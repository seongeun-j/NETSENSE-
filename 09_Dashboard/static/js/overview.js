
const datasetSelect = document.getElementById("dataset");
const losses = [0, 5, 10];
let charts = [];
let currentTrials = [];

function setText(id, value) {
    document.getElementById(id).textContent = value;
}

async function getJSON(url) {
    const response = await fetch(url);

    if (!response.ok) {
        throw new Error(`API request failed: ${response.status}`);
    }

    return await response.json();
}

function mean(values) {
    if (values.length === 0) return null;

    return values.reduce((a, b) => a + b, 0) / values.length;
}

function groupMean(trials, policy, loss, field) {
    const rows = trials.filter(row =>
        row.policy === policy &&
        row.loss_percent === loss
    );

    const values = rows
        .filter(row =>
            field !== "detection_time_s" ||
            row.fault_status === "DETECTED"
        )
        .map(row => row[field])
        .filter(value =>
            typeof value === "number" &&
            Number.isFinite(value)
        );

    return mean(values);
}

function createChart(id, trials, field, unit) {
    const style = getComputedStyle(document.documentElement);
    const muted = style.getPropertyValue("--muted").trim();
    const border = style.getPropertyValue("--border").trim();
    const light = document.documentElement.dataset.theme === "light";

    return new Chart(document.getElementById(id), {
        type: "bar",

        data: {
            labels: losses.map(loss => `${loss}%`),

            datasets: [
                {
                    label: "Policy A",
                    data: losses.map(loss =>
                        groupMean(trials, "A", loss, field)
                    ),
                    backgroundColor: light ? "#254b76" : "#75a9ee",
                    borderRadius: 4,
                    maxBarThickness: 42
                },
                {
                    label: "Policy B",
                    data: losses.map(loss =>
                        groupMean(trials, "B", loss, field)
                    ),
                    backgroundColor: "#c68b51",
                    borderRadius: 4,
                    maxBarThickness: 42
                }
            ]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: false,

            plugins: {
                legend: {
                    position: "bottom",
                    labels: {
                        color: muted,
                        padding: 20,
                        usePointStyle: true
                    }
                },

                tooltip: {
                    callbacks: {
                        label: context =>
                            `${context.dataset.label}: ` +
                            `${context.parsed.y.toFixed(3)} ${unit}`
                    }
                }
            },

            scales: {
                x: {
                    ticks: { color: muted },
                    grid: { display: false },
                    title: {
                        display: true,
                        text: "Packet Loss (%)",
                        color: muted
                    }
                },

                y: {
                    beginAtZero: true,
                    ticks: { color: muted },
                    grid: { color: border },
                    title: {
                        display: true,
                        text: unit,
                        color: muted
                    }
                }
            }
        }
    });
}

function renderCharts(trials) {
    charts.forEach(chart => chart.destroy());
    charts = [];

    if (typeof Chart === "undefined") {
        throw new Error("Chart.js could not be loaded.");
    }

    charts.push(
        createChart(
            "alarm-chart",
            trials,
            "false_alarms",
            "False Alarms / Trial"
        )
    );

    charts.push(
        createChart(
            "detection-chart",
            trials,
            "detection_time_s",
            "Seconds"
        )
    );
}

