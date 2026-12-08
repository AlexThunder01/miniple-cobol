"""Draw the report figures from the run outputs in runs/ and save their data.

Reads only files that the pipeline already wrote (metrics.jsonl, result.json,
dev.json, the final-test reports, and the course loss and benchmark JSON). It
writes PNG and SVG figures plus one CSV per figure with the plotted values.

    python scripts/grafici.py --out docs/grafici

Needs matplotlib. No GPU, no model weights.
"""

import argparse
import csv
from collections import defaultdict
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "runs"
DEV = ROOT / "dati/preparazione/sviluppo-v2.1/dev.jsonl"
PUBLISHED = ROOT / "miniple-challenge/baselines/50b/evaluation.json"

# One color per condition, in the fixed categorical order of the palette:
# family sampling, row sampling, base model.
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"

# Training runs: label, folder, color, line style.
TRAINING = [
    ("Family sampling, seed 1337", "famiglie", BLUE, "-"),
    ("Family sampling, seed 1338", "famiglie-s1338", BLUE, "--"),
    ("Family sampling, seed 1339", "famiglie-s1339", BLUE, ":"),
    ("Row sampling, seed 1337", "righe", ORANGE, "-"),
]
# Development evaluations: label, folder, color.
DEV_EVALS = [
    ("Base 50B (zero-shot)", "base-dev", AQUA),
    ("Family, seed 1337", "famiglie-dev", BLUE),
    ("Family, seed 1338", "famiglie-s1338-dev", BLUE),
    ("Family, seed 1339", "famiglie-s1339-dev", BLUE),
    ("Row, seed 1337", "righe-fix-dev", ORANGE),
]
FINAL = [("Base 50B", "base", AQUA), ("Family sampling", "famiglie", BLUE), ("Row sampling", "righe", ORANGE)]
BENCHMARKS = [
    ("HellaSwag", "hellaswag", "acc_norm"),
    ("PIQA", "piqa", "acc"),
    ("ARC-Easy", "arc_easy", "acc"),
    ("ARC-Challenge", "arc_challenge", "acc_norm"),
]


def rows(path):
    with path.open(encoding="utf-8") as file:
        return [json.loads(line) for line in file]


def style(ax, title=None):
    ax.set_facecolor("white")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.yaxis.label.set_color(TEXT)
    ax.xaxis.label.set_color(TEXT)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    if title:
        ax.set_title(title, loc="left", fontsize=11, color=TEXT)


def save(fig, out, name, header, data):
    fig.savefig(out / f"{name}.png", dpi=200, bbox_inches="tight", facecolor="white")
    fig.savefig(out / f"{name}.svg", bbox_inches="tight", facecolor="white")
    plt.close(fig)
    with (out / f"{name}.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(data)


def thousands(ax):
    ax.xaxis.set_major_formatter(
        matplotlib.ticker.FuncFormatter(lambda v, _: f"{v / 1e6:g}M" if v else "0")
    )


def sft_curves(out):
    """Dev CE at the scheduled checks and training CE per update, by input positions."""
    fig, (dev_ax, train_ax) = plt.subplots(1, 2, figsize=(11, 4.2))
    data = []
    for label, folder, color, line in TRAINING:
        metrics = rows(RUNS / folder / "metrics.jsonl")
        best = json.loads((RUNS / folder / "result.json").read_text())["best"]
        checks = [m for m in metrics if "dev_ce" in m]
        updates = [m for m in metrics if "train_ce" in m]
        x = [m["inputs"] for m in checks]
        y = [m["dev_ce"] for m in checks]
        dev_ax.plot(x, y, color=color, linestyle=line, linewidth=2, marker="o",
                    markersize=5, markeredgecolor="white", markeredgewidth=1, label=label)
        chosen = next(m for m in checks if m.get("checkpoint") == best["checkpoint"])
        dev_ax.plot(chosen["inputs"], chosen["dev_ce"], marker="o", markersize=10,
                    color=color, markeredgecolor="white", markeredgewidth=2, linestyle="none")
        # Training CE is one sequence batch per update, so it is noisy: show a
        # trailing 10-update mean.
        tx = [m["inputs"] for m in updates]
        raw = [m["train_ce"] for m in updates]
        smooth = [sum(raw[max(0, i - 9): i + 1]) / len(raw[max(0, i - 9): i + 1]) for i in range(len(raw))]
        train_ax.plot(tx, smooth, color=color, linestyle=line, linewidth=2, label=label)
        for m in checks:
            data.append([folder, "dev", m["step"], m["inputs"], m["targets"], m["dev_ce"],
                         m.get("checkpoint", ""), m.get("checkpoint") == best["checkpoint"]])
        for m, s in zip(updates, smooth):
            data.append([folder, "train", m["step"], m["inputs"], m["targets"], m["train_ce"], s, ""])
    style(dev_ax, "Development CE (260 examples, assistant tokens)")
    dev_ax.set_yscale("log")
    dev_ax.set_yticks([0.25, 0.3, 0.4, 0.6, 1.0, 1.5, 2.0])
    dev_ax.yaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter("%.2f"))
    dev_ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    dev_ax.set_ylabel("Cross-entropy (nats, log scale)")
    dev_ax.set_xlabel("SFT input positions")
    thousands(dev_ax)
    dev_ax.annotate("Large dot: selected checkpoint\n(lowest dev CE after one update)",
                    xy=(0.98, 0.95), xycoords="axes fraction", ha="right", va="top",
                    fontsize=8.5, color=MUTED)
    style(train_ax, "Training CE (assistant tokens, 10-update mean)")
    train_ax.set_ylabel("Cross-entropy (nats)")
    train_ax.set_xlabel("SFT input positions")
    train_ax.set_ylim(bottom=0)
    thousands(train_ax)
    train_ax.legend(frameon=False, fontsize=8.5, loc="upper right")
    fig.tight_layout()
    save(fig, out, "1-sft-curves",
         ["run", "kind", "update", "input_positions", "assistant_targets", "ce",
          "checkpoint_or_10_update_mean", "selected"], data)


