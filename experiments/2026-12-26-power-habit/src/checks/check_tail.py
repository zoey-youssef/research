"""Reading, and cutting, only the end of a log (`boss.tail`)."""

import json
import os
import tempfile

import numpy as np

KIND = "reference"
WHAT = "the last rows, and a log cut back to an iteration, against reading the whole file, at every block size, with a torn last line, empty and missing files, rows longer than a block, several rows an iteration and headers without one; a cut log goes on without a gap or a repeat"


def run(smoke):
    from boss import tail

    rng, tried = np.random.default_rng(0), 0
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "log.jsonl")
        assert tail.last_rows(path, 3) == [] and tail.cut(path, "it", 3) == 0
        for case in range(60):
            rows, it = [], 0
            for _ in range(int(rng.integers(0, 40))):
                it += int(rng.integers(0, 3)) if rows else 1
                rows.append({"it": it, "x": "y" * int(rng.integers(0, 9000 if case % 5 == 0 else 60))})
                if rng.random() < 0.1:
                    rows.append({"kind": "header", "start": it})
            torn = case % 3 == 0
            text = "".join(json.dumps(r) + "\n" for r in rows)
            for n in (1, 2, 7, 100):
                for block in (1, 17, 4096, tail.BLOCK):
                    if block == 1 and len(text) > 5000:
                        continue
                    with open(path, "w", encoding="utf-8") as f:
                        f.write(text + ('{"it": 99, "to' if torn else ""))
                    assert tail.last_rows(path, n, block) == rows[-n:], (case, n, block)
                    tried += 1
            for last in {0, 1, it // 2, it, it + 5}:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text + ('{"it": 99, "to' if torn else ""))
                tail.cut(path, "it", last)
                upto = max([i + 1 for i, r in enumerate(rows) if r.get("it", last + 1) <= last], default=0)
                with open(path, encoding="utf-8") as f:
                    assert [json.loads(x) for x in f] == rows[:upto], (case, last)
                tried += 1
    return "%d cases" % tried
