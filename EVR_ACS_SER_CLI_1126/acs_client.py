from opcua import Client, ua
import time
import os
import json


class ACSOPCUAClient:
    def __init__(self, server_url):
        # 创建一个 OPC UA 客户端实例
        self.client = Client(server_url)

        # 连接到 OPC UA 服务器
        self.client.connect()

        # 获取引用到服务器上的对象和变量
        root = self.client.get_root_node()
        # 获取命名空间索引
        idx = self.client.get_namespace_index("http://acs.server.control")
        
        objects = self.client.get_objects_node()
        self.myobj = objects.get_child([f"{idx}:MyObject"])
        self.acs_control_sequence = self.myobj.get_child([f"{idx}:ACSControlSequence"])
        self.acs_response_signal = self.myobj.get_child([f"{idx}:ACSResponseSignal"])
        self.change_energy = self.myobj.get_child([f"{idx}:ChangeEnergy"])
        self.SetEnergy = self.myobj.get_child([f"{idx}:SetEnergy"])

        # 创建一个订阅对象
        self.sub = self.client.create_subscription(500, self)

        # 订阅服务器的变量
        # self.sub.subscribe_data_change(self.treatment_plans)

        # 加入一个回调函数
        # self.callback = callback
        self.first_call = True

    # def datachange_notification(self, node, val, data):
    #     # 当服务器的变量值改变时，这个方法会被调用
    #     if self.first_call:
    #         self.first_call = False
    #         return
    #     # print(f"New data change event: ACS Plan -> {val}")
    #
    #     self.callback(val)

    def set_control_val(self, val):
        self.acs_control_sequence.set_value(val)
        
    def set_energy_val_for_test(self, val):
        self.SetEnergy.set_value(val)

    def get_signal(self):
        # 从服务器获取最新的数据
        return self.acs_response_signal.get_value()

    def stop(self):
        # 删除订阅，然后断开连接
        if self.sub:
            try:
                self.sub.delete()
            except Exception as e:
                print(f'Error when deleting subscription: {e}')
        if self.client:
            try:
                self.client.disconnect()
            except Exception as e:
                print(f'Error when disconnecting client: {e}')

    @staticmethod
    def quit():
        # self.stop()  # 在结束程序之前先做一些清理工作
        os._exit(1)


