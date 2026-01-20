import sys
import time
import configparser
from opcua import Client
from beam.accelerator_controller import AcceleratorController

def test_integration():
    # Load Config
    config = configparser.ConfigParser()
    config.read(r'd:\E\EISV1.1\src\config\opcua_node.ini', encoding='utf-8')
    
    # 从配置读取加速器本地调试地址
    url = config.get('Accelerator', 'OPCUA_SERVER_ACC', fallback='opc.tcp://10.0.30.111:4840')
    
    client = Client(url)
    try:
        client.connect()
        print("Connected to Server")
        
        controller = AcceleratorController(client, config)
        
        # Test 1: Change Energy
        print("\n--- Test 1: Change Energy ---")
        success = controller.change_energy(150.5)
        if success:
            print("PASS: Change Energy")
        else:
            print("FAIL: Change Energy")
            
        # Test 2: Request Beam Start
        print("\n--- Test 2: Request Beam Start ---")
        success = controller.request_beam("start")
        if success:
            print("PASS: Request Beam Start")
        else:
            print("FAIL: Request Beam Start")

        # Test 3: Request Beam Stop
        print("\n--- Test 3: Request Beam Stop ---")
        success = controller.request_beam("stop")
        if success:
            print("PASS: Request Beam Stop")
        else:
            print("FAIL: Request Beam Stop")
            
    except Exception as e:
        print(f"Test Failed: {e}")
    finally:
        try:
            client.disconnect()
        except Exception as e:
            print(f"Disconnect error: {e}")

if __name__ == "__main__":
    test_integration()
