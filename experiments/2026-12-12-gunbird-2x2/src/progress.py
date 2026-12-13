"""Files: the run's own state (`write_json`, `read_json`, whole files renamed into place) and what
the progress page reads under runs/<id>/progress/ (status.json, curves/<cell>-seed<k>.csv,
clips/index.json and the MP4s), which is best-effort: a write that keeps failing (Windows refuses a
rename onto a file another process has open) is logged and skipped. Adapted from
2026-12-12-reward-sign-smoke's progress.py; new are the evaluations' distance and `read_json`.
Standard library only."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import shutil
import time

CURVE_COLUMNS = (
    "step", "wall_s", "sps", "frames_per_s",
    "score_mean", "stage_mean", "past_stage1_rate", "frames_mean", "lives_lost_per_10k_steps",
    "entropy", "explained_variance",
    "share_stage_bonus", "share_life_loss", "share_score_rise",
    "shot_held_share",
    "eval_distance_mean", "eval_score_mean", "eval_stage_mean", "eval_frames_mean",
)
TERMS = ("stage_clear", "life_loss", "score", "score_rise", "stage_bonus")
"""Every term `gthrl.rewards.ScoreRiseReward` reports."""


REPLACE_TRIES = (0.05, 0.2, 0.5, 1.0)
"""Backoff (s) between tries of a rename into place: on Windows `os.replace` onto a file another
process holds open fails (lib/gthrl's README), e.g. while the Mac's pull reads it."""


_replace = os.replace
"""The rename every write here uses: src/checks/check_progress.py replaces it to make renames
fail, without touching `os.replace` for anyone else."""


def replace(tmp, path, log=print):
    """Renames ``tmp`` onto ``path``, retrying; on persistent failure logs, drops ``tmp`` and
    returns False. Progress files are best-effort: a failed write must never stop the run."""
    for wait in REPLACE_TRIES + (None,):
        try:
            _replace(tmp, path)
            return True
        except OSError as e:
            if wait is None:
                log("progress: skipped writing %s (%s)" % (path, e))
                try:
                    os.remove(tmp)
                except OSError:
                    pass
                return False
            time.sleep(wait)
    return False


def write_text(path, text):
    """The run's own state (results, sidecars): written whole and renamed into place. Another
    process may be reading the old file, which makes Windows refuse the rename for a moment, so
    it is tried again; one that keeps failing raises."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    for wait in REPLACE_TRIES:
        try:
            return _replace(tmp, path)
        except PermissionError:
            time.sleep(wait)
    _replace(tmp, path)


def write_json(path, obj):
    write_text(path, json.dumps(obj, indent=1, sort_keys=True) + "\n")


def read_json(path):
    """A file `write_json` wrote, perhaps being replaced at this moment by another process."""
    for wait in REPLACE_TRIES:
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except PermissionError:
            time.sleep(wait)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def publish_text(path, text, log=print):
    """A progress-page file under progress/: as `write_text`, but best-effort (`replace`);
    returns whether it was written."""
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    except OSError as e:
        log("progress: skipped writing %s (%s)" % (path, e))
        return False
    return replace(tmp, path, log)


def publish_json(path, obj, log=print):
    return publish_text(path, json.dumps(obj, indent=1, sort_keys=True) + "\n", log)


def read_jsonl(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    break  # a torn last line
    return out


def step_terms(row):
    """{term: count} of one curve.jsonl row. `Trainer` logs ``reward_terms`` per game, as
    {game index: {term: count}} (lib/gthrl/readouts.py); this run trains one game, so the
    counts are summed over games."""
    out = {t: 0 for t in TERMS}
    for per_game in (row.get("reward_terms") or {}).values():
        for t in TERMS:
            out[t] += per_game.get(t, 0)
    return out


def weighted_terms(rows, weights):
    """Each term's weighted sum over ``rows`` (curve.jsonl rows), and their shares of the
    total magnitude ({term: share or None})."""
    terms = {t: 0.0 for t in TERMS}
    for r in rows:
        for t, n in step_terms(r).items():
            terms[t] += n * weights.get(t, 0.0)
    mag = sum(abs(v) for v in terms.values())
    return terms, {t: (abs(v) / mag if mag else None) for t, v in terms.items()}


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def curve_rows(iterations, episodes, evals, *, every, frameskip, weights, finished):
    """One row per ``every`` steps from a run's logs: ``iterations`` (curve.jsonl rows),
    ``episodes`` (episodes.jsonl: each training game's readout and ``global_step``) and
    ``evals`` ({nominal step: the evaluation's means}), each eval
    joined to the first row at or past its step. A ``finished`` run also gets a row at its last
    iteration, which takes the evaluations still waiting: training ends on a whole rollout, so
    an evaluation's nominal step can be past the last logged one."""
    rows, ep_i, last100, window = [], 0, [], []
    next_row = every
    pending_evals = sorted(evals.items())
    for i, it in enumerate(iterations):
        end = finished and i == len(iterations) - 1
        window.append(it)
        while ep_i < len(episodes) and episodes[ep_i]["global_step"] <= it["global_step"]:
            last100.append(episodes[ep_i])
            ep_i += 1
        last100 = last100[-100:]
        if it["global_step"] < next_row and not end:
            continue
        next_row = (it["global_step"] // every + 1) * every
        _, shares = weighted_terms(window, weights)
        shot = sum(w.get("shot_steps", 0) for w in window)
        held = sum(w.get("shot_held_steps", 0) for w in window)
        steps_in_games = sum(e["length"] for e in last100)
        row = {
            "step": it["global_step"],
            "wall_s": round(it["wall_s"], 1),
            "sps": round(it["sps_recent"], 1),
            "frames_per_s": round(it["sps_recent"] * frameskip, 1),
            "score_mean": _mean([e.get("score") for e in last100]),
            "stage_mean": _mean([e.get("stage") for e in last100]),
            "past_stage1_rate": _mean([float(e["stage"] >= 1) for e in last100 if e.get("stage") is not None]),
            "frames_mean": _mean([e.get("frames") for e in last100]),
            "lives_lost_per_10k_steps": (1e4 * sum(e.get("lives_lost") or 0 for e in last100) / steps_in_games) if steps_in_games else None,
            "entropy": it["entropy"],
            "explained_variance": it["explained_variance"],
            "shot_held_share": held / shot if shot else None,
        }
        for t in TERMS:
            row["share_" + t] = shares[t]
        while pending_evals and (end or pending_evals[0][0] <= it["global_step"]):
            _, ev = pending_evals.pop(0)
            row.update({"eval_" + k: ev[k] for k in ("distance_mean", "score_mean", "stage_mean", "frames_mean")})
        rows.append(row)
        window = []
    return rows


def write_curve(path, rows, log=print):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=CURVE_COLUMNS, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({k: ("" if r.get(k) is None else r[k]) for k in CURVE_COLUMNS})
    return publish_text(path, buf.getvalue(), log)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def add_clip(progress_dir, run_name, step, clip, g, log=print):
    """Copies the MP4 ``clip`` of the game ``g`` into progress/clips/ and puts it first in
    clips/index.json; best-effort (returns None when a write was skipped)."""
    d = os.path.join(progress_dir, "clips")
    name = "%s-%d.mp4" % (run_name, step)
    tmp = os.path.join(d, name + ".tmp")
    try:
        os.makedirs(d, exist_ok=True)
        shutil.copyfile(clip, tmp)
    except OSError as e:
        log("progress: skipped clip %s (%s)" % (name, e))
        return None
    if not replace(tmp, os.path.join(d, name), log):
        return None
    entry = {
        "run": run_name,
        "step": step,
        "distance": g.get("distance"),
        "score": g.get("score"),
        "stage": g.get("stage"),
        "lives_lost": g.get("lives_lost"),
        "frames": g.get("frames"),
        "cleared": g.get("cleared"),
        "mp4": name,
        "mp4_bytes": os.path.getsize(os.path.join(d, name)),
        "mp4_sha256": sha256(os.path.join(d, name)),
        "gthrec": g.get("recording"),
    }
    index_path = os.path.join(d, "index.json")
    index = []
    try:
        if os.path.exists(index_path):
            with open(index_path, encoding="utf-8") as f:
                index = json.load(f)
    except (OSError, ValueError) as e:
        log("progress: rebuilding clips/index.json (%s)" % e)
        index = []
    index = [e for e in index if e["mp4"] != name]
    index.insert(0, entry)
    return entry if publish_json(index_path, index, log) else None
