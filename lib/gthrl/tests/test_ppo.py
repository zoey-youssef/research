import dataclasses
import functools

import gymnasium as gym
import numpy as np
import pytest
import torch
from gtharness.vecenv import ProcessVecEnv

import rl_support
from gthrl.encoders import make_encoder
from gthrl.policy import ActorCritic, Head
from gthrl.ppo import CLEANRL_ATARI_PPO, FrameStack, PPOConfig, Teacher, Trainer, distill_kl, gae, life_lost


def test_gae_matches_the_definition():
    rng = np.random.default_rng(0)
    steps, n, gamma, lam = 7, 3, 0.9, 0.8
    rewards = torch.tensor(rng.normal(size=(steps, n)), dtype=torch.float32)
    values = torch.tensor(rng.normal(size=(steps, n)), dtype=torch.float32)
    dones = torch.tensor(rng.random((steps, n)) < 0.3, dtype=torch.float32)
    next_value = torch.tensor(rng.normal(size=n), dtype=torch.float32)
    next_done = torch.tensor([0.0, 1.0, 0.0])
    adv, ret = gae(rewards, values, dones, next_value, next_done, gamma, lam)
    # The sum of discounted TD errors up to the episode's end.
    v_after = torch.cat([values[1:], next_value[None]])
    d_after = torch.cat([dones[1:], next_done[None]])
    delta = rewards + gamma * v_after * (1 - d_after) - values
    for i in range(n):
        for t in range(steps):
            want, k = 0.0, 1.0
            for u in range(t, steps):
                want += k * delta[u, i].item()
                if d_after[u, i]:
                    break
                k *= gamma * lam
            assert adv[t, i].item() == pytest.approx(want, abs=1e-5)
    torch.testing.assert_close(ret, adv + values)


def test_distill_kl():
    t = torch.tensor([[2.0, 0.0, -1e9], [0.0, 0.0, 0.0]])
    s = torch.tensor([[2.0, 0.0, -1e9], [1.0, 0.0, -1.0]])
    kl = distill_kl(t, s, 1.0)
    assert kl[0].item() == pytest.approx(0.0, abs=1e-6)
    pt, ps = torch.softmax(t[1], -1), torch.softmax(s[1], -1)
    assert kl[1].item() == pytest.approx((pt * (pt / ps).log()).sum().item(), rel=1e-5)
    # The temperature sharpens the teacher.
    assert distill_kl(t, s, 0.5)[1] == pytest.approx(distill_kl(t, s, 1.0)[1].item())  # uniform stays uniform


def test_life_lost():
    prev = np.array([3, 3, 1, 0, 2])
    now = np.array([2, 3, 0, 0, 5])
    ended = np.array([False, False, False, False, True])
    # A life lost with lives left; the last life (0 left) ends the game itself; a reset isn't a loss.
    assert life_lost(prev, now, ended).tolist() == [True, False, False, False, False]


def test_frame_stack(device):
    fs = FrameStack(2, 3, (2, 2, 1), device)
    frame = lambda v: torch.full((2, 1, 2, 2), v, dtype=torch.uint8, device=device)  # noqa: E731
    first = fs.push(frame(1), torch.tensor([True, True], device=device))
    assert first[:, :, 0, 0].tolist() == [[1, 1, 1], [1, 1, 1]]
    fs.push(frame(2), torch.tensor([False, False], device=device))
    out = fs.push(frame(3), torch.tensor([False, True], device=device))
    assert out[:, :, 0, 0].tolist() == [[1, 2, 3], [3, 3, 3]]


def test_config_validates():
    with pytest.raises(ValueError):
        PPOConfig(**{**CLEANRL_ATARI_PPO, "reward_clip": "tanh"})


SMALL = dict(
    CLEANRL_ATARI_PPO,
    num_steps=32,
    learning_rate=2.5e-3,
    ent_coef=0.0,
    frame_stack=2,
    life_loss_ends_episode=False,
    reward_clip=None,
)
OBS = (36, 36)


