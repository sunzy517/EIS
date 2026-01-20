#opc_server_class
import socket
from opcua import ua, Server, Client
import json
from epics import PV
import os
import time
from datetime import datetime
import threading
import pandas as pd


class ACSOPCUAServer:
    def __init__(self, ip, port=4840):
        self.server = Server()  # 创建一个OPC UA服务器实例
        # ip_address = get_ip_address()  # 获取IP地址
        # print(ip_address)
        url = f"opc.tcp://{ip}:{port}"  # OPC UA服务器的URL

        self.server.set_endpoint(url)  # 设置服务器的URL
        self.server.set_security_policy([ua.SecurityPolicyType.NoSecurity])  # 设置服务器的安全策略，这里设置为无安全性

        # 注册命名空间
        uri = "http://acs.server.control"
        idx = self.server.register_namespace(uri)

        # 获取 Objects 文件夹节点
        objects = self.server.get_objects_node()
        
        # 使用 idx 创建对象和变量 (库会自动分配唯一 NodeId)
        self.myobj = objects.add_object(idx, "MyObject")  # 在 Objects 下添加一个对象"MyObject"

        # 在"MyObject"对象下添加控制变量和反馈变量
        self.ACSControlSequence = self.myobj.add_variable(idx, "ACSControlSequence", "")
        self.ACSControlSequence.set_writable()
        
        self.ACSResponseSignal = self.myobj.add_variable(idx, "ACSResponseSignal", "")
        self.ACSResponseSignal.set_writable()

        # 设置换能信号，正式时这里使用硬线
        self.ChangeEnergy = self.myobj.add_variable(idx, "ChangeEnergy", 0)
        self.ChangeEnergy.set_writable()

        # 设置指定能量信号，用于测试
        self.SetEnergy = self.myobj.add_variable(idx, "SetEnergy", 0)
        self.SetEnergy.set_writable()

        # 在"MyObject"对象下添加一个变量"Timestamp"，初始值为当前时间，并设置该变量为可写
        # self.timestamp = self.myobj.add_variable(idx, "Timestamp", datetime.now())
        # self.timestamp.set_writable()

        self.server.start()  # 启动服务器
        self.first_call = True

        self.energy_pv = PV('energy')

        # 创建字典来存储以及开启PV通道
        self.pv_channels = {
            'energy': PV('energy'),
            'dose': PV('dose'),
            'totalnumshoot':PV('totalnumshoot'),
            'totalnumspots':PV('totalnumspots'),
            'numshoot':PV('numshoot'),
            'EVG:SQMevt1.DELY':PV('EVG:SQMevt1_DELY'),  # 这里暂时用_代替.
            'EVG:SQMevt2.DELY':PV('EVG:SQMevt2_DELY'),
            'EVG:SQMevt1.ENM':PV('EVG:SQMevt3_ENM'),#
            'EVG:SQMevt2.ENM':PV('EVG:SQMevt4_ENM'),#
            'EVG:SQMevt1.ENMCTRL':PV('EVG:SQMevt3_ENMCTRL'),
            'EVG:SQMevt2.ENMCTRL':PV('EVG:SQMevt4_ENMCTRL'),
            'EVG.UPDATE':PV('EVG_UPDATE'),
            'open_shutter':PV("clapat:Shot_Mshutter_OPEN"),#xxxx
            'close_shutter':PV("clapat:Shot_Mshutter_CLOSE"),#xxx
            "shutter_state":PV("clapat:Shot_Mshutter_STATE"),#xxx
            "IT:PS:QuaH01:DataWrite":PV("IT:PS:QuaH01_DataWrite"),
            "IT:PS:QuaH02:DataWrite":PV("IT:PS:QuaH02_DataWrite"),
            #暂时get失败
            "34EVR01.PSEN":PV("34EVR01_PSEN"),
            "34EVR02.PSEN":PV("34EVR01_PSEN"),
            "34EVR03.PSEN":PV("34EVR01_PSEN"),
            "34EVR04.PSEN":PV("34EVR01_PSEN"),

            }

        # 创建一个嵌入的客户端
        # self.acs_client = Client(url)
        # self.acs_client.connect()

        # 订阅变量的改变

        # self.sub_handler = SubHandler(self)  # 创建一个处理器实例
        # self.subscription = self.acs_client.create_subscription(500, self.sub_handler)  # 500ms为发布间隔
        # # 使用客户端节点进行订阅，避免服务端节点与客户端订阅混用导致的属性读取错误
        # self.handle_change_energy = self.subscription.subscribe_data_change(self.acs_client.get_node(self.ChangeEnergy.nodeid))
        # self.handle_acs_control_sequence = self.subscription.subscribe_data_change(self.acs_client.get_node(self.ACSControlSequence.nodeid))
        # self.handle_set_energy = self.subscription.subscribe_data_change(self.acs_client.get_node(self.SetEnergy.nodeid))
        
        # 使用轮询方式替代内部客户端订阅，彻底解决死锁和超时问题
        self.start_monitoring()

        self.currentenergy = 0
        self.approx_energy = 0
        self.currentSequence = ""
        self.nextSequence = ""
        self.currentShootDose = 0  # 模拟当前发次剂量
        self.isrunning = True
        self.mode_is_experiment = True

        self.energy_current_data = {}
        self.event1_code = {}
        self.event2_code = {}
        self.magnet_name_sequence = ['QuaH01','QuaH02','QuaH03','QuaH04','QuaH05','QuaH06','QuaH07','QuaH08','QuaH09','QuaH10','QuaH11',
                                     'CorH01','CorH02','CorH03','CorH04','CorH05','CorH06','BenH01','BenH02','OcbH01','OcbH02']
        self.get_std_PVs()
        self.read_energy_current_data()

    def start_monitoring(self):
        """
        启动监控线程，轮询变量值的变化
        """
        self.monitor_running = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop)
        self.monitor_thread.daemon = True
        self.monitor_thread.start()

    def _monitor_loop(self):
        """
        监控循环，检测变量值变化并触发相应逻辑
        """
        # 初始化上一次的值
        last_seq = self.ACSControlSequence.get_value()
        last_change_energy = self.ChangeEnergy.get_value()
        last_set_energy = self.SetEnergy.get_value()
        
        while self.monitor_running:
            try:
                time.sleep(0.1)  # 100ms 轮询间隔
                
                # Check ACSControlSequence
                curr_seq = self.ACSControlSequence.get_value()
                if curr_seq != last_seq:
                    print(f'ACSControlSequence 改变，新的值为: {curr_seq}')
                    # 异步触发逻辑
                    self.update_new_sequence(curr_seq)
                    last_seq = curr_seq
                
                # Check ChangeEnergy
                curr_change_energy = self.ChangeEnergy.get_value()
                if curr_change_energy != last_change_energy:
                    print('换能')
                    self.threading_process_plan()
                    last_change_energy = curr_change_energy
                    
                # Check SetEnergy
                curr_set_energy = self.SetEnergy.get_value()
                if curr_set_energy != last_set_energy:
                    print(f'SetEnergy 改变，新的值为: {curr_set_energy}')
                    self.set_energy(curr_set_energy)
                    last_set_energy = curr_set_energy
            except Exception as e:
                print(f"Error in monitor loop: {e}")

    def get_pv_values(self):
        pv_values = {}
        for name, pv in self.pv_channels.items():
            pv_values[name] = pv.get()
        return pv_values

    def start_shutter(self,plans):
        self.ACSResponseSignal.set_value(plans + '_ready')
        print('ACSResponseSignal值置为', self.ACSResponseSignal.get_value())
        self.pv_channels["open_shutter"].put(1)
        self.pv_channels["shutter_state"].put(1)  # 模拟打开shutter

        self.pv_channels["34EVR01.PSEN"].put(1)
        self.pv_channels["34EVR02.PSEN"].put(1)
        self.pv_channels["34EVR03.PSEN"].put(1)
        self.pv_channels["34EVR04.PSEN"].put(1)

        print("打开shutter")
        
    def close_shutter(self,plans):
        self.ACSResponseSignal.set_value(plans + '_ready')
        print('ACSResponseSignal值置为', self.ACSResponseSignal.get_value())
        self.pv_channels["close_shutter"].put(1)

        self.pv_channels["34EVR01.PSEN"].put(0)
        self.pv_channels["34EVR02.PSEN"].put(0)
        self.pv_channels["34EVR03.PSEN"].put(0)
        self.pv_channels["34EVR04.PSEN"].put(0)
    
    # 更新变量"nextSequence"的值
    def update_nextSequence(self, plans):   # retired
        time.sleep(0.8)
        self.nextSequence = plans
        self.ACSResponseSignal.set_value(plans + '_ready')
        print('ACSResponseSignal值置为', self.ACSResponseSignal.get_value())

    def update_new_sequence(self, plans):
        # time.sleep(0.8)
        self.currentSequence = plans
        
        # Add check for empty plan
        if not plans or not str(plans).strip():
            print("Received empty sequence plan, ignoring.")
            return

        if plans == "stop":
            self.close_shutter(plans)
            return
        elif plans == "start":
            self.start_shutter(plans)
            return
            
        parts = self.currentSequence.split("_")
        try:
            # Filter out empty strings and convert to float
            numbers = [float(part) for part in parts if part.strip()]
        except ValueError as e:
            print(f"Error parsing sequence '{plans}': {e}")
            return

        if not numbers:
            print(f"No valid numbers parsed from sequence '{plans}'")
            return

        if len(numbers) == 3:  # 实验模式
            currentRoom = numbers[0]
            currentEnergy = numbers[1]
            doseLevel = numbers[2]
            self.mode_is_experiment = True
        elif len(numbers) == 2:  # 原始模式
            currentRoom = numbers[0]
            currentEnergy = numbers[1]
            self.mode_is_experiment = False
        self.pv_channels['EVG:SQMevt1.ENMCTRL'].put(1)
        self.pv_channels['EVG:SQMevt2.ENMCTRL'].put(1)
        self.currentenergy = currentEnergy
        self.approx_energy = round(currentEnergy/5) * 5
        self.set_EVR_PVs()
        # ready = selfomparc_hurrentcandmrefeaence_current()
        ready = self.check_pv_right()
        if ready:
            self.pv_channels['EVG:SQMevt1.ENMCTRL'].put(0)
            self.pv_channels['EVG:SQMevt2.ENMCTRL'].put(0)
            self.ACSResponseSignal.set_value(plans + '_ready')
            QUAH01 = PV("IT:PS:QuaH01:CurrentRead").get()
            QUAH02 = PV("IT:PS:QuaH02:CurrentRead").get()
            print(f"IT:PS:QuaH01:current:{QUAH01}")
            print(f"IT:PS:QuaH02:current:{QUAH02}")
            print('ACSResponseSignal值置为', self.ACSResponseSignal.get_value())
            # self.set_EVR_PVs_to1Hz
        else:
            print('磁铁电流未到位，ACSResponseSignal值未置为ready')

    def set_energy(self, energy):
        self.currentenergy = energy
        self.approx_energy = round(self.currentenergy/5) * 5
        self.set_EVR_PVs()

    def set_EVR_PVs(self):
        # 设置EVR的PV值

        ENM1 = int(self.event1_code[self.approx_energy],16)
        ENM2 = int(self.event2_code[self.approx_energy],16)

        if self.mode_is_experiment:
            # self.pv_channels['EVG:SQMevt1.DELY'].put(0)
            # self.pv_channels['EVG:SQMevt2.DELY'].put(8000)
            
            self.pv_channels['EVG:SQMevt1.ENM'].put(ENM1)
            self.pv_channels['EVG:SQMevt2.ENM'].put(ENM2)
            self.pv_channels['EVG.UPDATE'].put(1)
        else:
            # self.pv_channels['EVG:SQMevt1.DELY'].put(0)
            # self.pv_channels['EVG:SQMevt2.DELY'].put(8000)
            self.pv_channels['EVG:SQMevt1.ENM'].put(ENM1)
            self.pv_channels['EVG:SQMevt2.ENM'].put(ENM2)
            self.pv_channels['EVG.UPDATE'].put(1)
        print('EVR PVs设置完成')

    def set_EVR_PVs_to1Hz(self):  # retired
        ENM1 = 0x01
        ENM2 = 0x72

        self.pv_channels['EVG:SQMevt1.DELY'].put(0)
        self.pv_channels['EVG:SQMevt2.DELY'].put(8000)
        self.pv_channels['EVG:SQMevt1.ENM'].put(ENM1)
        self.pv_channels['EVG:SQMevt2.ENM'].put(ENM2)
        self.pv_channels['EVG.UPDATE'].put(1)
        print("给EVR服务器回复1Hz信号")
        # 给EVR服务器控制发送一Hz信号的变量置1
        
 

    def _get_db_conn(self):
        return pymysql.connect(
            host='10.0.20.4',
            user='root',
            password='clapa123456',
            database='beamline',
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )

    def get_std_PVs(self):
        try:
            conn = self._get_db_conn()
            try:
                with conn.cursor() as cursor:
                    # 查询wave_energy表
                    sql = "SELECT energy, event_code_1, event_code_2 FROM wave_energy"
                    cursor.execute(sql)
                    result = cursor.fetchall()

                    # 初始化两个字典
                    event1 = {}
                    event2 = {}
                    
                    for row in result:
                        try:
                            energy = int(row['energy'])
                            event1[energy] = row['event_code_1']
                            event2[energy] = row['event_code_2']
                        except ValueError:
                            print(f"Skipping invalid energy value: {row['energy']}")
                            continue

                    self.event1_code = event1
                    self.event2_code = event2
                    print(f"Successfully loaded {len(event1)} wave energy records from database")
            finally:
                conn.close()
        except Exception as e:
            print(f"Error loading wave_energy from database: {e}")
            self.event1_code = {}
            self.event2_code = {}

    def read_energy_current_data(self):
        try:
            conn = self._get_db_conn()
            try:
                with conn.cursor() as cursor:
                    # 查询magnet_standards表
                    sql = "SELECT energy, magnet_name, current_val FROM magnet_standards"
                    cursor.execute(sql)
                    result = cursor.fetchall()

                    # 重构数据为嵌套字典
                    data_dict = {}
                    for row in result:
                        try:
                            energy = int(row['energy'])
                            magnet = row['magnet_name']
                            val = float(row['current_val'])

                            if energy not in data_dict:
                                data_dict[energy] = {}
                            data_dict[energy][magnet] = val
                        except ValueError:
                            continue

                    self.energy_current_data = data_dict
                    print(f"Successfully loaded {len(data_dict)} energy current records from database")
            finally:
                conn.close()
        except Exception as e:
            print(f"Error loading magnet_standards from database: {e}")
            self.energy_current_data = {}

    def compare_current_and_reference(self):
        if self.currentenergy not in self.energy_current_data:
            print(f"No current data found for energy {self.currentenergy}")
            return False

        current_data = self.energy_current_data[self.currentenergy]
        ready = True
        for i in self.magnet_name_sequence:
            # Skip if magnet not in standard data
            if i not in current_data:
                print(f"Warning: No standard value for {i} at {self.currentenergy}MeV")
                continue

            tmp_PV_name =f"IT:PS:{i}:CurrentRead"
            try:
                current = PV(tmp_PV_name).get()
                if current is None:
                    print(f"Failed to get PV value for {tmp_PV_name}")
                    ready = False
                    continue
                    
                reference = current_data[i]
                reference_min = reference * 0.95
                reference_max = reference * 1.05
                
                if current < reference_min or current > reference_max:
                    print(f'{i}电流不在设定值上: Current={current}, Ref={reference} ({reference_min}-{reference_max})')
                    ready = False
            except Exception as e:
                print(f"Error checking current for {i}: {e}")
                ready = False
        
        return ready

