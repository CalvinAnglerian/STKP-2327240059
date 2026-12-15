import os
import threading
import time
import xmlrpc.client
from xmlrpc.server import SimpleXMLRPCServer

PROXY_HOST = os.getenv("PROXY_HOST", "0.0.0.0")
PROXY_PORT = int(os.getenv("PROXY_PORT", "9000"))

default_workers = [
    "http://worker1:9001",
    "http://worker2:9001",
    "http://worker3:9001",
]
env_workers = os.getenv("WORKERS", "").strip()
WORKERS = [w.strip() for w in env_workers.split(",") if w.strip()] or default_workers

healthy_workers = []
lock = threading.Lock()
rr_index = 0


class TimeoutTransport(xmlrpc.client.Transport):
    def __init__(self, timeout=2.0, use_datetime=False):
        super().__init__(use_datetime=use_datetime)
        self.timeout = timeout

    def make_connection(self, host):
        conn = super().make_connection(host)
        conn.timeout = self.timeout
        return conn


def make_client(addr: str, timeout: float) -> xmlrpc.client.ServerProxy:
    transport = TimeoutTransport(timeout=timeout)
    return xmlrpc.client.ServerProxy(addr, transport=transport, allow_none=True)


def health_check_loop(interval: float = 2.0):
    global healthy_workers
    while True:
        alive = []
        for addr in WORKERS:
            try:
                backend = make_client(addr, timeout=1.0)
                if backend.ping() is True:
                    alive.append(addr)
            except Exception:
                pass

        with lock:
            if alive != healthy_workers:
                print(f"[HEALTH CHECK] Worker aktif: {alive}", flush=True)
            healthy_workers = alive

        time.sleep(interval)


def pick_worker() -> str:
    global rr_index
    with lock:
        if not healthy_workers:
            raise RuntimeError("Tidak ada worker sehat yang tersedia")
        target = healthy_workers[rr_index % len(healthy_workers)]
        rr_index += 1
        return target


class LoadBalancerRPC:
    def compute(self, x):
        target = pick_worker()
        print(f"[ROUTING] Request #{x} -> {target}", flush=True)
        backend = make_client(target, timeout=3.0)
        return backend.compute(x)


if __name__ == "__main__":
    threading.Thread(target=health_check_loop, daemon=True).start()

    server = SimpleXMLRPCServer((PROXY_HOST, PROXY_PORT), allow_none=True, logRequests=False)
    server.register_instance(LoadBalancerRPC())
    print(f"RPC Reverse Proxy & Load Balancer berjalan di {PROXY_HOST}:{PROXY_PORT}", flush=True)
    server.serve_forever()