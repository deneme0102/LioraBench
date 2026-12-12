"""Exercise an already-running deployment using the Python standard library."""

import json
import os
import time
import urllib.request

base = os.environ.get("LIORABENCH_BASE_URL", "http://127.0.0.1:8000") + "/api/v1"


def request(path, data=None):
    headers = {}
    if data is not None:
        headers = {
            "Authorization": "Bearer " + os.environ["LIORABENCH_API_KEY"],
            "Content-Type": "application/json",
        }
    req = urllib.request.Request(
        base + path, headers=headers, data=json.dumps(data).encode() if data is not None else None
    )
    with urllib.request.urlopen(req, timeout=10) as response:
        return json.load(response)


def main():
    assert request("/health")["status"] == "ok"
    run = request("/benchmarks/run", {"profile": "position-control", "limit": 18})
    uid = run["id"]
    for _ in range(60):
        job = request("/benchmarks/" + uid)
        if job["status"] == "completed":
            break
        if job["status"] == "failed":
            raise RuntimeError(job["error"])
        time.sleep(0.25)
    assert len(request("/results/" + uid)["rows"]) == 18
    print("Health, authenticated submission, worker and persisted report verified.")


if __name__ == "__main__":
    main()
