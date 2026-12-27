"""../dodge/tracing.py's `agent`, with the same arguments, and beside every trace what the network gave out.

    record.py agent RUN MARK FIRST LAST STEP

OUT/sure/<set>/<seed>.npz, a row per decision: row (of the trace), logp (float16, of the allowed actions), actions (their numbers), value, reward.
tracing.py leaves a game alone that has its trace already: such a game is recorded into another OUT (README.md, `again`)."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dodge"))
import numpy as np  # noqa: E402
import torch  # noqa: E402
import tracing as T  # noqa: E402

from boss import play  # noqa: E402

now = {}
play_game, policy_of, step = play.play, play.policy_of, play.Watched.step


class Log(T.Log):
    def __init__(self):
        super().__init__()
        now["log"] = self


def listened_to(job):
    """The policy, whose every answer is noted while a game is played. Loading it asks it too; that isn't noted."""
    policy, *rest = policy_of(job)
    if not hasattr(policy, "plain"):
        policy.plain = policy.forward

        def forward(x, state, done, head):
            out = policy.plain(x, state, done, head)
            if now.get("on"):
                now["out"].append((len(now["log"].ram) - 1, torch.log_softmax(out[0][0].detach(), -1).numpy().astype(np.float32), float(out[1].reshape(-1)[0])))
            return out

        policy.forward = forward
    return (policy, *rest)


def paid(self, action):
    o = step(self, action)
    now["reward"].append(float(o[1]))
    return o


def recorded(job):
    listened_to(job)
    now.update(on=True, out=[], reward=[])
    got = play_game(job)
    now["on"] = False
    row, logp, value = zip(*now["out"])
    logp, keep = np.array(logp), np.flatnonzero(np.array(job["mask"], bool))
    if not len(row) == len(now["reward"]) == got["decisions"] or abs(np.exp(logp[:, keep]).sum(1) - 1).max() > 1e-4 or abs(sum(now["reward"]) - got["return"]) > 1e-6 * max(1, abs(got["return"])):
        raise SystemExit("the record doesn't fit the game")
    folder = "%s/sure/%s-%s" % (T.OUT, sys.argv[2], sys.argv[3])
    os.makedirs(folder, exist_ok=True)
    np.savez_compressed("%s/%d.npz" % (folder, job["seed"]), row=row, logp=logp[:, keep].astype(np.float16), actions=keep, value=np.array(value, np.float32), reward=np.array(now["reward"], np.float32))
    return got


if __name__ == "__main__":
    if sys.argv[1] != "agent":
        raise SystemExit(__doc__)
    T.Log, play.policy_of, play.play, play.Watched.step = Log, listened_to, recorded, paid
    T.main()
