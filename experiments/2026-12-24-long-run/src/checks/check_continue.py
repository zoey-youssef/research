"""What a checkpoint keeps of the optimizer."""

KIND = "identity"
WHAT = "a loaded learner has the saved one's optimizer whole: every moment and step count, bit for bit (check_critic_first has the run that goes on)"


def run(smoke):
    import os
    import tempfile

    import torch
    from boss import device

    with tempfile.TemporaryDirectory() as d:
        a = device.make(torch.device("cpu"), 5, lambda row: None)
        a.train(until_step=4 * device.ENVS * device.STEPS)
        a.save(os.path.join(d, "c.pt"))
        b = device.make(torch.device("cpu"), 6, lambda row: None)
        b.seed = a.seed
        b.load(os.path.join(d, "c.pt"))
    x, y = a.optimizer.state_dict()["state"], b.optimizer.state_dict()["state"]
    assert x.keys() == y.keys() and x and all(torch.equal(x[k][n], y[k][n]) for k in x for n in x[k])
    return "%d tensors of Adam's" % len(x)
