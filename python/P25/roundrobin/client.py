import time
import xmlrpc.client

client = xmlrpc.client.ServerProxy("http://proxy:9000", allow_none=True)

for i in range(1, 21):
    try:
        response = client.compute(i)
        print(f"Client menerima: {response}")
    except Exception as e:
        print(f"Request #{i} gagal: {e}")
    time.sleep(0.5)