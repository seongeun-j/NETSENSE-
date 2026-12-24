import argparse
import urllib.request
import json
import time
from datetime import datetime, timezone

URL = "http://10.200.0.2:8080/health"
TIMEOUT = 0.8

POLICIES = {
    "A": {"interval": 1, "threshold": 3},
    "B": {"interval": 3, "threshold": 1}
}

def health_check():
    start = time.monotonic()

    try:
        with urllib.request.urlopen(URL, timeout=TIMEOUT) as response:
            data = json.loads(response.read())
            success = response.status == 200 and data["status"] == "UP"
            reason = "OK" if success else "INVALID_RESPONSE"

    except Exception as error:
        success = False
        reason = type(error).__name__

    elapsed = time.monotonic() - start
    return success, elapsed, reason


def monitor(policy):
    interval = POLICIES[policy]["interval"]
    threshold = POLICIES[policy]["threshold"]

    failures = 0
    state = "UP"
    next_check = time.monotonic()

    print(f"Policy {policy}: interval={interval}s, threshold={threshold}")

    while True:
        time.sleep(max(0, next_check - time.monotonic()))

        success, elapsed, reason = health_check()
        previous_state = state

        if success:
            failures = 0
            state = "UP"
        else:
            failures += 1
            if failures >= threshold:
                state = "DOWN"

        timestamp = datetime.now(timezone.utc).isoformat()
        result = "SUCCESS" if success else "FAIL"

        print(
            f"{timestamp} | {result} | "
            f"failures={failures} | state={state} | "
            f"elapsed={elapsed:.4f}s | {reason}",
            flush=True
        )

        if previous_state != state:
            print(f"STATE CHANGE: {previous_state} -> {state}", flush=True)

        next_check += interval

        while next_check < time.monotonic():
            next_check += interval


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--policy", choices=["A", "B"], required=True)
    args = parser.parse_args()

    try:
        monitor(args.policy)
    except KeyboardInterrupt:
        print("\nMonitor stopped.")
