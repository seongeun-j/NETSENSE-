
const selector = document.getElementById("dataset");
const losses = [0, 5, 10];

let charts = [];
let currentData = null;

async function getJSON(url) {
    const response = await fetch(url);

    if (!response.ok) {
        throw new Error(`API request failed: ${response.status}`);
    }

    return response.json();
}

function format(value, digits = 3, suffix = "") {
    if (value === null || value === undefined) {
        return "N/A";
    }

    return Number(value).toFixed(digits) + suffix;
}

function setText(id, value) {
    document.getElementById(id).textContent = value;
}

function renderMetrics(id, data) {
    const container = document.getElementById(id);
    container.replaceChildren();

    const metrics = [
        ["Total Trials", data.trial_count],
        ["Total False Alarms", data.false_alarm_total],
        ["Mean False Alarms", format(data.false_alarm_mean)],
        ["Mean Detection Time",
            format(data.detection_mean_s, 3, " s")],
        ["Median Detection Time",
            format(data.detection_median_s, 3, " s")],
        ["Valid Detection Samples", data.detection_valid_n],
        ["HTTP Check Failure Rate",
            format(data.http_failure_percent, 2, "%")]
    ];

    metrics.forEach(([label, value]) => {
        const row = document.createElement("div");
        row.className = "metric-row";

        const name = document.createElement("span");
        name.textContent = label;

        const number = document.createElement("strong");
        number.textContent = value;

        row.append(name, number);
        container.appendChild(row);
    });
}

function condition(data, policy, loss) {
    return data.conditions.find(row =>
        row.policy === policy &&
        row.loss_percent === loss
    );
}

function themeColors() {
    const style = getComputedStyle(document.documentElement);

    return {
        muted: style.getPropertyValue("--muted").trim(),
        border: style.getPropertyValue("--border").trim(),
        a: document.documentElement.dataset.theme === "light"
            ? "#254b76" : "#75a9ee",
        b: "#c68b51"
    };
}

function chartOptions(unit, stacked = false) {
    const colors = themeColors();

    return {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,

        plugins: {
            legend: {
                position: "bottom",
                labels: {
                    color: colors.muted,
                    usePointStyle: true,
                    padding: 18
                }
            }
        },

        scales: {
            x: {
                stacked,
                ticks: { color: colors.muted },
                grid: { display: false }
            },
            y: {
                stacked,
                beginAtZero: true,
                ticks: { color: colors.muted },
                grid: { color: colors.border },
                title: {
                    display: true,
                    text: unit,
                    color: colors.muted
                }
            }
        }
    };
}

function comparisonChart(id, data, field, unit, type = "bar") {
    const colors = themeColors();

    return new Chart(document.getElementById(id), {
        type,

        data: {
            labels: losses.map(loss => `${loss}%`),

            datasets: ["A", "B"].map(policy => {
                const color = policy === "A" ? colors.a : colors.b;

                return {
                    label: `Policy ${policy}`,
                    data: losses.map(loss =>
                        condition(data, policy, loss)?.[field] ?? null
                    ),
                    backgroundColor: color,
                    borderColor: color,
                    borderRadius: 4,
                    maxBarThickness: 42,
                    borderWidth: 2,
                    pointRadius: 4,
                    tension: 0,
                    spanGaps: false
                };
            })
        },

        options: chartOptions(unit)
    });
}

function outcomeChart(data) {
    const statuses = [
        ["Detected", "detected_count", "#58b49c"],
        ["Already Down", "already_down_count", "#c68b51"],
        ["Not Detected", "not_detected_count", "#b94b50"]
    ];

    const options = chartOptions("Trials", true);
    options.scales.y.ticks.precision = 0;

    return new Chart(document.getElementById("outcome-chart"), {
        type: "bar",

        data: {
            labels: ["Policy A", "Policy B"],

            datasets: statuses.map(([label, field, color]) => ({
                label,
                data: [
                    data.policies.A[field],
                    data.policies.B[field]
                ],
                backgroundColor: color,
                maxBarThickness: 70
            }))
        },

        options
    });
}

function renderCharts(data) {
    charts.forEach(chart => chart.destroy());
    charts = [];

    if (typeof Chart === "undefined") {
        throw new Error("Chart.js could not be loaded.");
    }

    charts.push(
        comparisonChart(
            "alarm-chart", data,
            "false_alarm_mean", "False Alarms / Trial"
        ),
        comparisonChart(
            "detection-chart", data,
            "detection_mean_s", "Seconds"
        ),
        comparisonChart(
            "failure-chart", data,
            "http_failure_percent", "Percent", "line"
        ),
        outcomeChart(data)
    );
}

