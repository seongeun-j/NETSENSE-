
const $ = id => document.getElementById(id);

const filterIds = [
    "policy-filter",
    "loss-filter",
    "phase-filter",
    "result-filter",
    "state-filter",
    "trial-filter",
    "reason-filter"
];

let allLogs = [];
let filteredLogs = [];
let page = 1;
let requestVersion = 0;

function setText(id, value) {
    $(id).textContent = value;
}

async function getJSON(url) {
    const response = await fetch(url);

    if (!response.ok) {
        throw new Error(`API error: ${response.status}`);
    }

    return response.json();
}

function showError(error) {
    $("error-message").textContent = error.message;
    $("error-message").hidden = false;
}

function isSuccess(row) {
    return Number(row.success) === 1;
}

function isNormal(row) {
    return String(row.phase).toUpperCase() === "NORMAL";
}

function renderSummary() {
    const normal = allLogs.filter(isNormal);

    setText("total-checks", allLogs.length.toLocaleString());
    setText("normal-checks", normal.length.toLocaleString());

    setText(
        "normal-failures",
        normal.filter(row => !isSuccess(row)).length
    );

    setText("fault-checks", allLogs.length - normal.length);
}

function applyFilters() {
    const policy = $("policy-filter").value;
    const loss = $("loss-filter").value;
    const phase = $("phase-filter").value;
    const result = $("result-filter").value;
    const state = $("state-filter").value;
    const trial = $("trial-filter").value;

    const reason = $("reason-filter").value
        .trim().toLowerCase();

    filteredLogs = allLogs.filter(row => {
        return (
            (!policy || row.policy === policy) &&
            (!loss || Number(row.loss_percent) === Number(loss)) &&
            (!phase || String(row.phase).toUpperCase() === phase) &&
            (!result || Number(row.success) === Number(result)) &&
            (!state || row.state === state) &&
            (!trial || Number(row.trial_id) === Number(trial)) &&
            (!reason || String(row.reason).toLowerCase().includes(reason))
        );
    });

    page = 1;
    renderTable();
}

function renderTable() {
    const tbody = $("log-table");
    const size = Number($("page-size").value);

    const totalPages = Math.max(
        1, Math.ceil(filteredLogs.length / size)
    );

    page = Math.max(1, Math.min(page, totalPages));

    const start = (page - 1) * size;
    const rows = filteredLogs.slice(start, start + size);

    tbody.replaceChildren();

    if (!rows.length) {
        const tr = document.createElement("tr");
        const td = document.createElement("td");

        td.colSpan = 11;
        td.className = "empty-state";
        td.textContent = "No matching log records.";

        tr.appendChild(td);
        tbody.appendChild(tr);
    }

    rows.forEach(row => {
        const tr = document.createElement("tr");

        const values = [
            String(row.trial_id).padStart(3, "0"),
            `Policy ${row.policy}`,
            `${row.loss_percent}%`,
            `${Number(row.check_end_s).toFixed(3)} s`,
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

            if (index === 0) {
                const link = document.createElement("a");

                link.textContent = value;
                link.className = "table-action";

                link.href = "/timeline?" +
                    new URLSearchParams({
                        dataset: $("dataset").value,
                        trial: row.trial_id
                    });

                td.replaceChildren(link);
            }

            if (index === 1) {
                td.className = row.policy === "A"
                    ? "policy-text-a"
                    : "policy-text-b";
            }

            if (index === 5) {
                td.className = isSuccess(row)
                    ? "status-detected"
                    : "status-warning";
            }

            if (index === 10) {
                td.className = row.state === "UP"
                    ? "status-detected"
                    : "status-warning";
            }

            tr.appendChild(td);
        });

        tbody.appendChild(tr);
    });

    setText(
        "record-count",
        `${filteredLogs.length.toLocaleString()} / ` +
        `${allLogs.length.toLocaleString()} records`
    );

    setText("page-info", `${page} / ${totalPages}`);

    $("prev-page").disabled = page <= 1;
    $("next-page").disabled = page >= totalPages;
    $("export-csv").disabled = !filteredLogs.length;
}

function exportCSV() {
    if (!filteredLogs.length) return;

    const headers = [
        "trial_id", "policy", "loss_percent",
        "timestamp_utc", "phase",
        "check_start_s", "check_end_s",
        "success", "response_time_s", "reason",
        "consecutive_failures",
        "previous_state", "state"
    ];

    function escapeCSV(value) {
        if (value === null || value === undefined) {
            return "";
        }

        return '"' +
            String(value).replace(/"/g, '""') +
            '"';
    }

    const lines = [
        headers.join(","),
        ...filteredLogs.map(row =>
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
    link.download =
        `NETSENSE_${$("dataset").value}_logs.csv`;

    document.body.appendChild(link);
    link.click();
    link.remove();

    setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function loadLogs() {
    const version = ++requestVersion;

    try {
        $("error-message").hidden = true;
        $("export-csv").disabled = true;

        const data = await getJSON(
            "/api/logs?dataset=" +
            encodeURIComponent($("dataset").value)
        );

        if (version !== requestVersion) return;

        allLogs = data.records;

        allLogs.sort((a, b) =>
            b.trial_id - a.trial_id ||
            a.check_end_s - b.check_end_s
        );

        setText("dataset-name", data.dataset);

        setText(
            "mode-label",
            data.mode === "pilot" ? "PILOT DATA" : "FULL DATA"
        );

        const trialFilter = $("trial-filter");

        trialFilter.replaceChildren(
            new Option("All Trials", "")
        );

        const ids = [...new Set(
            allLogs.map(row => row.trial_id)
        )].sort((a, b) => a - b);

        ids.forEach(id => {
            trialFilter.appendChild(
                new Option(`Trial #${id}`, id)
            );
        });

        renderSummary();
        applyFilters();

    } catch (error) {
        if (version !== requestVersion) return;

        allLogs = [];
        filteredLogs = [];
        renderSummary();
        renderTable();
        showError(error);
    }
}

async function initialize() {
    try {
        const datasets = await getJSON("/api/datasets");

        if (!datasets.length) {
            throw new Error("No datasets found.");
        }

        datasets.forEach(name => {
            $("dataset").appendChild(
                new Option(
                    name.startsWith("pilot_")
                        ? "Pilot Experiment"
                        : "Full Experiment",
                    name
                )
            );
        });

        $("dataset").value =
            datasets.filter(name =>
                name.startsWith("full_")
            ).pop() || datasets[datasets.length - 1];

        await loadLogs();

    } catch (error) {
        showError(error);
    }
}

filterIds.forEach(id => {
    $(id).addEventListener(
        id === "reason-filter" ? "input" : "change",
        applyFilters
    );
});

$("reset-filters").addEventListener("click", () => {
    filterIds.forEach(id => $(id).value = "");
    applyFilters();
});

$("export-csv").addEventListener("click", exportCSV);

$("prev-page").addEventListener("click", () => {
    page--;
    renderTable();
});

$("next-page").addEventListener("click", () => {
    page++;
    renderTable();
});

$("page-size").addEventListener("change", () => {
    page = 1;
    renderTable();
});

$("dataset").addEventListener("change", loadLogs);

initialize();
