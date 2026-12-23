"""kkings: detecting kings in functional digraphs.

A transformation t of X_n = {1, ..., n} is a sequence t = (t[0], ..., t[n-1])
of values in 1..n; t[i-1] is the image of i.  The functional digraph has one arc
i -> t(i) from every vertex.  A *king* is a vertex v whose trajectory
v, t(v), t(t(v)), ... visits every vertex within n-1 steps.

Three algorithms are provided, all returning the sorted tuple of kings:

* brute_force_king  - simulate a trajectory from every vertex, Theta(n^2)
* scc_king          - general-purpose method (strongly connected components,
                      unique source component), Theta(n)
* linear_king       - the in-degree-0 characterisation, Theta(n)
* constant_space_king - Theta(n) time, O(1) extra words (power sums + Brent)

Inputs are assumed to be valid (see is_valid_map).  No external dependencies.
"""
from math import factorial
import random

BRANCHES = (
    "A: two or more sources",
    "B: one source, spanning trajectory",
    "C: one source, trajectory misses a vertex",
    "D: permutation, single n-cycle",
    "E: permutation, several cycles",
)


def is_valid_map(t):
    """True iff t is a tuple/list of length n with every value in 1..n."""
    n = len(t)
    return n >= 1 and all(isinstance(v, int) and 1 <= v <= n for v in t)


# --------------------------------------------------------------------------
# Algorithm 1: brute force, a direct translation of the definition
# --------------------------------------------------------------------------
def brute_force_king(t):
    """Return the kings of t by simulating n-1 steps from every vertex."""
    n = len(t)
    kings = []
    for start in range(1, n + 1):
        visited = {start}
        cur = start
        for _ in range(n - 1):
            cur = t[cur - 1]
            visited.add(cur)
        if len(visited) == n:
            kings.append(start)
    return tuple(kings)


# --------------------------------------------------------------------------
# Algorithm 2: general-purpose baseline (iterative Tarjan SCC)
# --------------------------------------------------------------------------
def scc_king(t):
    """Kings via strongly connected components.

    Some vertex reaches every vertex iff the condensation has exactly one
    source component; the kings are then precisely the vertices of that
    component.  Runs in Theta(n) time (iterative, so no recursion limit).
    """
    n = len(t)
    index = [-1] * n
    low = [0] * n
    on_stack = [False] * n
    expanded = [False] * n
    comp = [-1] * n
    stack = []
    counter = 0
    ncomp = 0
    for root in range(n):
        if index[root] != -1:
            continue
        index[root] = low[root] = counter
        counter += 1
        stack.append(root)
        on_stack[root] = True
        call = [root]
        while call:
            v = call[-1]
            if not expanded[v]:
                expanded[v] = True
                w = t[v] - 1
                if index[w] == -1:
                    index[w] = low[w] = counter
                    counter += 1
                    stack.append(w)
                    on_stack[w] = True
                    call.append(w)
                    continue
                if on_stack[w] and index[w] < low[v]:
                    low[v] = index[w]
            if low[v] == index[v]:
                while True:
                    x = stack.pop()
                    on_stack[x] = False
                    comp[x] = ncomp
                    if x == v:
                        break
                ncomp += 1
            call.pop()
            if call:
                p = call[-1]
                if low[v] < low[p]:
                    low[p] = low[v]
    has_in = [False] * ncomp
    for v in range(n):
        w = t[v] - 1
        if comp[v] != comp[w]:
            has_in[comp[w]] = True
    sources = [c for c in range(ncomp) if not has_in[c]]
    if len(sources) != 1:
        return ()
    c = sources[0]
    return tuple(v + 1 for v in range(n) if comp[v] == c)


# --------------------------------------------------------------------------
# Algorithm 3: Linear-King
# --------------------------------------------------------------------------
def linear_king_branch(t):
    """Return (kings, branch) where branch is the index into BRANCHES of the
    case taken.  linear_king is exactly the first component."""
    n = len(t)
    seen = [False] * (n + 1)
    for i in range(n):
        seen[t[i]] = True
    sources = [v for v in range(1, n + 1) if not seen[v]]
    if len(sources) >= 2:
        return (), 0
    v0 = sources[0] if sources else 1
    visited = {v0}
    cur = v0
    for _ in range(n - 1):
        cur = t[cur - 1]
        visited.add(cur)
    covers = len(visited) == n
    if sources:
        return ((v0,), 1) if covers else ((), 2)
    return (tuple(range(1, n + 1)), 3) if covers else ((), 4)


def linear_king(t):
    """Return the kings of t in Theta(n) time (Algorithm Linear-King)."""
    return linear_king_branch(t)[0]