def two_actions():
    mask = np.zeros(144, bool)
    mask[[0, rl_support.SHOT]] = True
    return mask


def make_envs(testcore, n, frames=48):
    factory = functools.partial(rl_support.testcore_env, testcore, max_episode_frames=frames, obs_size=OBS)
    return ProcessVecEnv([factory] * n, autoreset_mode="SameStep", copy=False, spin_wait=0.0)


def make_policy(device, recurrent=None, heads=1, stack=2):
    enc = make_encoder("nature", in_channels=stack, obs_hw=OBS)
    return ActorCritic(enc, recurrent_hidden=recurrent, heads=[Head.of("g%d" % i, two_actions()) for i in range(heads)]).to(device)


def shot_probability(policy, trainer):
    with torch.no_grad():
        logits, _, _ = policy(trainer.next_obs, policy.initial_state(trainer.n, trainer.device), torch.zeros(trainer.n, device=trainer.device), trainer.game)
    return torch.softmax(logits, -1)[:, rl_support.SHOT].mean().item()


def test_ppo_learns_to_shoot(testcore, device, tmp_path):
    torch.manual_seed(0)
    rows = []
    envs = make_envs(testcore, 4)
    try:
        policy = make_policy(device)
        trainer = Trainer(envs, policy, PPOConfig(**SMALL), device=device, game_of_env=[0] * 4, teachers=[], total_steps=4 * 32 * 12, seed=3, log=rows.append)
        trainer.train()
        assert len(rows) == 12 and rows[-1]["global_step"] == 4 * 32 * 12
        # From the random policy's 0.5. The same seed reaches a different value per platform's
        # CPU kernels: 0.887 on Windows' torch (TheaterPC), above 0.9 on macOS.
        assert shot_probability(policy, trainer) > 0.8
        finished = [e for r in rows for e in r["episodes"]]
        # 48 frames less the reset script's one.
        assert finished and {e["length"] for e in finished} == {47}
        # Raw returns (a point a frame with shot held) rise from the random policy's half.
        early, late = (np.mean([e["return"] for e in eps]) for eps in (finished[:4], finished[-4:]))
        assert late > 34 and late > early + 8
    finally:
        envs.close()


def test_recurrent_and_multi_head_run(testcore, device):
    torch.manual_seed(0)
    rows = []
    envs = make_envs(testcore, 4)
    try:
        cfg = PPOConfig(**{**SMALL, "frame_stack": 1, "num_steps": 16})
        policy = make_policy(device, recurrent=16, heads=2, stack=1)
        trainer = Trainer(envs, policy, cfg, device=device, game_of_env=[0, 1, 0, 1], teachers=[], total_steps=4 * 16 * 2, seed=1, log=rows.append)
        trainer.train()
        assert len(rows) == 2 and all(np.isfinite(r["pg_loss"]) for r in rows)
    finally:
        envs.close()


def test_distillation_pulls_toward_the_teacher(testcore, device):
    torch.manual_seed(0)
    teacher = make_policy(device)
    with torch.no_grad():  # a teacher that always plays NOOP
        teacher.actors[0].bias[0] = 20.0
    rows = []
    envs = make_envs(testcore, 4)
    try:
        cfg = PPOConfig(**{**SMALL, "learning_rate": 1e-3})
        student = make_policy(device)
        trainer = Trainer(envs, student, cfg, device=device, game_of_env=[0] * 4, teachers=[Teacher(teacher, weight=50.0, temperature=1.0, heads={0: 0})], total_steps=4 * 32 * 6, seed=2, log=rows.append)
        trainer.train()
        assert rows[-1]["distill_kl_0"] < rows[0]["distill_kl_0"]
        assert shot_probability(student, trainer) < 0.2  # the teacher outweighs the reward
    finally:
        envs.close()


