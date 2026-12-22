"""plan.md, "Is sooner better?": the formula, and the code against it."""

import sympy as sp

from hold import reward

KIND = "SymPy"
WHAT = "clearing a step later changes the return by -(1 - g)(R + S - r) g^n with the rest and by (r - (1 - g) S) g^n without it, and `Hold` gives those numbers"


def symbolic():
    g, r, s, c = sp.symbols("gamma r S C", positive=True)
    n = sp.symbols("n", integer=True, nonnegative=True)
    held = r * (1 - g**n) / (1 - g)
    full, bare = held + g**n * (c - n * r + s), held + g**n * s
    later = lambda v: v.subs(n, n + 1) - v  # noqa: E731
    left = c - n * r
    assert sp.simplify(later(full) + (1 - g) * (left + s - r) * g**n) == 0
    assert sp.simplify(later(bare) - (r - (1 - g) * s) * g**n) == 0
    # The bars the plan quotes for S without the rest.
    bar = sp.solve(later(bare), s)[0]
    assert [sp.nsimplify(bar.subs({r: sp.Rational(4, 1000), g: x})) for x in (sp.Rational(995, 1000), sp.Rational(999, 1000))] == [sp.Rational(4, 5), 4]


def scoring():
    """An extra step that scores p: the change is p - (1 - g)(R + S - r), and the plan's numbers from it."""
    g, r, s, c, p = sp.symbols("gamma r S C p", positive=True)
    n = sp.symbols("n", integer=True, nonnegative=True)
    full = r * (1 - g**n) / (1 - g) + g**n * (c - n * r + s)
    later = full.subs(n, n + 1) - full + p * g**n
    left = sp.symbols("left", positive=True)  # R + S
    assert sp.simplify(later - (p - (1 - g) * (c - n * r + s - r)) * g**n) == 0
    turn = lambda x: sp.solve(p - (1 - g) * (left - r), left)[0].subs({p: sp.Rational(1, 100), r: sp.Rational(4, 1000), g: x})  # noqa: E731
    assert turn(sp.Rational(995, 1000)) == sp.Rational(2004, 1000) and turn(sp.Rational(999, 1000)) == sp.Rational(10004, 1000)
    # With S = 1 waiting is better once R is under 1.004: after (7.115 - 1.004) * 1000 frames.
    assert round((7.115 - 1.004) * 1000 / 59.29) == 103


def value(n, gamma, clear, rest):
    """The discounted return of a stop of n steps that ends in a clear worth ``clear``."""
    h, total = reward.Hold.of(59.29, rest=rest), 0.0
    for k in range(n + 1):
        paid, left = h.step(4, moved=False, playing=True, lives=1, cleared=k == n)
        total += gamma**k * ((paid + left) / reward.UNIT + (clear if k == n else 0.0))
    return total


def numeric():
    count = 0
    for gamma in (0.995, 0.999, 1.0):
        for n in (149, 400, 1000, 1700):
            for clear in (0.0, 1.0, 5.0):
                for rest in (True, False):
                    left = (7115 - 4 * n) / 1000
                    want = (-(1 - gamma) * (left + clear - 0.004) if rest else 0.004 - (1 - gamma) * clear) * gamma**n
                    got = value(n + 1, gamma, clear, rest) - value(n, gamma, clear, rest)
                    assert abs(got - want) < 1e-9, (gamma, n, clear, rest, got, want)
                    count += 1
    return count


def run(smoke):
    symbolic()
    scoring()
    return "three formulas and both bars; %d differences by the code" % numeric()
