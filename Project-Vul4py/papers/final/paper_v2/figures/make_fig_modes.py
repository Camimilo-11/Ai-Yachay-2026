"""Figure of Modes A, C and B (VRR and FAR with 95% Wilson intervals). Counts from the Mode C analysis
(main sample: 29 complete cases; confirmation: 65). Run: python make_fig_modes.py"""
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch


def wilson(k, n, z=1.959964):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, c - h, c + h


# (label, verified, N, false claims, claims)
GROUPS = [("Main sample (29 cases)", [("A", 11, 29, 18, 29), ("C", 19, 29, 7, 26), ("B (ceiling)", 27, 29, 2, 29)]),
          ("Confirmation (65 cases)", [("A", 32, 65, 33, 65), ("C", 37, 65, 20, 55)])]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8})
fig, axes = plt.subplots(1, 2, figsize=(6.3, 2.5), gridspec_kw={"width_ratios": [3, 2]}, sharey=True, layout="constrained")
cV, cF = "#0072B2", "#D55E00"
for ax, (title, rows) in zip(axes, GROUPS):
    for i, (lab, v, n, f, c) in enumerate(rows):
        for j, (k, m, col, hatch) in enumerate([(v, n, cV, None), (f, c, cF, "//")]):
            p, lo, hi = wilson(k, m); x = i + (j - 0.5) * 0.36
            ax.bar(x, 100 * p, 0.34, color=col if not hatch else "white", edgecolor=col, hatch=hatch, linewidth=1)
            ax.errorbar(x, 100 * p, yerr=[[100 * (p - lo)], [100 * (hi - p)]], color="black", capsize=2, lw=0.8)
            ax.text(x, 100 * hi + 2, f"{100 * p:.0f}", ha="center", fontsize=7)
    ax.set_xticks(range(len(rows))); ax.set_xticklabels(["Mode " + r[0] for r in rows]); ax.set_title(title, fontsize=8)
    ax.set_ylim(0, 110); ax.spines[["top", "right"]].set_visible(False)
axes[0].set_ylabel("Percent")
axes[1].legend(handles=[Patch(facecolor=cV, edgecolor=cV, label="VRR"),
                        Patch(facecolor="white", edgecolor=cF, hatch="//", label="FAR")], frameon=False, loc="upper right")
fig.savefig("fig_modes.pdf")
