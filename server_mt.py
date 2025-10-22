#!/usr/bin/env python3
"""
Concurrent HTTP server for Lab 2.
Features:
- Thread pool to handle requests concurrently.
- Per-file request counters with optional naive (race) demonstration and locked version.
- Simple rate limiting per client IP (~5 requests/sec) using sliding window.
- Serves .html, .png, .pdf and directory listings.
Usage:
  python3 server_mt.py <port> <directory> [--workers N] [--naive-counter]
Example:
  python3 server_mt.py 8000 site --workers 8
"""
import socket, threading, sys, os, urllib.parse, mimetypes, time, collections, argparse
from concurrent.futures import ThreadPoolExecutor

mimetypes.init()
ALLOWED = ('.html','.htm','.png','.pdf')

def guess_mime(path):
    if path.endswith('.html') or path.endswith('.htm'):
        return 'text/html; charset=utf-8'
    t, _ = mimetypes.guess_type(path)
    return t or 'application/octet-stream'

def sanitize_path(path):
    path = urllib.parse.unquote(path)
    if '?' in path:
        path = path.split('?',1)[0]
    if path.startswith('/'):
        path = path[1:]
    parts = []
    for p in path.split('/'):
        if p == '..':
            if parts:
                parts.pop()
        elif p and p != '.':
            parts.append(p)
    return os.path.join(*parts) if parts else ''

def make_response(status_code, reason, headers=None, body=b''):
    hdrs = headers or {}
    hdr_lines = ''.join(f"{k}: {v}\r\n" for k,v in hdrs.items())
    return f"HTTP/1.1 {status_code} {reason}\r\n".encode() + hdr_lines.encode() + b"\r\n" + body

def directory_listing(fullpath, relpath, counter_map=None):
    items = sorted(os.listdir(fullpath))
    body = ["<html><body><h1>Index of /{}</h1><ul>".format(relpath)]
    if relpath:
        parent = '/' + '/'.join(relpath.strip('/').split('/')[:-1])
        if not parent.endswith('/'):
            parent += '/'
        body.append(f'<li><a href="{parent}">../</a></li>')
    for name in items:
        display = name + ('/' if os.path.isdir(os.path.join(fullpath, name)) else '')
        href = '/' + os.path.join(relpath, name).replace('\\','/')
        if os.path.isdir(os.path.join(fullpath, name)):
            href += '/'
        count_str = ''
        if counter_map is not None:
            path = href
            count = counter_map.get(path, 0)
            count_str = f' ({count} requests)'
        body.append(f'<li><a href="{href}">{display}</a>{count_str}</li>')
    body.append("</ul></body></html>")
    return '\n'.join(body).encode('utf-8')

class RateLimiter:
    def __init__(self, max_req_per_sec=5):
        self.max = max_req_per_sec
        self.wh = {}  # ip -> deque of timestamps
        self.lock = threading.Lock()
    def allow(self, ip):
        now = time.time()
        with self.lock:
            dq = self.wh.get(ip)
            if dq is None:
                dq = collections.deque()
                self.wh[ip] = dq
            # remove old
            while dq and dq[0] < now - 1.0:
                dq.popleft()
            if len(dq) >= self.max:
                return False
            dq.append(now)
            return True

