"""Runs one stage's jobs in processes of their own: `python -I -B -u worker.py STAGE.json`, the
file `scoring.stages.Stages.run` writes. Its ``path`` goes first on sys.path here and in the
workers, so a stage can run on the training run's old code and harness.

A finished job leaves <done>/<id>.json, and a restart skips it. The first job that fails stops the
stage with exit code 1; other jobs running then are thrown away."""

from __future__ import annotations

import json
import multiprocessing
import os
import sys
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed

NICE = 10
KILLED = 9
"""The exit code of a worker the smoke kills (``die_on``)."""

_ctx = {}


def begin(stage):
    os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
    if stage["threads"]:
        import torch

        torch.set_num_threads(stage["threads"])
        if stage["fn"] in ("fit", "score"):
            torch.use_deterministic_algorithms(True)
    _ctx.update(stage)


def one(job):
    from scoring import jobs

    if job["id"] == _ctx.get("die_on"):
        os._exit(KILLED)
    result = jobs.FUNCTIONS[_ctx["fn"]](job, _ctx["ctx"])
    path = os.path.join(_ctx["done"], job["id"] + ".json")
    with open(path + ".part", "w", encoding="utf-8") as f:
        json.dump(result, f)
    os.replace(path + ".part", path)
    return job["id"]


def main(path):
    with open(path, encoding="utf-8") as f:
        stage = json.load(f)
    sys.path[:0] = stage["path"]
    if os.name == "posix":
        os.nice(NICE)
    os.makedirs(stage["done"], exist_ok=True)
    todo = [j for j in stage.pop("jobs") if not os.path.exists(os.path.join(stage["done"], j["id"] + ".json"))]
    pool = ProcessPoolExecutor(stage["workers"], mp_context=multiprocessing.get_context("spawn"), initializer=begin, initargs=(stage,))
    futures = {pool.submit(one, j): j["id"] for j in todo}
    for n, f in enumerate(as_completed(futures), 1):
        try:
            f.result()
        except BaseException:
            print("%s: job %s failed" % (stage["fn"], futures[f]), flush=True)
            traceback.print_exc()
            sys.stderr.flush()
            for p in list((pool._processes or {}).values()):
                p.kill()
            os._exit(1)
        if n % max(1, len(todo) // 10) == 0 or n == len(todo):
            print("%s: %d of %d" % (stage["fn"], n, len(todo)), flush=True)
    pool.shutdown()


if __name__ == "__main__":
    main(sys.argv[1])
