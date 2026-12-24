
from flask import Flask, jsonify, request, render_template, send_file, abort
from pathlib import Path
import pandas as pd
import json

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
# Use the research package's original files without duplicating or modifying them.
PACKAGE_DIR = BASE_DIR.parent
DATA_DIR = PACKAGE_DIR / "03_Raw_Data"
VERIFICATION_DIR = PACKAGE_DIR / "06_Results"

# Fixed document paths: never accept arbitrary system paths from the request.
DOCUMENTS = {
    "paper": PACKAGE_DIR / "01_Paper" / "NETSENSE_paper_v1.3.pdf",
    "process": PACKAGE_DIR / "02_Research_Process" / "NETSENSE_research_process_v1.0.pdf",
    "reproduction": PACKAGE_DIR / "08_Reproducibility" / "NETSENSE_reproducibility_v1.0.pdf",
    "readme": PACKAGE_DIR / "README.md",
}


# 실험 데이터 목록
def get_datasets():
    if not DATA_DIR.is_dir():
        raise ValueError("Original data directory not found. Extract the complete ZIP first.")
    return sorted([
        folder.name
        for folder in DATA_DIR.iterdir()
        if folder.is_dir()
        and (folder / "trials.csv").is_file()
        and (folder / "checks.csv").is_file()
        and (folder / "metadata.json").is_file()
    ])


# 실험 데이터 불러오기
def load_data():
    datasets = get_datasets()

    if not datasets:
        raise ValueError("No experiment data found.")

    dataset = request.args.get("dataset") or next(
        (name for name in datasets if name.startswith("full_")), datasets[-1]
    )

    if dataset not in datasets:
        raise ValueError("Invalid dataset.")

    folder = DATA_DIR / dataset

    trials = pd.read_csv(folder / "trials.csv")
    checks = pd.read_csv(folder / "checks.csv")

    with open(folder / "metadata.json", encoding="utf-8") as f:
        metadata = json.load(f)

    return dataset, trials, checks, metadata


# DataFrame을 JSON으로 변환
def to_records(df):
    return json.loads(
        df.to_json(orient="records")
    )


# 데이터 오류 처리
@app.errorhandler(ValueError)
def handle_error(error):
    return jsonify({"error": str(error)}), 400


# 메인 화면
@app.route("/")
def index():
    return render_template("overview.html")

# 데이터 목록 API
@app.route("/api/datasets")
def datasets():
    return jsonify(get_datasets())

def load_hypothesis(dataset):
    folder = VERIFICATION_DIR / dataset

    verdict_file = folder / "hypothesis_verdict.json"
    evaluation_file = folder / "hypothesis_evaluation.csv"

    if not verdict_file.is_file() or not evaluation_file.is_file():
        return None

    try:
        with open(verdict_file, encoding="utf-8") as f:
            verdict = json.load(f)

        evaluation = pd.read_csv(evaluation_file)

        return {
            "verdict": verdict,
            "conditions": to_records(evaluation)
        }

    except (OSError, ValueError, KeyError, pd.errors.ParserError):
        return None

# 전체 실험 요약 API
@app.route("/api/overview")
def overview():
    dataset, trials, checks, metadata = load_data()

    detected = trials[
        trials["fault_status"] == "DETECTED"
    ]

    mean_time = detected["detection_time_s"].mean()

    return jsonify({
        "dataset": dataset,
        "mode": metadata.get("mode"),
	"hypothesis": load_hypothesis(dataset),
        "total_trials": len(trials),
        "total_checks": len(checks),
        "total_false_alarms": int(
            trials["false_alarms"].sum()
        ),
        "detected_count": len(detected),
        "already_down_count": int(
            (trials["fault_status"] == "ALREADY_DOWN").sum()
        ),
        "not_detected_count": int(
            (trials["fault_status"] == "NOT_DETECTED").sum()
        ),
        "mean_detection_time_s": (
            round(float(mean_time), 4)
            if pd.notna(mean_time) else None
        )
    })


# 개별 실험 목록 API
@app.route("/api/trials")
def trial_list():
    dataset, trials, checks, metadata = load_data()

    return jsonify(to_records(trials))


# 개별 실험 헬스체크 로그 API
@app.route("/api/checks/<int:trial_id>")
def check_list(trial_id):
    dataset, trials, checks, metadata = load_data()

    if trial_id not in trials["trial_id"].values:
        return jsonify({"error": "Trial not found."}), 404

    selected = checks[
        checks["trial_id"] == trial_id
    ]

    return jsonify(to_records(selected))


# 실험 환경 및 설정 API
@app.route("/api/metadata")
def experiment_metadata():
    dataset, trials, checks, metadata = load_data()

    return jsonify(metadata)


# 정책 분석 페이지
@app.route("/policy")
def policy_page():
    return render_template("policy.html")


