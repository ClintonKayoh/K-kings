"""Turn bench_results.json into paper/scaling.pdf and the LaTeX tables.

Run:  python report.py        (after python bench.py)
"""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = json.load(open("bench_results.json"))
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
STYLE = {  # validated categorical slots 1-3; markers + dashes give a second encoding
    "brute": dict(color="#257de0", marker="o", ls="-", label="Brute-Force-King"),
    "scc": dict(color="#f47230", marker="s", ls="--", label="SCC-King"),
    "linear": dict(color="#00b894", marker="^", ls="-.", label="Linear-King"),
}


def fmt(x, nd=None):
    if nd is None:
        nd = 4 if x < 1 else (3 if x < 10 else (2 if x < 100 else 1))
    return f"{x:,.{nd}f}".replace(",", "{,}")


def series(block, alg):
    pts = [(int(n), v[alg]) for n, v in block.items() if alg in v]
    pts.sort()
    return [p[0] for p in pts], [p[1] for p in pts]


def panel(ax, block, title, ref_alg_quadratic=True):
    for alg, st in STYLE.items():
        ns, vs = series(block, alg)
        if not ns:
            continue
        med = [v["median_ms"] for v in vs]
        lo = [v["median_ms"] - v["q1_ms"] for v in vs]
        hi = [v["q3_ms"] - v["median_ms"] for v in vs]
        ax.errorbar(ns, med, yerr=[lo, hi], color=st["color"], marker=st["marker"], ls=st["ls"],
                    lw=1.6, ms=5, capsize=0, elinewidth=0.8, label=st["label"],
                    markeredgecolor="white", markeredgewidth=0.6)
        ax.annotate(st["label"], (ns[-1], med[-1]), xytext={"brute": (-8, -4), "scc": (-4, -9), "linear": (-4, -13)}[alg],
                    textcoords="offset points", ha={"brute": "right", "scc": "right", "linear": "right"}[alg], va="top" if alg in ("linear", "scc") else "bottom", fontsize=7.5, color=INK)
    # reference slopes anchored on the brute-force / linear data
    ns, vs = series(block, "brute")
    if ns:
        n0, v0 = ns[len(ns) // 2], vs[len(ns) // 2]["median_ms"]
        ax.plot(ns, [v0 * (n / n0) ** 2 for n in ns], color=MUTED, lw=0.8, ls=":", zorder=0)
        ax.text(ns[len(ns) // 2 + 1], v0 * (ns[len(ns) // 2 + 1] / n0) ** 2 * 0.25, r"$\propto n^2$", fontsize=7.5, color=MUTED, ha="left")
    ns, vs = series(block, "linear")
    n0, v0 = ns[len(ns) // 2], vs[len(ns) // 2]["median_ms"]
    ax.plot(ns, [v0 * (n / n0) for n in ns], color=MUTED, lw=0.8, ls=":", zorder=0)
    ax.text(ns[1], v0 * (ns[1] / n0) * 0.45, r"$\propto n$", fontsize=7.5, color=MUTED, ha="left")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("$n$", color=INK); ax.set_ylabel("time per call (ms), median", color=INK)
    ax.set_title(title, fontsize=9, color=INK, loc="left")
    ax.grid(True, which="major", color=GRID, lw=0.6)
    ax.tick_params(colors=MUTED, labelsize=8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bbbbbb")


fig, (a, b) = plt.subplots(1, 2, figsize=(7.4, 3.1))
panel(a, R["worst"], "(a) worst case for Linear-King: single $n$-cycle")
panel(b, R["random"], "(b) uniformly random $t \\in T_n$")
a.legend(loc="lower right", fontsize=7.5, frameon=False)
fig.tight_layout()
fig.savefig("paper/scaling.pdf")
fig.savefig("paper/scaling.png", dpi=200)

# ---------------- tables -----------------
W = R["worst"]
rows = [10, 100, 500, 1000, 4000, 10000, 100000, 1000000]
t = [r"\begin{tabular}{@{}rrrrr@{}}", r"\toprule",
     r"$n$ & Brute-Force (ms) & SCC-King (ms) & Linear-King (ms) & Brute/Linear \\", r"\midrule"]
for n in rows:
    v = W[str(n)]
    br = fmt(v["brute"]["median_ms"]) if "brute" in v else "--"
    sp = f"{v['brute']['median_ms'] / v['linear']['median_ms']:,.0f}$\\times$".replace(",", "{,}") if "brute" in v else "--"
    t.append(f"{fmt(n, 0)} & {br} & {fmt(v['scc']['median_ms'])} & {fmt(v['linear']['median_ms'])} & {sp} \\\\")
t += [r"\bottomrule", r"\end{tabular}"]
open("paper/table_worst.tex", "w").write("\n".join(t) + "\n")

Rn = R["random"]
t = [r"\begin{tabular}{@{}rrrrr@{}}", r"\toprule",
     r"$n$ & Brute-Force (ms) & SCC-King (ms) & Linear-King (ms) & mean $|Z|/n$ \\", r"\midrule"]
for n in [10, 100, 1000, 3000, 10000, 100000, 1000000]:
    v = Rn[str(n)]
    br = fmt(v["brute"]["median_ms"]) if "brute" in v else "--"
    t.append(f"{fmt(n, 0)} & {br} & {fmt(v['scc']['median_ms'])} & {fmt(v['linear']['median_ms'])} & {v['mean_Z_over_n']:.3f} \\\\")
t += [r"\bottomrule", r"\end{tabular}"]
open("paper/table_random.tex", "w").write("\n".join(t) + "\n")

t = [r"\begin{tabular}{@{}rrrrrr@{}}", r"\toprule",
     r"$n$ & $n^n$ & enumeration only (s) & Brute-Force (s) & SCC-King (s) & Linear-King (s) \\", r"\midrule"]
for c in R["classify"]:
    sc = fmt(c["scc_s"], 2) if "scc_s" in c else "--"
    t.append(f"{c['n']} & {fmt(c['maps'], 0)} & {fmt(c['enum_s'], 2)} & {fmt(c['brute_s'], 2)} & {sc} & {fmt(c['linear_s'], 2)} \\\\")
t += [r"\bottomrule", r"\end{tabular}"]
open("paper/table_classify.tex", "w").write("\n".join(t) + "\n")

# macros used in the text
c8 = [c for c in R["classify"] if c["n"] == 8][0]
net = lambda c, k: c[k] - c["enum_s"]
W6, W1 = W["4000"], W["4000"]
m = [
    (r"\BenchCPU", R["cpu"].replace("(R)", "").replace("(TM)", "")),
    (r"\BenchPython", R["python"]),
    (r"\BenchRepeats", str(R["repeats"])),
    (r"\SpeedupWorstFour", f"{W['4000']['brute']['median_ms'] / W['4000']['linear']['median_ms']:,.0f}".replace(",", "{,}")),
    (r"\ClassifyEightBrute", f"{c8['brute_s']:.1f}"),
    (r"\ClassifyEightLinear", f"{c8['linear_s']:.1f}"),
    (r"\ClassifyEightEnum", f"{c8['enum_s']:.1f}"),
    (r"\ClassifyEightNet", f"{net(c8, 'brute_s') / net(c8, 'linear_s'):.1f}"),
    (r"\ClassifyEightTotal", f"{c8['brute_s'] / c8['linear_s']:.1f}"),
    (r"\LinearRandomMillion", f"{Rn['1000000']['linear']['median_ms']:.0f}"),
    (r"\LinearWorstMillion", f"{W['1000000']['linear']['median_ms']:.0f}"),
    (r"\SccWorstMillion", f"{W['1000000']['scc']['median_ms']:.0f}"),
    (r"\SccOverLinearWorst", f"{W['1000000']['scc']['median_ms'] / W['1000000']['linear']['median_ms']:.1f}"),
]
open("paper/bench_generated.tex", "w").write("".join(f"\\newcommand{{{k}}}{{{v}}}\n" for k, v in m))
print("wrote paper/scaling.pdf and tables")
