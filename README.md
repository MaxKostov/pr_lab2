### Laboratory Work №2

**Topic:** Developing a Concurrent HTTP Server with Counters and Rate Limiting  
**Student:** Maksim Costov, FAF-232  

---

## 1. Purpose of the Work
The purpose of this laboratory work is to extend the simple HTTP server from Lab 1 and make it **concurrent**,  
capable of serving multiple clients simultaneously.  
Additionally, the server must implement **per-file request counters**, demonstrate a **race condition** when using shared data without synchronization, and include a **rate limiter** to restrict excessive client requests.

---

## 2. Tasks
1. Implement a **concurrent HTTP server** that:
   - Uses **multithreading** to handle multiple requests in parallel.  
   - Implements a **shared counter** for counting requests per file or directory.  
   - Demonstrates a **race condition** when synchronization is disabled.  
   - Uses locks to safely update shared data.

2. Add **rate limiting**:
   - Restrict the number of requests per IP address (e.g., 5 requests per second).  
   - Respond with **429 Too Many Requests** if the limit is exceeded.

3. Maintain support for:
   - HTTP `GET` method only.  
   - File types `.html`, `.png`, `.pdf`.  
   - Directory listings with current request counters.  
   - Redirection for directories missing the trailing slash.

4. Implement an **HTTP client** and a **load testing script** for measuring concurrency efficiency.

5. Create a **Dockerfile** and **docker-compose.yml** for containerized execution.

---

## 3. Implementation Details

### Server — `server_mt.py`
The concurrent server:
1. Uses the `ThreadPoolExecutor` to handle many simultaneous client requests.  
2. Maintains a shared dictionary of request counters.  
3. Can run in two modes:
   - **Naive mode (`--naive-counter`)** — no locking, used to demonstrate a **race condition**.  
   - **Synchronized mode** — uses a thread lock to protect shared data.  
4. Implements a **rate limiter** — max. 5 requests per second per client IP.  
5. Handles standard HTTP responses:
   - `200 OK`, `404 Not Found`, `405 Method Not Allowed`,  
     `301 Moved Permanently`, `429 Too Many Requests`.  
6. Automatically generates an HTML directory listing showing file request counters.

---

### Client — `client.py`
The client:
- Sends HTTP `GET` requests.  
- Displays HTML or saves binary files (PNG/PDF).  
- Shows the HTTP status line and saves response files to a local directory.

---

### Load Tester — `load_test.py`
The load test script:
- Creates multiple threads that send concurrent requests to the server.  
- Measures total time and number of successful responses.  
- Helps demonstrate the advantage of multithreading and race condition behavior.

---

## 4. Example Run

### Start the server (normal mode)
```bash
python3 server_mt.py 8000 site --workers 8
````

Output example:

```
Serving /path/to/site on port 8000 workers= 8 naive_counter= False
```

---

### Start the server (race condition mode)

```bash
python3 server_mt.py 8000 site --workers 8 --naive-counter
```

In this mode, request counters might be **inaccurate** when multiple clients access the same file simultaneously.

---

### Run the client

```bash
python3 client.py localhost 8000 /sample.pdf ./downloads
```

Output example:

```
Status: HTTP/1.1 200 OK
Saved to ./downloads/sample.pdf
```

---

### Run load testing

```bash
python3 load_test.py localhost 8000 /sample.pdf 10 1
```

Output example:

```
Completed 10 requests in 1.243s, success=10
```

---

## 5. Rate Limiting Test

If one client exceeds the allowed number of requests (e.g., more than 5 per second):

```
HTTP/1.1 429 Too Many Requests
```

Other clients sending fewer requests will continue receiving valid responses normally.

---

## 6. Running in Docker

Build and run:

```bash
docker-compose up --build
```

After build:

* Server starts on port `8000`.
* Accessible at [http://localhost:8000](http://localhost:8000)

---

## 7. Demonstration Screenshots

<img src="images/normal_mode.png" width="550" />

<img src="images/load_test_normal_mode.png" width="400" />

---

### 7.2 Race Condition Demonstration

<img src="images/naive_server.png" width="500" />

<img src="images/load_test_naive_counter.png" width="400" />

---

### 7.4 Directory Listing with Counters

<img src="images/main.png" width="250" />

---

### 7.5 Client Output

<img src="images/client.png" width="400" />

---

## 8. Conclusion

During this laboratory work, I have:

* Implemented a **multithreaded HTTP server** using Python’s `ThreadPoolExecutor`.
* Demonstrated a **race condition** in shared data and fixed it with synchronization.
* Added a **rate limiter** to control client request frequency.
* Compared the performance of naive and synchronized implementations.
* Verified functionality using a custom **HTTP client** and **load testing script**.
* Containerized the solution with **Docker** for easier deployment.
---