def bars(ax, labels, values, colors, total, title):
    y = range(len(labels))[::-1]
    ax.barh(list(y), values, color=colors, height=0.62, edgecolor="white", linewidth=2)
    for yy, v in zip(y, values):
        ax.text(v + total * 0.015, yy, f"{v}", va="center", fontsize=9, color=TEXT)
    ax.set_yticks(list(y))
    ax.set_yticklabels(labels, fontsize=9, color=TEXT)
    ax.set_xlim(0, total * 1.12)
    style(ax, title)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=GRID, linewidth=0.8)


def dev_results(out):
    family = {r["task_id"]: r["family_id"] for r in rows(DEV)}
    metrics = [("passed", "Pass@1 (all cases pass)"), ("compiled", "Compiles"),
               ("prompts_all_checks", "All 4 instruction checks")]
    reports = [(label, json.loads((RUNS / folder / "dev.json").read_text()), color)
               for label, folder, color in DEV_EVALS]
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.4), sharey=True)
    for ax, (key, title) in zip(axes, metrics):
        bars(ax, [r[0] for r in reports], [r[1][key] for r in reports],
             [r[2] for r in reports], 260, title)
        ax.set_xlabel("Tasks out of 260")
    fig.suptitle("Development split, greedy decoding, one answer per task", x=0.01,
                 ha="left", fontsize=10, color=MUTED)
    fig.tight_layout()
    data = []
    for label, report, _ in reports:
        groups = defaultdict(list)
        for e in report["exercises"]:
            groups[family[e["task_id"]]].append(e["passed"])
        dec_add = sum(e["passed"] for e in report["exercises"]
                      if family[e["task_id"]] == "F-DEC-ADD-001")
        data.append([label, report["passed"], dec_add, report["compiled"],
                     report["prompts_all_checks"], report["checks_passed"],
                     sum(any(v) for v in groups.values()),
                     round(sum(sum(v) / len(v) for v in groups.values()) / len(groups), 4)])
    save(fig, out, "2-dev-results",
         ["model", "passed", "passed_in_F-DEC-ADD-001", "compiled", "prompts_all_checks",
          "checks_passed_of_1040", "families_with_a_pass", "mean_family_pass_rate"], data)


def final_results(out):
    reports = [(label, json.loads((RUNS / "finale" / f"{name}.json").read_text()), color)
               for label, name, color in FINAL]
    metrics = [("passed", "Pass@1", 50), ("compiled", "Compiles", 50),
               ("prompts_all_checks", "All 4 instruction checks", 50),
               ("checks_passed", "Instruction checks passed", 200)]
    fig, axes = plt.subplots(1, 4, figsize=(13, 2.6), sharey=True)
    for ax, (key, title, total) in zip(axes, metrics):
        bars(ax, [r[0] for r in reports], [r[1][key] for r in reports],
             [r[2] for r in reports], total, title)
        ax.set_xlabel(f"Out of {total}")
    fig.suptitle("Frozen final test (50 unseen tasks), run once after selection", x=0.01,
                 ha="left", fontsize=10, color=MUTED)
    fig.tight_layout()
    save(fig, out, "3-final-test",
         ["model", "passed_of_50", "compiled_of_50", "prompts_all_checks_of_50",
          "checks_passed_of_200"],
         [[label, r["passed"], r["compiled"], r["prompts_all_checks"], r["checks_passed"]]
          for label, r, _ in reports])