# 정책별 상세 분석 API
@app.route("/api/policy")
def policy_analysis():
    dataset, trials, checks, metadata = load_data()

    def summarize(rows):
        detected = rows[
            rows["fault_status"] == "DETECTED"
        ]

        times = detected["detection_time_s"].dropna()
        alarms = rows["false_alarms"]
        total_checks = int(rows["normal_checks"].sum())
        total_failures = int(rows["normal_failures"].sum())

        def safe_number(value):
            return round(float(value), 4) if pd.notna(value) else None

        return {
            "trial_count": len(rows),
            "false_alarm_total": int(alarms.sum()),
            "false_alarm_mean": safe_number(alarms.mean()),
            "false_alarm_std": safe_number(alarms.std()),
            "detection_valid_n": len(times),
            "detection_mean_s": safe_number(times.mean()),
            "detection_median_s": safe_number(times.median()),
            "detection_std_s": safe_number(times.std()),
            "detection_min_s": safe_number(times.min()),
            "detection_max_s": safe_number(times.max()),
            "normal_checks": total_checks,
            "normal_failures": total_failures,
            "http_failure_percent": (
                round(total_failures / total_checks * 100, 4)
                if total_checks > 0 else None
            ),
            "detected_count": len(detected),
            "already_down_count": int(
                (rows["fault_status"] == "ALREADY_DOWN").sum()
            ),
            "not_detected_count": int(
                (rows["fault_status"] == "NOT_DETECTED").sum()
            )
        }

    policies = {}
    conditions = []

    for policy in ["A", "B"]:
        selected = trials[trials["policy"] == policy]
        policies[policy] = summarize(selected)

        for loss in [0, 5, 10]:
            rows = selected[
                selected["loss_percent"] == loss
            ]

            conditions.append({
                "policy": policy,
                "loss_percent": loss,
                **summarize(rows)
            })

    return jsonify({
        "dataset": dataset,
        "mode": metadata.get("mode"),
        "policies": policies,
        "conditions": conditions
    })

# 개별 실험 탐색 페이지
@app.route("/trials")
def trials_page():
    return render_template("trials.html")


# 이벤트 타임라인 페이지
@app.route("/timeline")
def timeline_page():
    return render_template("timeline.html")


# 전체 헬스체크 로그 페이지
@app.route("/logs")
def logs_page():
    return render_template("logs.html")


# 전체 헬스체크 로그 API
@app.route("/api/logs")
def health_logs():
    dataset, trials, checks, metadata = load_data()

    records = checks.astype(object).where(
        pd.notna(checks), None
    )

    return jsonify({
        "dataset": dataset,
        "mode": metadata.get("mode"),
        "records": records.to_dict(orient="records")
    })


# Data Integrity
import hashlib
import json
import csv
from pathlib import Path


@app.route("/integrity")
def integrity_page():
    return render_template("integrity.html")


@app.route("/api/integrity")
def integrity_api():
    dataset, trials, checks, metadata = load_data()

    data_root = DATA_DIR / dataset
    verify_root = VERIFICATION_DIR / dataset

    hash_file = verify_root / "source_hashes.json"
    report_file = verify_root / "validation_report.csv"

    expected = {}
    files = []
    validation = []

    if hash_file.is_file():
        with hash_file.open(encoding="utf-8-sig") as f:
            expected = json.load(f)

    actual_files = {
        p.relative_to(data_root).as_posix(): p
        for p in data_root.rglob("*")
        if p.is_file()
    }

    for name in sorted(set(expected) | set(actual_files)):
        expected_hash = expected.get(name)
        path = actual_files.get(name)
        actual_hash = None

        if path is not None:
            actual_hash = hashlib.sha256(
                path.read_bytes()
            ).hexdigest()

        if path is None:
            status = "MISSING"
        elif not hash_file.is_file():
            status = "UNVERIFIED"
        elif expected_hash is None:
            status = "EXTRA"
        elif expected_hash == actual_hash:
            status = "MATCH"
        else:
            status = "MISMATCH"

        files.append({
            "file": name,
            "expected": expected_hash,
            "actual": actual_hash,
            "status": status
        })

    if report_file.is_file():
        with report_file.open(
            encoding="utf-8-sig",
            newline=""
        ) as f:
            validation = list(csv.DictReader(f))

    matched = sum(
        row["status"] == "MATCH" for row in files
    )

    passed = sum(
        row["result"] == "PASS" for row in validation
    )

    failed = sum(
        row["result"] == "FAIL" for row in validation
    )

    if any(
        row["status"] in ["MISSING", "EXTRA", "MISMATCH"]
        for row in files
    ) or failed:
        overall = "FAIL"

    elif (
        expected
        and matched == len(files)
        and validation
        and passed == len(validation)
    ):
        overall = "PASS"

    else:
        overall = "UNVERIFIED"

    return jsonify({
        "dataset": dataset,
        "mode": metadata.get("mode"),
        "source_files": len(files),
        "matched": matched,
        "validation_count": len(validation),
        "passed": passed,
        "failed": failed,
        "overall": overall,
        "files": files,
        "validation": validation
    })

# Research
@app.route("/research")
def research_page():
    return render_template("research.html")


@app.route("/documents/<name>")
def research_document(name):
    path = DOCUMENTS.get(name)
    if path is None or not path.is_file():
        abort(404)
    content_type = "application/pdf" if path.suffix == ".pdf" else "text/plain"
    return send_file(path, mimetype=content_type, as_attachment=False)



if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5050,
        debug=False
    )
