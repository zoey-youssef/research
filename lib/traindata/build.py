"""Builds one DuckDB file from the copied logs (docs/training-data.md, "Tables").

The log files stay the record: the database holds nothing they don't, and every build starts
from scratch and replaces the last one only when it is whole.

    build.py --runs ~/research-data/runs --db ~/research-data/training.duckdb
"""
import argparse
import glob
import json
import math
import os
import re
import sys
import tempfile
import time

import duckdb

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

UNKNOWN = "unknown"
# {table: {log file: the value of its `part` column, or None for a table with one kind of file}}
TABLES = {
    "iterations": {"curve.jsonl": None},
    "episodes": {"episodes.jsonl": None},
    "times": {"times.jsonl": None},
    "details": {"details.jsonl": None},
    "imitation": {"imitation.jsonl": "imitation", "blind-imitation.jsonl": "blind-imitation", "held-out.jsonl": "held-out", "blind-held-out.jsonl": "blind-held-out"},
    "waits": {"iterations.jsonl": None},
}
EVALUATION = re.compile(r"^(?:evals|games)/(\d+)-([a-z]+)\d*(?:/(.+))?\.json$")
# A word in the run's name says what kind of run it is, the first folder that has one counts;
# without one it is "main".
KINDS = (("smoke", "smoke"), ("shake", "shake-down"), ("measure", "measurement"), ("pilot", "pilot"), ("test", "test"), ("tmp", "test"))
RUN_NAME = re.compile(r"^(?:\d+-)?(.+)-seed(\d+)$")


class BuildError(Exception):
    pass


