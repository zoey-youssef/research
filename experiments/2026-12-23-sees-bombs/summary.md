# Does the agent see its bombs, and does it care?

In plain words. The numbers with their intervals are in [results.md](results.md), the rules in [plan.md](plan.md).

**The bombs are in the picture and the network notices them, but they hardly change how often it presses the bomb. The bigger problem came out beside that: the agents press the bomb on about half of all steps, in danger or not. An untrained network does the same.**

## Could a person count the bombs in the agent's picture?

Yes. Left the game, right what the agent gets, below the corner with 0, 1, 2 and 3 bombs.

![The game's picture, the network's picture, and the icons' corner at 0 to 3 bombs](figures/as-seen.png)

## Does it act differently when only the icons change?

Hardly. I took 944 moments of stage 1, set the bomb count in the game's memory and had the game draw the picture again. Only the icons changed.

| Agent | Presses the bomb, 3 shown | 0 shown |
|---|---|---|
| `C-seed1` | 56% of steps | 52% |
| `LR-seed1` | 57% | 55% |
| `later+pull-pair1` | 49% | 49% |
| `later+pull-pair2` | 51% | 51% |
| `later-pair1` | 50% | 51% |

With 0 bombs the button does nothing. In the 46 moments where the ship was about to be hit, a bomb saved it 98% of the time with 3 left, and never with 0.

Single moments do move, some up and some down, and more than when the same pixels change in another corner. So the icons reach the decision, but not as "I have none left, so don't press".

**By the rules I set beforehand this counts as "can't tell", not as "no link".** The method first had to show that the bomb action reacts to something it must react to, and I had picked moving the ship. That changed the bomb action even less than the icons did. The bomb action follows nothing I tried in a sensible way, so it says little about the icons alone.

## Is the count still inside the network?

Yes, though weaker at the end. A simple read-out gets the count right in 88% of cases from the picture and in 55% to 57% from the network's last layer. Guessing gives 25%, an untrained network's last layer 42%.

The agent also expects a little less from the game when it has no bombs left, which is the right direction.

## Your maps

Yellow is where a small change would move the output most; the blue box is the bomb icons. Columns: the picture; `C-seed1`'s bomb action and its expectation; the same two for `later+pull-pair1`; the untrained network's bomb action.

![On the way calm, on the way in danger, at the boss calm](figures/saliency-1.png)
![At the boss in danger, with no bombs left, on the last ship](figures/saliency-2.png)

The trained agents look at the icons more than at most places, the untrained one doesn't. So the map alone would have said "it's looking at the bombs". You were right that this proves little: it looks, and still presses just as often.

## What this points to

- **Not the picture.** Shrinking it less wouldn't fix this.
- **Probably the training or the reward.** The reward pays nothing for a bomb kept, and pressing without one costs nothing. That is my reading, not something this check tested.
- **The next question is wider than the count:** why hasn't the bomb button been learned at all?

Limits: only 46 moments were dangerous, 6 of them on the way. It's stage 1 only, with five agents that come from two starting ones.
