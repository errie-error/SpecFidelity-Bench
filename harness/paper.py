"""Publication figures and comparison tables from validated metrics."""
import csv


def figures(summary, out, layers, markers):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    out.mkdir(exist_ok=True)
    tracks = ("engineering", "research")
    colors = ("#24679c", "#c05721")

    def save(fig, name):
        for suffix in ("png", "pdf"):
            fig.savefig(out / f"{name}.{suffix}", dpi=300, bbox_inches="tight")
        plt.close(fig)

    def rates(key, names):
        return np.array([[summary[key].get(t, {}).get(n, {}).get("rate")
                          for n in names] for t in tracks], dtype=float) * 100

    with plt.rc_context({"font.family": "DejaVu Sans", "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "pdf.fonttype": 42}):
        fig, ax = plt.subplots(figsize=(6.4, 3))
        x = np.arange(len(layers))
        for i, row in enumerate(rates("track_layer", layers)):
            bars = ax.bar(x + (i - .5) * .38, row, .36, color=colors[i],
                          label=f"Track {i+1} ({tracks[i].title()})")
            ax.bar_label(bars, labels=["–" if np.isnan(v) else f"{v:g}" for v in row],
                         fontsize=8, padding=2)
        ax.set(xticks=x, xticklabels=layers, ylim=(0, 115), ylabel="Task pass rate (%)")
        ax.legend(frameon=False, ncol=2, loc="lower center", bbox_to_anchor=(.5, 1))
        save(fig, "track_layer_pass_rate")

        fig, ax = plt.subplots(figsize=(6.4, 2.2))
        matrix = rates("track_diagnostics", markers)
        ax.imshow(matrix, cmap="Blues", aspect="auto", vmin=0, vmax=100)
        ax.set(xticks=range(4), xticklabels=[n.replace("_", " ").title() for n in markers],
               yticks=[0, 1], yticklabels=["Engineering", "Research"],
               title="Hidden case pass rate")
        for (i, j), val in np.ndenumerate(matrix):
            ax.text(j, i, "–" if np.isnan(val) else f"{val:.1f}%", ha="center", va="center",
                    color="white" if val > 60 else "black")
        save(fig, "diagnostic_heatmap")

        fig, axes = plt.subplots(1, 2, figsize=(7.5, 3.2), layout="constrained")
        for ax, key, color in zip(axes, ("domain", "difficulty"), colors):
            data = summary[key]
            names = sorted(data) if key == "domain" else [
                n for n in ("easy", "medium", "hard") if n in data]
            ax.barh([n.replace("_", " ").title() for n in names],
                    [100 * data[n]["rate"] for n in names], color=color)
            ax.invert_yaxis()
            ax.set(title=key.title(), xlabel="Task pass rate (%)", xlim=(0, 100))
        save(fig, "domain_difficulty")

        if "checkpoints" in summary:
            from harness.pytest_probe import CHECKPOINTS
            fig, ax = plt.subplots(figsize=(6.4, 3))
            x = np.arange(len(CHECKPOINTS))
            for i, key in enumerate(("tasks", "cumulative_tasks")):
                values = [summary["checkpoints"][name][key]["rate"] for name in CHECKPOINTS]
                ax.bar(x + (i - .5) * .38, 100 * np.array(values, dtype=float), .36,
                       color=colors[i], label=("Stage only", "Through stage")[i])
            ax.set(xticks=x, xticklabels=[name.split("_")[0].upper() for name in CHECKPOINTS],
                   ylim=(0, 105), ylabel="Task pass rate (%)")
            ax.legend(frameon=False, ncol=2, loc="lower center", bbox_to_anchor=(.5, 1))
            save(fig, "checkpoint_funnel")


def tex(value):
    escapes = {c: "\\" + c for c in "#$%&_{}"}
    escapes.update({"\\": r"\textbackslash{}", "^": r"\textasciicircum{}", "~": r"\textasciitilde{}"})
    return "".join(escapes.get(c, c) for c in value)


def comparison(runs, out):
    out.mkdir(parents=True, exist_ok=True)
    header = ["Run", "Model", "N", "Workspace Pass (%)", "Submitted Pass (%)", "Hidden (%)", "Seconds"]
    rows = [[path.name, s["model"], str(s["tasks"]["total"]),
             *(f"{s[k]['rate']*100:.2f}" for k in ("tasks", "submitted_tasks", "hidden_cases")),
             f"{s['efficiency']['mean_seconds']:.2f}"] for path, s in runs]
    with (out / "comparison.csv").open("w", newline="") as f:
        csv.writer(f).writerows([header, *rows])
    md = ["| " + " | ".join(v.replace("|", r"\|") for v in row) + " |"
          for row in [header, ["---"] * len(header), *rows]]
    (out / "comparison.md").write_text("\n".join(md) + "\n")
    lines = [r"\begin{tabular}{llrrrrr}", r"\toprule"]
    for i, row in enumerate([header, *rows]):
        lines.append(" & ".join(map(tex, row)) + r" \\")
        if i == 0:
            lines.append(r"\midrule")
    lines.extend([r"\bottomrule", r"\end{tabular}"])
    (out / "comparison_table.tex").write_text("\n".join(lines) + "\n")
