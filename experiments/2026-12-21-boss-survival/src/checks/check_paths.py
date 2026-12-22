"""No folder of this machine gets into the results."""

import os
import tempfile

KIND = "hand-worked"
WHAT = "a package built from a folder is listed by the folder's name, on macOS, Linux and Windows, and a folder left in the results is found"


def run(smoke):
    import main as M

    for line, want in (
        ("-e file:///Users/me/runs/gthrl/harness", "-e builds/harness"), ("-e file:///D:/research/x/harness/", "-e builds/harness"), ("h @ file:///C:/Users/me/harness", "h @ builds/harness"),
        ("numpy==2.4.1", "numpy==2.4.1"), ("x @ https://example.org/x.whl", "x @ https://example.org/x.whl"),
    ):
        assert M.no_folder(line) == want, (line, M.no_folder(line))
    bad = ("/Users/me/x", "/home/me/x", "D:\\\\research\\\\x", "C:/Users/me", "file:///x", os.path.expanduser("~"))
    with tempfile.TemporaryDirectory() as d:
        for text in ("fine: runs/x, [a](b.md), https://example.org/home/x, ratio 3:4", *bad):
            for name in ("results.json", "results.md"):
                with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                    f.write('{"x": "%s"}' % text if text in bad else text)
            assert len(M.local_paths(d)) >= 2 * (text in bad) and (text in bad or not M.local_paths(d)), (text, M.local_paths(d))
    return "5 lines, %d folders" % len(bad)
