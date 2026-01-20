import sys
import time
from opcua import ua, Server

class LocalMockServer:
    def __init__(self):
        # Setup server
        self.server = Server()
        # 监听所有网卡，端口4840
        self.server.set_endpoint("opc.tcp://0.0.0.0:4840")
        
        # Setup namespace
        uri = "http://examples.freeopcua.github.io"
        idx = self.server.register_namespace(uri)

        # Get Objects node
        objects = self.server.get_objects_node()

        # Populate address space
        self.myobj = objects.add_object(idx, "MyObject")

        # 强制使用 opcua_node.ini 中配置的 String NodeID (Namespace Index = 2)
        # 配置中: ns=2;s=ACSControlSequence
        ns = 2
        
        print(f"Creating nodes in namespace {ns}...")

        # 1. ACSControlSequence (String)
        self.ACSControlSequence = self.myobj.add_variable(f"ns={ns};s=ACSControlSequence", "ACSControlSequence", "")
        self.ACSControlSequence.set_writable()
        
        # 2. ACSResponseSignal (String)
        self.ACSResponseSignal = self.myobj.add_variable(f"ns={ns};s=ACSResponseSignal", "ACSResponseSignal", "")
        self.ACSResponseSignal.set_writable()
        
        # 3. ChangeEnergy (Int)
        self.ChangeEnergy = self.myobj.add_variable(f"ns={ns};s=ChangeEnergy", "ChangeEnergy", 0)
        self.ChangeEnergy.set_writable()
        
        # 4. SetEnergy (Int/Float - based on usage, usually Double or Int)
        self.SetEnergy = self.myobj.add_variable(f"ns={ns};s=SetEnergy", "SetEnergy", 0)
        self.SetEnergy.set_writable()

        print("Nodes created successfully.")

    def start(self):
        self.server.start()
        print("Mock ACS Server started at opc.tcp://0.0.0.0:4840")
        print("Press Ctrl+C to stop.")
        
        try:
            while True:
                time.sleep(0.5)
                # --- Simulation Logic ---
                
                # 1. 模拟换能逻辑
                # 当 Client 写 SetEnergy 并置 ChangeEnergy=1 时
                change_val = self.ChangeEnergy.get_value()
                if change_val == 1:
                    target_energy = self.SetEnergy.get_value()
                    print(f"[Server] 收到换能请求 -> 目标能量: {target_energy}")
                    
                    # 模拟耗时
                    time.sleep(1)
                    
                    # 复位 ChangeEnergy (表示完成)
                    self.ChangeEnergy.set_value(0)
                    print("[Server] 换能完成 (ChangeEnergy reset to 0)")
                
                # 2. 模拟出束/控制逻辑
                # 当 Client 写 ACSControlSequence (如 "1_200" 或 "start"/"stop")
                ctrl_seq = self.ACSControlSequence.get_value()
                if ctrl_seq:
                    print(f"[Server] 收到控制指令: {ctrl_seq}")
                    
                    # 简单回显逻辑：回复 "{cmd}_ready"
                    # EIS Client 期望收到 "{cmd}_ready"
                    response = f"{ctrl_seq}_ready"
                    self.ACSResponseSignal.set_value(response)
                    print(f"[Server] 回复信号: {response}")
                    
                    # 清空指令以避免重复处理 (可选)
                    self.ACSControlSequence.set_value("")
                        
        except KeyboardInterrupt:
            print("Server stopping...")
        finally:
            self.server.stop()

if __name__ == "__main__":
    server = LocalMockServer()
    server.start()
