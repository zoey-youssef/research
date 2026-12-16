"""The rollout's forward passes, launched once instead of kernel by kernel.

A rollout makes hundreds of passes over a few observations each. The GPU needs a fraction of a
millisecond for one and the main thread several to launch it, so the GPU idles (README.md, "Acting").
On CUDA `Acting` records a policy's pass as a CUDA graph the first time it sees a batch size and then
replays it: the same kernels on the same addresses, so the same bits, as `ActorCritic.act`'s. The
sampling stays outside the recording and draws from torch's generator as `act` does. Elsewhere the
pass runs as it is. The entropy isn't computed, nor the distribution's arguments checked: each check
waits for the GPU. A NaN or an infinity still ends the rollout with a RuntimeError, from
`torch.multinomial`'s own check. On CUDA that is an assertion on the GPU: it shows once the action is
read, and the process can't use the GPU after it.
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


class _Recorded:
    """One recording of ``fn(*inputs)``, all tensors, for inputs of these shapes."""

    def __init__(self, fn, inputs):
        self.inputs = [x.clone() for x in inputs]
        fn(*self.inputs)  # cuBLAS and cuDNN make their workspaces on first use, which can't be recorded
        torch.cuda.synchronize()
        self.graph = torch.cuda.CUDAGraph()
        with nothing_freed(), torch.cuda.graph(self.graph):
            self.outputs = fn(*self.inputs)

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

    def _pass(self, obs, done, game, *state):
        logits, values, state = self.policy(obs, state or None, done, game)
        # As torch.distributions.Categorical(logits=logits) does, to the bit.
        logp = logits - logits.logsumexp(dim=-1, keepdim=True)
        return (logits, logp, torch.softmax(logp, dim=-1), values, *(state or ()))

    def _run(self, obs, state, done, game):
        inputs = (obs, done, game, *(state or ()))
        if not self.record:
            out = self._pass(*inputs)
        else:
            # A recording reads the weights where they were. The optimizer and load_state_dict change
            # them in place; should anything move them, it is made again.
            where = [p.data_ptr() for p in (*self.policy.parameters(), *self.policy.buffers())]
            if where != self.where:
                self.recordings, self.where = {}, where
            key = tuple((x.shape, x.dtype) for x in inputs)
            if key not in self.recordings:
                self.recordings[key] = _Recorded(self._pass, inputs)
            out = self.recordings[key](inputs)
        return out[:4], out[4:] or None

    @torch.no_grad()
    def sample(self, obs, state, done, game):
        """(action, its log-probability, value, new state), as `ActorCritic.act` gives them."""
        if not self.known:
            action, logprob, _, value, _, state = self.policy.act(obs, state, done, game)
            return action, logprob, value, state
        (_, logp, probs, value), state = self._run(obs, state, done, game)
        action = torch.multinomial(probs, 1, True)
        return action.squeeze(-1), logp.gather(-1, action).squeeze(-1), value, state

    @torch.no_grad()
    def logits(self, obs, state, done, game):
        """(masked logits, new state), for a teacher."""
        if not self.known:
            logits, _, state = self.policy(obs, state, done, game)
            return logits, state
        (logits, _, _, _), state = self._run(obs, state, done, game)
        return logits, state
