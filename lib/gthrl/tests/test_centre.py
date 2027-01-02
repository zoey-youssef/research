"""gthrl.centre.Centre: pictures less a mean picture, over one spread (README.md, "Centred pictures")."""

import copy

import numpy as np
import pytest
import test_told
import torch

from gthrl import fused
from gthrl.centre import Centre
from gthrl.encoders import Attention, Conv, Norm, Project, Staged, make_encoder
from gthrl.overlap import OverlapTrainer
from gthrl.policy import ActorCritic, Head
from gthrl.ppo import Trainer
from gthrl.squares import Squares

HW, CHANNELS = test_told.OBS, 2
KINDS = ("nature", "impala", "staged", "squares")


def encoder(kind, seed=0):
    torch.manual_seed(seed)
    if kind == "squares":
        return Squares(CHANNELS, HW, square=12, width=16, blocks=1, head_width=8, games=1, own_vectors=True)
    if kind == "staged":
        return Staged(CHANNELS, HW, stages=[Conv(4), Conv(4), Conv(4), Project(8), Attention(8, 2, 16, "gelu", "layer", "learned"), Norm("layer")], out_dim=16)
    return make_encoder(kind, in_channels=CHANNELS, obs_hw=HW)


def centred(kind, seed=0):
    e = encoder(kind, seed)
    e.centre = Centre(CHANNELS, HW)
    e.centre.measure(pictures(20))
    return e


def policy(e):
    return ActorCritic(e, recurrent_hidden=None, heads=[Head.of("x", np.ones(144, bool))])


def pictures(n, seed=1):
    """Pictures that are mostly alike, as a game's are: a fixed one and a little that changes."""
    dice = torch.Generator().manual_seed(seed)
    still = torch.randint(0, 200, (CHANNELS, *HW), generator=torch.Generator().manual_seed(9))
    return (still + torch.randint(0, 20, (n, CHANNELS, *HW), generator=dice)).to(torch.uint8)


def answer(e, x):
    return e(x, torch.zeros(len(x), dtype=torch.long, device=x.device)) if getattr(e, "takes_game", False) else e(x)


def test_it_is_its_formula(device):
    x = pictures(20)
    c = Centre(CHANNELS, HW).to(device)
    c.measure(x.to(device))
    of = x.numpy().astype(np.float64) / 255
    mean = of.mean(0)
    spread = np.sqrt(((of - mean) ** 2).mean())
    assert np.allclose(c.mean.cpu(), mean, atol=1e-7) and abs(float(c.spread) - spread) < 1e-7
    got = c(x.to(device))
    assert got.dtype == torch.float32 and np.allclose(got.cpu(), (of - mean) / spread, atol=1e-4)
    assert not list(c.parameters()) and not got.requires_grad


