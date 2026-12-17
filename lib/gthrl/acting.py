"""The rollout's forward passes, launched once instead of kernel by kernel.

A rollout makes hundreds of passes over a few observations each. The GPU needs a fraction of a
millisecond for one and the main thread several to launch it, so the GPU idles (README.md, "Acting").
On CUDA `Acting` records a policy's pass as a CUDA graph the first time it sees a batch size and then
replays it: the same kernels on the same addresses, so the same bits, as `ActorCritic.act`'s. The
sampling is recorded with it: `torch.multinomial` is a dozen small kernels on CUDA, and a recording
draws from torch's generator as many numbers, at the same place in its sequence, as the call does.
Elsewhere the pass runs as it is. The entropy isn't computed, nor the distribution's arguments checked:
each check waits for the GPU. A NaN or an infinity still ends the rollout with a RuntimeError, from
`torch.multinomial`'s own check. On CUDA that is an assertion on the GPU: it shows once the action is
read, and the process can't use the GPU after it.

`gthrl.overlap` records a whole step of a group, its writes into the rollout's buffers included, with
`record` and this module's pure parts (`Acting.draw`, `Acting.forward`).
"""

from __future__ import annotations

import contextlib
import gc

import torch

from .policy import ActorCritic


@contextlib.contextmanager
def nothing_freed():
    """For the time a CUDA graph is recorded. Python's garbage collector can run at any line, and destroying
    an older recording it finds then breaks the one being made ("operation failed due to a previous error during
    capture"). torch collects first only if asked to, and doesn't stop it in between.

    A recording that fails all the same raises here, with a line saying what that means, before anything keeps
    it: the run ends rather than go on with a broken one."""
    gc.collect()
    was_on = gc.isenabled()
    gc.disable()
    try:
        yield
    except Exception as e:
        e.add_note("This happened while a forward or backward pass was being recorded as a CUDA graph (lib/gthrl/README.md, \"Acting\"). Nothing was trained on it, and this process can't go on; start it again from its checkpoint.")
        raise
    finally:
        if was_on:
            gc.enable()


def record(fn, warm, pool=None):
    """``fn()`` recorded as a CUDA graph: (the graph, what ``fn`` returned). ``warm()`` runs first, with no effects
    of its own: cuBLAS and cuDNN make their workspaces on first use, which can't be recorded. Recording itself
    runs nothing and draws nothing from torch's generator. ``pool``: a memory pool shared with other recordings
    (`torch.cuda.graph_pool_handle`), safe for recordings replayed one after another on one stream whose
    results that matter outlive them in tensors of their own."""
    warm()
    torch.cuda.synchronize()
    graph = torch.cuda.CUDAGraph()
    with nothing_freed(), torch.cuda.graph(graph, pool=pool):
        out = fn()
    return graph, out


class _Recorded:
    """One recording of ``fn(*inputs)``, all tensors, for inputs of these shapes. ``warm(*inputs)`` does the same
    work as ``fn`` without drawing from torch's generator."""

    def __init__(self, fn, warm, inputs):
        self.inputs = [x.clone() for x in inputs]
        self.graph, self.outputs = record(lambda: fn(*self.inputs), lambda: warm(*self.inputs))

    def __call__(self, inputs):
        for mine, x in zip(self.inputs, inputs):
            mine.copy_(x)
        self.graph.replay()
        return self.outputs


class Acting:
    """``policy``'s passes without gradients. What the methods return is overwritten by the next call
    with the same batch size: copy it before then. A policy that isn't an `ActorCritic` (the tests'
    stand-ins) is called as it is."""

    def __init__(self, policy, device, *, record=True):
        self.policy = policy
        self.known = isinstance(policy, ActorCritic)
        self.record = record and self.known and torch.device(device).type == "cuda"
        self.recordings, self.where = {}, None

    def forward(self, obs, done, game, *state):
        """(masked logits, log-probabilities, probabilities, values, *new state), for an `ActorCritic`. No effects,
        nothing drawn: it warms a recording up."""
        logits, values, state = self.policy(obs, state or None, done, game)
        # As torch.distributions.Categorical(logits=logits) does, to the bit.
        logp = logits - logits.logsumexp(dim=-1, keepdim=True)
        return (logits, logp, torch.softmax(logp, dim=-1), values, *(state or ()))

    def _draw(self, obs, done, game, *state):
        _, logp, probs, value, *state = self.forward(obs, done, game, *state)
        action = torch.multinomial(probs, 1, True)
        return (action.squeeze(-1), logp.gather(-1, action).squeeze(-1), value, *state)

    def draw(self, obs, state, done, game):
        """(action, its log-probability, value, new state), as `ActorCritic.act` gives them, never recorded: for
        a caller that records its own."""
        if not self.known:
            action, logprob, _, value, _, state = self.policy.act(obs, state, done, game)
            return action, logprob, value, state
        out = self._draw(obs, done, game, *(state or ()))
        return out[0], out[1], out[2], tuple(out[3:]) or None

    def weights(self):
        """Where the policy's weights are: a recording reads them there."""
        return [p.data_ptr() for p in (*self.policy.parameters(), *self.policy.buffers())]

    def _run(self, kind, obs, state, done, game):
        inputs = (obs, done, game, *(state or ()))
        fn = self._draw if kind == "sample" else self.forward
        if not self.record:
            return fn(*inputs)
        # The optimizer and load_state_dict change the weights in place; should anything move them, the
        # recordings are made again.
        where = self.weights()
        if where != self.where:
            self.recordings, self.where = {}, where
        key = (kind, *((x.shape, x.dtype) for x in inputs))
        if key not in self.recordings:
            self.recordings[key] = _Recorded(fn, self.forward, inputs)
        return self.recordings[key](inputs)

    @torch.no_grad()
    def sample(self, obs, state, done, game):
        """(action, its log-probability, value, new state), as `ActorCritic.act` gives them."""
        if not self.known:
            return self.draw(obs, state, done, game)
        out = self._run("sample", obs, state, done, game)
        return out[0], out[1], out[2], tuple(out[3:]) or None

    @torch.no_grad()
    def logits(self, obs, state, done, game):
        """(masked logits, new state), for a teacher."""
        if not self.known:
            logits, _, state = self.policy(obs, state, done, game)
            return logits, state
        out = self._run("logits", obs, state, done, game)
        return out[0], tuple(out[4:]) or None
