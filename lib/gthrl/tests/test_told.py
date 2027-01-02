"""A policy whose encoder is told its game (`gthrl.squares.Squares`) in PPO: each environment's own game reaches it in
the rollout, the update and the test games (README.md, "Squares and a game token")."""

import functools

import numpy as np
import pytest
import rl_support
import torch
from gtharness.vecenv import ProcessVecEnv

from gthrl import details, overlap
from gthrl.encoders import make_encoder
from gthrl.evaluate import play_game
from gthrl.policy import ActorCritic, Head
from gthrl.ppo import CLEANRL_ATARI_PPO, PPOConfig, Teacher, Trainer

OBS = (36, 36)
GAMES = [0, 2, 1, 0]
HEADS = pytest.mark.parametrize("heads", [None, 1], ids=["a head each", "one head"])


def config(**kw):
    return PPOConfig(**{**CLEANRL_ATARI_PPO, "num_steps": 16, "num_minibatches": 2, "life_loss_ends_episode": False, "reward_clip": None, "frame_stack": 2, **kw})


def factory(testcore, **kw):
    return functools.partial(rl_support.testcore_env, testcore, max_episode_frames=23, obs_size=OBS, **kw)


def make(cls, testcore, policy, device, *, games=GAMES, factories=None, cfg=None, updates=3, log=lambda row: None, **kw):
    factories, cfg = factories or [factory(testcore)] * len(games), cfg or config()
    vec = lambda f: ProcessVecEnv(f, autoreset_mode="SameStep", copy=False, spin_wait=0.0)  # noqa: E731
    half = len(games) // 2
    envs = vec(factories) if cls is Trainer else overlap.EnvGroups([vec(factories[:half]), vec(factories[half:])])
    try:
        return cls(envs, policy.to(device), cfg, device=device, game_of_env=games, teachers=kw.pop("teachers", []), total_steps=updates * len(games) * cfg.num_steps, seed=3, log=log, **kw)
    except BaseException:
        envs.close()
        raise


def close(a, b):
    return torch.allclose(a, b, rtol=1e-4, atol=1e-4)


@HEADS
def test_the_policy_hands_its_encoder_the_game(heads, device):
    p = rl_support.squares(2, OBS, games=3, heads=heads).to(device)
    obs = torch.randint(0, 256, (6, 2, *OBS), dtype=torch.uint8, device=device)
    done, game = torch.zeros(6, device=device), torch.tensor([0, 1, 2, 2, 1, 0], device=device)
    with torch.no_grad():
        logits, values, _ = p(obs, None, done, game)
        features = p.encoder(obs, game)
        for i, g in enumerate(game.tolist()):
            k = g if heads is None else 0
            assert close(values[i], p.critics[k](features[i]).squeeze(-1)) and close(logits[i], p.actors[k](features[i]))
        assert not close(logits, p(obs, None, done, (game + 1) % 3)[0])


def test_games_can_share_heads_without_being_told(device):
    """``head_of_game`` with an ordinary encoder: games 0 and 2 have one head, game 1 the other."""
    torch.manual_seed(0)
    encoder = make_encoder("nature", in_channels=2, obs_hw=OBS)
    masks = np.eye(2, 144, dtype=bool) + np.eye(2, 144, 5, dtype=bool)
    p = ActorCritic(encoder, recurrent_hidden=None, heads=[Head.of("a", masks[0]), Head.of("b", masks[1])], head_of_game=(0, 1, 0)).to(device)
    plain = ActorCritic(encoder, recurrent_hidden=None, heads=[Head.of("a", masks[0]), Head.of("b", masks[1])]).to(device)
    plain.load_state_dict(p.state_dict())  # no weight or name differs
    obs, done = torch.randint(0, 256, (3, 2, *OBS), dtype=torch.uint8, device=device), torch.zeros(3, device=device)
    got, want = p(obs, None, done, torch.tensor([0, 1, 2], device=device)), plain(obs, None, done, torch.tensor([0, 1, 0], device=device))
    assert torch.equal(got[0], want[0]) and torch.equal(got[1], want[1]) and p.n_games == 3


def test_wrong_numbers_of_games_are_refused(testcore):
    encoder, head = rl_support.squares(2, OBS, games=3, heads=1).encoder, Head.of("x", np.ones(144, bool))
    with pytest.raises(ValueError, match="made for 3 games and the policy for 1"):
        ActorCritic(encoder, recurrent_hidden=None, heads=[head])
    for wrong in ((0, 2, 0), (0, 0, 0), (0, 1, -1)):
        with pytest.raises(ValueError, match="must name each of the 2 heads"):
            ActorCritic(encoder, recurrent_hidden=None, heads=[head] * 2, head_of_game=wrong)
    with pytest.raises(ValueError, match="names a game or head the policy lacks"):
        make(Trainer, testcore, rl_support.squares(2, OBS, games=3, heads=1), "cpu", games=[0, 3])


@HEADS
@pytest.mark.parametrize("cls", [Trainer, overlap.OverlapTrainer])
def test_each_environments_game_reaches_the_rollout_and_the_update(cls, heads, testcore, device):
    """What the rollout stored is the network's answer for each environment's own game and no other, a teacher's too,
    and the update's first look at it gives ratios of 1."""
    teacher = rl_support.squares(2, OBS, games=3, heads=heads, seed=1).to(device)
    tr = make(cls, testcore, rl_support.squares(2, OBS, games=3, heads=heads), device, teachers=[Teacher(teacher, 1.0, 1.0, {0: 1, 1: 2, 2: 0})])
    try:
        tr.game_np = tr.game.cpu().numpy()
        tr._reset_envs()
        adv, ret, _ = tr._rollout()
        obs, t = tr.obs.flatten(0, 1), tr.cfg.num_steps
        with torch.no_grad():
            ask = lambda net, games: net(obs, None, torch.zeros(len(obs), device=device), torch.tensor(games * t, device=device))  # noqa: E731
            right, wrong = ask(tr.policy, GAMES), ask(tr.policy, [1, 0, 2, 1])
            assert close(right[1], tr.values.flatten()) and not close(wrong[1], tr.values.flatten())
            assert close(ask(teacher, [1, 0, 2, 1])[0], tr.teacher_logits[0].flatten(0, 1))
        b = tr._batch(adv, ret)
        for mb, envs in tr._minibatches():
            assert close(tr._loss(b, mb, envs)[2], torch.ones(len(mb), device=device))
        b["game"] = (b["game"] + 1) % 3
        assert not close(tr._loss(b, mb, envs)[2], torch.ones(len(mb), device=device))
    finally:
        tr.envs.close()


