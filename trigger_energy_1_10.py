import sys
import os
from PyQt5.QtCore import QCoreApplication

# Add src to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), 'src')))

from accelerator.accelerator import AcceleratorController

def main():
    # QCoreApplication is needed for QObject to work properly
    app = QCoreApplication(sys.argv)
    
    controller = AcceleratorController()
    
    print("Connecting to OPC UA Server at 10.0.30.111:4840...")
    print("Attempting to send command '1_10' (Room 1, Energy 10)...")
    
    # set_energy sends '{room_id}_{energy_val}' to ACSControlSequence
    # and waits for '{room_id}_{energy_val}_ready' in ACSResponseSignal
    success = controller.set_energy('1', '10')
    
    if success:
        print("✅ Success: Command '1_10' sent and acknowledged.")
    else:
        print("❌ Failure: Command failed or timed out.")
        print("Please check if the OPC UA server is running and accessible.")

if __name__ == '__main__':
    main()
