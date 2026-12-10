"""plan.md's "Success criteria", "Pilot and stop rule" and the measure stage's budget rule, as
pure functions of evaluation summaries (`gthrl.evaluate.summarize`). Standard library only;
check_rank and check_gate test them."""

from __future__ import annotations

import math
import statistics

ARMS = ("nature-stack4", "impala-stack4", "impala-lstm")

PLACEHOLDERS = {"depth_u": 4.5, "history_u": 4.5, "nature_learned": 0, "stack_learned": 0, "lstm_learned": 0}
"""A stopped run's criterion metrics: every pair a tie, no run learned (plan.md, "What these
criteria can and can't show"). Placeholders, not measurements."""


def key(summary):
    """A run's key: (clear_rate, stage_mean, score_mean), compared left to right."""
    return (float(summary["clear_rate"]), float(summary["stage_mean"]), float(summary["score_mean"]))


def u_count(a, b):
    """Over every pair of a run in ``a`` and a run in ``b`` (summaries), the number of pairs
    where a's key is higher; an equal pair counts 0.5."""
    total = 0.0
    for x in a:
        for y in b:
            kx, ky = key(x), key(y)
            total += 1.0 if kx > ky else 0.5 if kx == ky else 0.0
    return total


def random_stats(games):
    """``random_frames_mean``, ``random_score_mean`` and the score's sample standard deviation
    over the random policy's games."""
    scores = [float(g["score"]) for g in games]
    return {
        "random_frames_mean": statistics.fmean(float(g["frames"]) for g in games),
        "random_score_mean": statistics.fmean(scores),
        "random_score_sd": statistics.stdev(scores) if len(scores) > 1 else 0.0,
        "games": len(games),
    }


def learned(summary, rnd):
    """plan.md's bar: frames_mean and score_mean both at least twice random's, and score_mean
    above random's mean plus two standard deviations."""
    return (
        summary["frames_mean"] >= 2 * rnd["random_frames_mean"]
        and summary["score_mean"] >= 2 * rnd["random_score_mean"]
        and summary["score_mean"] > rnd["random_score_mean"] + 2 * rnd["random_score_sd"]
    )


def gate(summary, rnd):
    """The pilot's go (True) or stop (False), from its 30-game gate evaluation."""
    return learned(summary, rnd)


def criterion_metrics(finals, rnd):
    """``finals``: {arm: [final evaluation summary per seed]}. The five criterion metrics plus
    ``learned_runs``."""
    count = {arm: sum(bool(learned(s, rnd)) for s in finals.get(arm, [])) for arm in ARMS}
    return {
        "depth_u": u_count(finals["impala-stack4"], finals["nature-stack4"]),
        "history_u": u_count(finals["impala-lstm"], finals["impala-stack4"]),
        "nature_learned": count["nature-stack4"],
        "stack_learned": count["impala-stack4"],
        "lstm_learned": count["impala-lstm"],
        "learned_runs": sum(count.values()),
    }


def verdict_impala(m):
    """espeholt2018impala#C10: supports if depth_u >= 9 and stack_learned >= 2; contradicts if
    depth_u <= 0 and nature_learned >= 2; otherwise inconclusive."""
    if m["depth_u"] >= 9 and m["stack_learned"] >= 2:
        return "supports"
    if m["depth_u"] <= 0 and m["nature_learned"] >= 2:
        return "contradicts"
    return "inconclusive"


def verdict_drqn(m):
    """hausknecht2015deep#C4: supports if lstm_learned >= 2 and history_u >= 2 and
    history_u <= 7; contradicts if (history_u >= 9 and lstm_learned >= 2) or (history_u <= 0
    and stack_learned >= 2) or (lstm_learned <= 0 and stack_learned >= 2); otherwise
    inconclusive."""
    h, lstm, stack = m["history_u"], m["lstm_learned"], m["stack_learned"]
    if lstm >= 2 and 2 <= h <= 7:
        return "supports"
    if (h >= 9 and lstm >= 2) or (h <= 0 and stack >= 2) or (lstm <= 0 and stack >= 2):
        return "contradicts"
    return "inconclusive"


VERDICTS = {"espeholt2018impala#C10": verdict_impala, "hausknecht2015deep#C4": verdict_drqn}


def criterion_text(claim):
    return VERDICTS[claim].__doc__.split(": ", 1)[1].replace("\n   ", "").replace("    ", " ")


