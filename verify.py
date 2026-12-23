"""Full verification run.  Writes verify_results.json and paper/verify_generated.tex.

1. Exhaustive: every t in T_n, n = 1..8.  Linear-King vs Brute-Force-King (all n);
   SCC-King vs Brute-Force-King (n <= 7).  Also checks the counting formulas.
2. Structured differential testing for n >= 9, with per-branch coverage.
3. How often uniform random maps have a king (why uniform sampling is not enough).
"""
import itertools, json, random, sys, time
from math import factorial
from multiprocessing import Pool
import kkings as K

N_EXH = 8
SCC_EXH_MAX = 7


def _chunk(args):
    n, first, do_scc = args
    tested = mism = with_king = pairs = 0
    for rest in itertools.product(range(1, n + 1), repeat=n - 1):
        t = (first,) + rest
        a = K.brute_force_king(t)
        if a != K.linear_king(t) or a != K.constant_space_king(t) or (do_scc and a != K.scc_king(t)):
            mism += 1
        tested += 1
        if a:
            with_king += 1
            pairs += len(a)
    return tested, mism, with_king, pairs


def exhaustive():
    rows = []
    with Pool(2) as pool:
        for n in range(1, N_EXH + 1):
            t0 = time.time()
            parts = pool.map(_chunk, [(n, f, n <= SCC_EXH_MAX) for f in range(1, n + 1)])
            tested = sum(p[0] for p in parts); mism = sum(p[1] for p in parts)
            wk = sum(p[2] for p in parts); pairs = sum(p[3] for p in parts)
            assert tested == n ** n
            rows.append(dict(n=n, maps=tested, mismatches=mism, with_king=wk, pairs=pairs,
                             formula_maps=K.king_map_count(n), formula_pairs=K.king_pair_count(n),
                             scc_checked=n <= SCC_EXH_MAX, secs=round(time.time() - t0, 1)))
            print(rows[-1], flush=True)
    return rows


NS_STRUCT = [9, 10, 12, 15, 20, 25, 50, 100, 200, 500, 1000]
PER_FAMILY = 1000  # maps per (n, family)


def structured():
    rng = random.Random(20261222)
    cover = [[0] * 5 for _ in NS_STRUCT]
    total = mism = 0
    for ni, n in enumerate(NS_STRUCT):
        for name, gen in K.FAMILIES.items():
            for _ in range(PER_FAMILY):
                t = gen(n, rng)
                assert K.is_valid_map(t)
                k, b = K.linear_king_branch(t)
                cover[ni][b] += 1
                total += 1
                if n <= 200:   # brute force oracle only where affordable
                    if k != K.brute_force_king(t) or k != K.scc_king(t) or k != K.constant_space_king(t):
                        mism += 1
                else:          # at large n compare the two linear-time methods
                    if k != K.scc_king(t) or k != K.constant_space_king(t):
                        mism += 1
    return dict(ns=NS_STRUCT, per_family=PER_FAMILY, families=list(K.FAMILIES), cover=cover,
                total=total, mismatches=mism)


def uniform_stats():
    rng = random.Random(7)
    out = []
    for n in (9, 15, 25, 50):
        trials = 100000
        hits = sum(1 for _ in range(trials) if K.linear_king(K.random_map(n, rng)))
        out.append(dict(n=n, trials=trials, with_king=hits))
        print(out[-1], flush=True)
    return out


def write_tex(res):
    L = []
    L.append(r"\newcommand{\ExhTotal}{%s}" % f"{sum(r['maps'] for r in res['exhaustive']):,}".replace(",", "{,}"))
    L.append(r"\newcommand{\ExhKingTotal}{%s}" % f"{sum(r['with_king'] for r in res['exhaustive']):,}".replace(",", "{,}"))
    L.append(r"\newcommand{\StructTotal}{%s}" % f"{res['structured']['total']:,}".replace(",", "{,}"))
    L.append(r"\newcommand{\StructPer}{%d}" % res['structured']['per_family'])
    L.append(r"\newcommand{\StructFamilies}{%d}" % len(res['structured']['families']))
    L.append(r"\newcommand{\StructMismatch}{%d}" % res['structured']['mismatches'])
    L.append(r"\newcommand{\ExhMismatch}{%d}" % sum(r['mismatches'] for r in res['exhaustive']))
    # exhaustive table
    t = [r"\begin{tabular}{@{}rrrrrr@{}}", r"\toprule",
         r" & & \multicolumn{2}{c}{maps with a king} & \multicolumn{2}{c}{pairs $(t,v)$} \\", r"\cmidrule(lr){3-4}\cmidrule(lr){5-6}",
         r"$n$ & $n^n$ & observed & $(n{-}1)!+(n{-}1)\,n!$ & observed & $n\cdot n!$ \\", r"\midrule"]
    for r in res['exhaustive']:
        f = lambda x: f"{x:,}".replace(",", "{,}")
        t.append(f"{r['n']} & {f(r['maps'])} & {f(r['with_king'])} & {f(r['formula_maps'])} & {f(r['pairs'])} & {f(r['formula_pairs'])} \\\\")
    t += [r"\bottomrule", r"\end{tabular}"]
    open("paper/table_exhaustive.tex", "w").write("\n".join(t) + "\n")
    # branch coverage table
    s = res['structured']
    t = [r"\begin{tabular}{@{}rrrrrr@{}}", r"\toprule",
         r"$n$ & A & B & C & D & E \\", r"\midrule"]
    for n, row in zip(s['ns'], s['cover']):
        t.append(f"{n} & " + " & ".join(str(x) for x in row) + r" \\")
    t += [r"\bottomrule", r"\end{tabular}"]
    open("paper/table_branches.tex", "w").write("\n".join(t) + "\n")
    # uniform stats table
    t = [r"\begin{tabular}{@{}rrr@{}}", r"\toprule", r"$n$ & uniform maps & with a king \\", r"\midrule"]
    for r in res['uniform']:
        t.append(f"{r['n']} & {r['trials']:,} & {r['with_king']} \\\\".replace(",", "{,}", 1))
    t += [r"\bottomrule", r"\end{tabular}"]
    open("paper/table_uniform.tex", "w").write("\n".join(t) + "\n")
    open("paper/verify_generated.tex", "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    res = {"exhaustive": exhaustive(), "structured": structured(), "uniform": uniform_stats()}
    json.dump(res, open("verify_results.json", "w"), indent=1)
    write_tex(res)
    bad = sum(r["mismatches"] for r in res["exhaustive"]) + res["structured"]["mismatches"]
    ok_formula = all(r["with_king"] == r["formula_maps"] and r["pairs"] == r["formula_pairs"] for r in res["exhaustive"])
    print("TOTAL MISMATCHES:", bad, "| formulas match exhaustive counts:", ok_formula)
    sys.exit(0 if bad == 0 and ok_formula else 1)
