"""Figure 1: VRR and FAR (95% Wilson intervals) of the main configurations. Run: python make_fig_all_results.py

Every number in ROWS is checked against the raw records by the audit of the revision.
executed = the claim is backed by executed tests; filter = the rule only filters the claims of the row above, so the patches and VRR are the same."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

M29, U63, ALL = "Main sample, 29 cases (GPT-6.2 Sol)", "Unused cases, 63 (GPT-6.2 Sol)", "All 95 cases (92 to 95 complete)"
O29, O65, O33 = "Main sample, 29 cases (Opus 5.5)", "Unused cases, 65 (Opus 5.5)", "The 33 unused cases that Mode A did not repair (Opus 5.5)"
# group, label, VRR, lo, hi, FAR, lo, hi, executed, filter
ROWS = [
 ("M29", "C0: repairer alone", 55.2, 37.5, 71.6, 42.9, 26.5, 60.9, False, False),
 ("M29", "C0g: + mechanical gate", 48.3, 31.4, 65.6, 50.0, 32.6, 67.4, False, False),
 ("M29", "C1: + analyst and jury", 48.3, 31.4, 65.6, 46.2, 28.8, 64.5, False, False),
 ("M29", "C1's patches, model-written tests", 48.3, 31.4, 65.6, 54.5, 28.0, 78.7, True, True),
 ("U63", "C0: repairer alone", 34.9, 24.3, 47.2, 65.6, 53.0, 76.3, False, False),
 ("U63", "C0 with the coverage rule", 34.9, 24.3, 47.2, 47.8, 29.2, 67.0, False, True),
 ("U63", "C0, stated confidence at least 0.95 \u2020", 34.9, 24.3, 47.2, 45.5, 29.8, 62.0, False, True),
 ("ALL", "GPT-6.2 Sol, C0", 40.4, 31.1, 50.5, 59.3, 49.1, 68.9, False, False),
 ("ALL", "Haiku 5.5, C0", 14.7, 9.0, 23.2, 77.4, 65.6, 86.0, False, False),
 ("ALL", "Haiku 5.5 with retrieval", 13.8, 8.3, 22.2, 77.6, 65.3, 86.4, False, False),
 ("ALL", "Sonnet 5.5, C0 + coverage hint", 29.8, 21.5, 39.7, 67.1, 56.5, 76.1, False, False),
 ("ALL", "Sonnet 5.5, Mode A", 33.0, 24.3, 43.0, 66.7, 56.6, 75.4, False, False),
 ("ALL", "Opus 5.5, C0 + coverage hint", 42.4, 32.8, 52.6, 57.6, 47.4, 67.2, False, False),
 ("ALL", "Opus 5.5, Mode A", 45.7, 36.0, 55.8, 54.3, 44.2, 64.0, False, False),
 ("O29", "Mode A: the model's word", 37.9, 22.7, 56.0, 62.1, 44.0, 77.3, False, False),
 ("O29", "+ the project's tests \u2020", 37.9, 22.7, 56.0, 35.3, 17.3, 58.7, True, True),
 ("O29", "+ the generated tests \u2020", 37.9, 22.7, 56.0, 30.8, 12.7, 57.6, True, True),
 ("O29", "Mode C: + up to two revisions", 65.5, 47.3, 80.1, 26.9, 13.7, 46.1, True, False),
 ("O29", "Mode B: official tests (ceiling)", 93.1, 78.0, 98.1, 6.9, 1.9, 22.0, True, False),
 ("O65", "Mode A: the model's word", 49.2, 37.5, 61.1, 50.8, 38.9, 62.5, False, False),
 ("O65", "+ the project's tests \u2020", 49.2, 37.5, 61.1, 34.7, 22.9, 48.7, True, True),
 ("O65", "+ the generated tests \u2020", 49.2, 37.5, 61.1, 27.0, 15.4, 43.0, True, True),
 ("O65", "Mode C: + up to two revisions", 56.9, 44.8, 68.2, 36.4, 24.9, 49.6, True, False),
 ("O33", "Mode C", 21.2, 10.7, 37.8, 73.1, 53.9, 86.3, True, False),
 ("O33", "Tests by an independent tester \u2020", 18.2, 8.6, 34.4, 78.3, 58.1, 90.3, True, False),
 ("O33", "Tests with the call graph \u2020", 21.2, 10.7, 37.8, 73.1, 53.9, 86.3, True, False),
]
HEADS = {"M29": M29, "U63": U63, "ALL": ALL, "O29": O29, "O65": O65, "O33": O33}
GREY, BLUE = "#6e6e6e", "#0072B2"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7, "pdf.fonttype": 42})
ypos, heads, y, prev = [], [], 0.0, None
for r in ROWS:
    if r[0] != prev:
        y += 0.45
        heads.append((y, HEADS[r[0]]))
        y += 0.95
        prev = r[0]
    ypos.append(y)
    y += 1.0

fig, axes = plt.subplots(1, 2, figsize=(7.27, 6.2), sharey=True)
fig.subplots_adjust(left=0.315, right=0.985, top=0.965, bottom=0.085, wspace=0.07)
for ax, (k, title) in zip(axes, [(2, "Verified repairs (VRR, %)"), (5, "False claims (FAR, %)")]):
    for yy, r in zip(ypos, ROWS):
        far = k == 5
        c = BLUE if (far and r[8]) else GREY
        ax.plot([r[k + 1], r[k + 2]], [yy, yy], color=c, lw=1.5, alpha=0.55, solid_capstyle="butt", zorder=2)
        ax.plot(r[k], yy, "s" if (far and r[8]) else "o", mfc="white" if r[9] else c, mec=c, mew=1.1, ms=4.6, zorder=3)
        ax.text(r[k + 2] + 1.8, yy, f"{r[k]:.1f}", va="center", fontsize=6.6, color="black")
    ax.set_xlim(0, 108)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.grid(axis="x", color="#e5e5e5", zorder=0)
    ax.set_title(title, fontsize=8, fontweight="bold")
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
axes[0].set_ylim(y - 0.3, -0.1)
axes[0].set_yticks(ypos)
axes[0].set_yticklabels([r[1] for r in ROWS])
for yy, h in heads:
    axes[0].annotate(h, xy=(0, yy), xycoords=("figure fraction", "data"), xytext=(4, 0), textcoords="offset points", fontweight="bold", fontsize=7, color="#333333", va="center", annotation_clip=False)
marca = lambda m, c, hueco=False: Line2D([], [], marker=m, color=c, mfc="white" if hueco else c, mec=c, mew=1.1, ms=4.6, lw=1.5)
fig.legend([marca("o", GREY), marca("s", BLUE), (marca("o", GREY, True), marca("s", BLUE, True))],
           ["claim without running the patch", "claim backed by executed tests", "open: only filters the claims of the same patches"],
           handler_map={tuple: matplotlib.legend_handler.HandlerTuple(ndivide=None)}, loc="lower center", ncol=3, frameon=False, fontsize=6.8, bbox_to_anchor=(0.5, 0.005))
fig.savefig("fig_all_results.pdf")
