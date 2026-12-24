import argparse
import json
from pathlib import Path

import pandas as pd
import numpy as np
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator

ROOT = Path(__file__).resolve().parent.parent

parser = argparse.ArgumentParser()
parser.add_argument("--input", required=True)
args = parser.parse_args()

source = Path(args.input).resolve()

metadata = json.loads(
    (source / "metadata.json").read_text(encoding="utf-8")
)

trials = pd.read_csv(source / "trials.csv")

summary = pd.read_csv(
    ROOT / "results" / source.name / "condition_summary.csv"
)

output = ROOT / "figures" / source.name
output.mkdir(parents=True, exist_ok=True)

MODE = metadata["mode"]

NAVY = "#254B76"
BRONZE = "#C68B51"
GREEN = "#287D68"
RED = "#B94B50"
SLATE = "#64748B"
DARK = "#0F172A"
GRID = "#E2E8F0"

COLORS = {"A": NAVY, "B": BRONZE}

LABELS = {
    "A": "Policy A - 1s / 3 failures",
    "B": "Policy B - 3s / 1 failure"
}

LOSSES = [0, 5, 10]
X = np.arange(3)
WIDTH = 0.30

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": GRID,
    "axes.labelcolor": SLATE,
    "xtick.color": SLATE,
    "ytick.color": SLATE,
    "xtick.major.size": 0,
    "ytick.major.size": 0,
    "axes.facecolor": "white",
    "figure.facecolor": "white",
    "savefig.facecolor": "white",
    "legend.frameon": False,
    "svg.fonttype": "none"
})


def prepare(section, title, subtitle, ylabel):

    fig, ax = plt.subplots(figsize=(9, 5.6))

    fig.subplots_adjust(
        left=0.16,
        right=0.95,
        top=0.70,
        bottom=0.23
    )

    fig.text(
        0.08, 0.94,
        f"NETSENSE / {section.upper()}",
        fontsize=9,
        color=SLATE,
        fontweight="normal"
    )

    fig.text(
        0.08, 0.88,
        title,
        fontsize=19,
        color=DARK,
        fontweight="bold"
    )

    fig.text(
        0.08, 0.83,
        subtitle,
        fontsize=10,
        color=SLATE
    )

    ax.set_ylabel(ylabel, labelpad=12)
    ax.set_xlabel(
        "Configured packet loss (%)",
        labelpad=12
    )

    ax.set_xticks(X)
    ax.set_xticklabels(["0%", "5%", "10%"])

    ax.grid(
        axis="y",
        color=GRID,
        linestyle="--",
        linewidth=0.8
    )

    ax.set_axisbelow(True)

    return fig, ax


def policy_legend(fig):

    handles = [
        Patch(
            facecolor=COLORS[p],
            label=LABELS[p]
        )
        for p in ["A", "B"]
    ]

    fig.legend(
        handles=handles,
        loc="upper left",
        bbox_to_anchor=(0.07, 0.81),
        ncol=2,
        fontsize=9,
        columnspacing=2
    )


def save(fig, name, note):

    mode_label = (
        "PILOT EXPERIMENT"
        if MODE == "pilot"
        else "FULL EXPERIMENT"
    )

    fig.add_artist(
        plt.Line2D(
            [0.08, 0.96],
            [0.095, 0.095],
            transform=fig.transFigure,
            color=GRID,
            linewidth=0.8
        )
    )

    fig.text(
        0.08, 0.05,
        f"{mode_label} | {note}",
        fontsize=8,
        color=SLATE
    )

    for ext in ["png", "svg"]:

        fig.savefig(
            output / f"{name}.{ext}",
            dpi=300
        )

    plt.close(fig)

    print("SAVED:", name)


def get_rows(policy):

    return (
        summary[summary["policy"] == policy]
        .set_index("loss_percent")
        .reindex(LOSSES)
    )


