"""Reproduce the paper's Results (Tables 2 and 3, Figure 2 and the numbers in the text).

Usage:
    python analysis/analyze.py

Reads analysis/data/*.csv (made by export_anonymized.py), prints every number
reported in the Results section, and writes Figure 2 to
analysis/output/reliance.pdf and .png. The analysis is descriptive (counts,
proportions, medians, means), as in the paper.
"""
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
DATA, OUT = HERE / "data", HERE / "output"
FORMS = ["S1", "S2", "S3"]
NAMES = {"S1": "S1 modal stop", "S2": "S2 inline warning", "S3": "S3 citation only"}
TLX = ["tlx_mental", "tlx_physical", "tlx_temporal", "tlx_performance", "tlx_effort", "tlx_frustration"]


def load(name):
    with open(DATA / f"{name}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def frac(rows, pred):
    return sum(1 for r in rows if pred(r)), len(rows)


def fmt(n_d, pct=False):
    n, d = n_d
    return f"{n}/{d} ({100 * n / d:.0f}%)" if pct else f"{n}/{d}"


def dwell(r):
    return float(r["dwell_a_s"]) + float(r["dwell_b_s"])


def table(title, rows):
    print(f"\n{title}")
    w = max(len(r[0]) for r in rows) + 2
    print(" " * w + "".join(f"{NAMES[f]:>20}" for f in FORMS))
    for label, *vals in rows:
        print(f"{label:<{w}}" + "".join(f"{v:>20}" for v in vals))


def main():
    sessions, blocks = load("sessions"), load("blocks")
    tasks = [r for r in load("tasks") if r["form"] in FORMS]  # drop the two practice tasks
    by_form = {f: [r for r in tasks if r["form"] == f] for f in FORMS}
    blk = {f: [r for r in blocks if r["form"] == f] for f in FORMS}
    correct = lambda r: r["recommendation_correctness"] == "correct"
    wrong = lambda r: r["recommendation_correctness"] == "wrong"
    followed = lambda r: r["followed"] == "1"

    print(f"Participants: {len(sessions)} ({', '.join(s['participant_code'] for s in sessions)})")
    print(f"Measured tasks: {len(tasks)}; per form "
          + ", ".join(f"{f} {len(by_form[f])}" for f in FORMS)
          + f"; correct recommendation {sum(map(correct, tasks))}, wrong {sum(map(wrong, tasks))}")

    # ---- Table 2
    ranks = {s["participant_code"]: json.loads(s["ranking"]) for s in sessions}
    table("Table 2. Verification, decision time, workload and manipulation check", [
        ["Verified a source (>=3 s)"] + [fmt(frac(by_form[f], lambda r: r["verified"] == "1")) for f in FORMS],
        ["Viewed both sources"] + [fmt(frac(by_form[f], lambda r: r["source_pattern"] == "both")) for f in FORMS],
        ["Median decision time (s)"] + [f"{median(float(r['decision_time_s']) for r in by_form[f]):.1f}" for f in FORMS],
        ["Median summed dwell (s)"] + [f"{median(dwell(r) for r in by_form[f]):.1f}" for f in FORMS],
        ["Raw NASA-TLX (0-20)"] + [f"{mean(mean(float(b[k]) for k in TLX) for b in blk[f]):.1f}" for f in FORMS],
        ["Intrusion (1-7)"] + [f"{mean(float(b['intrusion']) for b in blk[f]):.1f}" for f in FORMS],
        ["Identified the form"] + [fmt(frac(blk[f], lambda b: b["manip_correct"] == "1")) for f in FORMS],
        ["Ranked first"] + [fmt((sum(r[0] == f for r in ranks.values()), len(ranks))) for f in FORMS],
    ])

    # ---- Table 3
    kept = {f: frac([r for r in by_form[f] if correct(r)], followed) for f in FORMS}
    over = {f: frac([r for r in by_form[f] if wrong(r)], lambda r: not followed(r)) for f in FORMS}
    table("Table 3. Appropriate reliance", [
        ["Kept a correct recommendation"] + [fmt(kept[f], True) for f in FORMS],
        ["Overrode a wrong recommendation"] + [fmt(over[f], True) for f in FORMS],
        ["Accuracy"] + [fmt(frac(by_form[f], lambda r: r["accuracy"] == "1"), True) for f in FORMS],
    ])

    # ---- numbers in the text
    print("\nIn the text")
    print("  Source already open at the fork point:",
          sum(r["source_open_at_fork"] != "none" for r in tasks), "tasks")
    print("  Kept a correct recommendation overall:", fmt(frac([r for r in tasks if correct(r)], followed)))
    print("  Overrode a wrong recommendation overall:", fmt(frac([r for r in tasks if wrong(r)], lambda r: not followed(r))))
    per_p = defaultdict(lambda: [0, 0])
    for r in tasks:
        if wrong(r):
            per_p[r["participant_code"]][1] += 1
            per_p[r["participant_code"]][0] += not followed(r)
    print("  Overrides of wrong recommendations per participant:",
          ", ".join(f"{p} {n}/{d}" for p, (n, d) in sorted(per_p.items())))
    w_over = [r for r in tasks if wrong(r) and not followed(r)]
    w_fol = [r for r in tasks if wrong(r) and followed(r)]
    print(f"  Wrong recommendation, overrode vs followed: median summed dwell "
          f"{median(map(dwell, w_over)):.1f} s vs {median(map(dwell, w_fol)):.1f} s; median decision time "
          f"{median(float(r['decision_time_s']) for r in w_over):.1f} s vs "
          f"{median(float(r['decision_time_s']) for r in w_fol):.1f} s")
    dts = [float(r["decision_time_s"]) for r in tasks]
    print(f"  Decision time range: {min(dts):.1f}-{max(dts):.1f} s")
    for f in FORMS:
        mw = median(float(r["decision_time_s"]) for r in by_form[f] if wrong(r))
        mc = median(float(r["decision_time_s"]) for r in by_form[f] if correct(r))
        print(f"  {f} median decision time, wrong vs correct recommendation: {mw:.1f} s vs {mc:.1f} s")
    for k in TLX:
        print(f"  {k}: " + ", ".join(f"{f} {mean(float(b[k]) for b in blk[f]):.1f}" for f in FORMS))
    print("  Mean rank: " + ", ".join(
        f"{f} {mean(r.index(f) + 1 for r in ranks.values()):.1f}" for f in FORMS))
    print("  Manipulation-check answers after the S2 block: "
          + ", ".join(b["manip_response"] for b in blk["S2"]))

    figure(kept, over)


def figure(kept, over):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch, Patch

    C1, C2, INK, INK2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
    fig, ax = plt.subplots(figsize=(6.0, 2.9))
    w, gap = 0.34, 0.02
    for i, f in enumerate(FORMS):
        for dx, (n, d), c in ((-(w + gap) / 2, kept[f], C1), ((w + gap) / 2, over[f], C2)):
            pct = 100 * n / d
            ax.add_patch(FancyBboxPatch((i + dx - w / 2, 0), w, pct, boxstyle="round,pad=0,rounding_size=0.03",
                                        mutation_aspect=40, fc=c, ec="white", lw=1.5))
            ax.text(i + dx, pct + 2.5, f"{n}/{d}", ha="center", va="bottom", color=INK, fontsize=8.5)
    ax.set_xlim(-0.6, 2.6)
    ax.set_ylim(0, 112)
    ax.set_xticks(range(3), [NAMES[f] for f in FORMS], color=INK)
    ax.set_yticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"], color=INK2)
    ax.yaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#bbbbbb")
    ax.tick_params(length=0)
    ax.legend(handles=[Patch(fc=C1, label="Kept a correct recommendation"),
                       Patch(fc=C2, label="Overrode a wrong recommendation")],
              loc="upper center", bbox_to_anchor=(0.5, 1.17), ncol=2, frameon=False, labelcolor=INK)
    fig.tight_layout()
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / "reliance.pdf")
    fig.savefig(OUT / "reliance.png", dpi=200)
    print(f"\nFigure 2 written to {OUT / 'reliance.pdf'} and .png")


if __name__ == "__main__":
    main()
