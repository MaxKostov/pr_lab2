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

### Client making 100 requests
- With multithreaded server:

<img src="images/Multithread20Req.png" width="500" />


- With singlethreaded server:

<img src="images/SinglethreadServer.png" width="500" />

### Hit counter
#### In naive way:

Initial state:

<img src="images/initial.png" width="500" />

run test to make 10 requests:

<img src="images/10req.png" width="500" />

Get the result, Counter shows 3, even though 10 requests were made:

<img src="images/resultForNaive.png" width="500" />

#### With thread locks:

Initial state:

<img src="images/initial.png" width="500" />

run test to make 10 requests:

<img src="images/10reqReal.png" width="500" />

Now the counter shouws 10:

 <img src="images/result.png" width="500" />

### Rate limiter

Initial state:

<img src="images/initial.png" width="500" />

run test to make 10 requests:

<img src="images/10reqReal.png" width="500" />

Counter shows 5, because only 5 requests were processed and the others were dropped:

 <img src="images/FinallRateLim.png" width="500" />