
const selector = document.getElementById("dataset");
const trialSelect = document.getElementById("trial-select");

let trials = [];
let charts = [];
let currentTrial = null;
let currentChecks = [];
let requestVersion = 0;

const params = new URLSearchParams(location.search);

function setText(id, value) {
    document.getElementById(id).textContent = value;
}

function seconds(value) {
    return value === null || value === undefined
        ? "N/A"
        : `${Number(value).toFixed(3)} s`;
}

async function getJSON(url) {
    const response = await fetch(url);

    if (!response.ok) {
        throw new Error(`API error: ${response.status}`);
    }

    return response.json();
}

function showError(error) {
    const box = document.getElementById("error-message");
    box.textContent = error.message;
    box.hidden = false;
}

function themeColors() {
    const style = getComputedStyle(document.documentElement);

    return {
        muted: style.getPropertyValue("--muted").trim(),
        border: style.getPropertyValue("--border").trim(),
        accent: style.getPropertyValue("--accent").trim()
    };
}

function isNormal(row) {
    return String(row.phase).toUpperCase() === "NORMAL";
}

function isSuccess(row) {
    return row.success === 1 || row.success === true;
}

function extractEvents(trial, checks) {
    const events = [];

    checks.forEach(row => {
        if (
            row.previous_state === "UP" &&
            row.state === "DOWN"
        ) {
            events.push({
                time: row.check_end_s,
                title: isNormal(row)
                    ? "False Alarm"
                    : "Failure Detected",
                type: isNormal(row) ? "warning" : "danger",
                description:
                    `${row.consecutive_failures} consecutive failures · ` +
                    `${row.reason}`
            });
        }

        if (
            row.previous_state === "DOWN" &&
            row.state === "UP"
        ) {
            events.push({
                time: row.check_end_s,
                title: "State Recovery",
                type: "success",
                description: "DOWN → UP"
            });
        }
    });

    if (Number.isFinite(trial.fault_time_s)) {
        events.push({
            time: trial.fault_time_s,
            title: "Server Stop Confirmed",
            type: "danger",
            description:
                "실제 서버 프로세스 종료 확인 · " +
                `Pre-fault state: ${trial.pre_fault_state}`
        });
    }

    if (trial.fault_status === "ALREADY_DOWN") {
        events.push({
            time: trial.fault_time_s,
            title: "Already Down",
            type: "warning",
            description:
                "서버 중단 이전에 이미 DOWN 상태. " +
                "유효 감지 시간 없음."
        });
    }

    if (trial.fault_status === "NOT_DETECTED") {
        events.push({
            time: Math.max(
                trial.fault_time_s,
                ...checks.map(row => row.check_end_s)
            ),
            title: "Not Detected",
            type: "warning",
            description:
                "관찰된 검사 기록에서 장애 판정이 발생하지 않음."
        });
    }

    return events.sort((a, b) => a.time - b.time);
}

function renderEvents(trial, checks) {
    const container = document.getElementById("event-history");
    container.replaceChildren();

    const events = extractEvents(trial, checks);

    events.forEach(event => {
        const item = document.createElement("div");
        item.className = "event-item";

        const time = document.createElement("div");
        time.className = "event-time";
        time.textContent = seconds(event.time);

        const marker = document.createElement("div");
        marker.className = `event-marker ${event.type}`;

        const detail = document.createElement("div");
        detail.className = "event-detail";

        const title = document.createElement("strong");
        title.textContent = event.title;

        const description = document.createElement("p");
        description.textContent = event.description;

        detail.append(title, description);
        item.append(time, marker, detail);
        container.appendChild(item);
    });
}

