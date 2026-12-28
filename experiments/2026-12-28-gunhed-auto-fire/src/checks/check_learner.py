"""The learner on the CPU (`boss.device`); the speed test runs the same on the card."""

KIND = "reference, planted fault"
WHAT = "the step of two games is the mean of the gradients that each gives alone, and one gradient for both is another; a minibatch in two halves has the gradient of one piece, and halves normalised by themselves don't; a saved and loaded run goes on bit for bit in both arms; the learning rate and the bonus are the plan's at every iteration, and a change of course begins at its frame; what is only measured changes nothing; the arms' settings are equal per frame of play; a run that begins from another network has its weights and nothing else of it; the one group learns Gunhed with the shot held, from new weights"


def run(smoke):
    from boss import device, settings, start

    assert {p: (x.learns, x.fire, x.nets) for p, x in start.PAIRS.items()} == {"held": ("gunhed", settings.HELD, {})}, start.PAIRS

    four, two, full = settings.FOUR, settings.TWO, settings.FULL
    a, b = (settings.ppo_config(full, arm) for arm in (four, two))
    assert full.frames(four) == full.frames(two) == 8192 and (a.num_minibatches, b.num_minibatches) == (4, 4) and a.update_epochs == b.update_epochs == 4
    assert abs(b.gamma**2 - a.gamma) < 1e-12 and abs((b.gamma * b.gae_lambda) ** 2 - a.gamma * a.gae_lambda) < 1e-3
    differ = {k for k in vars(a) if getattr(a, k) != getattr(b, k)}
    assert differ == {"num_steps", "gamma", "gae_lambda", "frame_stack"}, differ
    assert (a.clip_coef, a.max_grad_norm, a.clip_vloss, a.vf_coef, a.life_loss_ends_episode, a.reward_clip) == (0.1, 0.5, True, 0.5, False, None), a
    return device.run("cpu", quick=smoke)
