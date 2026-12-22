"""The learner on the CPU: only the critic moves at first, a saved run goes on as it was, and the pull reaches only the steps it should."""

import numpy as np

from checks import training

KIND = "reference"
WHAT = "the critic-first iterations leave the policy as it was, bit for bit; a saved and loaded learner goes on as the saved one; a step that isn't pulled adds nothing to the loss, one that is counts as much as when all are; the critic's error near a clear"


def pull():
    import torch
    from boss import device, settings
    from gthrl.ppo import distill_kl

    tr = device.make(torch.device("cpu"), 3, lambda row: None)
    tr.train(until_step=3 * device.ENVS * device.STEPS)
    tr.teacher_weight = [0.5]
    tr.policy.eval()
    adv, ret, _ = tr._rollout()
    n = device.ENVS * device.STEPS
    mb, base = torch.arange(n), tr._batch(adv, ret)
    with torch.no_grad():  # the teacher has another opinion than the student
        base["tlogits"][0].copy_(torch.randn_like(base["tlogits"][0]))
    kls = distill_kl(base["tlogits"][0], tr.policy(base["obs"], None, base["dones"], base["game"])[0], 1.0).detach()
    first = lambda on: tr._loss({**base, "tvalid": [on]}, mb, None)[0].item()  # noqa: E731
    none, on = first(torch.zeros(n, dtype=torch.bool)), torch.arange(n) % 3 == 0
    for which in (on, torch.ones(n, dtype=torch.bool)):
        assert np.isclose(first(which) - none, 0.5 * float(kls[which].sum()) / n, rtol=1e-3, atol=1e-6), (first(which) - none, 0.5 * float(kls[which].sum()) / n)
    assert tr.teacher_weight == [0.5]
    # What the batch lets through is what the environments said, a step late: the observation's own flag.
    said = np.zeros((device.STEPS, device.ENVS), dtype=bool)
    act, flags = tr._act, []

    def spy(g, step):
        said[step, tr.envs.slices[g]] = tr.readouts.parts[g].pull
        flags.append(tr.readouts.parts[g].pull.copy())
        act(g, step)

    tr._act = spy
    for g in tr.envs.groups:
        g.said, step_wait = [], g.step_wait
        g.step_wait = lambda g=g, step_wait=step_wait: (lambda out: (g.said.append(out[4]["pull"]), out)[1])(step_wait())
    adv, ret, _ = tr._rollout()
    got = tr._batch(adv, ret)["tvalid"][0].reshape(device.STEPS, device.ENVS).numpy()
    for g, sl in zip(tr.envs.groups, tr.envs.slices):
        assert np.array_equal(got[1:, sl], np.stack(g.said[:-1]) > 0), "a step's flag isn't that of its observation"
    assert 0 < got.mean() < 1 and settings.PULL == 0.5
    return int(on.sum())


def error():
    from boss.learner import AROUND, critic_error

    t = np.zeros((128, 2))
    r, v, d = t.copy(), t.copy(), t.copy()
    r[100, 0], r[20, 1], d[10, 1] = 60.0, 9.0, 1  # the second's game began at step 10
    v[:, 0], v[:, 1] = 1.0, 3.0
    got = critic_error(r, t, v, d)
    want = (AROUND * 1.0 + 11 * 3.0) / (AROUND + 11)
    assert np.isclose(got["value_off_clear"], want) and got["value_off"] == 2.0 and got["clear_steps"] == 2 and got["reward_max"] == 60.0, (got, want)
    r[:] = 7.9
    assert critic_error(r, t, v, d)["value_off_clear"] is None


def run(smoke):
    if training.skips():
        return training.SKIPPED
    from boss import device

    said = device.run("cpu")
    n = pull()
    error()
    return "%s; %d of 64 steps pulled" % (said, n)
