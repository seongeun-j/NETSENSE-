
import argparse
import json
import hashlib
from pathlib import Path

import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parent.parent

parser = argparse.ArgumentParser()
parser.add_argument("--input", required=True)
args = parser.parse_args()

source = Path(args.input).resolve()

checks = pd.read_csv(source / "checks.csv")
trials = pd.read_csv(source / "trials.csv")
metadata = json.loads(
    (source / "metadata.json").read_text(encoding="utf-8")
)

mode = metadata["mode"]
repetitions = metadata["repetitions"]
duration = metadata["duration"]
expected_trials = 6 * repetitions

report = []

def verify(name, condition):
    passed = bool(condition)

    report.append({
        "item": name,
        "result": "PASS" if passed else "FAIL"
    })

    print(f"[{'PASS' if passed else 'FAIL'}] {name}")


print("=" * 60)
print("NETSENSE DATA VALIDATION")
print("=" * 60)

print("Mode:", mode)
print("Source:", source.name)
print("Expected trials:", expected_trials)
print("Actual trials:", len(trials))
print("Raw checks:", len(checks))
print()

# 1. Experiment structure

verify(
    "Total trial count",
    len(trials) == expected_trials
)

verify(
    "Unique trial IDs",
    trials["trial_id"].is_unique
)

verify(
    "Sequential trial IDs",
    sorted(trials["trial_id"]) ==
    list(range(1, expected_trials + 1))
)

verify(
    "Valid policies",
    set(trials["policy"]) == {"A", "B"}
)

verify(
    "Valid packet loss conditions",
    set(trials["loss_percent"]) == {0, 5, 10}
)

groups = trials.groupby(
    ["policy", "loss_percent"]
).size()

verify(
    "Balanced experiment conditions",
    len(groups) == 6 and
    (groups == repetitions).all()
)

verify(
    "Valid observation duration",
    (trials["normal_duration_s"] == duration).all()
)

verify(
    "Raw trial IDs match summary",
    set(checks["trial_id"]) ==
    set(trials["trial_id"])
)

verify(
    "Valid request results",
    checks["success"].isin([0, 1]).all()
)

verify(
    "Valid service states",
    checks["state"].isin(["UP", "DOWN"]).all()
    and checks["previous_state"].isin(["UP", "DOWN"]).all()
)

verify(
    "Valid experiment phases",
    checks["phase"].isin(["NORMAL", "FAULT"]).all()
)

verify(
    "Valid fault status",
    trials["fault_status"].isin(
        ["DETECTED", "ALREADY_DOWN", "NOT_DETECTED"]
    ).all()
)

verify(
    "Non-negative response time",
    (checks["response_time_s"] >= 0).all()
)

verify(
    "Valid request timestamps",
    (checks["check_end_s"] >=
     checks["check_start_s"]).all()
)

# 2. Compare raw and summary data

for _, trial in trials.iterrows():

    tid = int(trial["trial_id"])

    rows = checks[
        checks["trial_id"] == tid
    ].copy()

    normal = rows[
        rows["phase"] == "NORMAL"
    ]

    fault = rows[
        rows["phase"] == "FAULT"
    ]

    failures = int(
        (normal["success"] == 0).sum()
    )

    alarms = int((
        (normal["previous_state"] == "UP") &
        (normal["state"] == "DOWN")
    ).sum())

    condition_ok = (
        (rows["policy"] == trial["policy"]).all()
        and
        (rows["loss_percent"] ==
         trial["loss_percent"]).all()
    )

    count_ok = (
        len(normal) == trial["normal_checks"]
        and failures == trial["normal_failures"]
        and alarms == trial["false_alarms"]
    )

    verify(
        f"Trial {tid:03d}: raw and summary match",
        condition_ok and count_ok
    )

    status = trial["fault_status"]

    if status == "DETECTED":

        down = fault[
            fault["state"] == "DOWN"
        ]

        detection_ok = False

        if not down.empty:
            measured = (
                down.iloc[0]["check_end_s"]
                - trial["fault_time_s"]
            )

            detection_ok = (
                trial["pre_fault_state"] == "UP"
                and pd.notna(trial["detection_time_s"])
                and trial["detection_time_s"] >= 0
                and np.isclose(
                    measured,
                    trial["detection_time_s"],
                    atol=0.00001,
                    rtol=0
                )
            )

    elif status == "ALREADY_DOWN":

        detection_ok = (
            trial["pre_fault_state"] == "DOWN"
            and pd.isna(trial["detection_time_s"])
            and fault.empty
        )

    elif status == "NOT_DETECTED":

        detection_ok = (
            pd.isna(trial["detection_time_s"])
            and trial["pre_fault_state"] == "UP"
            and not (fault["state"] == "DOWN").any()
        )

    else:
        detection_ok = False

    verify(
        f"Trial {tid:03d}: detection time and status",
        detection_ok
    )

# 3. Preserve source hashes

output = ROOT / "results" / source.name
output.mkdir(parents=True, exist_ok=True)

hashes = {}

for file in sorted(source.rglob("*")):
    if file.is_file():
        hashes[file.relative_to(source).as_posix()] = (
            hashlib.sha256(file.read_bytes()).hexdigest()
        )

(output / "source_hashes.json").write_text(
    json.dumps(hashes, indent=2),
    encoding="utf-8"
)

# 4. Save validation report

result = pd.DataFrame(report)

result.to_csv(
    output / "validation_report.csv",
    index=False,
    encoding="utf-8-sig"
)

passed = int((result["result"] == "PASS").sum())
failed = int((result["result"] == "FAIL").sum())

print()
print("=" * 60)
print("PASSED:", passed)
print("FAILED:", failed)
print("REPORT:", output)

if failed == 0:
    print("ALL DATA VALIDATION CHECKS PASSED")
else:
    print("DATA VALIDATION FAILED")
    raise SystemExit(1)