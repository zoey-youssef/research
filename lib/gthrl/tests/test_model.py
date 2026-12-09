import numpy as np
import pytest
import torch

from gthrl import device as devices
from gthrl.encoders import ImpalaCNN, NatureCNN, make_encoder
from gthrl.policy import MASKED, ActorCritic, Head


@pytest.mark.parametrize("kind,cls", [("nature", NatureCNN), ("impala", ImpalaCNN)])
def test_encoders_shapes(kind, cls, device):
    enc = make_encoder(kind, in_channels=4, obs_hw=(84, 84)).to(device)
    assert isinstance(enc, cls)
    out = enc(torch.randint(0, 256, (3, 4, 84, 84), dtype=torch.uint8, device=device))
    assert out.shape == (3, enc.out_dim)
    assert torch.isfinite(out).all()


def test_unknown_encoder():
    with pytest.raises(ValueError):
        make_encoder("resnet", in_channels=1, obs_hw=(84, 84))


def _policy(heads, recurrent=None, device="cpu"):
    enc = make_encoder("nature", in_channels=2, obs_hw=(36, 36))
    return ActorCritic(enc, recurrent_hidden=recurrent, heads=heads).to(device)


def test_head_refuses_empty_mask():
    with pytest.raises(ValueError):
        Head.of("x", np.zeros(8, bool))


def test_heads_must_share_action_space():
    with pytest.raises(ValueError):
        _policy([Head.of("a", np.ones(8, bool)), Head.of("b", np.ones(9, bool))])


def test_masking_and_head_routing(device):
    torch.manual_seed(0)
    mask_a = np.zeros(8, bool)
    mask_a[[0, 1]] = True
    mask_b = np.zeros(8, bool)
    mask_b[[2, 5, 7]] = True
    p = _policy([Head.of("a", mask_a), Head.of("b", mask_b)], device=device)
    obs = torch.randint(0, 256, (6, 2, 36, 36), dtype=torch.uint8, device=device)
    game = torch.tensor([0, 1, 0, 1, 1, 0], device=device)
    action, logprob, entropy, values, logits, _ = p.act(obs, None, torch.zeros(6, device=device), game)
    masks = torch.tensor(np.stack([mask_a, mask_b]), device=device)[game]
    assert masks.gather(1, action[:, None]).all(), "sampled a masked action"
    assert (logits[~masks] == MASKED).all()
    assert torch.isfinite(entropy).all() and torch.isfinite(logprob).all()
    # Each sample's outputs are its own head's.
    hidden = p.encoder(obs)
    for i, g in enumerate(game.tolist()):
        torch.testing.assert_close(values[i], p.critics[g](hidden[i]).squeeze(-1))
        torch.testing.assert_close(logits[i][masks[i]], p.actors[g](hidden[i])[masks[i]])


def test_lstm_resets_where_done(device):
    torch.manual_seed(0)
    p = _policy([Head.of("a", np.ones(8, bool))], recurrent=16, device=device)
    steps, n = 6, 3
    obs = torch.randint(0, 256, (steps * n, 2, 36, 36), dtype=torch.uint8, device=device)
    done = torch.zeros(steps, n, device=device)
    done[3, 1] = 1  # env 1's episode restarts at step 3
    state = p.initial_state(n, device)
    state = (state[0] + 0.5, state[1] - 0.5)  # a state from before the sequence
    game = torch.zeros(steps * n, dtype=torch.long, device=device)
    logits, values, _ = p(obs, state, done.reshape(-1), game)
    # Env 1 from step 3 equals a fresh run of its last three observations.
    tail = obs.reshape(steps, n, 2, 36, 36)[3:, 1]
    fresh = p.initial_state(1, device)
    l2, v2, _ = p(tail, fresh, torch.zeros(3, device=device), game[:3])
    torch.testing.assert_close(logits.reshape(steps, n, -1)[3:, 1], l2, rtol=1e-4, atol=1e-4)
    torch.testing.assert_close(values.reshape(steps, n)[3:, 1], v2, rtol=1e-4, atol=1e-4)
    # Stepping one step at a time gives the same as the whole sequence.
    s, outs = state, []
    for t in range(steps):
        lt, _, s = p(obs.reshape(steps, n, 2, 36, 36)[t], s, done[t], game[:n])
        outs.append(lt)
    torch.testing.assert_close(torch.stack(outs), logits.reshape(steps, n, -1), rtol=1e-4, atol=1e-4)


def test_device_resolution():
    assert devices.resolve("cpu").type == "cpu"
    assert devices.resolve("auto").type == devices.available()[0]
    with pytest.raises(ValueError):
        devices.resolve("tpu")
    for name in ("cuda", "mps"):
        if name not in devices.available():
            with pytest.raises(ValueError):
                devices.resolve(name)


def test_device_rng_roundtrip(device):
    state = devices.rng_state(device)
    a = torch.rand(4, device=device)
    devices.set_rng_state(device, state)
    b = torch.rand(4, device=device)
    if device != "mps":
        assert state is None  # gthrun.resume.rng_state covers the CPU's and CUDA's generators
    else:
        torch.testing.assert_close(a, b)


def test_core_equals_nn_lstm():
    """The cell-stepped core (policy._core) computes nn.LSTM's own forward (checked on the CPU,
    where nn.LSTM's backward works at batch 1 too)."""
    torch.manual_seed(0)
    p = _policy([Head.of("a", np.ones(8, bool))], recurrent=16)
    x = torch.randn(5 * 3, p.lstm.input_size)
    state = (torch.randn(1, 3, 16), torch.randn(1, 3, 16))
    out, (h, c) = p._core(x, state, torch.zeros(15))
    want, (wh, wc) = p.lstm(x.reshape(5, 3, -1), state)
    torch.testing.assert_close(out, want.reshape(15, -1))
    torch.testing.assert_close((h, c), (wh, wc))
