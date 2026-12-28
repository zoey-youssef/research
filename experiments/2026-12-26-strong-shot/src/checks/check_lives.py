"""The analysis finds a planted cause in made-up lives, and none where none was planted (plan.md, "Checks that can fail")."""

import numpy as np

import lives as L

KIND = "planted effect"
WHAT = "the analysis finds a planted cause in made-up lives and none where none was planted"


def made_up(cause, games=40, draws=3, seed=0, halve=0.4):
    """Lives with a spread of about a factor 2: a strong ship lasts ``halve`` times as long, for one ``cause``: "bullets", "damage", "look", "sudden", or None for no drop at all."""
    rng = np.random.default_rng(seed)
    base = 25 * np.exp(0.4 * rng.normal(size=(games, 1)))
    hurt = {  # which causes are at work in an arm
        "weak": (), "strong": ("bullets", "damage", "look", "sudden"), "strong, slow bullets": ("damage", "look", "sudden"), "weak, fast bullets": ("bullets",), "strong, weak's damage": ("bullets", "look", "sudden"),
        "weak, strong's damage": ("damage",), "strong, slow bullets, weak's damage": ("look",) if cause != "sudden" else ("sudden",), "strong early": ("bullets", "damage", "look"),
    }
    return {a: np.minimum(60, base * np.exp(0.5 * rng.normal(size=(games, draws))) * (halve if cause in h else 1)) for a, h in hurt.items()}


def run(smoke=False):
    names = dict(zip(("damage", "look", "sudden", "bullets"), L.CAUSES))
    right = wrong = 0
    for seed in range(10):
        for cause, name in names.items():
            got = {k: v["verdict"] for k, v in L.judge(made_up(cause, seed=seed))["causes"].items()}
            right += got[name] == L.YES
            others = [v for k, v in got.items() if k != name and not (cause == "sudden" and k == names["look"])]
            wrong += L.YES in others
        none = L.judge(made_up(None, seed=100 + seed))
        wrong += any(v["verdict"] == L.YES for v in none["causes"].values())
    if right < 38 or wrong > 2:
        raise AssertionError("planted causes found: %d of 40; wrong ones: %d of 50" % (right, wrong))
    return "of 40 made-up experiments with one planted cause %d name it, and %d of 50 name a wrong one (10 have none planted)" % (right, wrong)


if __name__ == "__main__":
    print(run())
