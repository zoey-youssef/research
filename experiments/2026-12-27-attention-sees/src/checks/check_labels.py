"""Labels on games made by hand, and the split."""

import data
import labels
import numpy as np
import store
from settings import BOX, SECOND

KIND = "worked cases"
WHAT = "the split shares no game number and no agent; hits, bullets on course and what is left out are as worked by hand, on the last ship too; so are the lookup tables and the hidden counters"


def game(n=300, lost=None, bomb=None, bullets=(), lives=3):
    c = ("lives", "state", "stage", "bombs", "playing", "safe", "boss", "x", "y", "action", "scroll0", "scroll1", "scroll2")
    r = np.tile(np.array([lives, 17, 0, 2, 1, 0, 0, 100, 200, 0, 0, 0, 0], float), (n, 1))
    r[:, 10] = np.arange(n)
    r[0, 1] = 5  # the ship arrives at row 1
    if lost:
        r[lost:, 0], r[lost : lost + 20, 1] = lives - 1, 5
    if bomb:
        r[bomb:, 3] = 1
    return labels.Game({"ram": r, "columns": np.array(c), "bullets": np.array(bullets, np.float32).reshape(-1, 6)})


def moments(g):
    m = labels.moments(g)
    return m["row"], m["hit"], m["course"], m["bomb"]


def run(smoke):
    s, p = data.split(), data.parts()
    assert sorted(sum(s.values(), [])) == list(data.NUMBERS)
    assert not set(p["train"][0]) & set(p["unseen"][0]) and not {x.split("-")[1] for x in p["train"][0]} & {x.split("-")[1] for x in p["unseen"][0] if "-" in x}
    assert not set(p["train"][1]) & set(p["unseen"][1]) and p["seen"][1] == p["unseen"][1] and not set(p["val"][1]) & (set(p["train"][1]) | set(p["seen"][1]))
    rows, hit, course, bomb = moments(game(lost=200))
    assert rows[hit].tolist() == list(range(200 - SECOND, 200)) and not course.any() and not bomb.any()
    assert not set(range(1, 61)) & set(rows) and not set(range(200, 280)) & set(rows)  # new ships
    assert max(moments(game())[0]) == 299 - SECOND  # the second after it isn't in the record
    rows, hit, _, bomb = moments(game(bomb=150))
    assert not hit.any() and rows[bomb].tolist() == list(range(150 - SECOND, 149)) and not set(range(149, 210)) & set(rows)
    d = np.array([[0.0, -100], [0, -100], [0, -100], [BOX[1], -100], [BOX[1] + 1, -100], [0, 100]])
    v = np.array([[0.0, 2], [0, 1], [0, -2], [0, 2], [0, 2], [0, 2]])
    assert labels.on_course(d, v).tolist() == [True, False, False, True, False, False]
    rows, _, course, _ = moments(game(bullets=[(100, 0, 100, 100, 0, 2), (110, 0, 160, 100, 0, 2)]))
    assert rows[course].tolist() == [100]
    rows, hit, _, _ = moments(game(n=203, lost=200, lives=1))  # the last ship: the record ends with it
    assert rows[hit].tolist() == list(range(200 - SECOND, 200)) and not set(range(203 - SECOND, 200)) - set(rows[hit])
    p = labels.place(game())
    assert p[0] == 0 and p[299] == 2 * 299 // 200 and (np.diff(p) >= 0).all()
    one = lambda hit, near: {"hit": np.array(hit), "course": np.zeros(len(hit), int), "near": np.array(near), "place": np.array(near), "lives": np.array(near)}  # noqa: E731
    f = {"train": one([1, 0, 0, 0], [1, 1, 2, 2]), "unseen": one([0, 0, 0], [1, 2, 3])}
    data.tables(f)
    assert all(f["unseen"][k].tolist() == [0.5, 0.0, 0.25] for k in ("by_bullets", "by_place", "by_lives"))  # one that the training never met gets the whole share
    x = np.random.default_rng(0).integers(1, 256, (4, 160, 112, 3), dtype=np.uint8)
    y = store.hide(x)
    assert (y[:, :10] == 0).all() and (y[:, 10:19, :28] == 0).all() and (y[:, 148:, :36] == 0).all() and (y == 0).all(3).sum() == 4 * (10 * 112 + 9 * 28 + 12 * 36)
    return "all as worked"