def grouped_bar(
    name,
    section,
    title,
    subtitle,
    ylabel,
    mean_col,
    std_col,
    count_col,
    note
):

    fig, ax = prepare(
        section, title, subtitle, ylabel
    )

    highest = 0

    for policy, offset in [
        ("A", -WIDTH / 2),
        ("B", WIDTH / 2)
    ]:

        rows = get_rows(policy)

        values = rows[mean_col].to_numpy()
        errors = rows[std_col].to_numpy()
        counts = rows[count_col].to_numpy()

        for i in range(len(LOSSES)):

            xpos = X[i] + offset
            value = values[i]
            error = errors[i]

            if not np.isfinite(value):

                ax.annotate(
                    "N/A",
                    (xpos, 0),
                    xytext=(0, 6),
                    textcoords="offset points",
                    ha="center",
                    color=SLATE
                )

                continue

            ax.bar(
                xpos,
                value,
                width=WIDTH * 0.90,
                color=COLORS[policy],
                zorder=3
            )

            top = value

            if np.isfinite(error):

                ax.errorbar(
                    xpos,
                    value,
                    yerr=error,
                    fmt="none",
                    ecolor=DARK,
                    capsize=4,
                    linewidth=1.1,
                    zorder=4
                )

                top += error

            highest = max(highest, top)

            ax.annotate(
                f"{value:.2f}\n(n={int(counts[i])})",
                (xpos, top),
                xytext=(0, 6),
                textcoords="offset points",
                ha="center",
                fontsize=9,
                color=COLORS[policy],
                fontweight="medium"
            )

    # Set limits AFTER plotting all data.

    ax.set_ylim(0, max(1, highest * 1.30))

    policy_legend(fig)

    save(fig, name, note)


# FIGURE 03 - False alarm frequency

grouped_bar(
    "figure_03_false_alarms",
    "Monitoring accuracy",
    "False alarm frequency",
    "Mean false alarms by packet loss condition",
    "Mean false alarms per trial",
    "false_alarm_mean",
    "false_alarm_std",
    "trial_count",
    "Error bars: sample SD when available. n: trials."
)


# FIGURE 04 - Failure detection time

grouped_bar(
    "figure_04_detection_time",
    "Detection latency",
    "Failure detection time",
    "Mean detection latency by packet loss condition",
    "Detection time (seconds)",
    "detection_mean_s",
    "detection_std_s",
    "detection_valid_n",
    "Detected trials only. Error bars: sample SD."
)


# FIGURE 05 - HTTP failure rate

fig, ax = prepare(
    "Network reliability",
    "HTTP health check failure rate",
    "Observed request failures under configured packet loss",
    "Failed requests (%)"
)

highest = 0

for policy in ["A", "B"]:

    rows = get_rows(policy)

    values = rows["http_failure_percent"].to_numpy()

    ax.plot(
        X,
        values,
        color=COLORS[policy],
        marker="o",
        markersize=6,
        linewidth=2,
        zorder=3
    )

    for i, value in enumerate(values):

        if not np.isfinite(value):
            continue

        highest = max(highest, value)

        offset = (
            (-24, 10)
            if policy == "A"
            else (24, 10)
        )

        ax.annotate(
            f"{value:.2f}%",
            (X[i], value),
            xytext=offset,
            textcoords="offset points",
            ha="center",
            fontsize=9,
            color=COLORS[policy]
        )

ax.set_xlim(-0.25, 2.25)
ax.set_ylim(0, max(1, highest * 1.25))

policy_legend(fig)

save(
    fig,
    "figure_05_http_failure_rate",
    "Failed HTTP requests / total normal-phase requests."
)


# FIGURE 06 - Detection time distribution

fig, ax = prepare(
    "Latency distribution",
    "Individual detection times",
    "Observed latency and distribution of detected trials",
    "Detection time (seconds)"
)

highest = 0

