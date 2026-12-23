"""Made-up training logs, in a folder as fetch.py leaves it."""
import json

import duckdb
from traindata import build


class Logs:
    def __init__(self, folder):
        self.folder, self.runs = folder, {}

    def write(self, name, value):
        path = self.folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = value if isinstance(value, list) else [value]
        path.write_text("".join((v if isinstance(v, str) else json.dumps(v)) + "\n" for v in lines))

    def run(self, run, source, shared=(), **files):
        for name, value in files.items():
            self.write("%s/%s" % (run, name.replace("__", ".")), value)
        (self.folder / run).mkdir(parents=True, exist_ok=True)
        self.runs[run] = {"source": source, "shared": list(shared)}

    def build(self):
        (self.folder / "manifest.json").write_text(json.dumps({"runs": self.runs, "files": {}}))
        db = str(self.folder / "out" / "t.duckdb")
        build.build(str(self.folder), db, log=lambda *a: None)
        return duckdb.connect(db, read_only=True)


def one(con, sql):
    rows = con.execute(sql).fetchall()
    assert len(rows) == 1
    return rows[0]
