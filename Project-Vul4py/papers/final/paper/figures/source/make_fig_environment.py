"""Figure 2: cases with a valid oracle, from the public release to the oracle control.

Data: experiments/v1_environment/scan_report_round{0..5}.tsv (status per case and scan round) and
oracle_report.tsv; the public-release count (18) is from the first scan in a sandbox the size of the instance.
Each round is a scan of the environments, not a run of the experiment: R0 installs every case with its
repairs; R1-R5 deselect the tests that fail even with the official fix (auto_skip) or rebuild a broken
install, and rescan only the cases that were not yet OK.
usage: python3 make_fig_environment.py out.pdf
"""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

matplotlib.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "pdf.fonttype": 42,
                            "axes.spines.top": False, "axes.spines.right": False})
labels = ["Public\nrelease", "R0", "R1", "R2", "R3", "R4", "R5", "Oracle\ncontrol"]
what = ["first scan,\nno repairs", "install with\nthe repairs", "auto-skip\n+ rescan", "rescan", "rescan",
        "rebuild the\nlast install", "auto-skip\n+ rescan", "fix passes,\nvuln. fails"]
ok = [18, 86, 98, 99, 99, 99, 100, 100]
unexpected = [0, 13, 0, 0, 0, 1, 0, 0]
non_oracle = [0, 0, 1, 0, 0, 0, 0, 0]
infra = [0, 1, 1, 1, 1, 0, 0, 0]
failed_public = [82, 0, 0, 0, 0, 0, 0, 0]
C = {"ok": "#0072B2", "unexp": "#E69F00", "nonor": "#CC79A7", "infra": "#7F7F7F", "fail": "#D9D9D9"}

fig, ax = plt.subplots(figsize=(7.2, 3.4), layout="constrained")
x = range(len(labels))
b = [0] * len(labels)
for vals, col, name in [(ok, C["ok"], "valid (OK)"), (unexpected, C["unexp"], "unexpected test results"),
                        (non_oracle, C["nonor"], "no oracle signal"), (infra, C["infra"], "install broken"),
                        (failed_public, C["fail"], "failed the first scan")]:
    ax.bar(x, vals, bottom=b, color=col, width=0.62, label=name, edgecolor="white", linewidth=0.6)
    b = [p + v for p, v in zip(b, vals)]
for i, v in enumerate(ok):
    ax.text(i, v / 2 if v < 40 else v - 8, str(v), ha="center", va="center", color="white", fontweight="bold")
for i in range(1, len(ok)):
    d = ok[i] - ok[i - 1]
    if d > 0 and i < len(ok) - 1:
        ax.annotate(f"+{d}", (i, 103), ha="center", fontsize=8, color="#333333")
ax.set_xticks(list(x))
ax.set_xticklabels([f"{l}\n{w}" for l, w in zip(labels, what)], fontsize=7.5)
ax.axvline(0.5, color="#999999", lw=0.8, ls="--")
ax.axvline(6.5, color="#999999", lw=0.8, ls="--")
ax.set_ylim(0, 110)
ax.set_ylabel("Cases (of 100)")
ax.set_xlabel("Scan rounds of the environments on the instance (not repeated runs of the experiment)")
ax.legend(ncol=5, fontsize=7, frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0))
fig.savefig(sys.argv[1] if len(sys.argv) > 1 else "fig_environment.pdf")
