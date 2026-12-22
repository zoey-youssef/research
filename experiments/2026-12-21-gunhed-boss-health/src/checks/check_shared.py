import os
import shutil
import tempfile

import extras

KIND = "table"
WHAT = "src/bosshealth is the Gunbird experiment's at %s, by git's id of the folder, and a changed copy is refused" % extras.SOURCE_COMMIT


def run(smoke):
    folder = os.path.join(extras.SRC, "bosshealth")
    if extras.tree_id(folder) != extras.SOURCE_TREE:
        raise AssertionError("src/bosshealth isn't the folder at %s" % extras.SOURCE_COMMIT)
    with tempfile.TemporaryDirectory() as d:
        copy = os.path.join(d, "bosshealth")
        shutil.copytree(folder, copy, ignore=shutil.ignore_patterns("__pycache__"))
        with open(os.path.join(copy, "rule.py"), "a", encoding="utf-8") as f:
            f.write("\n")
        if extras.tree_id(copy) == extras.SOURCE_TREE:
            raise AssertionError("a changed copy has the same id")
    return "tree %s" % extras.SOURCE_TREE[:12]
