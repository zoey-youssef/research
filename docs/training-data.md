# Training data: the copy, the database, the charts

Training writes plain log files on the training machine, one folder per run. `lib/traindata`
copies them to a second machine, loads them into one DuckDB file to query across runs, and
draws curves from it. Training never calls any of it.

```mermaid
flowchart LR
  A["Training machine:<br>run folders with *.jsonl"] -- fetch.py --> B["The copy:<br>~/research-data/runs"]
  B -- build.py --> C["~/research-data/training.duckdb"]
  C -- chart.py --> D["PNG"]
  C --> E["Your own SQL"]
```

The log files are the record. The database and the pictures can be deleted and made again. The
data is never committed: this repo is public, and the logs hold machine names and private paths.
A picture goes into the repo only with an experiment's finished results.

`lib/traindata/check.sh` runs the tests; `check.sh --setup` only builds the Python environment
in `runs/traindata/.venv`, which `build.py` and `chart.py` need (DuckDB 2 needs Python 3.11 or
newer). `fetch.py` needs only the system's `python3`.

## Copy

```sh
python3 lib/traindata/fetch.py --host theaterpc --root 'D:\research' --out ~/research-data/runs
```

Run it again whenever runs have ended: it fetches what is new or changed. It only reads on the
training machine, and it never deletes anything here.

- **A run is a folder with `curve.jsonl`, `iterations.jsonl`, `imitation.jsonl`, `times.jsonl` or
  `details.jsonl`.** Its JSON and JSON-lines files are copied, with its evaluations. Checkpoints,
  recordings, clips, RAM traces, profiler traces and git checkouts are not.
- **Files above the run** (`status.json`, `invocations.jsonl`, `machine.json`, `env.json`,
  `run.json`, `done.json`, `results.json`) go to `<experiment>/_shared/`.
- **The local folder is `<experiment>/<name>/`.** The name is the source path, joined with `__`,
  without the parts that are the same for every run.
- **It refuses while a run is going** (exit 3, nothing fetched): when a launcher job is running,
  or a run's file changed in the last 15 minutes (`--idle-min`).
- **Hashes.** Each file is hashed on the training machine first, and is accepted here only with
  the same hash. They are in `SHA256SUMS` (`shasum -a 256 -c SHA256SUMS`, or
  `fetch.py --verify --out ...`), and with sizes and source paths in `manifest.json`.
- **Old rows are never lost.** A new version replaces the copy only when it is the old one with
  more at its end. Otherwise, as when a run resumed from an older checkpoint and wrote other rows,
  the old copy stays beside it as `<file>.old-<date>-<hash>`, and the script names it. The database
  is built from the new one.
- **Runs under `checkpoints/` or `archive/`** are left out when every file of theirs is also in
  another run, there or copied earlier; `manifest.json` names them (`also_at`). A file above them
  is left out only when its content is elsewhere in the copy. The script says how many.
- **A damaged copy:** `--verify` finds it, a fetch doesn't, since it trusts what it copied. Move
  the file away and fetch again.
- **It stops before the disk has less than 6 GB free** (`--free-gb`).

## Tables

```sh
runs/traindata/.venv/bin/python lib/traindata/build.py --runs ~/research-data/runs --db ~/research-data/training.duckdb
```

Every build starts from scratch and replaces the last file only once it is whole.

| Table | A row is | From |
|---|---|---|
| `runs` | a run, and what it was made with | the run's own files and those above it |
| `iterations` | a training iteration | `curve.jsonl` |
| `episodes` | a training game | `episodes.jsonl` |
| `evaluations` | an evaluation game, at `at_step` | `evals/`, `games/` |
| `times` | where an iteration's time went | `times.jsonl` |
| `details` | an iteration's learning in detail | `details.jsonl` |
| `imitation` | an imitation update or its held-out test (`part`) | `imitation.jsonl`, `held-out.jsonl`, `blind-*.jsonl` |
| `waits` | an iteration's waits and CPU time, from the speed tests | `iterations.jsonl` |
| `problems` | a line or file that couldn't be read | |

- **Join on `run_id`.** `line_no` is the line in the log file.
- **A log's fields are the columns**, whatever they are; an older run has NULL where it didn't log
  one. Lists and objects are JSON columns: `(terms->>'first_kill')::INT`. `return` is a reserved
  word: `"return"`.
- **An evaluation's `game_seed`** is the game's, `runs.seed` the training's.
- **`times` and `details` start with a `header` row** per start of the run: filter
  `kind = 'iteration'`.
- **`runs` says `unknown` where no file gives a fact.** `commit_from`, `core_from`, `card_from`
  and the like name the file it came from. The commit can come from the name of the clone's
  folder (`run-<sha7>`, docs/experiments.md, "TheaterPC"), and arm and seed from the run's name
  (`<arm>-seed<n>`). A run started at several commits lists them all.
- **`core`** is the emulator core's build where the job names it, else the hash of every core
  installed for the run.
- **`finished`** is `true` or `false` where `done.json` or the run's entry in `status.json` says
  so, else `unknown`: the speed tests and some early runs recorded neither.
- **`kind`** comes from words in the run's name: `smoke`, `shake-down`, `measurement`, `pilot`,
  `test`, else `main`. The `gthrl-*` experiments are speed tests, whatever their kind.

Traps when comparing runs:

- **A continued run repeats the rows of the run it continues:** `first-loop-continue` holds
  `first-loop`'s, and `gunbird-2x2`'s `extend-25M` those of its 10M-step run. Don't add games up
  across them.
- **A run repeated in a second clone is there twice,** with the same arm and seed (`gunbird-2x2`,
  `run-a5081b9` and `run-0d8a456`). `source` tells them apart.

```sql
-- The final evaluations of every main run: mean score and games.
SELECT run_id, arm, seed, at_step, avg(score), count(*)
FROM evaluations JOIN runs USING (run_id)
WHERE kind = 'main' AND evaluation = 'final'
GROUP BY ALL
ORDER BY ALL;
```

## Charts

```sh
runs/traindata/.venv/bin/python lib/traindata/chart.py --db ~/research-data/training.duckdb \
  --experiment boss-survival --measure kills --measure outlasted --every 250000 --out curves.png
```

A row of panels per measure and a column per arm, on the same scale. A thin line is one run, the
thick one their mean; the seeds (or pairs) are named above.

- **Measures:** `kills`, `outlasted` (boss-survival's practice games), `score`, `length`,
  `return` (training games), or any number column of `iterations`, such as `entropy`. A new named
  measure is a line in `MEASURES`.
- **`--every` is the only averaging:** a point is the mean of that many steps' games or
  iterations, and the picture says so. It has no default, because it decides how smooth the
  curves look.
- **The mean stops where the first run stops,** so that it never moves because a run dropped out.
- **A stretch of `--every` steps that a run trained through for less than half is left out:** a
  run's last few steps hold a game or two, and drew a spike to 100%.
- **NaN and infinite values** are left out of the means, and the picture says how many, in which
  run. No line is drawn across a stretch without data.
- **A run without training iterations** (imitation only) isn't drawn; the script names it.
- **Only `main` runs,** unless `--kind` says otherwise. When an arm has a seed twice it asks you
  to choose: `--runs 'gunbird-2x2/run-0d8a456%'` (SQL LIKE).
