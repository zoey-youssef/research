"""The learner on the CPU (`boss.device`); the speed test runs the same on the card."""

KIND = "reference, planted fault"
WHAT = "each picture is taught by its own game's teacher, whose part goes into that game's gradient before its cut; a teacher that is the student pulls with nothing; the step of two games is the mean of the gradients that each gives alone, and one gradient for both is another; a minibatch in two halves has the gradient of one piece, and halves normalised by themselves don't; a saved and loaded run goes on bit for bit in both arms; the learning rate and the bonus are the plan's at every iteration, and a change of course begins at its frame; what is only measured changes nothing, the distance to teachers that no longer pull included; from one saved state both sides are one network, optimizer and random state while their pulls are equal, and not after; the arms' settings are equal per frame of play"


def run(smoke):
    import torch
    from boss import device, settings

    four, two, full = settings.FOUR, settings.TWO, settings.FULL
    a, b = (settings.ppo_config(full, arm) for arm in (four, two))
    assert full.frames(four) == full.frames(two) == 12_288 and (a.num_minibatches, b.num_minibatches) == (4, 4) and a.update_epochs == b.update_epochs == 4
    assert abs(b.gamma**2 - a.gamma) < 1e-12 and abs((b.gamma * b.gae_lambda) ** 2 - a.gamma * a.gae_lambda) < 1e-3
    differ = {k for k in vars(a) if getattr(a, k) != getattr(b, k)}
    assert differ == {"num_steps", "gamma", "gae_lambda", "frame_stack"}, differ
    assert (a.clip_coef, a.max_grad_norm, a.clip_vloss, a.vf_coef, a.life_loss_ends_episode, a.reward_clip) == (0.1, 0.5, True, 0.5, False, None), a
    device.stored_teacher(torch.device("cpu"), settings.PROTOCOL["obs_size"])  # with the card's picture size, which `run` takes only there
    return device.run("cpu", quick=smoke)