def retention(out):
    names = [(label, name, color) for label, name, color in FINAL]
    ce = {name: json.loads((RUNS / "finale" / f"{name}-ce.json").read_text())["loss"]
          for _, name, _ in names}
    bench = {name: json.loads((RUNS / "finale" / f"{name}-benchmark.json").read_text())["results"]
             for _, name, _ in names}
    fig, (ce_ax, delta_ax) = plt.subplots(1, 2, figsize=(11, 3.6),
                                           gridspec_kw={"width_ratios": [1, 1.6]})
    bars(ce_ax, [n[0] for n in names], [round(ce[n[1]], 4) for n in names],
         [n[2] for n in names], 3.6, "Course validation CE (262,144 frozen targets)")
    ce_ax.set_xlabel("Cross-entropy (nats), lower is better")
    data = [[n[0], "validation_ce", "", round(ce[n[1]], 6), "", ""] for n in names]
    width = 0.36
    for offset, (label, name, color) in zip((-width / 2, width / 2), names[1:]):
        xs, deltas, errors = [], [], []
        for i, (title, task, metric) in enumerate(BENCHMARKS):
            base = bench["base"][task][f"{metric},none"]
            tuned = bench[name][task][f"{metric},none"]
            err = (bench["base"][task][f"{metric}_stderr,none"] ** 2
                   + bench[name][task][f"{metric}_stderr,none"] ** 2) ** 0.5
            xs.append(i + offset)
            deltas.append(100 * (tuned - base))
            errors.append(100 * err)
            data.append([label, task, metric, round(100 * tuned, 2), round(100 * (tuned - base), 2),
                         round(100 * err, 2)])
        delta_ax.bar(xs, deltas, width=width, color=color, edgecolor="white", linewidth=2,
                     label=label, yerr=errors, error_kw=dict(ecolor=MUTED, lw=1, capsize=3))
    delta_ax.axhline(0, color=MUTED, linewidth=1)
    delta_ax.set_xticks(range(len(BENCHMARKS)))
    delta_ax.set_xticklabels([f"{t}\n{m}" for t, _, m in BENCHMARKS], fontsize=9, color=TEXT)
    style(delta_ax, "Benchmark change after SFT vs. base (zero-shot, full sets)")
    delta_ax.set_ylabel("Percentage points (±1 combined s.e.)")
    delta_ax.legend(frameon=False, fontsize=9, loc="lower left")
    fig.tight_layout()
    save(fig, out, "4-retention",
         ["model", "task", "metric", "value_percent_or_ce", "delta_vs_base_pp",
          "combined_stderr_pp"], data)


def course_ce_curve(out):
    """Course validation CE of every saved checkpoint, against SFT input positions."""
    folder = RUNS / "ce-curve"
    if not folder.is_dir():
        print("Skipping the course CE curve: runs/ce-curve is missing")
        return
    base = json.loads((RUNS / "finale" / "base-ce.json").read_text())["loss"]
    fig, ax = plt.subplots(figsize=(7, 4.2))
    data = [["base", 0, 0, round(base, 6), "", ""]]
    for label, folder_name, color, line in TRAINING:
        best = json.loads((RUNS / folder_name / "result.json").read_text())["best"]
        points = []
        for path in sorted(folder.glob(f"{folder_name}-step-*.json")):
            report = json.loads(path.read_text())
            checkpoint = path.stem.removeprefix(folder_name + "-") + ".pt"
            points.append((report["sft_input_positions"], report["loss"], checkpoint,
                           report["checkpoint_sha256"]))
        if not points:
            continue
        points.sort()
        ax.plot([0] + [p[0] for p in points], [base] + [p[1] for p in points], color=color,
                linestyle=line, linewidth=2, marker="o", markersize=5,
                markeredgecolor="white", markeredgewidth=1, label=label)
        for p in points:
            if p[2] == best["checkpoint"]:
                ax.plot(p[0], p[1], marker="o", markersize=10, color=color,
                        markeredgecolor="white", markeredgewidth=2, linestyle="none")
            data.append([folder_name, p[0], p[2], round(p[1], 6), p[2] == best["checkpoint"], p[3]])
    ax.axhline(base, color=AQUA, linewidth=1.5, linestyle="-", zorder=0)
    ax.annotate(f"Base 50B: {base:.4f}", xy=(0.01, base), xycoords=("axes fraction", "data"),
                xytext=(0, 4), textcoords="offset points", fontsize=8.5, color=MUTED)
    style(ax, "Course validation CE during SFT (262,144 frozen targets)")
    ax.set_ylabel("Cross-entropy (nats)")
    ax.set_xlabel("SFT input positions (large dot: selected checkpoint)")
    thousands(ax)
    ax.legend(frameon=False, fontsize=8.5, loc="lower right")
    fig.tight_layout()
    save(fig, out, "5-course-ce-curve",
         ["run", "sft_input_positions", "checkpoint", "validation_ce", "selected",
          "checkpoint_sha256"], data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "docs/grafici")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "svg.fonttype": "none"})
    sft_curves(args.out)
    dev_results(args.out)
    final_results(args.out)
    retention(args.out)
    course_ce_curve(args.out)
    print(f"Wrote figures and data to {args.out}")


if __name__ == "__main__":
    main()