# --------------------------------------------------------------------------
# Counting (consequences of the characterisation)
# --------------------------------------------------------------------------
def _brent(t, x0):
    """Brent's cycle detection from x0 on the read-only map t (O(1) extra words).

    Returns (mu, lam): tail length and cycle length of the trajectory of x0, so the
    trajectory visits exactly mu + lam distinct vertices.  Takes O(mu + lam) steps.
    """
    power = lam = 1
    tortoise, hare = x0, t[x0 - 1]
    while tortoise != hare:
        if power == lam:
            tortoise, power, lam = hare, power * 2, 0
        hare = t[hare - 1]
        lam += 1
    tortoise = hare = x0
    for _ in range(lam):
        hare = t[hare - 1]
    mu = 0
    while tortoise != hare:
        tortoise, hare = t[tortoise - 1], t[hare - 1]
        mu += 1
    return mu, lam


def constant_space_king(t):
    """Kings of t in Theta(n) time with O(1) extra words; t is only read, never copied.

    If t has a king w_1 and t(w_n) = w_j with j >= 2, then the multiset {t(i)} is X_n
    with w_1 removed and w_j doubled, so
        s1 = sum t(i) - sum i     = w_j - w_1       (nonzero),
        s2 = sum t(i)^2 - sum i^2 = w_j^2 - w_1^2,
    hence s2 / s1 = w_j + w_1 and w_1 = (s2 / s1 - s1) / 2.  The candidate is then
    confirmed with Brent's algorithm: a vertex is a king iff its trajectory has
    mu + lam = n distinct vertices.  s1 == 0 rules out j >= 2, leaving the n-cycle.
    """
    n = len(t)
    s1 = s2 = 0
    for i, ti in enumerate(t, 1):
        s1 += ti - i
        s2 += ti * ti - i * i
    if s1 == 0:
        mu, lam = _brent(t, 1)
        return tuple(range(1, n + 1)) if mu + lam == n else ()
    q, r = divmod(s2, s1)
    if r:
        return ()
    twice_z = q - s1
    if twice_z % 2:
        return ()
    z = twice_z // 2
    if not 1 <= z <= n:
        return ()
    mu, lam = _brent(t, z)
    return (z,) if mu + lam == n else ()


def king_map_count(n):
    """Number of maps in T_n that have a king: (n-1)! + (n-1) * n!."""
    return factorial(n - 1) + (n - 1) * factorial(n)


def king_pair_count(n):
    """Number of pairs (t, v) with v a king of t: n * n!."""
    return n * factorial(n)


# --------------------------------------------------------------------------
# Structured generators (each takes a random.Random instance)
# --------------------------------------------------------------------------
def random_map(n, rng):
    """Uniform random element of T_n."""
    return tuple(rng.randint(1, n) for _ in range(n))


def _spanning_path(n, rng):
    w = list(range(1, n + 1))
    rng.shuffle(w)
    return w


def random_cycle(n, rng):
    """Uniform random single n-cycle (every vertex is a king)."""
    w = _spanning_path(n, rng)
    t = [0] * n
    for i in range(n):
        t[w[i] - 1] = w[(i + 1) % n]
    return tuple(t)


def random_permutation(n, rng):
    """Uniform random permutation (usually several cycles, so no king)."""
    w = list(range(1, n + 1))
    rng.shuffle(w)
    return tuple(w)


def random_lollipop(n, rng):
    """Random map with a spanning path w1 -> ... -> wn and t(wn) = wj, j >= 2.
    It has exactly one king, w1 (needs n >= 2)."""
    w = _spanning_path(n, rng)
    t = [0] * n
    for i in range(n - 1):
        t[w[i] - 1] = w[i + 1]
    t[w[n - 1] - 1] = w[rng.randint(1, n - 1)]
    return tuple(t)


def random_split(n, rng):
    """A lollipop on m vertices disjoint from a random permutation of the other
    n-m vertices (2 <= m <= n-1): exactly one source, but no king (needs n>=3)."""
    m = rng.randint(2, n - 1)
    verts = list(range(1, n + 1))
    rng.shuffle(verts)
    a, b = verts[:m], verts[m:]
    t = [0] * n
    for i in range(m - 1):
        t[a[i] - 1] = a[i + 1]
    t[a[m - 1] - 1] = a[rng.randint(1, m - 1)]
    perm = b[:]
    rng.shuffle(perm)
    for x, y in zip(b, perm):
        t[x - 1] = y
    return tuple(t)


def perturb(t, rng):
    """Change a single entry of t to a different value (a 'near miss')."""
    n = len(t)
    i = rng.randrange(n)
    new = rng.randint(1, n - 1)
    if new >= t[i]:
        new += 1
    u = list(t)
    u[i] = new
    return tuple(u)


FAMILIES = {
    "uniform": random_map,
    "cycle": random_cycle,
    "permutation": random_permutation,
    "lollipop": random_lollipop,
    "split": random_split,
    "perturbed cycle": lambda n, rng: perturb(random_cycle(n, rng), rng),
    "perturbed lollipop": lambda n, rng: perturb(random_lollipop(n, rng), rng),
}
