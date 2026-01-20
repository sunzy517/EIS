from opcua import Client
import time
import traceback

url = "opc.tcp://127.0.0.1:4840"
node_id = "ns=2;s=ACSControlSequence"
cmd = "1_30"

print(f"Connecting to {url}...")
client = Client(url)
# 显式设置超时为 10 秒
client.timeout = 10

try:
    client.connect()
    print("✅ Connected!")
    
    node = client.get_node(node_id)
    print(f"Sending command '{cmd}' to node {node_id}...")
    
    start_time = time.time()
    node.set_value(cmd)
    end_time = time.time()
    
    print(f"✅ Success! Write took {end_time - start_time:.2f} seconds.")

except Exception as e:
    print(f"❌ Failed: {e}")
    traceback.print_exc()
finally:
    try:
        client.disconnect()
        print("Disconnected.")
    except:
        pass
