import socket
import time 
from concurrent.futures import ThreadPoolExecutor

import psutil

def get_connections():
    """Return (local, remote, status, pid) for connections with a remote end."""
    rows = []
    try:
        conns = psutil.net_connections(kind="inet")
    except psutil.Accessdenied:
        return rows
    for c in conns:
        if not c.raddr:
            continue
        local = f"{c.laddr.ip}:{c.laddr.port}"
        remote = f"{c.raddr.ip}:{c.raddr.port}"
        rows.append((local, remote, c.status, c.pid or "-"))
    return rows
def ping(host="8.8.8.8", port=53, timeout=2.0):
    """Latency in ms, measured as TCP connect time. None if unreachable."""
    start = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            pass
    except OSError:
        return None
    return (time.perf_counter() - start) * 1000

def _check_port(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        if s.connect_ex(("127.0.0.1", port)) == 0:
            return port
        return None

def scan_localhost(start=1, end=1024):
    """Return a sorted list of open ports on this machine."""
    with ThreadPoolExecutor(max_workers=100) as pool:
        results = list(pool.map(_check_port, range(start, end + 1  )))
        return [p for p in results if p]
    