"""The stored games, played again and read back as tables: the first stages of the copied
`scoring.experiment`, without its bonuses, savestates, frames and sound."""

from __future__ import annotations

from scoring import experiment, steps


class Replays(experiment.Experiment):
    def run(self, die_on=None):
        die, s = die_on or {}, self.sets
        self.exact = self._run("exact", "exact", s.exact, self.play, threads=self.play_threads, die_on=die.get("exact"))
        played = self._run("record", "record", s.plays, self.play, threads=self.play_threads, die_on=die.get("record"))
        self.games = [{**p, "path": played[p["id"]]["path"], "played": played[p["id"]]} for p in s.plays] + [{**r, "played": None} for r in s.recordings]
        self.read_out = self._run("replay", "replay", [
            {"id": g["id"], "path": g["path"], "played": g["played"], "keep_frames": False, "state_at_stage": None} for g in self.games
        ], self.read, die_on=die.get("replay"))
        self._load()
        for g in self.games:
            g["bonus"] = g["frozen"] = {}
        self.credits = every_credit(self.games, self.game.ships)
        return self


def every_credit(games, ships):
    """Every credit of every stored game, cut-off ones too: {"id", "kind", "group", "table",
    "credit", "clock"}. The earlier recordings that follow one another are joined first."""
    out = []

    def add(name, kind, group, table):
        clock = steps.clock(table)
        for n, c in enumerate(steps.credits(table, ships)):
            out.append({"id": name if not n else "%s/%d" % (name, n), "kind": kind, "group": group, "table": table, "credit": c, "clock": clock})

    for g in games:
        if g["kind"] != "early":
            add(g["id"], g["kind"], g["group"], g["table"])
    early = [g for g in games if g["kind"] == "early"]
    left = [g["id"] for g in early]
    for t in steps.join([g["table"] for g in early]):
        first, rows = left[0], 0
        while rows < len(t):
            rows += len(next(g["table"] for g in early if g["id"] == left[0]))
            left.pop(0)
        add(first, "early", "early", t)
    return out