def plain(value):
    """``value`` with NaN and the infinities as strings, which JSON has no numbers for."""
    if isinstance(value, float) and not math.isfinite(value):
        return "NaN" if math.isnan(value) else ("Infinity" if value > 0 else "-Infinity")
    if isinstance(value, dict):
        return {k: plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [plain(v) for v in value]
    return value


def read_lines(path):
    """([(line number, row)], [(line number, what is wrong)]). A line cut short by a crash is
    reported, never silently dropped."""
    rows, bad = [], []
    with open(path, encoding="utf-8", errors="replace") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
                if not isinstance(row, dict):
                    raise ValueError("not an object")
                rows.append((n, row))
            except ValueError as e:
                bad.append((n, str(e)))
    return rows, bad


def read_object(path, bad):
    """The object in a JSON file, {} without one. A file that can't be read goes to ``bad``."""
    try:
        with open(path, encoding="utf-8") as f:
            value = json.load(f)
        if isinstance(value, dict):
            return value
        bad.append((path, None, "not an object"))
    except FileNotFoundError:
        pass
    except (OSError, ValueError) as e:
        bad.append((path, None, str(e)))
    return {}


class Columns:
    """The type of each column, from every value it holds: whole numbers BIGINT, others DOUBLE,
    lists and objects (and columns of mixed kinds) JSON."""

    def __init__(self, fixed):
        self.kinds, self.fixed, self.names = {}, dict(fixed), {k.lower(): k for k in fixed}

    def add(self, row):
        for k, v in row.items():
            if k in self.fixed:
                continue
            if self.names.setdefault(k.lower(), k) != k:
                raise BuildError("columns %r and %r differ in case only" % (self.names[k.lower()], k))
            kinds = self.kinds.setdefault(k, set())
            if v is None:
                continue
            if isinstance(v, bool):
                kinds.add("BOOLEAN")
            elif isinstance(v, int):
                kinds.add("BIGINT" if -2 ** 63 <= v < 2 ** 63 else "DOUBLE")
            elif isinstance(v, float):
                kinds.add("DOUBLE")
            else:
                kinds.add("VARCHAR" if isinstance(v, str) else "JSON")

    def types(self):
        def one(kinds):
            if kinds == {"BIGINT", "DOUBLE"}:
                return "DOUBLE"
            return next(iter(kinds)) if len(kinds) == 1 else ("JSON" if kinds else "VARCHAR")
        return {**self.fixed, **{k: one(v) for k, v in self.kinds.items()}}


def quoted(text, mark="'"):
    return mark + text.replace(mark, mark * 2) + mark


def load(con, table, fixed, rows, folder):
    """Creates ``table`` from ``rows`` (dicts): the ``fixed`` columns, then the rows' own."""
    columns, path = Columns(fixed), os.path.join(folder, table + ".ndjson")
    count = 0
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            columns.add(row)
            f.write(json.dumps(plain(row)) + "\n")
            count += 1
    types = columns.types()
    if count:
        spec = "{%s}" % ", ".join("%s: %s" % (quoted(k), quoted(t)) for k, t in types.items())
        con.execute("CREATE TABLE %s AS SELECT * FROM read_json(%s, format = 'newline_delimited', columns = %s, maximum_object_size = 268435456)" % (table, quoted(path), spec))
        have = con.execute("SELECT count(*) FROM " + table).fetchone()[0]
        if have != count:
            raise BuildError("%s has %d rows of %d" % (table, have, count))
    else:
        con.execute("CREATE TABLE %s (%s)" % (table, ", ".join("%s %s" % (quoted(k, '"'), t) for k, t in types.items())))
    os.remove(path)
    return count


def games_of(value):
    """The games in an evaluation's file: one, or a list of them beside facts they share."""
    if isinstance(value, list):
        return [g for g in value if isinstance(g, dict)]
    if not isinstance(value, dict):
        return []
    games = value.get("games")
    if isinstance(games, list) and games and all(isinstance(g, dict) for g in games):
        shared = {k: v for k, v in value.items() if not isinstance(v, (dict, list))}
        return [{**shared, **g} for g in games]
    return [value]


def found(*options):
    """The first (value, where it is written) whose value is there, or unknown twice."""
    for value, where in options:
        if value not in (None, ""):
            return value, where
    return UNKNOWN, UNKNOWN


def dig(value, *keys):
    for k in keys:
        value = value.get(k) if isinstance(value, dict) else None
    return value


def commits(path, bad):
    """The commits an experiment was started at, from its invocations.jsonl, in order."""
    out = []
    rows, broken = read_lines(path)
    bad.extend((path, n, e) for n, e in broken)
    for _, row in rows:
        sha = dig(row, "prov", "sha")
        if sha and sha not in out:
            out.append(sha)
    return out


def ended(own_done, status, name):
    """Whether the run got to its end, in words: "true", "false", or found nowhere. Older runs
    have no done.json, and the speed tests say nothing."""
    entry = next((r for r in status.get("runs") or () if isinstance(r, dict) and r.get("run") == name), {})
    said = entry.get("done") if isinstance(entry.get("done"), bool) else (entry["state"] == "done" if isinstance(entry.get("state"), str) else None)
    return found(("true" if own_done else None, "done.json"), (None if said is None else str(said).lower(), "status.json"))


def describe(folder, run, source, shared, bad):
    """A row of `runs`: what the files say the run was made with. A fact that no file gives is
    'unknown'; the `*_from` columns name the file that gave it."""
    parts = source.split("/")
    name = parts[-1]
    job = read_object(os.path.join(folder, "job.json"), bad)
    own = {n: read_object(os.path.join(folder, n), bad) for n in ("run.json", "env.json", "done.json")}
    header, header_file = {}, None
    for f in ("times.jsonl", "details.jsonl"):
        p = os.path.join(folder, f)
        if os.path.exists(p) and not header:
            # A resumed run writes another header; the last one is of the code that finished it.
            heads = [r for _, r in read_lines(p)[0] if r.get("kind") == "header"]
            header, header_file = (heads[-1], f) if heads else ({}, None)
    near = {}
    for p in shared:
        near.setdefault(os.path.basename(p), p)

    def above(name):
        return read_object(near[name], bad) if name in near else {}
    status = above("status.json")
    finished, finished_from = ended(os.path.exists(os.path.join(folder, "done.json")), status, name)
    env, env_file = (own["env.json"], "env.json") if own["env.json"] else (above("env.json"), "env.json above the run")
    run_json = own["run.json"] or above("run.json")
    named = RUN_NAME.match(name)
    started = commits(near["invocations.jsonl"], bad) if "invocations.jsonl" in near else []
    clone = next((m.group(1) for m in (re.match(r"^run-([0-9a-f]{7,40})(?:-.*)?$", p) for p in parts) if m), None)
    ctx = job.get("ctx") if isinstance(job.get("ctx"), dict) else {}
    asked = job.get("job") if isinstance(job.get("job"), dict) else {}

    arm, arm_from = found((asked.get("arm"), "job.json"), (named and named.group(1), "the run's name"))
    seed, seed_from = found((asked.get("seed"), "job.json"), (named and named.group(2), "the run's name"), (header.get("seed"), header_file))
    commit, commit_from = found(
        (dig(header, "code", "commit"), header_file), (ctx.get("commit"), "job.json"), (dig(run_json, "code", "commit"), "run.json"),
        (", ".join(started), "invocations.jsonl"), (status.get("commit"), "status.json"), (clone, "the clone's folder"))
    changed = dig(header, "code", "changed")
    build = re.match(r"^data-([0-9a-f]{7,40})$", re.split(r"[\\/]", str(dig(ctx, "spec", "data_dir") or ""))[-1])
    machine_json = above("machine.json")
    cores = {k.split("/")[-1]: v for k, v in machine_json.items() if k.startswith("data cores/")}
    core, core_from = found((build and build.group(1), "job.json"), (json.dumps(cores, sort_keys=True) if cores else None, "machine.json"))
    card, card_from = found((dig(header, "gpu", "name"), header_file), (dig(env, "gpu", "name") or (env.get("gpu") if isinstance(env.get("gpu"), str) else None), env_file))
    machine, machine_from = found((header.get("machine"), header_file), (env.get("machine"), env_file))
    settings, settings_from = found((header.get("settings"), header_file), (job or None, "job.json"), (run_json.get("settings"), "run.json"))
    kind = next((k for part in run.split("/")[1].split("__") for word, k in KINDS if re.search(r"(^|[-_])%s" % word, part)), "main")
    pair = asked.get("pair")
    return {
        "run_id": run, "experiment": run.split("/")[0], "name": name, "kind": kind, "arm": str(arm), "arm_from": arm_from,
        "seed": str(seed), "seed_from": seed_from, "pair": UNKNOWN if pair is None else str(pair),
        "commit": str(commit), "commit_from": commit_from, "changed": UNKNOWN if changed is None else str(changed).lower(),
        "harness": str(found((dig(header, "harness", "commit"), ""), (machine_json.get("harness"), ""))[0]),
        "core": str(core), "core_from": core_from, "card": str(card), "card_from": card_from, "machine": str(machine), "machine_from": machine_from,
        "settings": settings, "settings_from": settings_from, "finished": finished, "finished_from": finished_from, "source": source,
    }


RUN_COLUMNS = {**{k: "VARCHAR" for k in (
    "run_id", "experiment", "name", "kind", "arm", "arm_from", "seed", "seed_from", "pair", "commit", "commit_from", "changed", "harness",
    "core", "core_from", "card", "card_from", "machine", "machine_from")}, "settings": "JSON", "settings_from": "VARCHAR", "finished": "VARCHAR", "finished_from": "VARCHAR", "source": "VARCHAR", "also_at": "JSON"}


def build(runs_dir, db, log=print):
    try:
        with open(os.path.join(runs_dir, "manifest.json"), encoding="utf-8") as f:
            manifest = json.load(f)["runs"]
    except FileNotFoundError:
        raise BuildError("%s has no manifest.json: fetch.py writes it" % runs_dir)
    problems = []
    folders = {run: os.path.join(runs_dir, run) for run in sorted(manifest)}

    def lines(files):
        for run, folder in folders.items():
            for name, part in files.items():
                path = os.path.join(folder, name)
                if not os.path.exists(path):
                    continue
                rows, bad = read_lines(path)
                problems.extend({"run_id": run, "file": name, "line_no": n, "problem": e} for n, e in bad)
                for n, row in rows:
                    clash = {"run_id", "line_no", "part"}.intersection(row)
                    if clash:
                        raise BuildError("%s has a field named %s" % (path, clash.pop()))
                    yield {"run_id": run, "line_no": n, **({} if part is None else {"part": part}), **row}

    # Kept apart from the columns of `runs`: an evaluation's `seed` is the game's, and its `kind`
    # says again which evaluation it is.
    named_apart = {"seed": "game_seed", **{k: "log_" + k for k in ("kind", "run_id", "at_step", "evaluation", "file", "game_no")}}

    def evaluations():
        for run, folder in folders.items():
            paths = sorted(p for top in ("evals", "games") for p in glob.glob(os.path.join(glob.escape(os.path.join(folder, top)), "**", "*.json"), recursive=True))
            for path in paths:
                name = os.path.relpath(path, folder).replace(os.sep, "/")
                m = EVALUATION.match(name)
                try:
                    with open(path, encoding="utf-8") as f:
                        games = games_of(json.load(f)) if m else None
                except ValueError as e:
                    problems.append({"run_id": run, "file": name, "line_no": None, "problem": str(e)})
                    continue
                if not games:
                    problems.append({"run_id": run, "file": name, "line_no": None, "problem": "no games in it" if m else "not a name this loader knows"})
                    continue
                for n, g in enumerate(games):
                    yield {"run_id": run, "at_step": int(m.group(1)), "evaluation": m.group(2), "file": name, "game_no": n, **{named_apart.get(k, k): v for k, v in g.items()}}

    db = os.path.abspath(db)
    os.makedirs(os.path.dirname(db), exist_ok=True)
    counts = {}
    with tempfile.TemporaryDirectory(dir=os.path.dirname(db), prefix=".traindata-") as tmp:
        new = os.path.join(tmp, "new.duckdb")
        with duckdb.connect(new) as con:
            described = []
            for r, m in sorted(manifest.items()):
                bad = []
                described.append({**describe(folders[r], r, m["source"], [os.path.join(runs_dir, p) for p in m["shared"]], bad), "also_at": m.get("also_at", [])})
                problems.extend({"run_id": r, "file": os.path.relpath(p, folders[r]).replace(os.sep, "/"), "line_no": n, "problem": e} for p, n, e in bad)
            counts["runs"] = load(con, "runs", RUN_COLUMNS, described, tmp)
            for table, files in TABLES.items():
                start = time.time()
                fixed = {"run_id": "VARCHAR", "line_no": "BIGINT", **({"part": "VARCHAR"} if None not in files.values() else {})}
                counts[table] = load(con, table, fixed, lines(files), tmp)
                log("%-12s %9d rows  %5.1f s" % (table, counts[table], time.time() - start))
            counts["evaluations"] = load(con, "evaluations", {"run_id": "VARCHAR", "at_step": "BIGINT", "evaluation": "VARCHAR", "file": "VARCHAR", "game_no": "BIGINT"}, evaluations(), tmp)
            log("%-12s %9d rows" % ("evaluations", counts["evaluations"]))
            counts["problems"] = load(con, "problems", {"run_id": "VARCHAR", "file": "VARCHAR", "line_no": "BIGINT", "problem": "VARCHAR"}, problems, tmp)
        os.replace(new, db)
    log("%d runs, %d problems (table `problems`), %.0f MB" % (counts["runs"], counts["problems"], os.path.getsize(db) / 1e6))
    return counts


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--runs", required=True, help="the folder fetch.py copied into")
    p.add_argument("--db", required=True, help="the DuckDB file to write")
    a = p.parse_args(argv)
    try:
        build(os.path.expanduser(a.runs), os.path.expanduser(a.db))
    except BuildError as e:
        print("error: %s" % e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
