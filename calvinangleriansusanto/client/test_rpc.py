import xmlrpc.client
 
proxy = xmlrpc.client.ServerProxy(
    "http://localhost:8080/RPC2",
    allow_none=True
)
 
print("Pengujian Service Pesan")
 
for i in range(1, 9):
    try:
        hasil = proxy.hallo()
        print(f"Request #{i}: {hasil}")
    except Exception as e:
        print(f"Request #{i} gagal: {e}")