function renderTable(trials) {
    const tbody = document.getElementById("trial-table");
    tbody.replaceChildren();

    const recent = [...trials]
        .sort((a, b) => b.trial_id - a.trial_id)
        .slice(0, 8);

    recent.forEach(row => {
        const tr = document.createElement("tr");

        const values = [
            String(row.trial_id).padStart(3, "0"),
            `Policy ${row.policy}`,
            `${row.loss_percent}%`,
            row.normal_checks,
            row.normal_failures,
            row.false_alarms,
            row.fault_status,
            row.detection_time_s === null
                ? "N/A"
                : `${row.detection_time_s.toFixed(3)} s`
        ];

        values.forEach((value, index) => {
            const td = document.createElement("td");
            td.textContent = value;

            if (index === 6) {
                td.className = row.fault_status === "DETECTED"
                    ? "status-detected"
                    : "status-warning";
            }

            tr.appendChild(td);
        });

        tbody.appendChild(tr);
    });
}
function renderHypothesis(overview) {
    const box = document.getElementById("research-status");
    const result = overview.hypothesis;

    box.replaceChildren();
    box.style.borderLeftColor = "";

    if (!result || !result.verdict) {
        box.textContent = "NOT AVAILABLE · 가설 평가 결과 확인 필요";
        return;
    }

    const verdict = result.verdict;
    const pilot = overview.mode === "pilot";

    const colors = {
        SUPPORTED: "#287d68",
        PARTIALLY_SUPPORTED: "#c68b51",
        NOT_SUPPORTED: "#b94b50",
        INCONCLUSIVE: "#888888"
    };

    const color = colors[verdict.overall_verdict] || "#888888";

    box.style.borderLeftColor = color;

    function addLine(text, bold = false) {
        const line = document.createElement("div");
        line.textContent = text;
        line.style.marginBottom = "8px";

        if (bold) {
            line.style.fontWeight = "700";
            line.style.fontSize = "18px";
        }

        box.appendChild(line);
    }

    addLine(verdict.overall_verdict, true);

    addLine(
        `${verdict.supported_conditions}/${verdict.target_conditions} 조건 충족`
    );

    result.conditions
        .filter(row => Number(row.loss_percent) > 0)
        .forEach(row => {
            const alarm = Number(row.alarm_difference_A_minus_B);
            const time = Number(row.detection_difference_A_minus_B_s);

            const alarmText = Number.isFinite(alarm)
                ? alarm.toFixed(2) : "N/A";

            const timeText =
                row.detection_difference_A_minus_B_s != null &&
                Number.isFinite(time)
                    ? `${time >= 0 ? "+" : ""}${time.toFixed(4)} s`
                    : "N/A";

            addLine(
                `Loss ${row.loss_percent}% · 오탐 차이 ${alarmText}회`
            );

            addLine(`감지 시간 차이 ${timeText}`);
        });

    addLine(
        pilot
            ? "예비 실험 결과 · 최종 가설 판정에서 제외"
            : `본실험 ${overview.total_trials}회 · 기술통계 기반 판정`
    );

    addLine("통계적 유의성을 의미하지 않음");
}

async function loadDashboard() {
    const errorBox = document.getElementById("error-message");
    errorBox.hidden = true;

    try {
        const query = "?dataset=" +
            encodeURIComponent(datasetSelect.value);

        const [overview, trials] = await Promise.all([
            getJSON("/api/overview" + query),
            getJSON("/api/trials" + query)
        ]);

        currentTrials = trials;

        setText(
            "mode-label",
            overview.mode === "pilot" ? "PILOT DATA" : "FULL DATA"
        );

        setText("dataset-name", overview.dataset);
        setText("total-trials", overview.total_trials);
        setText("total-checks", overview.total_checks.toLocaleString());
        setText("false-alarms", overview.total_false_alarms);

        setText(
            "detection-time",
            overview.mean_detection_time_s === null
                ? "N/A"
                : `${overview.mean_detection_time_s.toFixed(3)} s`
        );

        setText("detected-count", overview.detected_count);
        setText("already-down", overview.already_down_count);
        setText("not-detected", overview.not_detected_count);

        const rate = overview.total_trials > 0
            ? overview.detected_count / overview.total_trials * 100
            : 0;

        document.getElementById("detected-bar").style.width =
            `${rate}%`;

        renderHypothesis(overview);

        renderTable(trials);
        renderCharts(trials);

    } catch (error) {
        errorBox.textContent = error.message;
        errorBox.hidden = false;
    }
}

async function initialize() {
    try {
        const datasets = await getJSON("/api/datasets");

        if (datasets.length === 0) {
            throw new Error("No experiment datasets found.");
        }

        datasets.forEach(dataset => {
            const option = document.createElement("option");
            option.value = dataset;
            option.textContent = dataset.startsWith("pilot_")
                ? "Pilot Experiment"
                : "Full Experiment";

            datasetSelect.appendChild(option);
        });

        datasetSelect.value =
            datasets.find(dataset => dataset.startsWith("full_"))
            || datasets[datasets.length - 1];

        await loadDashboard();

    } catch (error) {
        const errorBox = document.getElementById("error-message");
        errorBox.textContent = error.message;
        errorBox.hidden = false;
    }
}

datasetSelect.addEventListener("change", loadDashboard);

new MutationObserver(() => {
    if (currentTrials.length > 0 && typeof Chart !== "undefined") {
        renderCharts(currentTrials);
    }
}).observe(document.documentElement, {
    attributes: true,
    attributeFilter: ["data-theme"]
});

initialize();