#电源数据库检查，拉取mysql 10.0.20.4           能量表
    def change_energy(self):
        if hasattr(self, 'energy_thread') and self.energy_thread.is_alive():
            # 如果线程已经存在并且正在运行，更新标志以允许新的数据处理
            self.isrunning = False
            self.energy_thread.join()  # 等待现有线程完成

        self.currentSequence = self.nextSequence
        print('currentSequence:', self.currentSequence, "前面是currentsequence")

        # 重置打印标志和启动打印线程
        self.isrunning = True
        self.energy_thread = threading.Thread(target=self.print_energy)
        self.energy_thread.start()

    def print_energy(self):
        if not self.currentSequence:
            # print("Current sequence is empty")
            return
        parts = self.currentSequence.split("_")
        try:
            numbers = [float(part) for part in parts if part.strip()]
        except ValueError:
            print(f"Invalid sequence format: {self.currentSequence}")
            return

        if len(numbers) == 3:  # 实验模式
            currentRoom = numbers[0]
            currentEnergy = numbers[1]
            doseLevel = numbers[2]

            energy_pv = PV('energy')
            totalnumshoot_pv = PV('totalnumshoot')
            numshoot_pv = PV('numshoot')
            energy_pv.put(currentEnergy)
            count = 0
            while self.isrunning:

                if currentEnergy == 0:
                    print('stop')
                    self.isrunning = False  # 停止打印
                else:
                    count += 1
                    print(f"第{currentRoom}治疗室，{currentEnergy}MeV能量，{doseLevel}档位，第{count}发")
                    time.sleep(1)  # 每秒输出一次

            print('**********************************************')

        elif len(numbers) == 2:  # 原始模式
            currentRoom = numbers[0]
            currentEnergy = numbers[1]

            energy_pv = PV('energy')
            totalnumshoot_pv = PV('totalnumshoot')
            numshoot_pv = PV('numshoot')

            energy_pv.put(currentEnergy)
            count = 0
            while self.isrunning:

                if currentEnergy == 0:
                    print('stop')
                    self.isrunning = False  # 停止打印
                else:
                    count += 1
                    print(f"第{currentRoom}治疗室，{currentEnergy}MeV能量，第{count}发")
                    time.sleep(1)  # 每秒输出一次

            print('**********************************************')
        else:
            print('ACS Control Sequence计划格式错误')
            
    

    def threading_process_plan(self):
        # 这个函数会在值发生变化时被调用
        thread1 = threading.Thread(target=self.change_energy)
        thread1.start()

    # 停止服务器
    def stop(self):
        self.server.stop()

        # 关闭PV通道
        for pv in self.pv_channels.values():
            pv.clear_channel()


