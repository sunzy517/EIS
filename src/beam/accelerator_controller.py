import time
from opcua import ua

class AcceleratorController:
    def __init__(self, client, config):
        """
        Initialize the AcceleratorController.
        :param client: OPC UA Client object (connected).
        :param config: ConfigParser object containing node configuration.
        """
        self.client = client
        self.config = config
        
        # Read NodeIDs from config
        # Assuming config section 'Room1ACS' matches the updated opcua_node.ini
        self.node_control_sequence = self.config.get('Room1ACS', 'ACS_Control_Sequence')
        self.node_response_signal = self.config.get('Room1ACS', 'ACS_Response_Signal')
        self.node_change_energy = self.config.get('Room1ACS', 'Change_Energy')
        self.node_set_energy = self.config.get('Room1ACS', 'Set_Energy')
        
        self.stop_cmd = self.config.get('Room1ACS', 'ACS_STOP')
        self.ready_status = self.config.get('Room1ACS', 'ACS_Ready_Status')
        self.timeout_status = self.config.get('Room1ACS', 'ACS_Timeout_Status')

    def change_energy(self, energy_value, timeout=10):
        """
        Request energy change.
        1. Set 'Set_Energy' to energy_value.
        2. Set 'Change_Energy' to 1 (Trigger).
        3. Wait for 'Change_Energy' to return to 0 (Done) or timeout.
        :param energy_value: Target energy (float/int).
        :param timeout: Timeout in seconds.
        :return: True if successful, False otherwise.
        """
        try:
            print(f"AcceleratorController: Requesting Energy Change to {energy_value}...")
            # 1. Set Energy Value
            node_set = self.client.get_node(self.node_set_energy)
            node_set.set_value(float(energy_value))
            
            # 2. Trigger Change
            node_change = self.client.get_node(self.node_change_energy)
            node_change.set_value(1, varianttype=ua.VariantType.Int16) # Or Int32/UInt16 depending on server. Server uses 0 (int).
            
            # 3. Wait for completion
            start_time = time.time()
            while time.time() - start_time < timeout:
                val = node_change.get_value()
                if val == 0:
                    print("AcceleratorController: Energy Change Completed.")
                    return True
                time.sleep(0.2)
            
            print("AcceleratorController: Energy Change Timeout.")
            return False
        except Exception as e:
            print(f"AcceleratorController: Error in change_energy: {e}")
            return False

    def request_beam(self, command, timeout=10):
        """
        Request beam control (start/stop).
        1. Write command to 'ACS_Control_Sequence'.
        2. Wait for 'ACS_Response_Signal' to contain '{command}_ready'.
        :param command: "start" or "stop" (as per config).
        :param timeout: Timeout in seconds.
        :return: True if successful, False otherwise.
        """
        try:
            print(f"AcceleratorController: Requesting Beam: {command}")
            node_seq = self.client.get_node(self.node_control_sequence)
            node_resp = self.client.get_node(self.node_response_signal)
            
            node_seq.set_value(str(command))
            
            # Construct expected response, e.g. "start_ready"
            expected_response = f"{command}_{self.ready_status}"
            
            start_time = time.time()
            while time.time() - start_time < timeout:
                response = node_resp.get_value()
                if expected_response in str(response):
                    print(f"AcceleratorController: Beam Request '{command}' Successful.")
                    return True
                if self.timeout_status in str(response):
                    print(f"AcceleratorController: Beam Request '{command}' Failed (Timeout reported by server).")
                    return False
                time.sleep(0.2)
                
            print(f"AcceleratorController: Beam Request '{command}' Timeout.")
            return False
        except Exception as e:
            print(f"AcceleratorController: Error in request_beam: {e}")
            return False
