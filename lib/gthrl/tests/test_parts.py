"""The update's minibatches learned in parts (`Trainer(pass_size=...)`; README.md, "Learning in parts")."""

import numpy as np
import pytest
import rl_support
import test_told
import torch
from rl_support import off

from gthrl.encoders import make_encoder
from gthrl.overlap import OverlapTrainer
from gthrl.policy import ActorCritic, Head
from gthrl.ppo import Teacher, Trainer

OBS, GAMES = test_told.OBS, test_told.GAMES


def policy(kind, seed=0):
    if kind.startswith("squares"):
        return rl_support.squares(2, OBS, games=3, heads=1, recurrent_hidden=16 if kind == "squares-lstm" else None, seed=seed)
    torch.manual_seed(seed)
    return ActorCritic(make_encoder("nature", in_channels=2, obs_hw=OBS), recurrent_hidden=16 if kind == "lstm" else None, heads=[Head.of(str(k), np.ones(144, bool)) for k in range(3)])


def trainer(testcore, device, kind, cls=OverlapTrainer, **kw):
    # Two teachers, neither of which knows every game: a part has another share of their decisions than the whole.
    teachers = [Teacher(policy(kind, 1).to(device), 3.0, 1.0, {1: 0, 2: 2}), Teacher(policy(kind, 2).to(device), 2.0, 0.5, {0: 1})]
    cfg = test_told.config(num_minibatches=kw.pop("num_minibatches", 1), norm_adv=kw.pop("norm_adv", True))
    return test_told.make(cls, testcore, policy(kind), device, teachers=teachers, cfg=cfg, **kw)


@pytest.mark.parametrize("norm_adv", [True, False])
@pytest.mark.parametrize("kind, sizes", [("stack", (40, 16, 7)), ("squares", (40, 16, 7)), ("lstm", (16, 35, 50)), ("squares-lstm", (35,))])
def test_the_parts_gradients_add_up_to_the_wholes(kind, sizes, norm_adv, testcore, device):
    """Every weight's gradient and every number for the log, also where the parts aren't of one size: 64 decisions of 4
    environments in parts of 40 and 24, of 7, or of 1, 2 or 3 environments."""
    tr = trainer(testcore, device, kind, norm_adv=norm_adv)
    try:
        tr.game_np = tr.game.cpu().numpy()
        tr._reset_envs()
        tr._rollout()
        b = tr._batch(*tr._rollout()[:2])  # the second begins with a core state that isn't zero
        with torch.no_grad():  # away from the rollout's weights, or the ratios are 1 and the clips never act
            for p in tr.policy.parameters():
                p.add_(0.02 * torch.randn_like(p))
        (mb, envs), = tr._minibatches()

        def learned(size):
            tr.pass_size, seen = size, []
            hook = tr.policy.encoder.register_forward_pre_hook(lambda _, args: seen.append(len(args[0])))
            tr.optimizer.zero_grad()
            parts = tr._gradient(b, mb, envs)
            hook.remove()
            return [None if p.grad is None else p.grad.cpu().clone() for p in tr.policy.parameters()], {k: float(v) for k, v in parts.items()}, seen

        want, logged, seen = learned(None)
        assert seen == [64] and {"distill_kl_0", "distill_kl_1", "pg_loss", "approx_kl"} <= logged.keys()
        assert learned(64)[2] == [64]  # no larger than a part: whole
        for size in sizes:
            got, parts, seen = learned(size)
            assert sum(seen) == 64 and max(seen) <= size and len(seen) > 1, seen
            for (name, _), x, y in zip(tr.policy.named_parameters(), got, want, strict=True):
                assert (x is None) == (y is None) and (y is None or off(x, y) < 1e-4), (size, name)
            assert parts == pytest.approx(logged, rel=1e-4, abs=1e-6)
        assert tr.cfg.norm_adv == norm_adv
    finally:
        tr.envs.close()


@pytest.mark.parametrize("cls", [Trainer, OverlapTrainer])
@pytest.mark.parametrize("kind", ["squares", "lstm"])
def test_a_training_in_parts(kind, cls, testcore, device, tmp_path):
    """Close to the training in one pass after an update, logged, and a resume may take another size."""
    def train(size, **kw):
        rows = []
        tr = trainer(testcore, device, kind, cls, num_minibatches=2, updates=2, pass_size=size, log=rows.append)
        try:
            if "load" in kw:
                tr.load(kw.pop("load"))
            tr.train(**kw)
            return [p.detach().cpu().clone() for p in tr.policy.parameters()], rows
        finally:
            tr.envs.close()

    path = str(tmp_path / "ck.pt")
    whole, _ = train(None, until_step=64)
    parts, rows = train(16, until_step=64, checkpoint_path=path, checkpoint_every=1)
    assert [r["pass_size"] for r in rows] == [16]
    for x, y in zip(parts, whole, strict=True):
        assert off(x, y) < 1e-2
    _, rows = train(None, load=path)
    assert [(r["iteration"], r["pass_size"]) for r in rows] == [(2, None)]


def test_wrong_sizes_are_refused(testcore):
    for kind, size in (("stack", 0), ("lstm", 15)):
        with pytest.raises(ValueError, match="pass_size must be at least"):
            trainer(testcore, "cpu", kind, pass_size=size)
