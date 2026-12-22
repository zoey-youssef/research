import os
import tempfile

from bosshealth.readout import HeldOut, Library, freeze

KIND = "table"
WHAT = "no held-out recording opens before the frozen file is there and matches its hash"


def run(smoke):
    with tempfile.TemporaryDirectory() as d:
        frozen, second, opened = os.path.join(d, "readout.json"), os.path.join(d, "picture.json"), []
        lib = Library(lambda n: opened.append(n) or n, {"held"}, frozen)

        def shut(what, error):
            try:
                lib.open("held")
            except error:
                if "held" in opened:
                    raise AssertionError("%s: read before the refusal" % what) from None
                return
            raise AssertionError("%s: it opened" % what)

        lib.open("search")
        shut("nothing frozen", HeldOut)
        freeze(frozen, {"parts": [1]})
        with open(frozen, encoding="utf-8") as f:
            good = f.read()
        with open(frozen, "w", encoding="utf-8") as f:
            f.write(good.replace("[1]", "[2]"))
        shut("changed after freezing", RuntimeError)
        with open(frozen, "w", encoding="utf-8") as f:
            f.write(good)
        lib.also_needs(second)
        shut("the second file missing", HeldOut)
        freeze(second, {})
        lib.open("held")
        if opened != ["search", "held"]:
            raise AssertionError("opened %s" % opened)
        try:
            freeze(frozen, {"parts": [3]})
        except RuntimeError:
            return "5 refusals, 2 openings"
        raise AssertionError("a frozen file was replaced")
