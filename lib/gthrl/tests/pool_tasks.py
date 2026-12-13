"""Tasks for test_evalpool.py, importable by name in a spawned worker."""

import faulthandler
import os
import time


def die_once(arg):
    """Dies the first time (a file remembers it), then answers."""
    path, value = arg
    if not os.path.exists(path):
        open(path, "w").close()
        os._exit(9)
    return value * 2


def crash(_):
    faulthandler._sigsegv()


def die(_):
    os._exit(5)


def double(value):
    return value * 2


def slow(seconds):
    time.sleep(seconds)
    return os.getpid()


def out_of_memory(_):
    raise MemoryError


def torch_out_of_memory(_):
    import torch

    torch.empty(2**60, dtype=torch.uint8)


def wrong_shape(_):
    import torch

    torch.ones(2, 3) @ torch.ones(2, 3)


def wrong(_):
    raise ValueError("a wrong checkpoint")


def note(arg):
    path, text = arg
    with open(path, "a") as f:
        f.write(text)
    return text


def bad_start():
    os._exit(4)


def game(arg):
    """One whole evaluation game; with ``mark``, the first try dies in the middle of it."""
    import functools

    import rl_support
    import torch

    from gthrl.encoders import make_encoder
    from gthrl.evaluate import play_game
    from gthrl.policy import ActorCritic, Head

    env = rl_support.testcore_env(arg["core"], max_episode_frames=60, obs_size=(36, 36))
    if arg["mark"] and not os.path.exists(arg["mark"]):
        real, count = env.step, [0]

        def step(action):
            count[0] += 1
            if count[0] == 25:
                open(arg["mark"], "w").close()
                os._exit(9)
            return real(action)

        env.step = functools.wraps(real)(step)
    torch.manual_seed(0)
    policy = ActorCritic(make_encoder("nature", in_channels=2, obs_hw=(36, 36)), recurrent_hidden=8, heads=[Head.of("g", [a < 3 for a in range(144)])]).eval()
    try:
        return play_game(policy, env, game=0, frame_stack=2, life_loss_ends_episode=False, greedy=False, seed=arg["seed"])
    finally:
        env.close()