class Server:
    def __init__(self, port, base_dir, workers=8, naive=False):
        self.port = port
        self.base_dir = os.path.abspath(base_dir)
        self.workers = workers
        self.naive = naive
        self.counter = {}  # path -> count
        self.counter_lock = threading.Lock()
        self.rate_limiter = RateLimiter(5)
        self.sock = None

    def start(self):
        print("Serving", self.base_dir, "on port", self.port, "workers=", self.workers, "naive_counter=", self.naive)
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(('0.0.0.0', self.port))
            s.listen(100)
            self.sock = s
            with ThreadPoolExecutor(max_workers=self.workers) as pool:
                while True:
                    conn, addr = s.accept()
                    pool.submit(self.handle_conn, conn, addr)

    def increment_counter(self, path):
        # naive option: no locking (to show race)
        if self.naive:
            v = self.counter.get(path, 0)
            # small delay to amplify race
            time.sleep(0.01)
            self.counter[path] = v + 1
            return
        # locked version
        with self.counter_lock:
            self.counter[path] = self.counter.get(path, 0) + 1

    def handle_conn(self, conn, addr):
        ip = addr[0]
        try:
            data = conn.recv(65536)
            if not data:
                conn.close(); return
            request_line = data.split(b'\r\n',1)[0].decode(errors='ignore')
            parts = request_line.split()
            if len(parts) < 2:
                conn.sendall(make_response(400, "Bad Request")); conn.close(); return
            method, target = parts[0], parts[1]
            if method != 'GET':
                conn.sendall(make_response(405, "Method Not Allowed", {'Allow':'GET'})); conn.close(); return
            # rate limiting
            if not self.rate_limiter.allow(ip):
                body = b"<h1>429 Too Many Requests</h1>"
                conn.sendall(make_response(429, "Too Many Requests", {'Content-Type':'text/html; charset=utf-8', 'Content-Length': str(len(body))}, body))
                conn.close(); return
            rel = sanitize_path(target)
            fs_path = os.path.join(self.base_dir, rel)
            # directory handling
            if os.path.isdir(fs_path):
                # count even if missing slash
                count_path = '/' + rel.rstrip('/') + '/'
                self.increment_counter(count_path)

                if not target.endswith('/'):
                    location = target + '/'
                    conn.sendall(make_response(301, "Moved Permanently", {'Location': location}, b''))
                    conn.close()
                    return

                body = directory_listing(fs_path, rel, self.counter)
                headers = {'Content-Type': 'text/html; charset=utf-8', 'Content-Length': str(len(body))}
                conn.sendall(make_response(200, "OK", headers, body))
                conn.close()
                return

            if not os.path.exists(fs_path) or not fs_path.startswith(self.base_dir):
                body = b"<h1>404 Not Found</h1>"
                conn.sendall(make_response(404, "Not Found", {'Content-Type':'text/html; charset=utf-8', 'Content-Length': str(len(body))}, body)); conn.close(); return
            if not fs_path.lower().endswith(ALLOWED):
                body = b"<h1>404 Not Found</h1>"
                conn.sendall(make_response(404, "Not Found", {'Content-Type':'text/html; charset=utf-8', 'Content-Length': str(len(body))}, body)); conn.close(); return
            reqpath = '/' + rel.replace("\\","/")
            self.increment_counter(reqpath)
            with open(fs_path, 'rb') as f:
                content = f.read()
            ctype = guess_mime(fs_path)
            headers = {'Content-Type': ctype, 'Content-Length': str(len(content))}
            # simulate work delay if ?delay=xxx in query
            if '?' in target and 'delay=' in target:
                try:
                    q = target.split('?',1)[1]
                    for p in q.split('&'):
                        if p.startswith('delay='):
                            d = float(p.split('=',1)[1])
                            time.sleep(d)
                except:
                    pass
            conn.sendall(make_response(200, "OK", headers, content))
            conn.close()
        except Exception as e:
            try:
                body = f"<h1>500 Internal Server Error</h1><pre>{e}</pre>".encode('utf-8')
                conn.sendall(make_response(500, "Internal Server Error", {'Content-Type':'text/html; charset=utf-8','Content-Length':str(len(body))}, body))
            except:
                pass
            finally:
                try: conn.close()
                except: pass

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('port', type=int)
    parser.add_argument('directory')
    parser.add_argument('--workers', type=int, default=8)
    parser.add_argument('--naive-counter', action='store_true', dest='naive')
    args = parser.parse_args()
    s = Server(args.port, args.directory, workers=args.workers, naive=args.naive)
    s.start()