for i, loss in enumerate(LOSSES):

    for policy, offset in [
        ("A", -0.16),
        ("B", 0.16)
    ]:

        values = trials.loc[
            (trials["policy"] == policy)
            & (trials["loss_percent"] == loss)
            & (trials["fault_status"] == "DETECTED"),
            "detection_time_s"
        ].dropna().to_numpy()

        position = i + offset

        if len(values) == 0:

            ax.annotate(
                "N/A",
                (position, 0),
                xytext=(0, 6),
                textcoords="offset points",
                ha="center",
                color=SLATE
            )

            continue

        highest = max(highest, values.max())

        if len(values) >= 2:

            bp = ax.boxplot(
                [values],
                positions=[position],
                widths=0.24,
                patch_artist=True,
                manage_ticks=False,
                showfliers=False
            )

            for box in bp["boxes"]:

                box.set_facecolor(COLORS[policy])
                box.set_edgecolor(COLORS[policy])
                box.set_alpha(0.18)

            for median in bp["medians"]:

                median.set_color(COLORS[policy])
                median.set_linewidth(2)

        jitter = (
            np.linspace(-0.06, 0.06, len(values))
            if len(values) > 1
            else np.array([0])
        )

        ax.scatter(
            position + jitter,
            values,
            color=COLORS[policy],
            s=35,
            alpha=0.85,
            edgecolors="white",
            linewidths=0.6,
            zorder=4
        )

        if len(values) == 1:

            ax.annotate(
                f"{values[0]:.2f}",
                (position, values[0]),
                xytext=(0, 9),
                textcoords="offset points",
                ha="center",
                color=COLORS[policy],
                fontsize=9
            )

ax.set_xlim(-0.5, 2.5)
ax.set_ylim(0, max(1, highest * 1.20))

policy_legend(fig)

save(
    fig,
    "figure_06_detection_distribution",
    "Points: detected trials. Boxplots require n >= 2."
)


# FIGURE 07 - Detection status

fig, ax = prepare(
    "Detection reliability",
    "Failure detection status",
    "Detection outcomes across experimental conditions",
    ""
)

rows = summary.sort_values(
    ["loss_percent", "policy"]
)

detected = int(rows["detected_count"].sum())
already_down = int(rows["already_down_count"].sum())
not_detected = int(rows["not_detected_count"].sum())
total = int(rows["trial_count"].sum())

fig.subplots_adjust(
    left=0.16,
    right=0.88,
    top=0.59,
    bottom=0.18
)

for xpos, value, label, color in [
    (0.08, f"{detected}/{total}", "DETECTED", GREEN),
    (0.40, str(already_down), "ALREADY DOWN", BRONZE),
    (0.72, str(not_detected), "NOT DETECTED", RED)
]:

    fig.text(
        xpos, 0.75,
        label,
        fontsize=9,
        color=SLATE
    )

    fig.text(
        xpos, 0.67,
        value,
        fontsize=23,
        fontweight="bold",
        color=color
    )

positions = np.arange(len(rows))
left = np.zeros(len(rows))

for column, color in [
    ("detected_count", GREEN),
    ("already_down_count", BRONZE),
    ("not_detected_count", RED)
]:

    values = rows[column].to_numpy()

    ax.barh(
        positions,
        values,
        left=left,
        color=color,
        height=0.50,
        zorder=3
    )

    for i, value in enumerate(values):

        if value > 0:

            ax.text(
                left[i] + value / 2,
                i,
                str(int(value)),
                ha="center",
                va="center",
                color="white",
                fontweight="bold"
            )

    left += values

ax.set_yticks(positions)

ax.set_yticklabels([
    f"{r.policy} / {r.loss_percent}%"
    for r in rows.itertuples()
])

for i, row in enumerate(rows.itertuples()):

    ax.annotate(
        f"{row.detected_count}/{row.trial_count}",
        (row.trial_count, i),
        xytext=(8, 0),
        textcoords="offset points",
        va="center",
        fontsize=9,
        color=SLATE
    )

ax.invert_yaxis()

ax.set_xticks(
    range(0, int(max(left)) + 1)
)

ax.set_xticklabels([
    str(i)
    for i in range(0, int(max(left)) + 1)
])

ax.set_xlabel("Number of trials", labelpad=12)

ax.set_xlim(0, max(left) * 1.20)

ax.xaxis.set_major_locator(
    MaxNLocator(integer=True)
)

ax.grid(False)

ax.grid(
    axis="x",
    color=GRID,
    linestyle="--",
    linewidth=0.8
)

save(
    fig,
    "figure_07_detection_status",
    "Already DOWN and not detected are reported separately."
)

print()
print("=" * 60)
print("NETSENSE VISUALIZATION V2.1")
print("MODE:", MODE)
print("OUTPUT:", output)
print("PNG FILES:", len(list(output.glob("*.png"))))
print("SVG FILES:", len(list(output.glob("*.svg"))))
print("GRAPH GENERATION COMPLETE")