function chartOptions(unit) {
    const colors = themeColors();

    return {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,

        interaction: {
            mode: "nearest",
            intersect: false
        },

        plugins: {
            legend: {
                position: "bottom",
                labels: {
                    color: colors.muted,
                    usePointStyle: true
                }
            }
        },

        scales: {
            x: {
                type: "linear",
                min: 0,
                ticks: { color: colors.muted },
                grid: { color: colors.border },
                title: {
                    display: true,
                    text: "Elapsed Time (s)",
                    color: colors.muted
                }
            },

            y: {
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

function faultMarker(trial) {
    return {
        id: "faultMarker",

        afterDatasetsDraw(chart) {
            if (!Number.isFinite(trial.fault_time_s)) return;

            const { ctx, chartArea, scales } = chart;
            const x = scales.x.getPixelForValue(
                trial.fault_time_s
            );

            if (x < chartArea.left || x > chartArea.right) {
                return;
            }

            ctx.save();

            ctx.strokeStyle = "#b94b50";
            ctx.lineWidth = 2;
            ctx.setLineDash([5, 4]);

            ctx.beginPath();
            ctx.moveTo(x, chartArea.top);
            ctx.lineTo(x, chartArea.bottom);
            ctx.stroke();

            ctx.setLineDash([]);
            ctx.fillStyle = "#b94b50";
            ctx.font = "11px Segoe UI";

            const rightSide = x > chartArea.right - 110;

            ctx.textAlign = rightSide ? "right" : "left";

            ctx.fillText(
                "Server Stop",
                x + (rightSide ? -6 : 6),
                chartArea.top + 12
            );

            ctx.restore();
        }
    };
}

function renderStateChart(trial, checks) {
    const colors = themeColors();
    const options = chartOptions("Monitor State");

    options.scales.y.min = -0.15;
    options.scales.y.max = 1.15;

    options.scales.y.ticks = {
        color: colors.muted,
        stepSize: 1,
        callback: value =>
            value === 1 ? "UP" :
            value === 0 ? "DOWN" : ""
    };

    options.scales.y.afterBuildTicks = axis => {
        axis.ticks = [{ value: 0 }, { value: 1 }];
    };

    const stateData = checks.map(row => ({
        x: row.check_end_s,
        y: row.state === "UP" ? 1 : 0
    }));

    if (checks.length) {
        stateData.unshift({
            x: 0,
            y: checks[0].previous_state === "UP" ? 1 : 0
        });
    }

    const lastTime = Math.max(
        trial.fault_time_s || 0,
        ...checks.map(row => row.check_end_s)
    );

    if (
        stateData.length &&
        stateData[stateData.length - 1].x < lastTime
    ) {
        stateData.push({
            x: lastTime,
            y: stateData[stateData.length - 1].y
        });
    }

    options.scales.x.suggestedMax = lastTime * 1.03;

    const falseAlarms = checks
        .filter(row =>
            isNormal(row) &&
            row.previous_state === "UP" &&
            row.state === "DOWN"
        )
        .map(row => ({ x: row.check_end_s, y: 0 }));

    const recoveries = checks
        .filter(row =>
            row.previous_state === "DOWN" &&
            row.state === "UP"
        )
        .map(row => ({ x: row.check_end_s, y: 1 }));

    return new Chart(document.getElementById("state-chart"), {
        type: "line",

        data: {
            datasets: [
                {
                    label: "Monitor State",
                    data: stateData,
                    borderColor: colors.accent,
                    backgroundColor: colors.accent,
                    stepped: "before",
                    borderWidth: 2,
                    pointRadius: 0,
                    order: 2
                },
                {
                    type: "scatter",
                    label: "False Alarm",
                    data: falseAlarms,
                    backgroundColor: "#c68b51",
                    pointRadius: 6,
                    order: 1
                },
                {
                    type: "scatter",
                    label: "Recovery",
                    data: recoveries,
                    backgroundColor: "#58b49c",
                    pointRadius: 6,
                    order: 0
                }
            ]
        },

        options,
        plugins: [faultMarker(trial)]
    });
}

function renderFailureChart(trial, checks) {
    const colors = themeColors();
    const threshold = trial.policy === "A" ? 3 : 1;

    const lastTime = Math.max(
        trial.fault_time_s || 0,
        ...checks.map(row => row.check_end_s)
    );

    const options = chartOptions("Consecutive Failures");
    options.scales.y.ticks.precision = 0;

    return new Chart(document.getElementById("failure-chart"), {
        type: "line",

        data: {
            datasets: [
                {
                    label: "Failure Count",
                    data: checks.map(row => ({
                        x: row.check_end_s,
                        y: row.consecutive_failures
                    })),
                    borderColor: colors.accent,
                    backgroundColor: colors.accent,
                    stepped: "before",
                    pointRadius: 2
                },
                {
                    label: "Failure Threshold",
                    data: [
                        { x: 0, y: threshold },
                        { x: lastTime, y: threshold }
                    ],
                    borderColor: "#c68b51",
                    borderDash: [5, 4],
                    pointRadius: 0
                }
            ]
        },

        options,
        plugins: [faultMarker(trial)]
    });
}

function renderResponseChart(trial, checks) {
    return new Chart(document.getElementById("response-chart"), {
        type: "scatter",

        data: {
            datasets: [
                {
                    label: "Success",
                    data: checks
                        .filter(isSuccess)
                        .map(row => ({
                            x: row.check_end_s,
                            y: row.response_time_s * 1000
                        })),
                    backgroundColor: "#58b49c",
                    pointRadius: 3
                },
                {
                    label: "Failure",
                    data: checks
                        .filter(row => !isSuccess(row))
                        .map(row => ({
                            x: row.check_end_s,
                            y: row.response_time_s * 1000
                        })),
                    backgroundColor: "#b94b50",
                    pointRadius: 4
                }
            ]
        },

        options: chartOptions("Duration (ms)"),
        plugins: [faultMarker(trial)]
    });
}

function renderCharts(trial, checks) {
    charts.forEach(chart => chart.destroy());
    charts = [];

    if (typeof Chart === "undefined") {
        throw new Error("Chart.js could not be loaded.");
    }

    charts.push(
        renderStateChart(trial, checks),
        renderFailureChart(trial, checks),
        renderResponseChart(trial, checks)
    );
}

function renderChecks(checks) {
    const tbody = document.getElementById("check-table");
    tbody.replaceChildren();

    checks.forEach(row => {
        const tr = document.createElement("tr");

        const values = [
            seconds(row.check_end_s),
            row.phase,
            isSuccess(row) ? "SUCCESS" : "FAILURE",
            `${(row.response_time_s * 1000).toFixed(2)} ms`,
            row.reason,
            row.consecutive_failures,
            row.previous_state,
            row.state
        ];

        values.forEach((value, index) => {
            const td = document.createElement("td");
            td.textContent = value;

            if (index === 2) {
                td.className = isSuccess(row)
                    ? "status-detected"
                    : "status-warning";
            }

            if (index === 7) {
                td.className = row.state === "UP"
                    ? "status-detected"
                    : "status-warning";
            }

            tr.appendChild(td);
        });

        tbody.appendChild(tr);
    });
}

async function loadTrial() {
    const version = ++requestVersion;

    try {
        document.getElementById("error-message").hidden = true;

        const trial = trials.find(row =>
            row.trial_id === Number(trialSelect.value)
        );

        if (!trial) return;

        const query = "?dataset=" +
            encodeURIComponent(selector.value);

        const checks = await getJSON(
            `/api/checks/${trial.trial_id}` + query
        );

        if (version !== requestVersion) return;

        checks.sort((a, b) =>
            a.check_end_s - b.check_end_s
        );

        currentTrial = trial;
        currentChecks = checks;

        setText("normal-checks", trial.normal_checks);
        setText("false-alarms", trial.false_alarms);
        setText("fault-time", seconds(trial.fault_time_s));
        setText("detection-time", seconds(trial.detection_time_s));
        setText("fault-status", trial.fault_status);

        setText(
            "trial-description",
            `Trial #${String(trial.trial_id).padStart(3, "0")} · ` +
            `Policy ${trial.policy} · ` +
            `Packet Loss ${trial.loss_percent}% · ` +
            `Normal Duration ${trial.normal_duration_s}s`
        );

        document.getElementById("back-link").href =
            "/trials" + query;

        const newParams = new URLSearchParams({
            dataset: selector.value,
            trial: trial.trial_id
        });

        history.replaceState(
            null, "", "/timeline?" + newParams.toString()
        );

        renderEvents(trial, checks);
        renderChecks(checks);
        renderCharts(trial, checks);

    } catch (error) {
        if (version === requestVersion) showError(error);
    }
}

async function loadDataset(preferredTrial = null) {
    try {
        const query = "?dataset=" +
            encodeURIComponent(selector.value);

        trials = await getJSON("/api/trials" + query);

        trials.sort((a, b) => b.trial_id - a.trial_id);

        trialSelect.replaceChildren();

        trials.forEach(row => {
            const option = document.createElement("option");

            option.value = row.trial_id;
            option.textContent =
                `Trial #${String(row.trial_id).padStart(3, "0")} · ` +
                `Policy ${row.policy} · Loss ${row.loss_percent}%`;

            trialSelect.appendChild(option);
        });

        if (
            preferredTrial !== null &&
            trials.some(row =>
                row.trial_id === Number(preferredTrial)
            )
        ) {
            trialSelect.value = preferredTrial;
        }

        setText("dataset-name", selector.value);

        setText(
            "mode-label",
            selector.value.startsWith("pilot_")
                ? "PILOT DATA"
                : "FULL DATA"
        );

        await loadTrial();

    } catch (error) {
        showError(error);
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
                ? "Pilot Experiment"
                : "Full Experiment";

            selector.appendChild(option);
        });

        selector.value = datasets.includes(params.get("dataset"))
            ? params.get("dataset")
            : datasets.filter(name => name.startsWith("full_")).pop()
                || datasets[datasets.length - 1];

        await loadDataset(params.get("trial"));

    } catch (error) {
        showError(error);
    }
}

selector.addEventListener("change", () => loadDataset());
trialSelect.addEventListener("change", loadTrial);

new MutationObserver(() => {
    if (currentTrial && typeof Chart !== "undefined") {
        renderCharts(currentTrial, currentChecks);
    }
}).observe(document.documentElement, {
    attributes: true,
    attributeFilter: ["data-theme"]
});

initialize();
