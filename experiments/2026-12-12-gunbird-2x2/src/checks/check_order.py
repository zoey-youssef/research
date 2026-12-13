"""The queue: seed by seed through the four cells, whatever finishes or is interrupted when."""

import random

KIND = "assertion"
WHAT = "simulated runs of random lengths, one or two at once, with interruptions: no cell starts a seed before all four have started the one before, an interrupted run goes first, every run ends once; a queue ordered by cell fails"


def simulate(settings, runs, parallel, rng):
    """The order the runs first start in, with random ends and interruptions."""
    finished, running, started = [], [], []
    while len(finished) < len(runs):
        while len(running) < parallel:
            r = settings.next_run(runs, finished, running)
            if r is None:
                break
            waiting = [x for x in started if x not in finished and x not in running]
            assert not waiting or r == waiting[0], "%s started while %s was interrupted" % (r, waiting)
            running.append(r)
            if r not in started:
                started.append(r)
        if rng.random() < 0.2:
            running.clear()  # everything stopped, as for a resume
            parallel = rng.choice((1, parallel))
        else:
            finished.append(running.pop(rng.randrange(len(running))))
    return started


def staggered(started, cells):
    """Whether each seed is started by all the cells before any starts the next."""
    seeds = [s for _, s in started]
    return all(len({c for c, _ in started[i : i + cells]}) == cells and len(set(seeds[i : i + cells])) == 1 for i in range(0, len(started), cells)) and seeds == sorted(seeds)


def run(smoke):
    import settings

    runs = settings.order(settings.FULL.seeds)
    assert runs[:5] == [("stack", 1), ("lstm", 1), ("stack-kick", 1), ("lstm-kick", 1), ("stack", 2)] and len(set(runs)) == 12
    rng = random.Random(0)
    n = 200
    for i in range(n):
        started = simulate(settings, runs, 1 + i % 2, rng)
        assert sorted(started) == sorted(runs) and staggered(started, 4), started
    by_cell = sorted(runs)
    assert not staggered(simulate(settings, by_cell, 2, rng), 4), "a queue ordered by cell passed"
    return "%d simulated runs; a queue by cell is refused" % n
