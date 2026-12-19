"""`V`'s value loss (plan.md, "Settings"), through the trainer's own update."""

import os

KIND = "reference"
WHAT = "on one update of one minibatch by a trainer of V, the logged value loss is half the plain squared error worked out from the rollout; C's, on the same rollout, is the clipped one; each differs from the other's formula"


def run(smoke):
    import dataclasses

    import torch
    from gthrl.overlap import OverlapTrainer

    import games
    from checks.check_overlap import trainer

    core = os.environ.get("GUNBIRD_GAMMA_TESTCORE")
    assert core, "GUNBIRD_GAMMA_TESTCORE is unset (run.sh sets it)"
    spec = games.EnvSpec.of(games.TESTCORE, games.SMOKE_PROTOCOL, core_path=core)
    found = {}
    for arm in ("C", "V"):
        tr, envs = trainer(spec, arm, "cpu", OverlapTrainer)
        try:
            tr.cfg = dataclasses.replace(tr.cfg, update_epochs=1, num_minibatches=1)
            tr.game_np = tr.game.cpu().numpy()
            tr._reset_envs()
            tr.policy.eval()
            tr._rollout()
            stored = tr.values.reshape(-1).clone()
            with torch.no_grad():
                dict(tr.policy.named_parameters())["critics.0.bias"].add_(0.3)  # so that new and old values differ by more than the clip
                flat = lambda t: t.reshape(-1, *t.shape[2:])  # noqa: E731
                new = tr.policy.act(flat(tr.obs), None, flat(tr.dones), tr.game.repeat(tr.cfg.num_steps), flat(tr.actions))[3].reshape(-1)
            returns = stored + torch.linspace(-3, 3, len(stored))
            tr.optimizer.param_groups[0]["lr"] = 0.0
            stats = tr._update((returns - stored).reshape(tr.values.shape), returns.reshape(tr.values.shape))
            plain = 0.5 * ((new - returns) ** 2).mean()
            clipped = 0.5 * torch.max((new - returns) ** 2, (stored + (new - stored).clamp(-0.1, 0.1) - returns) ** 2).mean()
            found[arm] = (float(stats["v_loss"]), float(plain), float(clipped))
        finally:
            envs.close()
    for arm, (got, plain, clipped) in found.items():
        assert abs(plain - clipped) > 1e-3 * plain, "the two losses can't be told apart: %s" % (found,)
        want = plain if arm == "V" else clipped
        assert abs(got - want) < 1e-4 * want, (arm, found[arm])
    return "V %.4f (plain), C %.4f (clipped)" % (found["V"][0], found["C"][0])
