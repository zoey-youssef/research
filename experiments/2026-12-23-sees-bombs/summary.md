# Does the agent see its bombs, and does it care?

In plain words. The numbers with their intervals are in [results.md](results.md), the rules in [plan.md](plan.md).

**The bombs are in the picture and the network notices them, but they hardly change how often it presses the bomb. The bigger problem came out beside that: on average the agents press the bomb on about half of all steps, in danger or not. An untrained network does the same.**

## Could a person count the bombs in the agent's picture?

Yes. Left the game, right what the agent gets, below the corner with 0, 1, 2 and 3 bombs.

![The game's picture, the network's picture, and the icons' corner at 0 to 3 bombs](figures/as-seen.png)

## Does it act differently when only the icons change?

Hardly. I took 944 moments of stage 1, set the bomb count in the game's memory and had the game draw the picture again. Only the icons changed.

| Agent | Presses the bomb, 3 shown | 0 shown |
|---|---|---|
| `C-seed1` | 56% of steps | 51% |
| `LR-seed1` | 57% | 55% |
| `later+pull-pair1` | 49% | 50% |
| `later+pull-pair2` | 51% | 51% |
| `later-pair1` | 50% | 51% |

With 0 bombs the button does nothing. In the 46 moments where the ship was about to be hit, a bomb saved it 98% of the time with 3 left, and never with 0.

Single moments do move, some up and some down, and more than when the same pixels change in another corner. So the icons reach the decision. The two agents from before the boss practice press slightly less with none left, 2 to 4 points; that's far too little to matter. The three from after it show no clear direction.

**By the rules I set beforehand this counts as "can't tell", not as "no link".** The method first had to show that the bomb action reacts to something it must react to, and I had picked moving the ship. That changed the bomb action even less than the icons did. So the ship was a weak test for this button. The pressing is half on average, but it varies a lot from moment to moment (for `LR-seed1` mostly between 23% and 84%), for reasons I didn't find.

## Is the count still inside the network?

Yes, though weaker at the end. A simple read-out gets the count right in 88% of cases from the picture and in 55% to 57% from the network's last layer. Guessing gives 25%, an untrained network's last layer 42%.

The agent also expects a little less from the game when it has no bombs left, which is the right direction.

## Your maps

Yellow is where a small change would move the output most; the blue box is the bomb icons. Columns: the picture; `C-seed1`'s bomb action and its expectation; the same two for `later+pull-pair1`; the untrained network's bomb action.

![On the way calm, on the way in danger, at the boss calm](figures/saliency-1.png)
![At the boss in danger, with no bombs left, on the last ship](figures/saliency-2.png)

The trained agents look at the icons more than at most places, the untrained one doesn't. So the map alone would have said "it's looking at the bombs". You were right that this proves little: it looks, and still presses just as often.

## What may be behind it

This part came after the first results, from stored games and logs, so it's a lead and not a test.

- **Bombs are gone almost at once.** After a bomb the button does nothing for about 2 seconds. Once it works again, the next one is typically gone within two or three steps (a step is 1/15 of a second), about as fast as random pressing would do it. None was kept for a full second ([how I measured it](analysis/bomb-delay.md)).
- **You keep them.** At the boss you had a bomb ready 99% of the time, the agents 5% to 7%. It isn't quite a fair comparison: you came to the boss with 2.8 bombs on average, they started there with 2.2.
- **The share rose to half during the reward training.** Right after imitating you, two runs pressed on about 0.2% and 1% of steps. At 2 million steps it was 2% to 3%, at 3 million 20% to 34%, and from 5 million on about half. All 12 runs I could check at 10 million steps were near half.
- **One likely cause** is the bonus for trying things out. Half of the possible actions hold the bomb, so that bonus pulls toward pressing half the time. It isn't proven: dropping bombs early may also simply pay in the short run.

The start rests on only two runs. The later numbers are one played game per run and point, plus one run's network watching 13 of your games ([all of them](analysis/bomb-over-training.md)).

## What this points to

- **Not the picture.** Shrinking it less wouldn't fix this.
- **Probably the training.** Pressing with no bomb left costs nothing, and saving is hardly ever tried.

Two small things to try, neither with a penalty or a counter:

1. **A much smaller try-things-out bonus for the bomb alone,** starting from the network that imitates you. Against it: the button can get stuck at never or always. If pressing still climbs to half, the bonus wasn't the cause.
2. **Decide about the bomb once a second instead of 15 times.** Then saving is one choice, not 15 in a row. Against it: a bomb can come up to a second too late.

Only starting low is not enough: both runs above started low and still ended at half.

Limits: only 46 moments were dangerous, 6 of them on the way. It's stage 1 only, with five agents that come from two starting ones.