@pytest.mark.parametrize("kind", KINDS)
def test_every_encoder_takes_it(kind, device):
    """Off is the division by 255 and no new name in the state; on, the first layer gets `Centre`'s numbers."""
    plain, on, x = encoder(kind).to(device), centred(kind).to(device), pictures(3, seed=2).to(device)
    assert plain.centre is None and not any("centre" in k for k in plain.state_dict())
    assert {k for k in on.state_dict()} - {k for k in plain.state_dict()} == {"centre.mean", "centre.spread"}

    def first(e):
        seen = []
        layer = next(m for m in e.modules() if isinstance(m, (torch.nn.Conv2d, torch.nn.Linear)))
        hook = layer.register_forward_pre_hook(lambda _, args: seen.append(args[0].detach().clone()))
        out = answer(e, x)
        hook.remove()
        return seen[0], out

    def as_cells(v):
        n, c, h, w = v.shape
        return v.reshape(n, c, h // 12, 12, w // 12, 12).permute(0, 2, 4, 1, 3, 5).reshape(n, -1, c * 144) if kind == "squares" else v

    (a, before), (b, after) = first(plain), first(on)
    assert torch.equal(a, as_cells(x.float() / 255.0)) and torch.equal(b, as_cells(on.centre(x)))
    assert not torch.allclose(before, after)
    # a mean of 0 over a spread of 1 is the division alone: nothing else differs
    on.centre.mean.zero_(), on.centre.spread.fill_(1.0)
    assert torch.equal(answer(on, x), before)


def test_the_state_carries_it(device):
    e, x = centred("squares"), pictures(3, seed=2).to(device)
    fresh = encoder("squares", seed=5)
    fresh.centre = Centre(CHANNELS, HW)
    with pytest.raises(RuntimeError, match="isn't measured"):
        answer(fresh, x.cpu())
    for other in (fresh, copy.deepcopy(e)):
        other.load_state_dict(e.state_dict())
        assert torch.equal(answer(other.to(device), x), answer(copy.deepcopy(e).to(device), x))
    with pytest.raises(RuntimeError, match="Unexpected key"):
        encoder("squares").load_state_dict(e.state_dict())
    with pytest.raises(RuntimeError, match="Missing key"):
        centred("squares").load_state_dict(encoder("squares").state_dict())
    blank = Centre(CHANNELS, HW)
    blank.load_state_dict(Centre(CHANNELS, HW).state_dict())  # one that was never measured stays so
    assert not blank.ready


@pytest.mark.parametrize("cls", [Trainer, OverlapTrainer])
@pytest.mark.parametrize("kind", ["squares", "staged"])
def test_a_training_keeps_it_and_resumes_with_it(kind, cls, testcore, device, tmp_path):
    """The rollout and the update see the same pictures (ratios of 1 at the first look), training changes neither number,
    and a checkpoint brings both back."""
    path = str(tmp_path / "ck.pt")
    tr = test_told.make(cls, testcore, policy(centred(kind)), device, games=[0] * 4)
    try:
        was = [b.clone() for b in tr.policy.encoder.centre.buffers()]
        tr.game_np = tr.game.cpu().numpy()
        tr._reset_envs()
        b = tr._batch(*tr._rollout()[:2])
        _, now, _ = tr._loss(b, torch.arange(tr.batch_size, device=device), None)
        assert abs(float(now["approx_kl"])) < 1e-5
        tr.train()
        assert all(torch.equal(x, y) for x, y in zip(was, tr.policy.encoder.centre.buffers(), strict=True))
        tr.save(path)
    finally:
        tr.envs.close()
    again = encoder(kind, seed=4)
    again.centre = Centre(CHANNELS, HW)
    two = test_told.make(cls, testcore, policy(again), device, games=[0] * 4)
    try:
        two.load(path)
        x = pictures(3, seed=2).to(device)
        assert torch.equal(answer(two.policy.encoder, x), answer(tr.policy.encoder, x))
    finally:
        two.envs.close()


def test_wrong_pictures_are_refused():
    c = Centre(CHANNELS, HW)
    for wrong in (pictures(1), pictures(4).float(), pictures(4)[:, :1], pictures(4)[0]):
        with pytest.raises(ValueError, match="must be uint8"):
            c.measure(wrong)
    for n in (2, 3, 4, 128):  # at 3 and 128 the mean is off by a rounding error
        with pytest.raises(ValueError, match="all the same"):
            c.measure(pictures(1).repeat(n, 1, 1, 1))
    assert not c.ready


def test_our_kernels_refuse_it():
    """Also when the centre comes after the trainer: acting would centre the pictures and the update wouldn't."""
    f = object.__new__(fused.Fused)  # making one needs CUDA
    f.encoder = encoder("impala")
    with f.used():
        pass
    f.encoder.centre = Centre(CHANNELS, HW)
    with pytest.raises(ValueError, match="don't take the mean picture away"), f.used():
        pass
    if torch.cuda.is_available():
        with pytest.raises(ValueError, match="don't take the mean picture away"):
            fused.Fused(centred("impala").to("cuda"), (CHANNELS, *HW), "cuda")