def test_teacher_skips_games_it_lacks(testcore):
    envs = make_envs(testcore, 2)
    try:
        trainer = Trainer(envs, make_policy("cpu", heads=2), PPOConfig(**SMALL), device="cpu", game_of_env=[0, 1], teachers=[Teacher(make_policy("cpu"), weight=1.0, temperature=1.0, heads={1: 0})], total_steps=64, seed=0, log=lambda r: None)
        assert trainer.teacher_valid[0].tolist() == [False, True]
    finally:
        envs.close()


def test_a_run_keeps_the_tf32_setting_it_began_with(testcore, tmp_path):
    """Off unless asked for, recorded with the run, and on in a checkpoint from before it was recorded."""
    envs, seen, rows, before = make_envs(testcore, 4), [], [], torch.backends.cudnn.allow_tf32

    def made(**kw):
        tr = Trainer(envs, make_policy("cpu"), PPOConfig(**SMALL), device="cpu", game_of_env=[0] * 4, teachers=[], total_steps=512, seed=5, log=rows.append, **kw)
        update = tr._update
        tr._update = lambda *a: seen.append(torch.backends.cudnn.allow_tf32) or update(*a)
        return tr

    def goes_on(path, **kw):
        tr = made(**kw)
        tr.acting.recordings = {"made under": "the other setting"}
        tr.load(path)
        return tr.conv_tf32, not tr.acting.recordings

    try:
        for kw, on in (({}, False), ({"conv_tf32": True}, True)):
            path = str(tmp_path / ("%s.pt" % on))
            made(**kw).train(until_step=128, checkpoint_path=path, checkpoint_every=1)
            assert (seen.pop(), rows[-1]["conv_tf32"], torch.backends.cudnn.allow_tf32) == (on, on, before)
            assert goes_on(path, conv_tf32=on) == (on, False) and goes_on(path, conv_tf32=not on) == (on, True)
        old = torch.load(str(tmp_path / "False.pt"), weights_only=False)
        del old["conv_tf32"]
        torch.save(old, tmp_path / "old.pt")
        assert goes_on(str(tmp_path / "old.pt")) == (True, True)
    finally:
        envs.close()


