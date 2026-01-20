import argparse
import socket
import time

from ACSserverV2 import ACSOPCUAServer


def get_auto_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('10.255.255.255', 1))
        ip = s.getsockname()[0]
    except Exception:
        ip = '127.0.0.1'
    finally:
        s.close()
    return ip


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ip", default="127.0.0.1")
    parser.add_argument("--auto-ip", action="store_true")
    parser.add_argument("--port", type=int, default=4840)
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    ip = get_auto_ip() if args.auto_ip else args.ip
    OPCserver = ACSOPCUAServer(ip, port=args.port)

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        OPCserver.stop()