def budget_decision(projected_min, share_min, cap_min):
    """The measure stage's rule (plan.md, "Plan changes", 2026-12-10): over the cap the user
    set (8,460 min) stops before the pilot ("blocked"); between the run's share (4,100 min)
    and the cap goes on and is reported ("over"); else "ok". Before that change the cap was
    1.5 times the share."""
    if not math.isfinite(projected_min) or projected_min > cap_min:
        return "blocked"
    return "over" if projected_min > share_min else "ok"


EVAL5_SKIP_MAX = 0.25
"""The pilot evaluator rule (plan.md, "Plan changes", 2026-12-10, code review 5 M1): more than
this fraction of the pilot's 5-game evaluations skipped sends the evaluator back to normal
priority for the rest of the run."""

GROUPS_BREAKEVEN = 0.34
"""The evaluator busy fraction below which the overlapped rollout (2 groups) is slower than
the lockstep one (1 group): f with f x busy gain = (1 - f) x idle loss, from 769fb0c's trainer
profile (impala-stack4 +6.8% busy, -3.5% idle: 0.34; impala-lstm +5.1%, -2.6%: 0.34;
nature-stack4 +16.5%, -2.5%: 0.13), the largest of the arms' (plan.md, "Plan changes")."""


def pilot_eval_stats(eval5, clips, backlog, wall_s, steps, snap_after, total_steps, final_ratio):
    """The pilot's evaluator log (plan.md, "Plan changes", 2026-12-10). ``eval5``: one entry
    per 5-game snapshot before the gate, None while it hasn't finished, {"skipped": True}, or
    {"seconds", "games"}; ``clips``: the finished clips' {"seconds", "games"}; ``backlog``:
    the jobs queued or running at each pilot snapshot, before its own jobs, in step order;
    ``wall_s``: the pilot's training wall clock over ``steps`` steps; ``snap_after``: the steps
    between snapshots after the pilot; ``total_steps``: a run's steps; ``final_ratio``: a
    final evaluation's games over a 5-game evaluation's (30 / 5).

    ``busy_fraction`` is the background evaluator's share of the pilot's training time;
    ``busy_fraction_full`` projects it onto a run after the pilot, at the pilot's steps per
    second and its jobs' mean seconds: a clip at each of the run's ``total_steps /
    snap_after`` snapshots, a 5-game evaluation at each but the last, and at the last the
    final evaluation, ``final_ratio`` times a 5-game one, which runs on the background
    process while the next run trains (code review 6, L1; the last run's final waits for
    the drain, so this slightly overstates the busy time)."""
    done = [e for e in eval5 if e and not e.get("skipped")]
    skipped = sum(1 for e in eval5 if e and e.get("skipped"))
    busy = sum(e["seconds"] for e in done) + sum(c["seconds"] for c in clips)
    games = sum(e["games"] for e in done) + sum(c["games"] for c in clips)
    mean = lambda xs: sum(xs) / len(xs) if xs else 0.0  # noqa: E731
    e5, clip, n = mean([e["seconds"] for e in done]), mean([c["seconds"] for c in clips]), total_steps // snap_after
    per_run = (n - 1) * e5 + n * clip + final_ratio * e5
    run_wall = total_steps * wall_s / steps if steps > 0 else math.inf
    return {
        "eval5_snapshots": len(eval5), "eval5_done": len(done), "eval5_skipped": skipped,
        "eval5_pending": sum(1 for e in eval5 if not e), "clips_done": len(clips),
        "skip_fraction": skipped / len(eval5) if eval5 else 0.0,
        "busy_s": busy, "wall_s": wall_s, "busy_fraction": busy / wall_s if wall_s > 0 else 0.0,
        "games_per_busy_min": games / (busy / 60) if busy > 0 else 0.0,
        "backlog": list(backlog),
        "busy_fraction_full": per_run / run_wall if run_wall > 0 else math.inf,
    }


def eval_priority(stats):
    """"normal" when more than EVAL5_SKIP_MAX of the pilot's 5-game evaluations were skipped
    or the evaluator's backlog grew across the pilot (more jobs waiting at its last snapshot
    than at its first), else "low" (plan.md, "Plan changes", 2026-12-10)."""
    b = stats["backlog"]
    grew = len(b) >= 2 and b[-1] > b[0]
    return "normal" if stats["skip_fraction"] > EVAL5_SKIP_MAX or grew else "low"


def env_groups_for_full(stats):
    """The rollout's groups after the pilot run: 2 (overlapped) unless the evaluator's
    projected busy fraction at the full run's cadence is below GROUPS_BREAKEVEN, where the
    lockstep rollout is faster (plan.md, "Plan changes", 2026-12-10)."""
    return 2 if stats["busy_fraction_full"] >= GROUPS_BREAKEVEN else 1
