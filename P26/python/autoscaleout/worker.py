import os
import sys
import time
import threading
from socketserver import ThreadingMixIn
from xmlrpc.server import SimpleXMLRPCServer

WORKER_HOST = os.getenv("WORKER_HOST", "0.0.0.0")
WORKER_PORT = int(os.getenv("WORKER_PORT", "9000"))

class ThreadedXMLRPCServer(ThreadingMixIn, SimpleXMLRPCServer):
    daemon_threads = True

class WorkerNode:
    def __init__(self, name: str):
        self.name = name
        self.active = False if name == "worker3" else True
        self.busy = 0
        self.lock = threading.Lock()

    def ping(self) -> bool:
        return True

    def set_active(self, status: bool) -> bool:
        with self.lock:
            if self.active != status:
                self.active = status
                state = "ACTIVE (Scaled Out)" if status else "STANDBY (Scaled In)"
                print(f"[{self.name}] Status -> {state}", flush=True)
        return self.active

    def status(self) -> dict:
        with self.lock:
            return {"name": self.name, "active": self.active, "busy": self.busy}

    def process(self, task_id: int, duration: float = 2.0) -> str:
        with self.lock:
            if not self.active:
                return f"{self.name} STANDBY, task #{task_id} ditolak"
            self.busy += 1
            current_busy = self.busy

        print(f"[{self.name}] Mulai task #{task_id} (busy={current_busy})", flush=True)
        try:
            time.sleep(duration)
        finally:
            with self.lock:
                self.busy -= 1
                rem = self.busy

        print(f"[{self.name}] Selesai task #{task_id} (busy={rem})", flush=True)
        return f"OK dari {self.name} (task #{task_id})"


if __name__ == "__main__":
    worker_name = sys.argv[1] if len(sys.argv) > 1 else os.getenv("HOSTNAME", "worker1")
    node = WorkerNode(worker_name)
    server = ThreadedXMLRPCServer((WORKER_HOST, WORKER_PORT), allow_none=True, logRequests=False)
    server.register_instance(node)
    print(f"[{worker_name}] RPC Worker listening on {WORKER_HOST}:{WORKER_PORT} (active={node.active})", flush=True)
    server.serve_forever()