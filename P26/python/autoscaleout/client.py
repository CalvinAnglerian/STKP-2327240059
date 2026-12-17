import sys
import time
import threading
from xmlrpc.client import ServerProxy

PROXY_URL = "http://proxy:9000"
DEFAULT_DURATION = 3.0

def send_task(task_id: int, duration: float = DEFAULT_DURATION):
    start = time.perf_counter()
    proxy = ServerProxy(PROXY_URL, allow_none=True)
    result = proxy.submit_task(task_id, duration)
    elapsed = time.perf_counter() - start
    print(f"[CLIENT] {result} ({elapsed:.2f}s)", flush=True)


def run_batch(total_requests: int, stagger: float = 0.02):
    threads = [
        threading.Thread(target=send_task, args=(i, DEFAULT_DURATION))
        for i in range(1, total_requests + 1)
    ]
    start_all = time.perf_counter()
    for t in threads:
        t.start()
        if stagger > 0:
            time.sleep(stagger)
    for t in threads:
        t.join()
    total_time = time.perf_counter() - start_all
    print(f"[CLIENT] Selesai {total_requests} request dalam {total_time:.2f}s", flush=True)


def get_request_count():
    if len(sys.argv) >= 2:
        return int(sys.argv[1])

    raw = input("Masukkan jumlah request (atau 'q' untuk keluar): ").strip()
    if raw.lower() in ("q", "exit"):
        return None
    return int(raw)

if __name__ == "__main__":
    while True:
        try:
            count = get_request_count()
            if count is None:
                break
            if count <= 0:
                print("[CLIENT] Jumlah request harus lebih dari 0.", flush=True)
                if len(sys.argv) >= 2:
                    break
                continue

            run_batch(total_requests=count)

            if len(sys.argv) >= 2:
                break
        except ValueError:
            print("[CLIENT] Input tidak valid. Masukkan angka bulat.", flush=True)
            if len(sys.argv) >= 2:
                break
        except KeyboardInterrupt:
            print("\n[CLIENT] Dihentikan.", flush=True)
            break