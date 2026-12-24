import argparse
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent

parser = argparse.ArgumentParser()
parser.add_argument("--input", required=True)
args = parser.parse_args()

source = Path(args.input).resolve()
output = ROOT / "results" / source.name

metadata = json.loads(
    (source / "metadata.json").read_text(encoding="utf-8")
)

summary = pd.read_csv(
    output / "condition_summary.csv"
)

records = []

print("=" * 70)
print("NETSENSE HYPOTHESIS EVALUATION")
print("=" * 70)
print("Mode:", metadata["mode"])

for loss in [0, 5, 10]:

    a = summary[
        (summary["policy"] == "A") &
        (summary["loss_percent"] == loss)
    ].iloc[0]

    b = summary[
        (summary["policy"] == "B") &
        (summary["loss_percent"] == loss)
    ].iloc[0]

    alarm_diff = (
        a["false_alarm_mean"]
        - b["false_alarm_mean"]
    )

    detection_diff = (
        a["detection_mean_s"]
        - b["detection_mean_s"]
    )

    alarm_supported = alarm_diff < 0

    detection_available = (
        pd.notna(a["detection_mean_s"])
        and pd.notna(b["detection_mean_s"])
    )

    detection_supported = (
        detection_diff > 0
        if detection_available else None
    )

    if loss == 0:
        verdict = "BASELINE"

    elif not detection_available:
        verdict = "INCONCLUSIVE"

    elif alarm_supported and detection_supported:
        verdict = "SUPPORTED"

    else:
        verdict = "NOT_SUPPORTED"

    records.append({
        "loss_percent": loss,

        "alarm_mean_A": a["false_alarm_mean"],
        "alarm_mean_B": b["false_alarm_mean"],
        "alarm_difference_A_minus_B": alarm_diff,
        "alarm_supported": alarm_supported,

        "detection_mean_A_s": a["detection_mean_s"],
        "detection_mean_B_s": b["detection_mean_s"],
        "detection_difference_A_minus_B_s": detection_diff,
        "detection_supported": detection_supported,

        "detection_valid_n_A": a["detection_valid_n"],
        "detection_valid_n_B": b["detection_valid_n"],

        "trial_count_A": a["trial_count"],
        "trial_count_B": b["trial_count"],

        "verdict": verdict
    })

    print()
    print(f"Packet loss: {loss}%")
    print(f"Alarm difference A-B: {alarm_diff:.4f}")
    print(f"Detection difference A-B: {detection_diff:.4f}s")
    print("Verdict:", verdict)

result = pd.DataFrame(records)

target = result[result["loss_percent"].isin([5, 10])]

supported = int(
    (target["verdict"] == "SUPPORTED").sum()
)

if (target["verdict"] == "INCONCLUSIVE").any():
    overall = "INCONCLUSIVE"

elif supported == 2:
    overall = "SUPPORTED"

elif supported == 1:
    overall = "PARTIALLY_SUPPORTED"

else:
    overall = "NOT_SUPPORTED"

result.to_csv(
    output / "hypothesis_evaluation.csv",
    index=False,
    encoding="utf-8-sig",
    float_format="%.6f"
)

final_result = {
    "mode": metadata["mode"],
    "evaluation_type": "descriptive",
    "overall_verdict": overall,
    "supported_conditions": supported,
    "target_conditions": 2,
    "pilot_only": metadata["mode"] == "pilot"
}

(output / "hypothesis_verdict.json").write_text(
    json.dumps(final_result, indent=2),
    encoding="utf-8"
)

print()
print("=" * 70)
print("OVERALL VERDICT:", overall)

if metadata["mode"] == "pilot":
    print("PILOT ONLY - NOT A FINAL RESEARCH CONCLUSION")

print("HYPOTHESIS EVALUATION COMPLETE")