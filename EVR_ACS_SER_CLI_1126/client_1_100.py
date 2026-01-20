import socket
from opcua import ua, Server, Client
import json
from epics import PV
import os
import time
from datetime import datetime
import threading
import pandas as pd


class ACSOPCUAClient:
    def __init__(self, server_url):
        self.client = Client(server_url)
        self.client.timeout = 10
        self.client.connect()

        idx = self.client.get_namespace_index("http://acs.server.control")
        objects = self.client.get_objects_node()
        self.myobj = objects.get_child([f"{idx}:MyObject"])
        self.acs_control_sequence = self.myobj.get_child([f"{idx}:ACSControlSequence"])
        self.acs_response_signal = self.myobj.get_child([f"{idx}:ACSResponseSignal"])
        self.change_energy = self.myobj.get_child([f"{idx}:ChangeEnergy"])
        self.SetEnergy = self.myobj.get_child([f"{idx}:SetEnergy"])

    def set_energy_val_for_test(self, val):
        self.SetEnergy.set_value(val)
    
    def set_ACSControlSequence(self,val):
        self.acs_control_sequence.set_value(val)

    def stop(self):
        if self.client:
            self.client.disconnect()

def get_ip_address():
    # 默认使用本地回环地址，确保同机测试可连接
    return '127.0.0.1'

# def get_ip_address():
#     s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
#     try:
#         # doesn't even have to be reachable
#         s.connect(('10.255.255.255', 1))
#         IP = s.getsockname()[0]
#     except Exception:
#         IP = '127.0.0.1'
#     finally:
#         s.close()
#     return IP


ip = get_ip_address()
acs_client_url = f"opc.tcp://{ip}:4840"  # acs OPC客户端的URL
opcua_client = ACSOPCUAClient(acs_client_url)  # 修改为你的OPC UA服务器URL
url = "1_100"
opcua_client.set_ACSControlSequence(f"{url}")
t = 0
while True:
    ready = opcua_client.acs_response_signal.get_value()
    
    if ready==f"{url}_ready" or t>3:
        print(ready)
        break
    else:
        time.sleep(0.1)
        t+=0.1
