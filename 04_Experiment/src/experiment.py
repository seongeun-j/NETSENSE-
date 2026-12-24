import argparse
import csv
import json
import os
import random
import subprocess
import time
from pathlib import Path
from datetime import datetime, timezone

from health_monitor import health_check, POLICIES

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads(
    (ROOT / "docs/experiment_config.json").read_text()
)

def utc_now():
    return datetime.now(timezone.utc).isoformat()


def run_trial(trial_id, policy, loss, duration, raw_writer, log_dir, rng):
    interval = POLICIES[policy]["interval"]
    threshold = POLICIES[policy]["threshold"]

    subprocess.run(
        ["bash", str(ROOT / "scripts/set_loss.sh"), "0"],
        check=True
    )

    log_path = log_dir / f"trial_{trial_id:03d}.log"

    with log_path.open("w") as server_log:
        server = subprocess.Popen(
            ["ip", "netns", "exec", "ns-server",
             "python3", "-u", str(ROOT / "src/health_server.py")],
            stdout=server_log,
            stderr=subprocess.STDOUT
        )

        try:
            ready = False

            for _ in range(20):
                if server.poll() is not None:
                    raise RuntimeError("Server exited unexpectedly")

                success, _, _ = health_check()

                if success:
                    ready = True
                    break

                time.sleep(0.2)

            if not ready:
                raise RuntimeError("Server readiness check failed")

            subprocess.run(
                ["bash", str(ROOT / "scripts/set_loss.sh"), str(loss)],
                check=True
            )

            state = "UP"
            failures = 0
            false_alarms = 0
            normal_checks = 0
            normal_failures = 0
            detection = None
            stopped_at = None
            pre_fault_state = None
            fault_status = "NOT_DETECTED"

            start = time.monotonic()
            fault_at = start + duration
            next_check = start + rng.uniform(0, interval)

            while True:
                now = time.monotonic()

                if stopped_at is None and server.poll() is not None:
                    raise RuntimeError("Unexpected server failure")

                if stopped_at is None and now >= fault_at:
                    pre_fault_state = state

                    server.terminate()
                    server.wait(timeout=5)
                    stopped_at = time.monotonic()

                    if state == "DOWN":
                        fault_status = "ALREADY_DOWN"
                        break

                    print("  Server stopped", flush=True)

                if stopped_at is not None:
                    if now - stopped_at >= 30:
                        break

                if now < next_check:
                    wake_at = next_check

                    if stopped_at is None:
                        wake_at = min(wake_at, fault_at)

                    time.sleep(max(0, wake_at - now))
                    continue

                check_start = time.monotonic()
                phase = "NORMAL" if stopped_at is None else "FAULT"

                success, elapsed, reason = health_check()
                finished = time.monotonic()
                previous_state = state

                if success:
                    failures = 0
                    state = "UP"
                else:
                    failures += 1

                    if failures >= threshold:
                        state = "DOWN"

                if phase == "NORMAL":
                    normal_checks += 1
                    normal_failures += int(not success)

                    if previous_state == "UP" and state == "DOWN":
                        false_alarms += 1

                raw_writer.writerow([
                    trial_id, policy, loss, utc_now(),
                    phase, round(check_start - start, 6),
                    round(finished - start, 6),
                    int(success), round(elapsed, 6),
                    reason, failures, previous_state, state
                ])

                if phase == "FAULT" and state == "DOWN":
                    detection = finished - stopped_at
                    fault_status = "DETECTED"
                    break

                next_check += interval

                while next_check < time.monotonic():
                    next_check += interval

            return [
                trial_id, policy, loss, duration,
                normal_checks, normal_failures,
                false_alarms, pre_fault_state,
                fault_status,
                round(stopped_at - start, 6)
                if stopped_at is not None else "",
                round(detection, 6)
                if detection is not None else ""
            ]

        finally:
            if server.poll() is None:
                server.terminate()

                try:
                    server.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--mode", choices=["pilot", "full"], required=True
    )
    args = parser.parse_args()

    if os.geteuid() != 0:
        raise SystemExit("Run with sudo")

    duration = 30 if args.mode == "pilot" else CONFIG[
        "normal_duration_seconds"
    ]

    repetitions = 1 if args.mode == "pilot" else CONFIG[
        "repetitions_per_condition"
    ]

    rng = random.Random(20261223)

    trials = [
        (policy, loss)
        for policy in POLICIES
        for loss in CONFIG["packet_loss_percent"]
        for _ in range(repetitions)
    ]

    rng.shuffle(trials)

    run_id = datetime.now(timezone.utc).strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    output = ROOT / "data/raw" / f"{args.mode}_{run_id}"
    output.mkdir(parents=True, exist_ok=False)

    log_dir = output / "server_logs"
    log_dir.mkdir()

    metadata = {
        "mode": args.mode,
        "started_at": utc_now(),
        "duration": duration,
        "repetitions": repetitions,
        "seed": 20261223,
        "trial_order": trials,
        "config": CONFIG
    }

    (output / "metadata.json").write_text(
        json.dumps(metadata, indent=2)
    )

    print(f"OUTPUT: {output}", flush=True)

    try:
        with (output / "checks.csv").open("w", newline="") as raw_file, \
             (output / "trials.csv").open("w", newline="") as trial_file:

            raw_writer = csv.writer(raw_file)
            trial_writer = csv.writer(trial_file)

            raw_writer.writerow([
                "trial_id", "policy", "loss_percent",
                "timestamp_utc", "phase",
                "check_start_s", "check_end_s",
                "success", "response_time_s", "reason",
                "consecutive_failures",
                "previous_state", "state"
            ])

            trial_writer.writerow([
                "trial_id", "policy", "loss_percent",
                "normal_duration_s", "normal_checks",
                "normal_failures", "false_alarms",
                "pre_fault_state", "fault_status",
                "fault_time_s", "detection_time_s"
            ])

            for trial_id, (policy, loss) in enumerate(trials, 1):
                print(
                    f"[{trial_id}/{len(trials)}] "
                    f"Policy={policy} Loss={loss}%",
                    flush=True
                )

                result = run_trial(
                    trial_id, policy, loss, duration,
                    raw_writer, log_dir, rng
                )

                trial_writer.writerow(result)

                raw_file.flush()
                trial_file.flush()

                print(f"RESULT: {result}", flush=True)

                time.sleep(1)

        print("EXPERIMENT COMPLETED", flush=True)

    finally:
        subprocess.run(
            ["bash", str(ROOT / "scripts/set_loss.sh"), "0"],
            check=False
        )


if __name__ == "__main__":
    main()
