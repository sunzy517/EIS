from PyQt5.QtCore import QObject, pyqtSignal
import time
import configparser
import os

# 设置EPICS环境变量，必须在import epics之前
os.environ['EPICS_CA_ADDR_LIST'] = '10.0.24.31 10.0.21.75 10.0.30.14'
os.environ['EPICS_CA_AUTO_ADDR_LIST'] = 'NO'
import epics

from opcua_connect.OPCUAConnection import OPCUAConnectionManager
from opcua import ua

import traceback

class AcceleratorController(QObject):
    log_signal = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        path = os.path.join(base_dir, 'config', 'opcua_node.ini')
        self.config = configparser.ConfigParser()
        self.config.read(path, encoding='utf-8')
        self.url = self.config.get('Accelerator', 'OPCUA_SERVER_ACC', fallback='')
        self.w_str_control = self.config.get('Accelerator', 'W_STR_CONTROL', fallback='')
        self.r_str_response = self.config.get('Accelerator', 'R_STR_RESPONSE', fallback='')
        self.conn = None
        self.energy_pv_name = 'energy'
        self.shot_count_pv_name = 'clapa:C_S:Shot_total_numb'

    def _get_client(self):
        if not self.url:
            print('AcceleratorController: 缺少OPCUA地址配置')
            self.log_signal.emit('缺少OPCUA地址配置')
            return None
        try:
            if self.conn is None:
                self.conn = OPCUAConnectionManager.get_connection(self.url)
            client = self.conn.get_client()
            if client:
                client.timeout = 15 
            return client
        except Exception as e:
            print(f'AcceleratorController: 连接异常: {e}')
            self.log_signal.emit(f'连接异常: {e}')
            return None

    def set_energy(self, room_id, energy_val, mode='direct') -> bool:
        """
        切换能量
        mode='trigger': 触发模式 (OPC UA 发送 "1_200", 等待 "1_200_ready")
        mode='direct': 直连模式 (EPICS 直接写 energy PV)
        """
        if mode == 'trigger':
            cmd = f'{room_id}_{int(energy_val)}'
            log_msg = f'正在使用[触发模式]通过 OPC UA 切换能量: {cmd}'
            print(f'AcceleratorController: {log_msg}')
            self.log_signal.emit(log_msg)
            
            client = self._get_client()
            if client is None:
                print('AcceleratorController: OPC UA未连接')
                self.log_signal.emit('OPC UA未连接')
                return False
                
            try:
                control_node = None
                response_node = None
                try:
                    idx = client.get_namespace_index("http://acs.server.control")
                    objects = client.get_objects_node()
                    myobj = objects.get_child([f"{idx}:MyObject"])
                    control_node = myobj.get_child([f"{idx}:ACSControlSequence"])
                    response_node = myobj.get_child([f"{idx}:ACSResponseSignal"])
                except Exception:
                    control_node = client.get_node(f'ns=2;s={self.w_str_control}')
                    response_node = client.get_node(f'ns=2;s={self.r_str_response}')
                    
                control_node.set_value(ua.Variant(cmd, ua.VariantType.String))
                expected = f'{cmd}_ready'
                start = time.time()
                last_log = 0
                while time.time() - start < 30:
                    val = response_node.get_value()
                    if expected in str(val):
                        print(f'AcceleratorController: 换能就绪 {expected}')
                        self.log_signal.emit(f'换能就绪 {expected}')
                        return True
                    now = time.time()
                    if now - last_log >= 1:
                        self.log_signal.emit(f'等待就绪中 当前响应: {val}')
                        last_log = now
                    time.sleep(0.1)
                print('AcceleratorController: 换能超时')
                self.log_signal.emit('换能超时')
                return False
            except Exception as e:
                print(f'AcceleratorController: 触发模式换能异常: {e}')
                traceback.print_exc()
                self.log_signal.emit(f'触发模式换能异常: {e}')
                return False

        elif mode == 'direct':
            target_energy = int(energy_val)
            log_msg = f'正在使用[直连模式]通过 EPICS 直写 PV: Room={room_id}, Energy={target_energy}'
            print(f'AcceleratorController: {log_msg}')
            self.log_signal.emit(log_msg)
            
            try:
                # 连接PV
                pv = epics.PV(self.energy_pv_name, connection_timeout=2.0)
                
                # 检查连接状态
                if not pv.connect(timeout=2.0):
                    err_msg = f'EPICS PV连接失败: {self.energy_pv_name} (IOC IP: {os.environ.get("EPICS_CA_ADDR_LIST")})'
                    print(f'AcceleratorController: {err_msg}')
                    self.log_signal.emit(err_msg)
                    return False
                    
                # 写入值
                self.log_signal.emit(f'正在写入PV {self.energy_pv_name} = {target_energy} ...')
                status = pv.put(target_energy, wait=True, timeout=5.0)
                
                if status == 1:
                    success_msg = f'EPICS写入成功: {self.energy_pv_name} -> {target_energy}'
                    print(f'AcceleratorController: {success_msg}')
                    self.log_signal.emit(success_msg)
                    return True
                else:
                    fail_msg = f'EPICS写入返回失败状态: {status}'
                    print(f'AcceleratorController: {fail_msg}')
                    self.log_signal.emit(fail_msg)
                    return False
                    
            except Exception as e:
                err_msg = f'EPICS切换能量异常: {e}'
                print(f'AcceleratorController: {err_msg}')
                traceback.print_exc()
                self.log_signal.emit(err_msg)
                return False
        
        else:
            print(f'AcceleratorController: 未知模式 {mode}')
            return False

    def set_shot_count(self, count: int) -> bool:
        """
        设置辐照发次（基于当前值累加）
        """
        try:
            log_msg = f'正在设置辐照发次，增量: {count}'
            print(f'AcceleratorController: {log_msg}')
            self.log_signal.emit(log_msg)
            
            # 连接PV
            pv = epics.PV(self.shot_count_pv_name, connection_timeout=2.0)
            
            if not pv.connect(timeout=2.0):
                err_msg = f'EPICS PV连接失败: {self.shot_count_pv_name}'
                print(f'AcceleratorController: {err_msg}')
                self.log_signal.emit(err_msg)
                return False
                
            # 读取当前值
            current_val = pv.get()
            if current_val is None:
                err_msg = f'读取当前发次失败'
                self.log_signal.emit(err_msg)
                return False
                
            # 计算目标值
            target = int(current_val) + int(count)
            self.log_signal.emit(f'当前发次: {current_val}, 目标发次: {target}')
            
            # 写入目标值
            status = pv.put(target, wait=True, timeout=3.0)
            
            if status == 1:
                success_msg = f'发次设置成功: {current_val} -> {target}'
                self.log_signal.emit(success_msg)
                return True
            else:
                fail_msg = f'发次设置失败，状态码: {status}'
                self.log_signal.emit(fail_msg)
                return False
                
        except Exception as e:
            err_msg = f'设置发次异常: {e}'
            print(f'AcceleratorController: {err_msg}')
            traceback.print_exc()
            self.log_signal.emit(err_msg)
            return False

    def set_beam_state(self, is_on: bool) -> bool:
        cmd = 'start' if is_on else 'stop'
        print(f'AcceleratorController: 发送出束指令 {cmd}')
        self.log_signal.emit(f'发送出束指令 {cmd}')
        client = self._get_client()
        if client is None:
            print('AcceleratorController: OPC UA未连接')
            self.log_signal.emit('OPC UA未连接')
            return False
        try:
            control_node = None
            response_node = None
            try:
                idx = client.get_namespace_index("http://acs.server.control")
                objects = client.get_objects_node()
                myobj = objects.get_child([f"{idx}:MyObject"])
                control_node = myobj.get_child([f"{idx}:ACSControlSequence"])
                response_node = myobj.get_child([f"{idx}:ACSResponseSignal"])
            except Exception:
                control_node = client.get_node(f'ns=2;s={self.w_str_control}')
                response_node = client.get_node(f'ns=2;s={self.r_str_response}')
            control_node.set_value(ua.Variant(cmd, ua.VariantType.String))
            expected = f'{cmd}_ready'
            start = time.time()
            last_log = 0
            while time.time() - start < 30:
                val = response_node.get_value()
                if expected in str(val):
                    print(f'AcceleratorController: 出束就绪 {expected}')
                    self.log_signal.emit(f'出束就绪 {expected}')
                    return True
                now = time.time()
                if now - last_log >= 1:
                    self.log_signal.emit(f'等待就绪中 当前响应: {val}')
                    last_log = now
                time.sleep(0.1)
            print('AcceleratorController: 出束超时')
            self.log_signal.emit('出束超时')
            return False
        except Exception as e:
            print(f'AcceleratorController: 出束异常: {e}')
            self.log_signal.emit(f'出束异常: {e}')
            return False
