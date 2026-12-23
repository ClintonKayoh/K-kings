# kkings — kings in functional digraphs

Code, tests and benchmarks for the paper
**_Detecting Kings in Functional Digraphs in Linear Time_** by **Clinton Oluranran Kayoh and Ifeanyi Jeff Ugbene**.

Every table and figure in the paper can be regenerated from this repository.

---

## What the code does

A map `t` on `{1, ..., n}` defines a *functional digraph* with one arrow `i → t(i)`
out of every vertex. A vertex is a **king** if every vertex can be reached from it by
following the arrows.

The paper shows that a king exists exactly when either

- `t` is a single `n`-cycle (then **every** vertex is a king), or
- exactly one point lies outside the image of `t` and its trajectory covers all
  `n` points (then that point is the **unique** king).

From this it follows that exactly `(n-1)! + (n-1)·n!` maps of `{1..n}` have a king,
and that `n·n!` pairs `(t, v)` have `v` a king of `t`.

## The implementations

`kkings.py` contains four implementations and has **no dependencies** beyond the
Python standard library.

| function | time | extra space | notes |
|---|---|---|---|
| `brute_force_king` | Θ(n²) | Θ(n) | direct translation of the definition; used as the test oracle |
| `scc_king` | Θ(n) | Θ(n) | general-purpose baseline (iterative Tarjan strongly connected components) |
| `linear_king` | Θ(n) | Θ(n) | the algorithm of the paper: one marking pass over the image, then at most one trajectory |
| `constant_space_king` | Θ(n) | O(1) words | recovers the only possible king from two power sums, then confirms it with Brent's cycle-finding algorithm |

All four return the same answer: a tuple of the kings, in increasing order
(empty if there is none).

## Quick start

Maps are tuples or lists of length `n` with values in `1..n`. They are **1-indexed**:
the first entry is `t(1)`, the second is `t(2)`, and so on.

```python
from kkings import linear_king

linear_king((3, 1, 2, 3, 4, 5))   # -> (6,)       6 → 5 → 4 → 3 → 2 → 1 → 3: one king
linear_king((2, 3, 1))            # -> (1, 2, 3)  a 3-cycle: every vertex is a king
linear_king((1, 1, 1))            # -> ()         two points outside the image: no king
```

## Requirements

- Python 3.10 or later (the paper's timings used Python 3.13)
- For the tests and figures only: `pytest` and `matplotlib`

```bash
pip install pytest matplotlib
```

## Repository layout

| file or folder | purpose |
|---|---|
| `kkings.py` | the four implementations |
| `tests/` | unit tests (`pytest`) |
| `verify.py` | exhaustive and structured correctness checks (Section 5 of the paper) |
| `bench.py` | timing experiments (Section 6) |
| `report.py` | turns the results into the figure and the LaTeX tables |
| `paper/` | LaTeX source of the paper (`main.tex`) |

## Reproducing the paper

Run these commands from the top folder of the repository, in this order:

```bash
pytest tests/                # unit tests
python verify.py             # exhaustive n <= 8 + structured tests (a few minutes, uses 2 processes)
python bench.py              # timings (several minutes; do not run anything else meanwhile)
python report.py             # writes the figure and LaTeX tables into paper/
cd paper && latexmk -pdf main.tex
```

What each step checks:

- **`verify.py`** gives all 17,650,828 maps with `n ≤ 8` to every implementation and
  compares them with `brute_force_king` (`scc_king` is compared for `n ≤ 7`). It then
  tests 77,000 structured maps with `9 ≤ n ≤ 1000`, built so that every branch of
  `linear_king` is exercised. All comparisons agree.
- **`bench.py`** times the methods on the worst case (a single `n`-cycle) and on
  uniformly random maps, up to `n = 10^6`.
- **`report.py`** regenerates every number, table and figure used in the paper.

Timings in the paper were measured on one cloud virtual machine; yours will differ.
The shape of the curves, not the absolute times, is the finding.

## Expected results

Exhaustive enumeration (`verify.py`) should reproduce these counts:

| n | maps in T_n | maps with a king | pairs (t, v) |
|---|---|---|---|
| 1 | 1 | 1 | 1 |
| 2 | 4 | 3 | 4 |
| 3 | 27 | 14 | 18 |
| 4 | 256 | 78 | 96 |
| 5 | 3,125 | 504 | 600 |
| 6 | 46,656 | 3,720 | 4,320 |
| 7 | 823,543 | 30,960 | 35,280 |
| 8 | 16,777,216 | 287,280 | 322,560 |

## How to cite

If you use this code, please cite the paper:

```bibtex
@misc{kayoh2026kings,
  author = {Clinton O. Kayoh and Ifeanyi J. Ugbene},
  title  = {Detecting Kings in Functional Digraphs in Linear Time},
  year   = {2026}
}
```

## Licence

Released under the MIT Licence (see `LICENSE`).
Copyright (c) 2026 Clinton Kayoh.

## Contact

Questions and bug reports are welcome through the GitHub *Issues* tab of this repository.
