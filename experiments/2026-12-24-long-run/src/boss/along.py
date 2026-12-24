"""What the Mac measures beside the training (plan.md, "What is measured"): the starting agents once (`first`), then every stage as its snapshots arrive (`catch_up`): games, probes and
one video. It may be started at any time and any number of times: one at a time works, what is there isn't done again, and what failed is tried again by the next.

Under ``state``: `boss.games`' files, ``probe-frames.npz``, ``probes/``, ``videos/``, and ``stages/<agent or run>-<stage>.json``: all that the page and the report need of a stage."""

from __future__ import annotations

import glob
import os
import time

from . import games as G
from . import measures, progress, settings
from .alone import Alone

LOCK = "working.json"


def counts(kind, games, fps):
    """The sums of a kind's games: all that is drawn of them."""
    gs = list(games.values())
    out = {"games": len(gs), "seconds": round(sum(g["seconds"] for g in gs), 1), **{how: sum(g["how"] == how for g in gs) for how in (measures.KILLED, measures.LEFT, measures.LOST, measures.NO_BOSS)}, "bombs": sum(g["boss_presses"] for g in gs)}
    if kind in G.FORM:
        out["last_form"] = G.reached(games)[0]
    if kind == G.FULL:
        out["length_s"] = round(sum(g["frames"] for g in gs) / len(gs) / fps, 1) if gs else None
        out["scores"] = sorted(g["score"] for g in gs)
        out["stage_reached"] = [g["stage"] for g in gs]
    return out


def summary(found, fps):
    """{kind: {"all": `counts` over every player, player: its own}}, of `boss.games.play`'s."""
    out = {}
    for kind, by in found.items():
        if by:
            out[kind] = {"all": counts(kind, {(p, *k): g for p, games in by.items() for k, g in games.items()}, fps), **{p: counts(kind, games, fps) for p, games in by.items()}}
    return out


def video(ctx, player, log):
    """The filmed full game as ``videos/<player>.mp4``: its path, or None where nothing was recorded (the made-up game)."""
    path = ctx.path("videos", player.name + ".mp4")
    if ctx.spec.game == "toy" or os.path.exists(path):
        return path if os.path.exists(path) else None
    recorded = sorted(glob.glob(os.path.join(ctx.run_dir(player.name), "recordings", "*.gthrec")), key=os.path.getmtime)
    if not recorded:
        raise G.Stop(settings.EVAL_EXIT, "%s's full game of seed %d has no recording" % (player.name, G.FILMED))
    from gthrl import clips

    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = ctx.path("videos", player.name + ".part.mp4")
    clips.write_game_clip(recorded[-1], tmp, data_dir=ctx.spec.data_dir, rom_dir=ctx.spec.rom_dir, fps=settings.VIDEO_FPS, last_seconds=3600, crf=settings.VIDEO_CRF)
    os.replace(tmp, path)
    log("video: %s, %.1f MB" % (os.path.basename(path), os.path.getsize(path) / 1e6))
    return path


def note(ctx, name, found, probe, filmed, t0, **more):
    progress.write_json(ctx.path("stages", name + ".json"), {"t": time.time(), "wall_min": round((time.time() - t0) / 60, 1), "games": summary(found, ctx.spec.about.fps), "probe": probe and probe["layers"], "video": filmed and os.path.basename(filmed), **more})


def first(ctx, *, watchdog, beat, log, **how):
    """The starting agents, and an untrained network: every game, the probes, and the probes with shuffled truths, which must find nothing."""
    from . import probes

    with Alone(ctx.path(LOCK)):
        t0 = time.time()
        found = G.before(ctx, tuple(G.KINDS), watchdog=watchdog, beat=beat, log=log, **how)
        players = [G.starting(ctx, a) for a in settings.AGENTS]
        frames = probes.keep_frames(ctx, players, watchdog=watchdog, beat=beat, log=log, **how)
        probes.of_player(ctx, None, frames)
        probes.of_player(ctx, players[0], frames, shuffled=True)
        for p in players:
            note(ctx, p.name, {k: {p.name: v[p.name]} for k, v in found.items()}, probes.of_player(ctx, p, frames), video(ctx, p, log), t0, step=0, run=None, stage="start")
    return found


def catch_up(ctx, of, *, watchdog, beat, log, **how):
    """Every stage that is whole in ``of`` and not yet noted, the earliest first: the names of those done now."""
    from . import probes

    done = []
    with Alone(ctx.path(LOCK)):
        players = [G.starting(ctx, a) for a in settings.AGENTS]
        for stage, step in of.scale.stages:
            for run in of.runs:
                name, there = "%s-%s" % (run, stage), G.stage_players(of, run, stage)
                if there is None:
                    continue
                path = ctx.path("stages", name + ".json")
                if os.path.exists(path) and progress.read_json(path)["snapshot_ids"] == [p.snapshot_id for p in there]:
                    continue
                t0 = time.time()
                log("stage %s" % name)
                found = G.stage(ctx, of, run, stage, watchdog=watchdog, beat=beat, log=log, **how)
                frames = probes.keep_frames(ctx, players, watchdog=watchdog, beat=beat, log=log, **how)
                note(ctx, name, found, probes.of_player(ctx, there[-1], frames), video(ctx, there[-1], log), t0, step=step, run=run, stage=stage, snapshot_ids=[p.snapshot_id for p in there])
                done.append(name)
                log("stage %s is measured, %.0f min" % (name, (time.time() - t0) / 60))
    return done
