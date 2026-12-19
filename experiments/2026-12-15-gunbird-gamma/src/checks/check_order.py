"""The queue: seed by seed through the six arms in their pairs, whatever finishes or is interrupted when."""

import random

KIND = "assertion"
WHAT = "simulated runs of random lengths, one or two at once, with interruptions: no arm starts a seed before all six have started the one before, the planned pairs go together while nothing is interrupted, an interrupted run goes first, every run ends once; a queue ordered by arm fails"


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


def staggered(started, arms):
    """Whether each seed is started by all the arms before any starts the next."""
    seeds = [s for _, s in started]
    return all(len({a for a, _ in started[i : i + arms]}) == arms and len(set(seeds[i : i + arms])) == 1 for i in range(0, len(started), arms)) and seeds == sorted(seeds)


def run(smoke):
    import settings

    runs = settings.order(settings.FULL.seeds)
    assert runs[:5] == [("C", 1), ("V", 1), ("L", 1), ("R", 1), ("LR", 1)] and runs[5:7] == [("GLR", 1), ("C", 2)] and len(set(runs)) == 18
    rng = random.Random(0)
    n = 200
    for i in range(n):
        started = simulate(settings, runs, 1 + i % 2, rng)
        assert sorted(started) == sorted(runs) and staggered(started, 6), started
    by_arm = sorted(runs)
    assert not staggered(simulate(settings, by_arm, 2, rng), 6), "a queue ordered by arm passed"
    return "%d simulated runs; a queue by arm is refused" % n
