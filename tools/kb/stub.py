"""Behaviour that is wired but not built yet. A flag or check that is parsed but not
implemented raises NotBuilt: `kb.py` prints `not built yet: <what> (TODO(<id>))` and exits 2,
so nothing unbuilt returns a result that looks complete (docs/kb-contracts.md, contract 11)."""


class NotBuilt(Exception):
    def __init__(self, what, todo):
        super().__init__("not built yet: %s (TODO(%s))" % (what, todo))
