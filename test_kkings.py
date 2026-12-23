import itertools, random, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pytest
import kkings as K


def all_maps(n):
    return itertools.product(range(1, n + 1), repeat=n)


@pytest.mark.parametrize("n", range(1, 7))
def test_exhaustive_agreement_and_counts(n):
    with_king = pairs = 0
    for t in all_maps(n):
        a = K.brute_force_king(t)
        assert a == K.linear_king(t) == K.scc_king(t), t
        with_king += bool(a)
        pairs += len(a)
    assert with_king == K.king_map_count(n)
    assert pairs == K.king_pair_count(n)


@pytest.mark.parametrize("n", [2, 3, 5, 9, 20, 64])
@pytest.mark.parametrize("family", sorted(K.FAMILIES))
def test_structured_families_agree(n, family):
    if family == "split" and n < 3:
        return
    rng = random.Random(n * 7919)
    for _ in range(200):
        t = K.FAMILIES[family](n, rng)
        assert K.is_valid_map(t)
        assert K.brute_force_king(t) == K.linear_king(t) == K.scc_king(t)


def test_generators_hit_their_intended_branch():
    rng = random.Random(1)
    want = {"cycle": 3, "permutation": None, "lollipop": 1, "split": 2}
    for fam, b in want.items():
        for n in (4, 11, 40):
            for _ in range(100):
                k, branch = K.linear_king_branch(K.FAMILIES[fam](n, rng))
                if b is not None:
                    assert branch == b


def test_known_examples():
    assert K.linear_king((3, 1, 2, 3, 4, 5)) == (6,)       # paper Figure 1
    assert K.linear_king((1, 1, 3, 3, 5)) == ()            # two sources
    assert K.linear_king((2, 3, 1)) == (1, 2, 3)           # 3-cycle
    assert K.linear_king((1,)) == (1,)                     # n = 1


def test_large_inputs_no_recursion_error():
    n = 200_000
    cyc = tuple(list(range(2, n + 1)) + [1])
    assert K.scc_king(cyc) == K.linear_king(cyc) == tuple(range(1, n + 1))


@pytest.mark.parametrize("n", range(1, 8))
def test_constant_space_exhaustive(n):
    for t in all_maps(n):
        assert K.constant_space_king(t) == K.brute_force_king(t), t


@pytest.mark.parametrize("n", [2, 3, 9, 20, 64, 300])
@pytest.mark.parametrize("family", sorted(K.FAMILIES))
def test_constant_space_structured(n, family):
    if family == "split" and n < 3:
        return
    rng = random.Random(n * 104729)
    for _ in range(200):
        t = K.FAMILIES[family](n, rng)
        assert K.constant_space_king(t) == K.linear_king(t), t


def test_constant_space_large_cycle_and_lollipop():
    n = 200_000
    rng = random.Random(1)
    assert K.constant_space_king(K.random_cycle(n, rng)) == tuple(range(1, n + 1))
    t = K.random_lollipop(n, rng)
    assert K.constant_space_king(t) == K.linear_king(t) != ()
