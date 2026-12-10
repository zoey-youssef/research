"""Per-game readouts: what one game (one episode) did, from the harness's step infos.

An environment's info carries ``episode_frame``, the game's RAM variables (``info["ram"]``)
and, with a `gtharness.rewards.GameReward`, each reward term's unweighted count for the step
(``info["reward_terms"]``). A readout keeps the RAM conventions the harness's games share
(docs/games.md in the harness: ``score``, ``stage`` (stages cleared), ``cleared``) and each
term's sum, so it names no game: a game without a variable reads None there.

With same-step autoreset (`gtharness.vecenv.ProcessVecEnv`), the info of a step that ends a
game already belongs to the next game's reset: the ending step's own info is in
``infos["final_info"]``, which `VecReadouts` reads. The reward returned on that step is the
ending step's own.
"""

from __future__ import annotations

import numpy as np

LIVES_TERM = "life_loss"
"""The `GameReward` term that counts lives lost (the harness's `lost_a_life` rule)."""


def readout(*, ret, length, terms, final, terminated, truncated):
    """One game's readout.

    Args:
        ret: the sum of the rewards the environment returned (raw, before any clipping).
        length: agent steps.
        terms: each reward term's summed count (empty without a `GameReward`).
        final: the info of the game's last step (one environment's, not batched).
        terminated, truncated: how the game ended.

    Returns a dict: ``return``, ``length``, ``frames`` (emulated frames, the reset's
    included: ``episode_frame``), ``terminated``, ``truncated``, ``score``, ``stage`` and
    ``cleared`` (RAM at the end, None where the game lacks the variable; ``cleared`` as a
    bool), ``lives_lost`` (the life-loss term's sum, None without it) and ``terms``.
    """
    ram = final.get("ram", {})
    cleared = ram.get("cleared")
    return {
        "return": float(ret),
        "length": int(length),
        "frames": int(final["episode_frame"]),
        "terminated": bool(terminated),
        "truncated": bool(truncated),
        "score": _int(ram.get("score")),
        "stage": _int(ram.get("stage")),
        "cleared": None if cleared is None else bool(cleared),
        "lives_lost": _int(terms.get(LIVES_TERM)),
        "terms": {k: int(v) for k, v in terms.items()},
    }


def _int(v):
    return None if v is None else int(v)


def unbatch(infos, i):
    """Environment ``i``'s info from a gymnasium-batched info dict (``_key`` masks say which
    environments have each key)."""
    out = {}
    for key, value in infos.items():
        if key.startswith("_") or key == "final_obs":
            continue
        mask = infos.get("_" + key)
        if mask is not None and not mask[i]:
            continue
        out[key] = unbatch(value, i) if isinstance(value, dict) else value[i]
    return out


class VecReadouts:
    """Readouts for a same-step-autoreset vector env: `step` with each step's results gives
    the readouts of the games that ended on it.

    ``term_sums`` adds up each term over every step since `take_term_sums` (a trainer's
    iteration), per game: ``{game: {term: count}}`` over that game's environments, since each
    game weighs its terms its own way (a term's share of a game's reward).

    Args:
        game_of_env: each environment's game (a trainer's head index), the keys of
            ``term_sums``.
    """

    def __init__(self, game_of_env):
        self.game_of_env = [int(g) for g in game_of_env]
        self.n = len(self.game_of_env)
        self.reset()

    def reset(self):
        """Every environment starts a game (after the vector env's reset)."""
        self.ret = np.zeros(self.n)
        self.length = np.zeros(self.n, dtype=np.int64)
        self.terms = [{} for _ in range(self.n)]
        self.term_sums = {}

    def take_term_sums(self):
        sums, self.term_sums = self.term_sums, {}
        return sums

    def step(self, reward, terminated, truncated, infos):
        """Returns [(environment index, readout)] for the games that ended on this step."""
        ended = np.logical_or(terminated, truncated)
        self.ret += reward
        self.length += 1
        final = infos.get("final_info", {})
        step_terms = infos.get("reward_terms", {})
        finished = []
        for i in range(self.n):
            # An ending step's own terms are in final_info; the top level holds the reset's (0).
            terms = unbatch(final, i).get("reward_terms", {}) if ended[i] else unbatch(step_terms, i)
            acc = self.terms[i]
            sums = self.term_sums.setdefault(self.game_of_env[i], {}) if terms else None
            for k, v in terms.items():
                acc[k] = acc.get(k, 0) + int(v)
                sums[k] = sums.get(k, 0) + int(v)
            if ended[i]:
                if not infos.get("_final_info", np.zeros(self.n, bool))[i]:
                    raise ValueError("environment %d ended without a final_info: readouts need same-step autoreset" % i)
                finished.append((i, readout(ret=self.ret[i], length=self.length[i], terms=acc, final=unbatch(final, i), terminated=terminated[i], truncated=truncated[i])))
                self.ret[i] = 0.0
                self.length[i] = 0
                self.terms[i] = {}
        return finished
