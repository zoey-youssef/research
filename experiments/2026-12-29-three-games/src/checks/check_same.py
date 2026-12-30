"""Nothing that shapes the training differs from the agents that this run is measured against, but the number of games; and the pause for the PC's use when a game fills the card first."""

import dataclasses
import os
import tempfile
import time
import types

KIND = "reference, planted fault"
WHAT = "every setting equals 2026-12-26-gunhed-color's but the games, the saves, the end and the test games' marks, for each game the two-game run's, and a changed one is noticed; a card that Zoey's game fills before the watcher sees it, on both sides of the time limit"

M = 1_000_000
MAY = {
    "early": tuple(int(k * 3 * M) for k in (5, 10, 15, 19, 19.5, 20)), "ends_at": 60 * M, "tests": (30 * M, 57 * M, 58_500_000, 60 * M), "keep": (15 * M, 30 * M, 60 * M), "stops": (30 * M,),
    "num_envs": 24, "env_groups": 3, "check": 120 * M, "fade": 24 * M, "judged": 6 * M,
}
"""{a field of `Scale`: this experiment's}, in frames of all three games: the only ones that differ from the two-game run's (`TWO`)."""
TWO = {"num_envs": 16, "env_groups": 2, "check": 80 * M, "fade": 16 * M, "judged": 4 * M}
"""2026-12-28-two-games-pull-stays', in frames of both games: for each game these and `MAY`'s are the same."""
WAS = {
    "scale": dict(runs=(("four", 1), ("four", 2)), at_once=2, steps_over=1, minibatches_over=1, probe_n=32, checkpoint_every=100, feed_every=50, norms_every=16, part=512, trainer_threads=0, status_every_s=60.0, start=0, ends=None),
    "arm": dict(name="four", every=4, gamma=0.999, lam=0.95, steps=128, minibatches=4, began=None, lets_go=False, like=None),
    "protocol": dict(frameskip=2, maxpool=False, sticky_prob=0.25, noop_max=30, obs_size=(160, 112), grayscale=False, interpolation="area", max_episode_frames=288_000, later_episodes="reload", credits=1),
    "rest": dict(PIECE=2, PICTURES=4, UNIT=4, REWARD="out+scored", RULES="BEFORE", REWARD_SCALE=10.0, RATE=2.5e-4, RATE_THEN=1e-4, ENTROPY=0.01),
}
"""Written off that experiment's settings.py at research a70fc787, which trained the agents."""




def changed(now):
    return sorted("%s.%s" % (g, k) for g in WAS for k in {*WAS[g], *now[g]} if WAS[g].get(k) != now[g].get(k))


def settings_now():
    from boss import settings

    scale = dataclasses.asdict(settings.FULL)
    moved = {k: scale.pop(k) for k in MAY}
    assert moved == MAY and settings.GAMES == ("gunbird", "gunhed", "batsugunsp"), moved
    assert all(MAY[k] / 3 == v / 2 for k, v in TWO.items()), "a game has other terms than with two"
    # What the training makes of them: a game's decisions in a step, its environments, and the learning rate and the pull by its own frames.
    cfg = settings.ppo_config(settings.FULL, settings.FOUR)
    assert settings.FULL.batch(settings.FOUR) // cfg.num_minibatches == 3 * 256 and settings.PER == settings.FULL.frames(settings.FOUR) == 3 * settings.GAME == 12_288
    assert settings.MEASURE.ends_at == 30 * settings.PER
    return {"scale": scale, "arm": dataclasses.asdict(settings.FOUR), "protocol": dict(settings.PROTOCOL), "rest": {k: getattr(settings, k) for k in WAS["rest"]}}


