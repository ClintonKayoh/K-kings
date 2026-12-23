"""Benchmark Brute-Force-King, SCC-King and Linear-King.  Writes bench_results.json.

Method: each data point is the median of REPEATS timed calls after one untimed
warm-up call (inter-quartile range is stored too).  Inputs are generated outside
the timed region.  Garbage collection is disabled during timing.
Run:  python bench.py        then:  python report.py
"""
import gc, json, platform, random, statistics, subprocess, sys, time
import kkings as K

REPEATS = 9
WORST_NS = [10, 20, 50, 100, 200, 500, 1000, 2000, 3000, 4000, 6000]       # brute force included
WORST_LINEAR_NS = WORST_NS + [10000, 100000, 1000000]
RANDOM_NS_BRUTE = [10, 100, 1000, 3000]
RANDOM_NS = [10, 100, 1000, 3000, 10000, 50000, 100000, 1000000]
CLASSIFY_NS = [5, 6, 7, 8]


def timeit(f, t, repeats=REPEATS):
    f(t)                                   # warm-up
    gc.disable()
    xs = []
    for _ in range(repeats):
        t0 = time.perf_counter(); f(t); xs.append(time.perf_counter() - t0)
    gc.enable()
    xs.sort()
    q = statistics.quantiles(xs, n=4)
    return dict(median_ms=1e3 * statistics.median(xs), q1_ms=1e3 * q[0], q3_ms=1e3 * q[2])


def cpu_name():
    try:
        for line in open("/proc/cpuinfo"):
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or "unknown"


def main():
    rng = random.Random(12345)
    out = dict(cpu=cpu_name(), python=platform.python_version(), repeats=REPEATS,
               worst={}, random={}, classify=[])
    algs = {"brute": K.brute_force_king, "scc": K.scc_king, "linear": K.linear_king}
    for n in WORST_LINEAR_NS:
        t = K.random_cycle(n, rng)
        out["worst"][n] = {}
        for name, f in algs.items():
            if name == "brute" and n not in WORST_NS:
                continue
            out["worst"][n][name] = timeit(f, t)
        print("worst", n, {k: round(v["median_ms"], 4) for k, v in out["worst"][n].items()}, flush=True)
    for n in RANDOM_NS:
        reps_t = [K.random_map(n, rng) for _ in range(REPEATS + 1)]
        out["random"][n] = {}
        zs = []
        for name, f in algs.items():
            if name == "brute" and n not in RANDOM_NS_BRUTE:
                continue
            xs = []
            f(reps_t[0])
            gc.disable()
            for t in reps_t[1:]:
                t0 = time.perf_counter(); f(t); xs.append(time.perf_counter() - t0)
            gc.enable()
            xs.sort(); q = statistics.quantiles(xs, n=4)
            out["random"][n][name] = dict(median_ms=1e3 * statistics.median(xs), q1_ms=1e3 * q[0], q3_ms=1e3 * q[2])
        zs = [(n - len(set(t))) / n for t in reps_t[1:]]   # |Z| = n - |im(t)|
        out["random"][n]["mean_Z_over_n"] = sum(zs) / len(zs)
        print("random", n, {k: (round(v["median_ms"], 4) if isinstance(v, dict) else round(v, 3)) for k, v in out["random"][n].items()}, flush=True)
    import itertools
    for n in CLASSIFY_NS:
        row = dict(n=n, maps=n ** n)
        gc.disable()
        t0 = time.perf_counter()
        for t in itertools.product(range(1, n + 1), repeat=n):
            pass
        row["enum_s"] = time.perf_counter() - t0   # cost of enumerating T_n alone
        gc.enable()
        for name, f in (("brute", K.brute_force_king), ("scc", K.scc_king), ("linear", K.linear_king)):
            if name == "scc" and n > 7:
                continue
            gc.disable()
            t0 = time.perf_counter()
            for t in itertools.product(range(1, n + 1), repeat=n):
                f(t)
            row[name + "_s"] = time.perf_counter() - t0
            gc.enable()
        out["classify"].append(row)
        print("classify", row, flush=True)
    json.dump(out, open("bench_results.json", "w"), indent=1)


if __name__ == "__main__":
    main()
