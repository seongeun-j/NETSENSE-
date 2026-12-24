import argparse
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent

parser = argparse.ArgumentParser()
parser.add_argument("--input", required=True)
args = parser.parse_args()

source = Path(args.input).resolve()

trials = pd.read_csv(source / "trials.csv")

metadata = json.loads(
    (source / "metadata.json").read_text(encoding="utf-8")
)

output = ROOT / "results" / source.name
output.mkdir(parents=True, exist_ok=True)

# Require successful validation

validation = pd.read_csv(output / "validation_report.csv")

if validation.empty or not (validation["result"] == "PASS").all():
    raise SystemExit("DATA VALIDATION REQUIRED")

# Descriptive statistics

records = []

for (policy, loss), group in trials.groupby(
    ["policy", "loss_percent"]
):
    alarms = group["false_alarms"]

    detected = group[
        group["fault_status"] == "DETECTED"
    ]

    detection = detected["detection_time_s"]

    total_checks = group["normal_checks"].sum()
    total_failures = group["normal_failures"].sum()

    records.append({
        "policy": policy,
        "loss_percent": loss,
        "trial_count": len(group),

        "false_alarm_total": alarms.sum(),
        "false_alarm_mean": alarms.mean(),
        "false_alarm_median": alarms.median(),
        "false_alarm_std": alarms.std(),
        "false_alarm_min": alarms.min(),
        "false_alarm_max": alarms.max(),

        "detection_valid_n": detection.count(),
        "detection_mean_s": detection.mean(),
        "detection_median_s": detection.median(),
        "detection_std_s": detection.std(),
        "detection_min_s": detection.min(),
        "detection_max_s": detection.max(),

        "normal_checks_total": total_checks,
        "normal_failures_total": total_failures,
        "http_failure_percent": (
            total_failures / total_checks * 100
            if total_checks > 0 else float("nan")
        ),

        "detected_count": len(detected),
        "already_down_count": (
            group["fault_status"] == "ALREADY_DOWN"
        ).sum(),
        "not_detected_count": (
            group["fault_status"] == "NOT_DETECTED"
        ).sum(),

        "detection_success_percent": (
            len(detected) / len(group) * 100
        )
    })

summary = pd.DataFrame(records)

summary = summary.sort_values(
    ["loss_percent", "policy"]
)

summary.to_csv(
    output / "condition_summary.csv",
    index=False,
    encoding="utf-8-sig",
    float_format="%.6f"
)

# Timing verification

timing = trials[
    [
        "trial_id",
        "policy",
        "loss_percent",
        "normal_duration_s",
        "fault_time_s"
    ]
].copy()

timing["timing_drift_s"] = (
    timing["fault_time_s"]
    - timing["normal_duration_s"]
)

timing.to_csv(
    output / "timing_summary.csv",
    index=False,
    encoding="utf-8-sig",
    float_format="%.6f"
)

# Console output

print("=" * 70)
print("NETSENSE DESCRIPTIVE STATISTICS")
print("=" * 70)

print("Mode:", metadata["mode"])
print("Trials:", len(trials))

columns = [
    "policy",
    "loss_percent",
    "trial_count",
    "false_alarm_mean",
    "detection_mean_s",
    "http_failure_percent",
    "detection_valid_n"
]

print()
print(summary[columns].round(4).to_string(index=False))

print()
print("Maximum timing drift:", timing["timing_drift_s"].max())

print()
print("OUTPUT:", output)
print("ANALYSIS COMPLETE")