import json
import os
import sys
from xmlrpc.server import SimpleXMLRPCServer

CONFIG = {
    "1": {"name": "participant1", "port": 8001, "balance": 1000},
    "2": {"name": "participant2", "port": 8002, "balance": 1000},
}

cfg = CONFIG[sys.argv[1]]
NODE_NAME = cfg["name"]
PORT = cfg["port"]
INITIAL_BALANCE = cfg["balance"]
WAL_FILE = f"/app/log_{NODE_NAME}.jsonl"

state = {
    "node": NODE_NAME,
    "balance": INITIAL_BALANCE,
    "prepared": None,
    "committed_tx": [],
    "force_fail": False,
}


def append_wal(record: dict):
    """Menulis catatan status ke disk secara permanen (non-volatile log)."""
    with open(WAL_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
        f.flush()
        os.fsync(f.fileno())

def recover_from_wal():
    """Membaca ulang non-volatile log saat node mulai berjalan."""
    if not os.path.exists(WAL_FILE):
        return
    with open(WAL_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            entry = json.loads(line)
            event = entry.get("event")

            if event == "RESET":
                state["balance"] = int(entry["balance"])
                state["prepared"] = None
                state["committed_tx"] = []
                state["force_fail"] = bool(entry["force_fail"])
            elif event == "PREPARE":
                state["prepared"] = {
                    "tx_id": entry["tx_id"],
                    "amount": int(entry["amount"]),
                }
            elif event == "COMMIT":
                tx_id = entry["tx_id"]
                prep = state["prepared"]
                if prep and prep["tx_id"] == tx_id:
                    state["balance"] -= int(prep["amount"])
                    if tx_id not in state["committed_tx"]:
                        state["committed_tx"].append(tx_id)
                    state["prepared"] = None
            elif event == "ABORT":
                tx_id = entry["tx_id"]
                if state["prepared"] and state["prepared"]["tx_id"] == tx_id:
                    state["prepared"] = None
            elif event == "SAGA_STEP":
                state["balance"] = int(entry["balance"])
            elif event == "SAGA_COMPENSATE":
                state["balance"] = int(entry["balance"])

def reset_state(balance, force_fail):
    state["balance"] = int(balance)
    state["prepared"] = None
    state["committed_tx"] = []
    state["force_fail"] = bool(force_fail)
    append_wal({
        "event": "RESET",
        "balance": state["balance"],
        "force_fail": state["force_fail"],
    })
    return dict(state)

def get_state():
    return dict(state)

def prepare_2pc(tx_id, amount):
    amount = int(amount)
    if state["force_fail"] or state["balance"] < amount:
        append_wal({"event": "VOTE_ABORT", "tx_id": tx_id, "amount": amount})
        return "ABORT"

    state["prepared"] = {"tx_id": tx_id, "amount": amount}
    # Dicatat ke non-volatile log SEBELUM menjawab COMMIT ke coordinator
    append_wal({"event": "PREPARE", "tx_id": tx_id, "amount": amount})
    return "COMMIT"

def commit_2pc(tx_id):
    prep = state["prepared"]
    if prep and prep["tx_id"] == tx_id:
        # Dicatat ke non-volatile log SEBELUM menerapkan perubahan final
        append_wal({"event": "COMMIT", "tx_id": tx_id, "amount": prep["amount"]})
        state["balance"] -= int(prep["amount"])
        state["committed_tx"].append(tx_id)
        state["prepared"] = None
    return "ACK_COMMIT"

def abort_2pc(tx_id):
    if state["prepared"] and state["prepared"]["tx_id"] == tx_id:
        state["prepared"] = None
    append_wal({"event": "ABORT", "tx_id": tx_id})
    return "ACK_ABORT"


def saga_step(delta):
    delta = int(delta)
    if state["force_fail"] or (state["balance"] + delta < 0):
        return {"ok": False, "balance": state["balance"]}
    state["balance"] += delta
    append_wal({"event": "SAGA_STEP", "delta": delta, "balance": state["balance"]})
    return {"ok": True, "balance": state["balance"]}


def saga_compensate(compensate_delta):
    compensate_delta = int(compensate_delta)
    state["balance"] += compensate_delta
    append_wal({
        "event": "SAGA_COMPENSATE",
        "compensate_delta": compensate_delta,
        "balance": state["balance"],
    })
    return {"ok": True, "balance": state["balance"]}


if __name__ == "__main__":
    recover_from_wal()
    server = SimpleXMLRPCServer(("0.0.0.0", PORT), allow_none=True, logRequests=False)
    server.register_function(reset_state)
    server.register_function(get_state)
    server.register_function(prepare_2pc)
    server.register_function(commit_2pc)
    server.register_function(abort_2pc)
    server.register_function(saga_step)
    server.register_function(saga_compensate)
    print(f"[{NODE_NAME}] Listening on port {PORT}", flush=True)
    server.serve_forever()