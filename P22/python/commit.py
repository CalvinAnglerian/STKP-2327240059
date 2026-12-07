from xmlrpc.client import ServerProxy

p1 = ServerProxy("http://participant1:8001", allow_none=True)
p2 = ServerProxy("http://participant2:8002", allow_none=True)

p1.reset_state(1000, False)
p2.reset_state(1000, False)

tx_id = "TX-1"
amount = 250

# Phase 1: Prepare
vote1 = p1.prepare_2pc(tx_id, amount)
vote2 = p2.prepare_2pc(tx_id, amount)
print(f"Vote -> participant1: {vote1}, participant2: {vote2}")

# Phase 2: Commit or Abort
if vote1 == "COMMIT" and vote2 == "COMMIT":
    print("participant1:", p1.commit_2pc(tx_id))
    print("participant2:", p2.commit_2pc(tx_id))
    print("Hasil: GLOBAL_COMMIT")
else:
    print("participant1:", p1.abort_2pc(tx_id))
    print("participant2:", p2.abort_2pc(tx_id))
    print("Hasil: GLOBAL_ABORT")

print("State p1:", p1.get_state())
print("State p2:", p2.get_state())