def test_checkpoint_resume(testcore, device, tmp_path):
    ckpt = str(tmp_path / "ck.pt")
    cfg = PPOConfig(**SMALL)
    total = 4 * 32 * 4
    envs = make_envs(testcore, 4)
    try:
        torch.manual_seed(0)
        a = Trainer(envs, make_policy(device), cfg, device=device, game_of_env=[0] * 4, teachers=[], total_steps=total, seed=5, log=lambda r: None)
        a.train(until_step=total // 2, checkpoint_path=ckpt, checkpoint_every=1)
        assert a.iteration == 2
        # What a's next random draws would have been right after its last checkpoint.
        after_save = (torch.rand(4), np.random.random(), torch.rand(4, device=device))
        b = Trainer(envs, make_policy(device), cfg, device=device, game_of_env=[0] * 4, teachers=[], total_steps=total, seed=5, log=lambda r: None)
        torch.manual_seed(123)
        np.random.seed(123)
        if torch.device(device).type == "mps":
            torch.mps.manual_seed(123)
        b.load(ckpt)
        assert (b.iteration, b.global_step) == (2, total // 2)
        torch.testing.assert_close(torch.rand(4), after_save[0])
        assert np.random.random() == after_save[1]
        torch.testing.assert_close(torch.rand(4, device=device), after_save[2])
        for x, y in zip(a.policy.state_dict().values(), b.policy.state_dict().values()):
            torch.testing.assert_close(x, y)
        assert b.optimizer.state_dict()["state"].keys() == a.optimizer.state_dict()["state"].keys()
        b.train(checkpoint_path=ckpt, checkpoint_every=1)
        assert b.iteration == 4 and b.global_step == total
        assert [i["start_iteration"] for i in b.invocations] == [0, 2]
        # A different run's checkpoint is refused.
        c = Trainer(envs, make_policy(device), dataclasses.replace(cfg, gamma=0.5), device=device, game_of_env=[0] * 4, teachers=[], total_steps=total, seed=5, log=lambda r: None)
        with pytest.raises(ValueError, match="config"):
            c.load(ckpt)
    finally:
        envs.close()


def test_trainer_validates(testcore):
    envs = make_envs(testcore, 2)
    try:
        with pytest.raises(ValueError, match="game_of_env"):
            Trainer(envs, make_policy("cpu"), PPOConfig(**SMALL), device="cpu", game_of_env=[0], teachers=[], total_steps=64, seed=0, log=print)
        with pytest.raises(ValueError, match="head"):
            Trainer(envs, make_policy("cpu"), PPOConfig(**SMALL), device="cpu", game_of_env=[0, 1], teachers=[], total_steps=64, seed=0, log=print)
        with pytest.raises(ValueError, match="whole environments"):
            Trainer(envs, make_policy("cpu", recurrent=8, stack=2), PPOConfig(**SMALL), device="cpu", game_of_env=[0, 0], teachers=[], total_steps=64, seed=0, log=print)
    finally:
        envs.close()


@pytest.mark.parametrize("recurrent", [None, 16], ids=["feedforward", "lstm"])
def test_minibatches_recompute_the_rollout(testcore, device, recurrent):
    """The update's first pass over `_minibatches` (with the rollout's initial state for the
    core) reproduces the rollout's log-probs and values: a wrong slice, time order or state
    would give ratios away from 1."""
    torch.manual_seed(0)
    stack = 1 if recurrent else 2
    envs = make_envs(testcore, 4, frames=10)  # episodes end inside each 24-step rollout
    try:
        cfg = PPOConfig(**{**SMALL, "frame_stack": stack, "num_steps": 24, "num_minibatches": 2})  # 2 envs each
        policy = make_policy(device, recurrent=recurrent, heads=2, stack=stack)
        trainer = Trainer(envs, policy, cfg, device=device, game_of_env=[0, 1, 1, 0], teachers=[], total_steps=4 * 24 * 2, seed=4, log=lambda r: None)
        trainer.game_np = trainer.game.cpu().numpy()
        trainer._reset_envs()
        policy.eval()
        trainer._rollout()
        trainer._rollout()  # the second starts from a non-zero core state
        assert trainer.dones[1:].sum() > 0
        if recurrent:
            assert trainer.initial_state[0].abs().sum() > 0
        b_obs = trainer.obs.reshape(-1, *trainer.obs.shape[2:])
        b_dones, b_game = trainer.dones.reshape(-1), trainer.game.repeat(cfg.num_steps)
        seen = []
        with torch.no_grad():
            for mb, env_ids in trainer._minibatches():
                _, logprob, _, value, _, _ = policy.act(b_obs[mb], trainer._minibatch_state(env_ids), b_dones[mb], b_game[mb], trainer.actions.reshape(-1)[mb])
                torch.testing.assert_close(logprob, trainer.logprobs.reshape(-1)[mb], atol=1e-4, rtol=1e-4)
                torch.testing.assert_close(value, trainer.values.reshape(-1)[mb], atol=1e-4, rtol=1e-4)
                seen.append(mb)
        assert sorted(torch.cat(seen).tolist()) == list(range(trainer.batch_size))
    finally:
        envs.close()


class LivesVecEnv:
    """A scripted vec env (SameStep autoreset) with a ``lives`` RAM variable. Each observation
    is filled with the environment's step count. Env 0 loses a life after its 3rd step and its
    game ends after the 6th (lives 3 again in the reset game); env 1 keeps its lives."""

    num_envs = 2
    single_observation_space = gym.spaces.Box(0, 255, (*OBS, 1), np.uint8)
    single_action_space = gym.spaces.Discrete(144)

    def __init__(self):
        self.t = np.zeros(2, dtype=np.int64)

    def _lives(self):
        return np.array([3 if self.t[0] < 3 else 2, 3])

    def _out(self):
        obs = np.broadcast_to(np.minimum(self.t, 255).astype(np.uint8)[:, None, None, None], (2, *OBS, 1)).copy()
        return obs, {"ram": {"lives": self._lives(), "_lives": np.ones(2, bool)}}

    def reset(self, seed=None):
        self.t[:] = 0
        return self._out()

    def step(self, actions):
        self.t += 1
        terminated = np.array([self.t[0] == 6, False])
        final_t = self.t.copy()
        self.t[terminated] = 0
        obs, infos = self._out()
        if terminated.any():
            # Same-step autoreset: the ended game's last info.
            infos["final_info"] = {"episode_frame": final_t, "_episode_frame": terminated, "ram": {"lives": np.array([2, 3]), "_lives": terminated}, "_ram": terminated}
            infos["_final_info"] = terminated
        return obs, np.ones(2, np.float32), terminated, np.zeros(2, bool), infos

    def close(self):
        pass


@pytest.mark.parametrize("life_loss", [True, False])
def test_life_loss_ends_the_episode_for_learning(life_loss):
    torch.manual_seed(0)
    rows = []
    cfg = PPOConfig(**{**SMALL, "num_steps": 8, "num_minibatches": 2, "life_loss_ends_episode": life_loss})
    trainer = Trainer(LivesVecEnv(), make_policy("cpu"), cfg, device="cpu", game_of_env=[0, 0], teachers=[], total_steps=16, seed=0, log=rows.append)
    trainer.train()
    # dones[t] says observation t starts an episode: env 0's life ends after step 3 (index 2),
    # its game after step 6, which a reset to 3 lives doesn't count again.
    starts = [3, 6] if life_loss else [6]
    assert trainer.dones[:, 0].nonzero().flatten().tolist() == starts
    assert trainer.dones[:, 1].sum() == 0
    # The stack refills with the first frame where an episode starts for learning.
    first = trainer.obs[:, 0, :, 0, 0].tolist()
    assert first[3] == ([3, 3] if life_loss else [2, 3])
    assert first[6] == [0, 0] and first[5] == [4, 5]
    # The statistics count whole games only.
    assert [(e["env"], e["length"]) for e in rows[0]["episodes"]] == [(0, 6)]


def test_trainer_validates_teachers(testcore):
    envs = make_envs(testcore, 2)
    kw = dict(device="cpu", game_of_env=[0, 0], total_steps=64, seed=0, log=print)
    try:
        for teacher, match in (
            (Teacher(make_policy("cpu"), weight=1.0, temperature=1.0, heads={1: 0}), "game 1"),
            (Teacher(make_policy("cpu"), weight=1.0, temperature=1.0, heads={0: 1}), "head 1"),
            (Teacher(make_policy("cpu"), weight=1.0, temperature=0.0, heads={0: 0}), "temperature"),
            (Teacher(make_policy("cpu", stack=4), weight=1.0, temperature=1.0, heads={0: 0}), "observations"),
        ):
            with pytest.raises(ValueError, match=match):
                Trainer(envs, make_policy("cpu"), PPOConfig(**SMALL), teachers=[teacher], **kw)
        other = ActorCritic(make_encoder("nature", in_channels=2, obs_hw=OBS), recurrent_hidden=None, heads=[Head.of("g", np.ones(18, bool))])
        with pytest.raises(ValueError, match="actions"):
            Trainer(envs, make_policy("cpu"), PPOConfig(**SMALL), teachers=[Teacher(other, weight=1.0, temperature=1.0, heads={0: 0})], **kw)
        trainer = Trainer(envs, make_policy("cpu"), PPOConfig(**SMALL), teachers=[], **kw)
        with pytest.raises(ValueError, match="checkpoint_every"):
            trainer.train(checkpoint_path="unused.pt", checkpoint_every=0)
    finally:
        envs.close()
