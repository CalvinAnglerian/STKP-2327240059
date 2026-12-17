import os
import threading
import time
import xmlrpc.client
from socketserver import ThreadingMixIn
from xmlrpc.server import SimpleXMLRPCServer

PROXY_HOST = os.getenv("PROXY_HOST", "0.0.0.0")
PROXY_PORT = int(os.getenv("PROXY_PORT", "9000"))

default_workers = [
    "http://worker1:9000",
    "http://worker2:9000",
    "http://worker3:9000",
]
env_workers = os.getenv("WORKERS", "").strip()
WORKERS = [w.strip() for w in env_workers.split(",") if w.strip()] or default_workers

PRIMARY_WORKERS = WORKERS[:-1] if len(WORKERS) > 1 else WORKERS
SCALE_WORKER = WORKERS[-1] if len(WORKERS) > 1 else None

THRESHOLD_PER_WORKER = int(os.getenv("SCALE_THRESHOLD", "2"))

healthy_workers = []
scaled_out = False
lock = threading.Lock()
rr_index = 0


class ThreadedXMLRPCServer(ThreadingMixIn, SimpleXMLRPCServer):
    daemon_threads = True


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


def sync_scale_worker_state(active: bool):
    if not SCALE_WORKER:
        return
    try:
        make_client(SCALE_WORKER, timeout=1.5).set_active(active)
    except Exception:
        pass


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


def get_worker_load(addr: str) -> int:
    try:
        info = make_client(addr, timeout=1.0).status()
        if isinstance(info, dict):
            return int(info.get("busy", 0))
    except Exception:
        pass
    return 0


def pick_worker_with_autoscaling() -> str:
    global rr_index, scaled_out

    with lock:
        alive_set = set(healthy_workers)
        alive_primary = [w for w in PRIMARY_WORKERS if w in alive_set]
        scale_healthy = (SCALE_WORKER in alive_set) if SCALE_WORKER else False

        if not alive_primary and not scale_healthy:
            raise RuntimeError("Tidak ada worker sehat yang tersedia")

        loads = {w: get_worker_load(w) for w in (alive_primary + ([SCALE_WORKER] if scale_healthy else []))}

        overloaded = bool(alive_primary) and all(loads.get(w, 0) >= THRESHOLD_PER_WORKER for w in alive_primary)
        total_primary_busy = sum(loads.get(w, 0) for w in alive_primary)

        if scale_healthy and overloaded and not scaled_out:
            scaled_out = True
            sync_scale_worker_state(True)
            print(f"[AUTOSCALE] SCALE OUT -> {SCALE_WORKER} aktif (loads={loads})", flush=True)
        elif (not scale_healthy or (not overloaded and scaled_out and total_primary_busy == 0)) and scaled_out:
            scaled_out = False
            sync_scale_worker_state(False)
            print(f"[AUTOSCALE] SCALE IN -> {SCALE_WORKER} kembali standby", flush=True)

        candidates = list(alive_primary)
        if scale_healthy and (scaled_out or not alive_primary):
            candidates.append(SCALE_WORKER)

        min_load = min(loads.get(w, 0) for w in candidates)
        least_busy = [w for w in candidates if loads.get(w, 0) == min_load]
        target = least_busy[rr_index % len(least_busy)]
        rr_index += 1
        return target


class LoadBalancerRPC:
    def submit_task(self, task_id: int, duration: float = 2.0):
        target = pick_worker_with_autoscaling()
        print(f"[ROUTING] Task #{task_id} -> {target}", flush=True)
        backend = make_client(target, timeout=10.0)
        return backend.process(task_id, duration)


if __name__ == "__main__":
    sync_scale_worker_state(False)
    threading.Thread(target=health_check_loop, daemon=True).start()

    server = ThreadedXMLRPCServer((PROXY_HOST, PROXY_PORT), allow_none=True, logRequests=False)
    server.register_instance(LoadBalancerRPC())
    print(f"RPC Reverse Proxy, Health Check & Autoscaler berjalan di {PROXY_HOST}:{PROXY_PORT}", flush=True)
    server.serve_forever()