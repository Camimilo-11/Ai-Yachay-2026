"""All results: VRR and FAR (95% Wilson intervals) of every configuration. Run: python make_fig_all_results.py"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# group, label, VRR, lo, hi, FAR, lo, hi, backed by executed tests
ROWS = [
 ("Main sample, 29 cases (GPT-6.2 Sol)", "C0: repairer alone", 55.2, 37.5, 71.6, 42.9, 26.5, 60.9, False),
 ("Main sample, 29 cases (GPT-6.2 Sol)", "C0g: + mechanical gate", 48.3, 31.4, 65.6, 50.0, 32.6, 67.4, False),
 ("Main sample, 29 cases (GPT-6.2 Sol)", "C1: + analyst and jury", 48.3, 31.4, 65.6, 46.2, 28.8, 64.5, False),
 ("Unused cases, 63 (GPT-6.2 Sol)", "C0: repairer alone", 34.9, 24.3, 47.2, 65.6, 53.0, 76.3, False),
 ("All 95 cases", "GPT-6.2 Sol alone", 40.4, 31.1, 50.5, 59.3, 49.1, 68.9, False),
 ("All 95 cases", "Claude Haiku 5.5 alone", 14.7, 9.0, 23.2, 77.4, 65.6, 86.0, False),
 ("All 95 cases", "Claude Haiku 5.5 + retrieval", 13.8, 8.3, 22.2, 77.6, 65.3, 86.4, False),
 ("All 92-94 cases (Opus 5.5)", "Opus alone (C0)", 42.4, 32.8, 52.6, 57.6, 47.4, 67.2, False),
 ("All 92-94 cases (Opus 5.5)", "Mode A: with the brief", 45.7, 36.0, 55.8, 54.3, 44.2, 64.0, False),
 ("Main sample, 29 cases (Opus 5.5)", "Mode A: the model's claim", 37.9, 22.7, 56.0, 62.1, 44.0, 77.3, False),
 ("Main sample, 29 cases (Opus 5.5)", "Mode C: tests from the advisory", 65.5, 47.3, 80.1, 26.9, 13.7, 46.1, True),
 ("Main sample, 29 cases (Opus 5.5)", "Mode B: official tests (ceiling)", 93.1, 78.0, 98.1, 6.9, 1.9, 22.0, True),
 ("Unused cases, 65 (Opus 5.5)", "Mode A: the model's claim", 49.2, 37.5, 61.1, 50.8, 38.9, 62.5, False),
 ("Unused cases, 65 (Opus 5.5)", "Mode C: tests from the advisory", 56.9, 44.8, 68.2, 36.4, 24.9, 49.6, True),
]
GREY, BLUE = "#8c8c8c", "#0072B2"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.5})
ypos, labels, heads, y = [], [], [], 0.0
prev = None
for r in ROWS:
    if r[0] != prev:
        y += 0.6; heads.append((y, r[0])); y += 0.75; prev = r[0]
    ypos.append(y); labels.append(r[1]); y += 1.0
fig, axes = plt.subplots(1, 2, figsize=(6.6, 5.2), sharey=True, layout="constrained")
for ax, (k, title) in zip(axes, [(2, "Verified repairs (VRR, %)"), (5, "False claims (FAR, %)")]):
    for yy, r in zip(ypos, ROWS):
        c = BLUE if (k == 5 and r[8]) else GREY
        ax.plot([r[k + 1], r[k + 2]], [yy, yy], color=c, lw=1.6, alpha=0.55)
        ax.plot(r[k], yy, "o", color=c, ms=4.5)
        ax.text(r[k + 2] + 2, yy, f"{r[k]:.1f}", va="center", fontsize=6.8, color="black")
    ax.set_xlim(0, 112); ax.set_xticks([0, 50, 100]); ax.grid(axis="x", color="#e5e5e5")
    ax.set_title(title, fontsize=8, fontweight="bold"); ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
axes[0].set_yticks(ypos); axes[0].set_yticklabels(labels); axes[0].invert_yaxis()
for yy, h in heads:
    axes[0].annotate(h, xy=(0, yy), xycoords=("axes fraction", "data"), xytext=(-150, 0), textcoords="offset points",
                     fontweight="bold", fontsize=7, color="#444444", va="center", annotation_clip=False)
fig.savefig("fig_all_results.pdf"); fig.savefig("fig_all_results_check.png", dpi=110)
