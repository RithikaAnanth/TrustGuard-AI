import json
import statistics
import time
from urllib.request import Request, urlopen


BASE_URL = "http://localhost:8000/api"
CALL_COUNT = 100


def post(path, payload):
    request = Request(
        BASE_URL + path,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=20) as response:
        return response.status


durations = []
failures = 0
start = time.perf_counter()
for index in range(CALL_COUNT):
    payload = {
        "call_id": f"BENCH-{index}",
        "agent_id": "BENCH-AGENT",
        "transcript": "Agent: Hello. Customer: Please send my account email." if index % 2 else "Agent: The result is guaranteed to be approved.",
    }
    call_start = time.perf_counter()
    try:
        post("/calls", payload)
    except Exception:
        failures += 1
    durations.append(time.perf_counter() - call_start)

elapsed = time.perf_counter() - start
ordered = sorted(durations)
p95 = ordered[max(0, int(len(ordered) * 0.95) - 1)]
print(json.dumps({
    "calls_processed": CALL_COUNT - failures,
    "average_processing_seconds": round(statistics.mean(durations), 4),
    "p95_processing_seconds": round(p95, 4),
    "throughput_calls_per_second": round((CALL_COUNT - failures) / elapsed, 4),
    "failure_count": failures,
    "mode": "simulated local API workload",
}, indent=2))
