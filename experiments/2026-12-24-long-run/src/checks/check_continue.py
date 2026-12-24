"""A run that goes on from a checkpoint is the run it would have been, but for the held rate."""

KIND = "identity"
WHAT = "a learner loaded from a finished run's checkpoint has the losses, rates and weights, bit for bit, of the one that went on in the same process; with the rate held, those of one whose optimizer was given the held rate by hand; the full run holds the rate its stored runs used last, and Adam's steps go on counting"


def adam():
    """Adam's state comes back whole: moments and step counts."""
    import os
    import tempfile

    import torch
    from boss import device

    with tempfile.TemporaryDirectory() as d:
        a = device.make(torch.device("cpu"), 5, lambda row: None)
        a.train(until_step=4 * device.ENVS * device.STEPS)
        a.save(os.path.join(d, "c.pt"))
        b = device.make(torch.device("cpu"), 6, lambda row: None, hold_from=4 * device.ENVS * device.STEPS)
        b.seed = a.seed
        b.load(os.path.join(d, "c.pt"))
    x, y = a.optimizer.state_dict()["state"], b.optimizer.state_dict()["state"]
    assert x.keys() == y.keys() and x and all(torch.equal(x[k][n], y[k][n]) for k in x for n in x[k])
    return len(x)


def run(smoke):
    import torch
    from boss import device, learner, settings

    f, batch = settings.FULL, device.ENVS * device.STEPS
    said = device.goes_on(torch.device("cpu"))
    held = learner.held_rate(f.hold_from, f.batch, f.schedule_steps // f.batch, settings.LEARNING_RATE)
    assert held == 0.00010001535941019865, held  # what both stored runs logged at iteration 977
    try:
        device.make(torch.device("cpu"), 4, lambda row: None, hold_from=batch + 1)
    except ValueError:
        pass
    else:
        raise AssertionError("a hold from inside an iteration was taken")
    return "%s; %d tensors of Adam's; the held rate is %.5g" % (said, adam(), held)