@pytest.mark.parametrize("recurrent", [None, 16], ids=["stack", "lstm"])
def test_a_training(recurrent, testcore, device, tmp_path):
    """Every weight moves but the vectors of a game that nobody plays, and the checkpoint brings them back."""
    path, games = str(tmp_path / "ck.pt"), [0, 2, 2, 0]
    policy = lambda: rl_support.squares(2, OBS, games=3, heads=1, recurrent_hidden=recurrent)  # noqa: E731
    tr = make(overlap.OverlapTrainer, testcore, policy(), device, games=games, updates=2)
    try:
        start = [p.detach().clone() for p in tr.policy.parameters()]
        tr.train(checkpoint_path=path, checkpoint_every=1)
        for (name, p), was in zip(tr.policy.named_parameters(), start, strict=True):
            moved = (p != was).flatten(1).any(1) if p.dim() > 1 else (p != was).any()[None]
            assert p.isfinite().all() and (moved.tolist() == [True, False, True] if name in ("encoder.token", "encoder.vector") else moved.any()), name
        end = [p.detach().clone() for p in tr.policy.parameters()]
    finally:
        tr.envs.close()
    again = make(overlap.OverlapTrainer, testcore, policy(), device, games=games, updates=2)
    try:
        again.load(path)
        assert all(torch.equal(a, b) for a, b in zip(again.policy.parameters(), end, strict=True))
    finally:
        again.envs.close()


def test_it_learns_what_only_the_games_number_tells(testcore, device):
    """Two games with the same pictures and one head: shooting pays in one and costs in the other."""
    mask = np.zeros(144, bool)
    mask[[0, rl_support.SHOT]] = True
    games, rewards = [0, 1, 0, 1], (None, rl_support.score_drop)
    factories = [factory(testcore, **({} if rewards[g] is None else {"reward": rewards[g]})) for g in games]
    cfg = config(num_steps=32, learning_rate=2.5e-3, ent_coef=0.0)
    tr = make(overlap.OverlapTrainer, testcore, rl_support.squares(2, OBS, games=2, heads=1, mask=mask), device, games=games, factories=factories, cfg=cfg, updates=40)
    try:
        tr.train()
        with torch.no_grad():
            obs = tr.obs.flatten(0, 1)[:64]
            shoots = [torch.softmax(tr.policy(obs, None, torch.zeros(64, device=device), torch.full((64,), g, device=device))[0], -1)[:, rl_support.SHOT].mean().item() for g in (0, 1)]
        assert shoots[0] > 0.8 and shoots[1] < 0.2, shoots
    finally:
        tr.envs.close()


def test_a_test_game_is_played_as_its_own_game(testcore):
    policy, seen = rl_support.squares(2, OBS, games=3, heads=1).eval(), []
    policy.encoder.register_forward_pre_hook(lambda _, args: seen.append(args[1].tolist()))
    for game in (2, 0):
        env = factory(testcore)()
        try:
            play_game(policy, env, game=game, frame_stack=2, life_loss_ends_episode=False, greedy=False, seed=1)
        finally:
            env.close()
        assert seen and all(g == [game] for g in seen)
        seen.clear()


def test_dead_units_of_an_encoder_that_is_told_its_game(testcore):
    """`Squares` has no ReLU to look at; one that has is looked at with each observation's game."""

    class Told(torch.nn.Module):
        takes_game, games, out_dim = True, 3, 3

        def __init__(self):
            super().__init__()
            self.w, self.relu, self.seen, self.pictures = torch.nn.Parameter(torch.eye(3)), torch.nn.ReLU(), [], []

        def forward(self, x, game):
            self.seen.append(game)
            self.pictures.append(x[:, 0, 0, 0])
            return self.relu(self.w[game] - 0.5 + 0 * x.float().mean((1, 2, 3))[:, None])

    encoder = Told()
    _, dead = details.dead_units(encoder, torch.zeros(100, 2, *OBS, dtype=torch.uint8), torch.tensor([0, 2] * 50))
    assert dead.tolist() == [1] and [len(g) for g in encoder.seen] == [64, 36]
    policy = ActorCritic(encoder, recurrent_hidden=None, heads=[Head.of("x", np.ones(144, bool))], head_of_game=(0, 0, 0))
    tr = make(Trainer, testcore, policy, "cpu", updates=16)
    try:
        tr.train()
        assert set(tr.details["dead_units"]) == {"relu"}
        for env in range(tr.n):  # pictures that say which environment they are from
            tr.obs[:, env] = env
        encoder.seen, encoder.pictures = [], []
        look = details.Details(tr, tr.before)
        look.minibatches = [torch.zeros(3)]
        look.tensors(torch.zeros(1), torch.zeros(1))
        envs = torch.cat(encoder.pictures).tolist()
        assert set(envs) == set(range(tr.n)) and torch.cat(encoder.seen).tolist() == [GAMES[e] for e in envs]
    finally:
        tr.envs.close()
