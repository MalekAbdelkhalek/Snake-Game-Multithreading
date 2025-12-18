#snakegame/client/network.py
import threading
import json

def network_reader(sock, recv_q, stop_event):
    f = sock.makefile('r')
    while not stop_event.is_set():
        line = f.readline()
        if not line:
            stop_event.set()
            break
        try:
            msg = json.loads(line.strip())
            recv_q.put(msg)
        except Exception:
            continue

def send_dir(sock, d):
    try:
        sock.sendall((json.dumps({'type':'dir', 'payload': d}) + '\n').encode())
    except Exception:
        pass
