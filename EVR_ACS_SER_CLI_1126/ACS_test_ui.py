import socket
import sys
from PySide2.QtWidgets import QApplication, QWidget, QLabel, QLineEdit, QPushButton, QVBoxLayout, QMessageBox
from opcua import Client, ua

# 引入你的ACSOPCUAClient类
class ACSOPCUAClient:
    def __init__(self, server_url):
        self.client = Client(server_url)
        self.client.connect()

        root = self.client.get_root_node()
        self.myobj = root.get_child(["0:MyObject"])
        self.acs_control_sequence = self.myobj.get_child(["0:ACSControlSequence"])
        self.acs_response_signal = self.myobj.get_child(["0:ACSResponseSignal"])
        self.change_energy = self.myobj.get_child(["0:ChangeEnergy"])
        self.SetEnergy = self.myobj.get_child(['0:SetEnergy'])

    def set_energy_val_for_test(self, val):
        self.SetEnergy.set_value(val)

    def stop(self):
        if self.client:
            self.client.disconnect()

# 创建一个简单的UI
class EnergyControlApp(QWidget):
    def __init__(self, client):
        super().__init__()
        self.client = client
        self.initUI()

    def initUI(self):
        # 创建布局
        layout = QVBoxLayout()

        # 标签
        self.label = QLabel("Enter Energy Value:")
        layout.addWidget(self.label)

        # 输入框
        self.entry = QLineEdit(self)
        layout.addWidget(self.entry)

        # 按钮
        self.set_button = QPushButton("Set Energy", self)
        self.set_button.clicked.connect(self.set_energy)
        layout.addWidget(self.set_button)

        # 退出按钮
        self.quit_button = QPushButton("Quit", self)
        self.quit_button.clicked.connect(self.quit_app)
        layout.addWidget(self.quit_button)

        # 设置窗口布局
        self.setLayout(layout)
        self.setWindowTitle('Energy Control')

    def set_energy(self):
        try:
            # 获取输入框中的值并转换为float
            energy_value = float(self.entry.text())
            # 调用客户端的set_energy_val_for_test方法
            self.client.set_energy_val_for_test(energy_value)
            QMessageBox.information(self, "Success", "Energy value set successfully!")
        except ValueError:
            QMessageBox.critical(self, "Error", "Please enter a valid number.")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to set energy value: {e}")

    def quit_app(self):
        self.client.stop()
        self.close()
        
def get_ip_address():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # doesn't even have to be reachable
        s.connect(('10.255.255.255', 1))
        IP = s.getsockname()[0]
    except Exception:
        IP = '127.0.0.1'
    finally:
        s.close()
    return IP


# 主程序
if __name__ == "__main__":
    ip = get_ip_address()
    acs_client_url = f"opc.tcp://{ip}:4840"  # acs OPC客户端的URL
    opcua_client = ACSOPCUAClient(acs_client_url)  # 修改为你的OPC UA服务器URL
    app = QApplication(sys.argv)
    window = EnergyControlApp(opcua_client)
    window.show()
    sys.exit(app.exec_())