def full_card():
    """A game fills the card before the watcher has seen it: the fault's pause becomes one for the PC's use and ends as that. Without the watcher's word, or after too long, or beside a pause that is on, it
    stays what it was. Also the button pressed at that moment, and a run that is killed as it leaves."""
    from boss import control, progress, scheduler, settings, unheard
    from gthrun import pcuse

    def made(folder, says):
        s = scheduler.Scheduler.__new__(scheduler.Scheduler)
        path = os.path.join(folder, "watcher.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write("state=%s\nreason=made up\nepoch=%d\ninterval=15\n" % (says, time.time()))
        s.ctx = types.SimpleNamespace(state=folder, d={"deadline": None, "device": "cuda"}, path=lambda *p: os.path.join(folder, *p), scale=types.SimpleNamespace(status_every_s=1e9))
        s.said, s.leaving = [], set()
        s.log, s.alarm = s.said.append, lambda kind, text, run=None: s.said.append(text)
        s.pc = pcuse.Watch(path, log=s.said.append, alarm=s.said.append, idle_s=0, every_s=0)
        s.unheard = unheard.Unheard(s.pc)
        s.clock, s.guard = types.SimpleNamespace(tick=lambda _: None), types.SimpleNamespace(tripped=None)
        s.trainers, s.used_fn = types.SimpleNamespace(running={"a": 1}), lambda: 9.5
        s.last_status, s.last_gpu, s.gpu_peak, s.gpu_over = time.time(), 0.0, None, settings.GPU_LOOKS - 1
        return s

    why = lambda s: (control.paused(s.ctx.state) or {}).get("why")  # noqa: E731
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b, tempfile.TemporaryDirectory() as c:
        s = made(a, "busy")  # the watcher first: the fault of the same beat doesn't take over
        s.tick()
        assert why(s) == pcuse.REASON and s.gpu_over == 0, why(s)
        s = made(b, "idle")  # the card first
        s.tick()
        assert why(s) == settings.CARD, why(s)
        s.tick()
        assert why(s) == settings.CARD, "a fault ended by itself"
        began, busy = control.paused(b)["t"], made(b, "busy")
        busy.tick()
        assert why(busy) == pcuse.REASON and control.paused(b)["t"] == began, control.paused(b)
        idle = made(b, "idle")
        idle.used_fn = lambda: 1.0  # the game has gone
        idle.tick()
        assert why(s) is None and [r["what"] for r in progress.read_jsonl(os.path.join(b, control.LOG))] == ["pause", "becomes", "go on"], "it didn't end by itself"
        progress.write_json(os.path.join(c, control.PAUSE), {"why": settings.CARD, "text": "", "t": time.time() - settings.CARD_WAIT_S - 1})
        s = made(c, "busy")
        s.tick()
        assert why(s) == settings.CARD, "a fault from long before became one for the PC's use"
        control.pause(c)  # keeps the fault's reason
        assert not control.becomes(c, control.USER, pcuse.REASON, "") and not control.go_on(c, only=pcuse.REASON) and why(s) == settings.CARD
        s.trainers = types.SimpleNamespace(stop=lambda _: [("a", None)])
        s.leave_card()
        assert "goes on from its last checkpoint" in s.said[-1] and not os.path.exists(os.path.join(c, "runs")), s.said


def speed():
    """The plan's limit: 80% of the speed it expects, an iteration in 5.0 s, on both sides."""
    from boss import stage

    slow = lambda now: stage.too_slow({"arms": {"four": {"decisions_per_s": now}}})  # noqa: E731
    assert slow(983.0) and not slow(983.1), "the speed limit isn't the plan's"


def run(smoke):
    now = settings_now()
    assert changed(now) == [], "these settings aren't 2026-12-26-gunhed-color's: %s" % changed(now)
    for group, key in (("rest", "RATE"), ("scale", "part"), ("protocol", "sticky_prob"), ("arm", "gamma")):
        assert changed({**now, group: {**now[group], key: 0.5}}) == ["%s.%s" % (group, key)], "a changed %s isn't noticed" % key
    full_card()
    speed()
    return "0 changed settings, 3 full cards"
