import os, random, socket, threading, time
from xmlrpc.client import ServerProxy
from xmlrpc.server import SimpleXMLRPCServer

NODE_ID = os.uname().nodename
NODES = ["node1", "node2", "node3"]
PEERS = [f"http://{n}:8000" for n in NODES if n != NODE_ID]
QUORUM = (len(NODES) // 2) + 1

term, role, voted_for, leader_id = 0, "Follower", None, None
log = []
last_hb = time.time()


def call_rpc(url, method, *args):
    socket.setdefaulttimeout(0.4)
    try:
        return getattr(ServerProxy(url, allow_none=True), method)(*args)
    except Exception:
        return None

def request_vote(cand_term, cand_id):
    global term, role, voted_for, last_hb
    if cand_term > term:
        term, role, voted_for = cand_term, "Follower", None
    if cand_term == term and voted_for in (None, cand_id):
        voted_for, last_hb = cand_id, time.time()
        return True
    return False

def heartbeat(leader_term, l_id, leader_log):
    global term, role, leader_id, log, last_hb
    if leader_term >= term:
        term, role, leader_id, log, last_hb = leader_term, "Follower", l_id, leader_log, time.time()
        return True
    return False

def propose(data):
    if role != "Leader":
        return f"Ditolak: {NODE_ID} adalah {role} (Leader: {leader_id})"
    log.append((term, data))
    acks = 1 + sum(1 for p in PEERS if call_rpc(p, "heartbeat", term, NODE_ID, log))
    status = "COMMITTED" if acks >= QUORUM else "GAGAL KUORUM"
    print(f"[{NODE_ID}] '{data}' -> {status} ({acks}/{len(NODES)})", flush=True)
    return f"{status} (suara={acks}/{len(NODES)}, kuorum={QUORUM})"

def status():
    return {"node": NODE_ID, "role": role, "term": term, "leader": leader_id, "log": log}

def loop():
    global term, role, voted_for, leader_id
    timeout = random.uniform(1.5, 2.5)
    while True:
        time.sleep(0.3)
        if role == "Leader":
            for p in PEERS:
                call_rpc(p, "heartbeat", term, NODE_ID, log)
        elif time.time() - last_hb > timeout:
            timeout = random.uniform(1.5, 2.5)
            term += 1
            role, voted_for, leader_id = "Candidate", NODE_ID, None
            votes = 1 + sum(1 for p in PEERS if call_rpc(p, "request_vote", term, NODE_ID))
            if votes >= QUORUM:
                role, leader_id = "Leader", NODE_ID
                print(f"[{NODE_ID}] Menjadi LEADER (term={term}, suara={votes}/{len(NODES)})", flush=True)

if __name__ == "__main__":
    threading.Thread(target=loop, daemon=True).start()
    srv = SimpleXMLRPCServer(("0.0.0.0", 8000), allow_none=True, logRequests=False)
    for fn in (request_vote, heartbeat, propose, status):
        srv.register_function(fn)
    print(f"[{NODE_ID}] Aktif | Peers={PEERS} | Kuorum={QUORUM}", flush=True)
    srv.serve_forever()