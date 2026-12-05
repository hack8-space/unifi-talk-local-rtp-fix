import socket
import time
import sys

for _ in range(10):
    try:
        with socket.create_connection(("127.0.0.1", 3424), timeout=1):
            sys.exit(0)
    except OSError:
        time.sleep(0.5)

sys.exit(1)