function addRow(tbody, values, classes = {}) {
    const tr = document.createElement("tr");

    values.forEach((value, index) => {
        const td = document.createElement("td");
        td.textContent = value;

        if (classes[index]) {
            td.className = classes[index];
        }

        tr.appendChild(td);
    });

    tbody.appendChild(tr);
}

function renderConditionTable(data) {
    const tbody = document.getElementById("condition-table");
    tbody.replaceChildren();

    losses.forEach(loss => {
        ["A", "B"].forEach(policy => {
            const row = condition(data, policy, loss);

            addRow(tbody, [
                `${loss}%`,
                `Policy ${policy}`,
                row.trial_count,
                format(row.false_alarm_mean),
                format(row.false_alarm_std),
                row.detection_valid_n,
                format(row.detection_mean_s, 3, " s"),
                format(row.detection_median_s, 3, " s"),
                format(row.detection_std_s, 3, " s"),
                format(row.http_failure_percent, 2, "%")
            ], {
                1: policy === "A"
                    ? "policy-text-a" : "policy-text-b"
            });
        });
    });
}

function difference(a, b) {
    return a === null || b === null ? null : a - b;
}

function signed(value, suffix = "") {
    if (value === null) return "N/A";

    return (value > 0 ? "+" : "") +
        value.toFixed(3) + suffix;
}

function renderDifferences(data) {
    const tbody = document.getElementById("difference-table");
    tbody.replaceChildren();

    losses.forEach(loss => {
        const a = condition(data, "A", loss);
        const b = condition(data, "B", loss);

        const alarmDiff = difference(
            a.false_alarm_mean,
            b.false_alarm_mean
        );

        const timeDiff = difference(
            a.detection_mean_s,
            b.detection_mean_s
        );

        let pattern;
        let matched = false;

        if (loss === 0) {
            pattern = "Baseline";
        } else if (alarmDiff === null || timeDiff === null) {
            pattern = "Insufficient Data";
        } else {
            matched = alarmDiff < 0 && timeDiff > 0;

            pattern = matched
                ? "Matches Hypothesis"
                : "Does Not Match";
        }

        addRow(tbody, [
            `${loss}%`,
            signed(alarmDiff),
            signed(timeDiff, " s"),
            pattern
        ], {
            3: matched ? "pattern-match" : "pattern-other"
        });
    });

    setText(
        "analysis-disclaimer",
        data.mode === "pilot"
            ? "예비 실험은 조건별 1회입니다. 관찰된 방향만 표시하며 최종 가설 판정에는 포함하지 않습니다."
            : "기술통계 기반 비교입니다. 통계적 유의성을 의미하지 않으며 공식 가설 평가 결과는 별도로 확인합니다."
    );
}

async function loadPage() {
    const errorBox = document.getElementById("error-message");
    errorBox.hidden = true;

    try {
        const query = "?dataset=" +
            encodeURIComponent(selector.value);

        const data = await getJSON("/api/policy" + query);
        currentData = data;

        setText(
            "mode-label",
            data.mode === "pilot" ? "PILOT DATA" : "FULL DATA"
        );

        setText("dataset-name", data.dataset);

        renderMetrics("policy-a-stats", data.policies.A);
        renderMetrics("policy-b-stats", data.policies.B);

        renderConditionTable(data);
        renderDifferences(data);
        renderCharts(data);

    } catch (error) {
        errorBox.textContent = error.message;
        errorBox.hidden = false;
    }
}

async function initialize() {
    try {
        const datasets = await getJSON("/api/datasets");

        if (!datasets.length) {
            throw new Error("No experiment datasets found.");
        }

        datasets.forEach(dataset => {
            const option = document.createElement("option");
            option.value = dataset;
            option.textContent = dataset.startsWith("pilot_")
                ? "Pilot Experiment" : "Full Experiment";

            selector.appendChild(option);
        });

        selector.value =
            datasets.filter(name => name.startsWith("full_")).pop()
            || datasets[datasets.length - 1];

        await loadPage();

    } catch (error) {
        const errorBox = document.getElementById("error-message");
        errorBox.textContent = error.message;
        errorBox.hidden = false;
    }
}

selector.addEventListener("change", loadPage);

new MutationObserver(() => {
    if (currentData && typeof Chart !== "undefined") {
        renderCharts(currentData);
    }
}).observe(document.documentElement, {
    attributes: true,
    attributeFilter: ["data-theme"]
});

initialize();
