from xmlrpc.client import ServerProxy

p1 = ServerProxy("http://participant1:8001", allow_none=True)
p2 = ServerProxy("http://participant2:8002", allow_none=True)

p1.reset_state(1000, False)
p2.reset_state(100, False)

step1 = p1.saga_step(-300)
print("Step 1 (p1 -300):", step1)

step2 = p2.saga_step(-250)
print("Step 2 (p2 -250):", step2)

if step1["ok"] and not step2["ok"]:
    comp1 = p1.saga_compensate(300)
    print("Kompensasi p1 (+300):", comp1)

print("State akhir p1:", p1.get_state())
print("State akhir p2:", p2.get_state())