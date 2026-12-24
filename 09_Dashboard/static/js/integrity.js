
const $ = id => document.getElementById(id);

let requestVersion = 0;

function setText(id, value) {
    $(id).textContent = value;
}

async function getJSON(url) {
    const response = await fetch(url, {
        cache: "no-store"
    });

    if (!response.ok) {
        throw new Error(`API error: ${response.status}`);
    }

    return response.json();
}

function statusClass(status) {
    if (["MATCH", "PASS"].includes(status)) {
        return "integrity-pass";
    }

    if (["UNVERIFIED"].includes(status)) {
        return "integrity-warning";
    }

    return "integrity-fail";
}

function addCell(tr, value, className = "") {
    const td = document.createElement("td");

    td.textContent = value ?? "N/A";
    td.className = className;

    tr.appendChild(td);
    return td;
}

function addHash(tr, hash) {
    const td = addCell(
        tr,
        hash ? hash.slice(0, 16) + "..." : "N/A",
        "hash-value"
    );

    if (hash) {
        td.title = hash;
    }
}

function renderFiles(files) {
    const tbody = $("hash-table");
    tbody.replaceChildren();

    files.forEach(file => {
        const tr = document.createElement("tr");

        addCell(tr, file.file);
        addHash(tr, file.expected);
        addHash(tr, file.actual);

        addCell(
            tr,
            file.status,
            statusClass(file.status)
        );

        tbody.appendChild(tr);
    });
}

function renderValidation(rows) {
    const tbody = $("validation-table");
    tbody.replaceChildren();

    if (!rows.length) {
        const tr = document.createElement("tr");

        const td = addCell(
            tr,
            "No validation report available."
        );

        td.colSpan = 3;
        tbody.appendChild(tr);
        return;
    }

    rows.forEach((row, index) => {
        const tr = document.createElement("tr");

        addCell(tr, index + 1);
        addCell(tr, row.item);

        addCell(
            tr,
            row.result,
            statusClass(row.result)
        );

        tbody.appendChild(tr);
    });
}

function clearResults() {
    [
        "source-files",
        "hash-match",
        "validation-count",
        "integrity-status",
        "passed-count",
        "failed-count",
        "verified-at",
        "dataset-name"
    ].forEach(id => setText(id, "—"));

    $("integrity-status").className = "";
    $("hash-table").replaceChildren();
    $("validation-table").replaceChildren();
    $("validation-progress").style.width = "0%";
}

async function verify() {
    const version = ++requestVersion;

    $("verify-button").disabled = true;
    $("error-message").hidden = true;

    clearResults();
    setText("mode-label", "VERIFYING");

    try {
        const data = await getJSON(
            "/api/integrity?dataset=" +
            encodeURIComponent($("dataset").value)
        );

        if (version !== requestVersion) return;

        setText("dataset-name", data.dataset);

        setText(
            "mode-label",
            data.mode === "pilot"
                ? "PILOT DATA"
                : "FULL DATA"
        );

        setText("source-files", data.source_files);

        setText(
            "hash-match",
            `${data.matched} / ${data.source_files}`
        );

        setText(
            "validation-count",
            data.validation_count
        );

        setText("integrity-status", data.overall);

        $("integrity-status").className =
            statusClass(data.overall);

        setText("passed-count", data.passed);
        setText("failed-count", data.failed);

        const percent = data.validation_count
            ? data.passed / data.validation_count * 100
            : 0;

        $("validation-progress").style.width =
            `${percent}%`;

        renderFiles(data.files);
        renderValidation(data.validation);

        setText(
            "verified-at",
            "Hash checked: " +
            new Date().toLocaleString()
        );

    } catch (error) {
        if (version !== requestVersion) return;

        clearResults();

        setText("mode-label", "ERROR");
        setText("integrity-status", "ERROR");

        $("integrity-status").className =
            "integrity-fail";

        $("error-message").textContent =
            error.message;

        $("error-message").hidden = false;

    } finally {
        if (version === requestVersion) {
            $("verify-button").disabled = false;
        }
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

        await verify();

    } catch (error) {
        $("error-message").textContent = error.message;
        $("error-message").hidden = false;
    }
}

$("verify-button").addEventListener("click", verify);
$("dataset").addEventListener("change", verify);

initialize();
