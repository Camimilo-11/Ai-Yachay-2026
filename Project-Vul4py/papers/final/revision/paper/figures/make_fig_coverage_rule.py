"""Figure 3: FAR of the claims that each rule keeps on the 63 unused cases (C0, GPT-6.2 Sol). Run: python make_fig_coverage_rule.py

Every number in ROWS is checked against the raw records by the audit of the revision."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# label, FAR, lo, hi, false claims, claims, safe yield, is it the confirmatory rule
ROWS = [
 ("All claims", 65.6, 53.0, 76.3, 40, 61, 33.3, False),
 ("Coverage rule: every hinted range", 47.8, 29.2, 67.0, 11, 23, 19.0, True),
 ("Looser rule: three quarters of the ranges", 48.1, 30.7, 66.0, 13, 27, 22.2, False),
 ("Stated confidence of at least 0.95 \u2020", 45.5, 29.8, 62.0, 15, 33, 28.6, False),
]
GREY, DARK = "#6e6e6e", "#111111"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7, "pdf.fonttype": 42})
fig, ax = plt.subplots(figsize=(5.36, 1.55))
fig.subplots_adjust(left=0.385, right=0.7, top=0.86, bottom=0.24)
for y, (label, far, lo, hi, bad, n, safe, main) in enumerate(ROWS):
    c, m = (DARK, "D") if main else (GREY, "o")
    ax.plot([lo, hi], [y, y], color=c, lw=1.5, alpha=0.55, solid_capstyle="butt", zorder=2)
    ax.plot(far, y, m, color=c, ms=4.6, zorder=3)
    for x, t in ((1.31, f"{far:.1f}% ({bad}/{n})"), (1.76, f"{safe:.1f}%")):
        ax.text(x, y, t, transform=ax.get_yaxis_transform(), ha="center", va="center")
for x, t in ((1.31, "FAR"), (1.76, "Safe yield")):
    ax.text(x, -0.85, t, transform=ax.get_yaxis_transform(), ha="center", va="center", fontweight="bold")
ax.set_ylim(len(ROWS) - 0.5, -0.5)
ax.set_yticks(range(len(ROWS)))
ax.set_yticklabels([r[0] for r in ROWS])
ax.set_xlim(0, 100)
ax.set_xticks([0, 25, 50, 75, 100])
ax.set_xlabel("False claims (FAR, %), 95% Wilson interval")
ax.grid(axis="x", color="#e5e5e5", zorder=0)
ax.spines[["top", "right", "left"]].set_visible(False)
ax.tick_params(axis="y", length=0)
fig.savefig("fig_coverage_rule.pdf")
