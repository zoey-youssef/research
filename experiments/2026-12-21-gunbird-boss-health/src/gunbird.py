"""Gunbird: its settings, its files on this machine and plan.md's split of the recordings."""

import os
import tomllib

from bosshealth import harness, recordings
from bosshealth.machine import EmulatorMachine, sha
from bosshealth.memory import Var, View
from bosshealth.pipeline import Data
from bosshealth.settings import Bars, Game

GUNBIRD = Game(
    name="gunbird",
    fps=59.29,
    memory_id=2,
    # The 68000's RAM as the host's words: a 68000 word is "le" here, a long "be-swap16".
    views=(View(1, "", 1), View(2, "le", 2), View(4, "be-swap16", 2)),
    boss=Var(0x27D),
    stage=Var(0x26C),
    lives=Var(0x328),
    full_lives=3,
    ship=Var(0x326),
    ship_plays=17,
    score=Var(0x2F4, 4, "be-swap16"),
    shot=1 << 0,
    bomb=1 << 8,
    dpad=0xF0,
    tap=(3, 3),
    turn=1,
    hidden=((0, 22, 0, 224), (22, 38, 0, 48), (296, 320, 0, 56)),
)
"""The addresses are in the harness's games/gunbird/README.md; the boss byte in lib/gthrl/README.md, "Demonstrations"."""

BARS = Bars(
    kills_sooner=13, falls_without_shots=0.02, falls_with_shots=0.5, empty=0.05, wins_emptied=7, losses_not_emptied=3, leaving_counted=0,
    pixel_rate_without_shots=0.2, pixel_losses_below=3, pixel_longest_flat_s=15.0,
)  # fmt: skip
"""plan.md, "Success criteria": for 8 held-out wins and 3 fights not won."""

FBNEO_SHA256 = "96c12480f645d44f2ab712d514490eb16b8729a7634b3da0445d3772119cdf73"
ROM_SHA1 = "efc776b166da6ff7f1cd8eb9e7e22a6c86afcd5e"
HARNESS_COMMIT = "0f82e32a5b96369f79d44849e08e1d61e56713b6"

SEARCH = ("88658", "90068", "90491", "31818", "88184")
HELD_WINS = ("89547", "90168", "90595", "91209", "90956", "93936", "97374", "1745")
HELD_LOSSES = ("89507", "20499", "5263")
"""plan.md, "Data": the recordings by the number in their file names."""
SECOND_SEARCH = ("90068", "90491")
SECOND_TEST = ("31818", "91209")
"""plan.md, step 6: the four wins against the second boss."""

PATHS = {
    "GTH_HARNESS_DIR": "~/code/game-transformer-harness",
    "GUNBIRD_ROM": "~/roms/gunbird.zip",
    "GUNBIRD_CORE": "~/code/game-transformer-harness/data/cores/fbneo_libretro.dylib",
    "GUNBIRD_SYSTEM": "~/code/game-transformer-harness/data/system",
    "GUNBIRD_RECORDINGS": "~/gth-recordings/gunbird-marion",
    "GUNBIRD_OLDER": "~/gth-inbox/verified/gunbird",
    "GUNBIRD_AGENTS": "~/code/.supervisor/tmp/gunbird-2x2-games:~/code/research/runs/gunbird-25M/state/runs/lstm-kick-seed3/recordings",
}
"""Where the inputs are, all read only; the environment variable of the same name overrides each."""


def path(name):
    return os.path.expanduser(os.environ.get(name) or PATHS[name])


def missing():
    """The inputs that aren't on this machine."""
    return [n for n in PATHS if not all(os.path.exists(os.path.expanduser(p)) for p in path(n).split(":"))]


def by_number():
    """By the number in the file name: gunbird-<time>-<number>-0000.gthrec."""
    return {os.path.basename(p).split("-")[2]: p for p in recordings.find(path("GUNBIRD_RECORDINGS"))}


FOLDER = None
"""Where the harness is built; main.py sets it to runs/<id>/, which a smoke and the full run share."""
_machine = None


def machine(folder):
    """The emulator, one for the whole process. Stops if the ROM or the core isn't the recordings' own."""
    global _machine
    if _machine is None:
        rom, core = path("GUNBIRD_ROM"), path("GUNBIRD_CORE")
        if sha(rom, "sha1") != ROM_SHA1 or sha(core, "sha256") != FBNEO_SHA256:
            raise RuntimeError("the ROM or the FBNeo core isn't the one the recordings were made with")
        toml = recordings.read(by_number()[SEARCH[0]]).game_toml
        native = harness.native(path("GTH_HARNESS_DIR"), HARNESS_COMMIT, folder)
        _machine = EmulatorMachine(native, core, rom, path("GUNBIRD_SYSTEM"), toml, GUNBIRD.memory_id)
    return _machine


def _core(game_toml):
    t = tomllib.loads(game_toml)
    return t["core"], t.get("settle_frames", 0), t.get("core_options", {})


def data():
    """Names: a number for the 16 recordings of plan.md, "older/..." and "agent/..." for the others."""
    paths = by_number()
    older = {"older/" + os.path.basename(p)[len("gunbird-") : -len(".gthrec")]: p for p in recordings.find(path("GUNBIRD_OLDER"))}
    agents = {}
    for d in path("GUNBIRD_AGENTS").split(":"):
        for p in recordings.find(d):
            agents["agent/%03d" % len(agents)] = p
    paths_agents_older = {**older, **agents}
    paths.update(paths_agents_older)
    lost = [n for n in (*SEARCH, *HELD_WINS, *HELD_LOSSES) if n not in paths]
    if lost:
        raise RuntimeError("recordings %s aren't in %s" % (", ".join(lost), path("GUNBIRD_RECORDINGS")))

    def load(name):
        rec = recordings.read(paths[name], name)
        if rec.rom_sha1 != ROM_SHA1:
            raise ValueError("%s was played on another ROM" % name)
        if FBNEO_SHA256 not in rec.cores:
            raise ValueError("%s names another core" % name)
        if name in paths_agents_older and _core(rec.game_toml) != _core(recordings.read(paths[SEARCH[0]]).game_toml):
            raise ValueError("%s was played with other core settings" % name)
        return rec

    return Data(load, SEARCH, HELD_WINS, HELD_LOSSES, SECOND_SEARCH, SECOND_TEST, tuple(agents), tuple(older))
