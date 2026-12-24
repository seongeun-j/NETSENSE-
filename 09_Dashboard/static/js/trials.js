
const selector = document.getElementById("dataset");

const filterIds = [
    "policy-filter",
    "loss-filter",
    "status-filter",
    "alarm-filter"
];

let allTrials = [];
let filteredTrials = [];

function setText(id, value) {
    document.getElementById(id).textContent = value;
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

function formatTime(value) {
    return value === null || value === undefined
        ? "N/A"
        : `${Number(value).toFixed(3)} s`;
}

function renderTable(rows) {
    const tbody = document.getElementById("trial-table");
    tbody.replaceChildren();

    if (rows.length === 0) {
        const tr = document.createElement("tr");
        const td = document.createElement("td");

        td.colSpan = 11;
        td.className = "empty-state";
        td.textContent = "No matching experiment records.";

        tr.appendChild(td);
        tbody.appendChild(tr);
        return;
    }

    rows.forEach(row => {
        const tr = document.createElement("tr");

        const values = [
            String(row.trial_id).padStart(3, "0"),
            `Policy ${row.policy}`,
            `${row.loss_percent}%`,
            `${row.normal_duration_s} s`,
            row.normal_checks,
            row.normal_failures,
            row.false_alarms,
            row.pre_fault_state,
            row.fault_status,
            formatTime(row.detection_time_s)
        ];

        values.forEach((value, index) => {
            const td = document.createElement("td");
            td.textContent = value;

            if (index === 1) {
                td.className = row.policy === "A"
                    ? "policy-text-a"
                    : "policy-text-b";
            }

            if (index === 6 && row.false_alarms > 0) {
                td.className = "status-warning";
            }

            if (index === 8) {
                td.className = row.fault_status === "DETECTED"
                    ? "status-detected"
                    : "status-warning";
            }

            tr.appendChild(td);
        });

        const action = document.createElement("td");
        const link = document.createElement("a");

        link.className = "table-action";
        link.textContent = "View Timeline";

        const params = new URLSearchParams({
            dataset: selector.value,
            trial: row.trial_id
        });

        link.href = "/timeline?" + params.toString();

        action.appendChild(link);
        tr.appendChild(action);
        tbody.appendChild(tr);
    });
}

function applyFilters() {
    const policy =
        document.getElementById("policy-filter").value;

    const loss =
        document.getElementById("loss-filter").value;

    const status =
        document.getElementById("status-filter").value;

    const alarm =
        document.getElementById("alarm-filter").value;

    filteredTrials = allTrials.filter(row => {
        if (policy && row.policy !== policy) return false;

        if (loss && row.loss_percent !== Number(loss)) {
            return false;
        }

        if (status && row.fault_status !== status) {
            return false;
        }

        if (alarm === "yes" && row.false_alarms === 0) {
            return false;
        }

        if (alarm === "no" && row.false_alarms > 0) {
            return false;
        }

        return true;
    });

    const detected = filteredTrials.filter(row =>
        row.fault_status === "DETECTED"
    );

    const times = detected
        .map(row => row.detection_time_s)
        .filter(value =>
            typeof value === "number" &&
            Number.isFinite(value)
        );

    const meanTime = times.length
        ? times.reduce((a, b) => a + b, 0) / times.length
        : null;

    const alarms = filteredTrials.reduce(
        (sum, row) => sum + row.false_alarms, 0
    );

    setText("matched-trials", filteredTrials.length);
    setText("matched-alarms", alarms);
    setText("matched-detected", detected.length);
    setText("matched-time", formatTime(meanTime));

    setText(
        "record-count",
        `${filteredTrials.length} / ${allTrials.length} records`
    );

    renderTable(filteredTrials);
}

function exportCSV() {
    if (!filteredTrials.length) return;

    const headers = Object.keys(filteredTrials[0]);

    function escapeCSV(value) {
        if (value === null || value === undefined) {
            return "";
        }

        return '"' +
            String(value).replace(/"/g, '""') +
            '"';
    }

    const lines = [
        headers.map(escapeCSV).join(","),
        ...filteredTrials.map(row =>
            headers.map(key => escapeCSV(row[key])).join(",")
        )
    ];

    const blob = new Blob(
        ["\uFEFF" + lines.join("\r\n")],
        { type: "text/csv;charset=utf-8;" }
    );

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");

    link.href = url;
    link.download = `NETSENSE_${selector.value}_filtered.csv`;

    document.body.appendChild(link);
    link.click();
    link.remove();

    setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function loadTrials() {
    try {
        document.getElementById("error-message").hidden = true;

        const query = "?dataset=" +
            encodeURIComponent(selector.value);

        allTrials = await getJSON("/api/trials" + query);

        allTrials.sort((a, b) => b.trial_id - a.trial_id);

        setText("dataset-name", selector.value);

        setText(
            "mode-label",
            selector.value.startsWith("pilot_")
                ? "PILOT DATA"
                : "FULL DATA"
        );

        applyFilters();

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

        const requested =
            new URLSearchParams(location.search).get("dataset");

        selector.value = datasets.includes(requested)
            ? requested
            : datasets.filter(name => name.startsWith("full_")).pop()
                || datasets[datasets.length - 1];

        await loadTrials();

    } catch (error) {
        showError(error);
    }
}

filterIds.forEach(id => {
    document.getElementById(id)
        .addEventListener("change", applyFilters);
});

document.getElementById("reset-filters")
    .addEventListener("click", () => {
        filterIds.forEach(id => {
            document.getElementById(id).value = "";
        });

        applyFilters();
    });

document.getElementById("export-csv")
    .addEventListener("click", exportCSV);

selector.addEventListener("change", loadTrials);

initialize();
