"""Verify the original dataset and historical source hashes (standard library only)."""
from pathlib import Path
import hashlib
import csv
import json
root = Path(__file__).resolve().parent.parent
counts = {}
def verify(group, path, expected):
    ok = path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == expected.lower()
    counts.setdefault(group, []).append(ok)
    if not ok:
        print(f"FAIL {group}: {path.relative_to(root)}")
for line in (root/"08_Reproducibility/full_raw_sha256.txt").read_text().splitlines():
    digest, file = line.split(None, 1)
    verify("Full raw", root/"03_Raw_Data/full_20261223_013149_379007"/file.strip(), digest)
for name, digest in json.loads((root/"06_Results/pilot_20261223_012711_557798/source_hashes.json").read_text(encoding="utf-8-sig")).items():
    verify("Pilot raw", root/"03_Raw_Data/pilot_20261223_012711_557798"/name, digest)
for line in (root/"04_Experiment/docs/full_source_checksum.txt").read_text().splitlines():
    digest, file = line.split(None, 1)
    verify("Experiment source", root/"04_Experiment"/file.strip(), digest)
    verify("Pilot source snapshot", root/"04_Experiment/docs/pilot_source"/Path(file.strip()).name, digest)
with (root/"08_Reproducibility/analysis_source_checksum.csv").open(encoding="utf-8-sig") as file:
    for row in csv.DictReader(file):
        name = row["Path"].replace("\\", "/").split("/")[-1]
        if name == "plot_results_v1.py":
            print("INFO: historical plot_results_v1.py not included; current V2.1 verified.")
            continue
        verify("Current analysis source", root/"05_Analysis"/name, row["Hash"])
for group, checks in counts.items():
    print(f"{group}: {sum(checks)}/{len(checks)} PASS")
if not all(all(v) for v in counts.values()):
    raise SystemExit(1)
print("ALL INCLUDED ORIGINAL FILE CHECKS PASSED")
