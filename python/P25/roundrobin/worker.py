import os
import socket
from xmlrpc.server import SimpleXMLRPCServer

port = int(os.getenv("WORKER_PORT", "9001"))
node_id = os.getenv("NODE_ID") or socket.gethostname()

class WorkerService:
    def ping(self):
        return True

    def compute(self, x):
        return f"[{node_id}] memproses request #{x} -> hasil = {x * 10}"


server = SimpleXMLRPCServer(("0.0.0.0", port), allow_none=True, logRequests=False)
server.register_instance(WorkerService())
print(f"{node_id} siap menerima RPC di port {port}", flush=True)
server.serve_forever()