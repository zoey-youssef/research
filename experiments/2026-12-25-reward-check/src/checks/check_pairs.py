"""Question 1's pairs by hand."""

import numpy as np

import answers

KIND = "hand-worked"
WHAT = "which of two games got farther (stage, then distance, near ties left out), and the share of pairs a reward gets right; a reward turned round gets the rest"


def run(smoke):
    stage, reach = [0, 0, 1, 0], [100, 105, 50, 200]
    better = answers.farther(stage, reach)
    assert better.astype(int).tolist() == [[0, 0, 0, 0], [0, 0, 0, 0], [1, 1, 0, 1], [1, 1, 0, 0]]
    value = np.array([1.0, 2.0, 1.5, 3.0])  # right: 2>0, 3>0, 3>1; wrong: 2>1, 2>3
    assert answers.share(answers.right(value, better), better.astype(float))["right"] == 0.6
    assert answers.share(answers.right(-value, better), better.astype(float))["right"] == 0.4
    return "5 pairs"
