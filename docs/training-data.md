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
