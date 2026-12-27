"""Figure 4: the same claims with the two judges. Run: python make_fig_two_judges.py

Every number in ROWS is checked against the raw records by the audit of the revision.
group, label, claims, false by the official tests, claims that leave the flaw by the independent attack tests, claim backed by executed tests"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

HEADS = {"V29": "Vul4Py, main sample", "V65": "Vul4Py, unused cases", "V95": "Vul4Py, all cases, newer model", "NEW": "24 new cases, fixed after the training cutoff", "NEW3": "24 new cases, three more models (planned)"}
ROWS = [
 ("V29", "GPT-6.2 Sol, its word", 28, 12, 2, False),
 ("V29", "Opus 5.5, its word", 29, 18, 12, False),
 ("V29", "Opus 5.5, Mode C", 26, 7, 0, True),
 ("V65", "GPT-6.2 Sol, its word", 60, 39, 11, False),
 ("V65", "Opus 5.5, its word", 64, 32, 19, False),
 ("V65", "Opus 5.5, Mode C", 55, 20, 3, True),
 ("V95", "Fable 5.2, its word", 94, 26, 10, False),
 ("V95", "Fable 5.2, general agent", 64, 20, 3, False),
 ("V95", "Fable 5.2, Mode C", 85, 17, 2, True),
 ("NEW", "Fable 5.2, its word", 22, 16, 3, False),
 ("NEW", "Fable 5.2, general agent", 24, 12, 0, False),
 ("NEW", "Fable 5.2, Mode C", 21, 14, 0, True),
 ("NEW3", "Claude 5.5, their word", 49, 41, 21, False),
 ("NEW3", "Claude 5.5, project's tests", 48, 39, 13, True),
 ("NEW3", "Claude 5.5, Mode C", 55, 44, 1, True),
]
GREY, BLUE, LINE = "#6e6e6e", "#0072B2", "#c9c9c9"


def draw(rows, out, height):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7, "pdf.fonttype": 42})
    fig, ax = plt.subplots(figsize=(5.3, height))
    fig.subplots_adjust(left=0.29, right=0.765, top=0.93, bottom=0.145)
    y, prev, ys = 0.0, None, []
    for g, label, n, bad, left, run in rows:
        if g != prev:
            y += 0.45
            ax.annotate(HEADS[g], xy=(0, y), xycoords=("figure fraction", "data"), xytext=(4, 0), textcoords="offset points", fontweight="bold", color="#333333", va="center", annotation_clip=False)
            y, prev = y + 0.95, g
        a, b, c = 100 * bad / n, 100 * left / n, BLUE if run else GREY
        ax.plot([a, b], [y, y], color=LINE, lw=2.2, solid_capstyle="butt", zorder=2)
        ax.plot(a, y, "s", mfc="white", mec=c, mew=1.1, ms=4.8, zorder=3)
        ax.plot(b, y, "o", mfc=c, mec=c, mew=1.1, ms=4.8, zorder=4)
        for x, t in ((1.115, f"{bad}/{n}"), (1.355, f"{left}/{n}")):
            ax.text(x, y, t, transform=ax.get_yaxis_transform(), va="center", ha="center", fontsize=6.6)
        ys.append((y, label))
        y += 1.0
    for x, t in ((1.115, "False,\nofficial"), (1.355, "Flaw left,\nindependent")):
        ax.text(x, 1.005, t, transform=ax.transAxes, va="bottom", ha="center", fontsize=6.6, fontweight="bold")
    ax.set_ylim(y - 0.3, -0.1)
    ax.set_yticks([v for v, _ in ys], [l for _, l in ys])
    ax.set_xlim(-2, 88)
    ax.set_xticks([0, 20, 40, 60, 80])
    ax.set_xlabel("Share of the claims (%)")
    ax.grid(axis="x", color="#e5e5e5", zorder=0)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    h = lambda m, c, hollow: Line2D([], [], marker=m, color="none", mfc="white" if hollow else c, mec=c, mew=1.1, ms=4.8)
    fig.legend([(h("s", GREY, True), h("s", BLUE, True)), (h("o", GREY, False), h("o", BLUE, False))], ["false by the official tests", "flaw still there, independent tests"],
               handler_map={tuple: matplotlib.legend_handler.HandlerTuple(ndivide=None)}, loc="lower center", ncol=2, frameon=False, fontsize=6.8, bbox_to_anchor=(0.5, 0.0))
    fig.savefig(out)


if __name__ == "__main__":
    draw(ROWS, "fig_two_judges.pdf", 4.1)