class SubHandler:
    """
    订阅回调处理器
    """
    def __init__(self, server_instance):
        self.server_instance = server_instance
        self.first_call = True
        self.first_call_control = True
        self.first_call_change_energy = True

    def datachange_notification(self, node, val, data):
        if self.server_instance.first_call:
            self.server_instance.first_call = False
            return

        # 使用线程异步处理，避免阻塞OPC UA订阅线程
        t = threading.Thread(target=self._handle_change_async, args=(node, val))
        t.daemon = True
        t.start()

    def _handle_change_async(self, node, val):
        # 比较 NodeId 而不是节点对象本身，因为回调中的 node 是客户端节点，而 server_instance 中的是服务端节点
        if node.nodeid == self.server_instance.ChangeEnergy.nodeid:
            print('换能')
            if self.first_call_change_energy:
                self.first_call_change_energy = False
                return
            self.server_instance.threading_process_plan()
        elif node.nodeid == self.server_instance.ACSControlSequence.nodeid:
            print('ACSControlSequence 改变，新的值为:', val)
            if self.first_call_control:
                self.first_call_control = False
                return
            self.server_instance.update_new_sequence(val)
        elif node.nodeid == self.server_instance.SetEnergy.nodeid:
            if self.first_call:
                self.first_call = False
                return
            
            print('SetEnergy 改变，新的值为:', val)
            self.server_instance.set_energy(val)
