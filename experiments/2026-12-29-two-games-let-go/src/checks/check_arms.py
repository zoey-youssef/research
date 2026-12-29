"""Both arms on the made-up game (`boss.same`), and the order of the pictures in the network's input."""

import numpy as np

KIND = "reference, planted fault"
GAME = "toy-back"
WHAT = "the same buttons through both arms give the same memory, pictures, pay and counts after every 4 frames of whole made-up games; another button in one arm is noticed; the trainer's stack holds the pictures of now and 2, 4 and 6 frames ago, oldest first, and a game's first picture fills it; a last ship lost inside 4 frames still gets all 4 played and counted, in both arms"


def stacks(arm, seed, blocks):
    """The network's input after every 4 frames, as `gthrl.ppo.FrameStack` makes it, and [the emulator's own picture after every piece]."""
    import torch
    from gthrl.ppo import FrameStack

    from boss import env, settings

    spec, a = env.Spec.of(GAME, settings.TOY_PROTOCOL), settings.ARMS[arm]
    e, alone, rng = env.make_training(spec, arm), env.base(spec), np.random.default_rng(seed)
    h, w, c = e.observation_space.shape
    stack, new = FrameStack(1, a.stack, (h, w, c), torch.device("cpu")), lambda obs, first: stack.push(torch.from_numpy(np.array(obs)).permute(2, 0, 1)[None], torch.tensor([first])).numpy()[0].copy()  # noqa: E731
    obs, _ = e.reset(seed=seed)
    single, _ = alone.reset(seed=seed)
    out, pieces = [new(obs, True)], [single]
    for _ in range(blocks):
        action = int(rng.integers(8))
        for _ in range(settings.UNIT // a.every):
            obs, _, over, _, _ = e.step(action)
            x = new(obs, False)
        for _ in range(settings.UNIT // settings.PIECE):
            pieces.append(np.array(alone.step(action)[0]))
        if over:
            break
        out.append(x)
    return out, pieces


def ends(seed):
    """[(the frame since the start at which the emulator says that a random game is over, {arm: the frame at which its environment ends it})]: one game with a button per 4 frames."""
    from boss import env, settings

    spec, out = env.Spec.of(GAME, settings.TOY_PROTOCOL), {}
    for name in ("alone", *(a.name for a in settings.RATES)):
        rng, e, over, played = np.random.default_rng(seed), env.base(spec) if name == "alone" else env.make_training(spec, name), False, 0
        _, info = e.reset(seed=seed)
        began, each = info["episode_frame"], settings.PIECE if name == "alone" else settings.ARMS[name].every
        while not over:
            if played % settings.UNIT == 0:
                action = int(rng.integers(8))
            _, _, over, cut, info = e.step(action)
            played += each
            if cut:
                return None
        out[name] = info["episode_frame"] - began
    return out


def run(smoke):
    from boss import env, same, settings

    spec = env.Spec.of(GAME, settings.TOY_PROTOCOL)
    got = same.play(spec, range(4 if smoke else 12), 600)
    assert not got["differences"] and got["ended"] >= 4 and got["paid"] > 0, got
    planted = same.play(spec, [0], 200, wrong_at=20)
    assert planted["differences"] and planted["differences"][0][1] >= 20, planted
    found = [x for x in map(ends, range(100, 112 if smoke else 140)) if x]
    inside = [x for x in found if x["alone"] % 4 == 2]
    assert inside and len(inside) < len(found), found
    assert all(x["four"] == x["two"] == -(-x["alone"] // 4) * 4 for x in found), found
    seen = 0
    for seed in range(3):
        (four, pieces), (two, _) = stacks("four", seed, 60), stacks("two", seed, 60)
        assert len(four) == len(two) > 10
        for k, (x, y) in enumerate(zip(four, two)):
            now = 2 * k
            want = np.concatenate([pieces[max(0, now - back)].transpose(2, 0, 1) for back in (3, 2, 1, 0)])
            assert x.shape == (12, *want.shape[1:]) and np.array_equal(x, want) and np.array_equal(y, want), (seed, k)
            seen += 1
        assert not np.array_equal(four[5], four[6])
    return "%d games and %d comparisons without a difference; %d stacks picture by picture; %d of %d games lost inside 4 frames" % (got["games"], got["compared"], seen, len(inside), len(found))
