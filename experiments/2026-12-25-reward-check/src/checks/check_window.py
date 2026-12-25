"""The 2-frame rule on made-up games."""

import numpy as np

import pays
import rate
from boss import reward
from checks import made_up
from scoring import game as G
from scoring import steps

KIND = "identity"
WHAT = "on random made-up games read every 2 frames, `rate.Windows` counts what the 4-frame reward counts, one that ends in the middle of a window included, while counting plainly every 2 frames doesn't; the training counter equals the table's counts"


def random_game(rng, middle):
    """(rows every 2 frames, words): a stage that scrolls every 4th frame, a boss with a long stop, a clear, lost ships."""
    now, rows, words, word = {**dict.fromkeys(made_up.COLUMNS, 0), "lives": 3, "playing": 1, "state": 17, "bombs": 2}, [], [], 0
    n = 2 * int(rng.integers(300, 500))
    boss, clear = n // 4, n // 4 * 3
    lost = set(rng.choice(np.arange(5, n - 5), 2, replace=False).tolist())
    for t in range(n + 1):
        if t:
            now["scroll0"] += int(now["boss"] == 0 and t % 2 == 0)
            now["score"] += 100 * int(rng.random() < 0.5)
            now["boss"] = int(boss <= t < clear)
            now["stage"] = int(t >= clear)
            word += int(t == clear - 3)
            now["lives"] -= int(t in lost)
        rows.append([now[c] for c in made_up.COLUMNS])
        words.append(word)
    last = n - 1 if middle else n
    for t in range(last, n + 1):
        rows[t][made_up.COLUMNS.index("lives")] = 0
    return rows, words, last


def run(smoke):
    rng, plain_differs, games = np.random.default_rng(0), 0, 20 if smoke else 60
    for g in range(games):
        rows, words, last = random_game(rng, middle=g % 2 == 0)
        for rule in pays.RULES.values():
            whole = reward.Counter(G.GUNBIRD, rule)
            whole.begin(rows[0], words[0])
            four = [whole.step(rows[t], words[t], 4) for t in range(2, len(rows), 2)]
            ours, plain = rate.Windows(G.GUNBIRD, rule), reward.Counter(G.GUNBIRD, rule)
            ours.begin(rows[0], words[0])
            plain.begin(rows[0], words[0])
            two = [ours.step(rows[t], words[t], 2, t == last) for t in range(1, last + 1)]
            bare = [plain.step(rows[t], words[t], 2) for t in range(1, last + 1)]
            count = lambda out: {k: sum(x[k] for x in out if x) for k in pays.WEIGHT}  # noqa: B023, E731
            if last % 2 == 0:
                assert count(four) == count(two), (g, count(four), count(two))
                assert [x for x in two if x] == four
            else:  # the rows of the last half decision don't exist for the agent; all else is equal
                a, b = count(four), count(two)
                assert all(a[k] == b[k] for k in a if k != "scroll") and 0 <= a["scroll"] - b["scroll"] <= 4, (a, b)
            plain_differs += count(four) != count(bare)
        table = steps.Table(made_up.COLUMNS, rows[::2], [0] + [4] * (len(rows) // 2), [0] * (len(rows) // 2 + 1), rows[0])
        want = pays.counts(table, np.array(words[::2]), steps.Credit(0, len(table) - 1, True, True), "now")
        assert all(np.isclose(sum(x[k] for x in four) * pays.WEIGHT[k], want[k].sum()) for k in pays.WEIGHT)
    assert plain_differs == 2 * games
    return "%d games under both rewards" % games
