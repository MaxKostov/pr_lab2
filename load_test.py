#!/usr/bin/env python3
"""
Load test script: spawn N concurrent requests to the server for a given path.
Usage:
  python3 load_test.py host port path concurrency requests_per_thread
Example:
  python3 load_test.py localhost 8000 /sample.pdf 10 1
"""
import threading, time, sys, socket

def make_request(host, port, path, results, idx):
    try:
        req = f"GET {path} HTTP/1.1\r\nHost: {host}\r\nConnection: close\r\n\r\n".encode()
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.connect((host, port))
            s.sendall(req)
            data = b''
            while True:
                part = s.recv(4096)
                if not part: break
                data += part
        results[idx] = len(data)
    except Exception as e:
        results[idx] = -1

if __name__ == '__main__':
    if len(sys.argv) < 6:
        print("Usage: load_test.py host port path concurrency requests_per_thread")
        sys.exit(1)
    host, port, path = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    concurrency = int(sys.argv[4])
    rpt = int(sys.argv[5])
    total = concurrency * rpt
    results = [None] * total
    threads = []
    start = time.time()
    idx = 0
    for i in range(concurrency):
        for j in range(rpt):
            t = threading.Thread(target=make_request, args=(host, port, path, results, idx))
            threads.append(t)
            idx += 1
            time.sleep(0.1)
    for t in threads: t.start()
    for t in threads: t.join()
    elapsed = time.time() - start
    success = sum(1 for r in results if r and r>0)
    print(f"Completed {len(results)} requests in {elapsed:.3f}s, success={success}")
