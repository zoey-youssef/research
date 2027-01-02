# gthrl

Reinforcement learning on the harness's games: PPO adapted from CleanRL's `ppo_atari.py`
(plan decision D9), with a shallow (Nature) or deep residual (IMPALA) CNN encoder, an optional
LSTM core, distillation from teacher policies, and one head per game over the harness's shared
action space. Environments run in the harness's `ProcessVecEnv`; memory caps and checkpoints
come from `lib/gthrun`.

Like `lib/gthrun`, it pins its dependencies (it uses gthrun's venv: same `requirements.txt`),
so the repo's stdlib-only rule for `tools/` doesn't apply.

## Use

An experiment imports it through gthrun's bootstrap (lib/gthrun/README.md, "Use"), which puts
`lib/` on `sys.path`; its plan declares `uses_lib: [gthrl, gthrun]`.

```python
import functools
from gtharness.rewards import score_delta
from gtharness.vecenv import ProcessVecEnv
from gthrl import device, envs
from gthrl.encoders import make_encoder
from gthrl.policy import ActorCritic, Head
from gthrl.ppo import CLEANRL_ATARI_PPO, PPOConfig, Trainer

dev = device.resolve("mps")                       # or "cuda", "cpu", "auto"
factory = functools.partial(envs.retro_env, "atari-pong", data_dir, rom_dir,
                            reward=score_delta, **envs.CLEANRL_ATARI)
venv = ProcessVecEnv([factory] * 8, autoreset_mode="SameStep", copy=False, spin_wait=0.002)
head = Head.of("atari-pong", envs.atari_minimal_mask(envs.game_config("atari-pong")))
cfg = PPOConfig(**CLEANRL_ATARI_PPO)
policy = ActorCritic(make_encoder("nature", in_channels=cfg.frame_stack, obs_hw=(84, 84)),
                     recurrent_hidden=None, heads=[head]).to(dev)
trainer = Trainer(venv, policy, cfg, device=dev, game_of_env=[0] * 8, teachers=[],
                  total_steps=10_000_000, seed=1, log=print)
trainer.train(checkpoint_path="ckpt.pt", checkpoint_every=50, guard=memory_guard)
```

`train_atari.py` is that loop as a script for one Atari game (CleanRL's protocol), with the
memory guard, a JSONL curve, a summary and `--resume`; `check.sh --mps` runs it on Pong.

| Module | What it gives |
|---|---|
| `clips` | `write_clip` / `write_game_clip`: a `.gthrec` recording's last seconds as an H.264 MP4 at the core's resolution, cropped and upright; `upright` |
| `device` | `resolve` a named device (or `"auto"`: CUDA, MPS, CPU) and refuse one the machine lacks; `describe` it; the MPS generator's state, which `gthrun.resume.rng_state` leaves out |
| `encoders` | `NatureCNN` (DQN's, CleanRL's), `ImpalaCNN` (Espeholt et al. 2018: three conv + max-pool + two residual block stages), `make_encoder(kind, in_channels=, obs_hw=)`; `Staged`: an encoder from a list of stages, IMPALA's and attention blocks ("Stages") |
| `squares` | `Squares`: a transformer without convolutions over squares of the picture, told its game by a token ("Squares and a game token") |
| `centre` | `Centre`: an encoder's pictures less a fixed mean picture, over one spread, for runs that ask for it ("Centred pictures") |
| `policy` | `ActorCritic`: encoder, optional LSTM core (CleanRL's ppo_atari_lstm.py), one actor and critic per game (`Head`: a name and an action mask), or shared by games (`head_of_game`); hands the game on to an encoder that is told it |
| `envs` | `retro_env` (a picklable `RetroEnv` factory, every protocol choice required; `record=` records each episode), `CLEANRL_ATARI`, `FireOnReset`, the masks `atari_minimal_mask` and `distinct_actions_mask`, `game_config` |
| `readouts` | `readout` (one game's score, stage, cleared, lives lost, frames and each reward term's sum, from RAM and `info["reward_terms"]`), `VecReadouts` (the same per environment of a same-step-autoreset vector env, plus per-iteration term sums per game) |
| `rewards` | `ScoreRiseReward`: +1 for a step that scores, whatever the points, -1 for one that loses a life (which wins over everything else in the step), +1 per stage cleared, with the weights as arguments; a `GameReward` subclass, so the harness's counts and `info["reward_terms"]` stay |
| `evaluate` | `evaluate` (a checkpoint plays one game per seed on the CPU, optionally recorded), `play_game`, `summarize` (per-run rates and means), `EvalProcess` (a spawned CPU process that runs evaluations beside training) |
| `demos` | A person's recordings as training data: the labels' rules (`step_actions`, `find_episodes`, `step_rewards`) and the reader `DemoSet`; `export_demos.py` writes a set ("Demonstrations") |
| `turns` | `Turns`: runs that share a GPU update one at a time ("Taking turns") |
| `fused`, `attention` | the encoder's update in CUDA kernels of our own: IMPALA's stages ("The encoder's kernels") and attention ("The attention block's kernels"); `nvrtc` compiles them at run time |
| `strikers`, `samurai`, `psikyo`, `strikers_look` | Strikers 1945 and Samurai Aces for an experiment's training code: the boss and the scroll read from the game's scripts, each game's entry (`strikers.game`, `samurai.game`), what the two share (`psikyo`), and the checks on the real games ("Psikyo's games") |
| `speed/` | `attention.py`: what an encoder with attention costs in an update and when acting, with PyTorch's kernels, ours and recordings; `squares.py`: what `Squares` costs beside `impala`; `profile_run.py`: where N runs' time and memory go; `share.py`: how many fit and each one's GPU memory cap ("Profiling a run"); `count_runs.py`: how many to start ("How many runs"); `precision.py`: the precision audit ("Precision"); `kernel_coverage.py`: how much of the card's time runs in our kernels ("How much is ours") |
| `ppo` | `PPOConfig` (every hyperparameter required; `CLEANRL_ATARI_PPO`), `Teacher`, `Trainer`, and the pieces it tests on their own: `gae`, `distill_kl`, `life_lost`, `FrameStack` |

## Design

```mermaid
flowchart LR
  subgraph procs["ProcessVecEnv (one process per env)"]
    E["RetroEnv + FireOnReset<br/>frameskip, max-pool, no-ops,<br/>grey, resize (harness)"]
  end
  E -- "uint8 obs (shared memory),<br/>raw reward, ended, RAM info" --> T
  subgraph T["Trainer (main process)"]
    S["FrameStack on the device"] --> P["ActorCritic<br/>encoder → LSTM? → head[game]"]
    L["life loss (RAM lives),<br/>reward sign clip"] --> G["GAE, PPO update,<br/>teacher KL"]
    P --> G
  end
  P -- "actions" --> E
```

- **Shared action space, heads per game.** Every harness game has the same flat actions
  (`Discrete(144)`: 9 directions x 16 button-slot combinations, the harness's docs/actions.md).
  One encoder and core serve every game, and each game has its own actor and critic (reward
  scales differ), with a mask over the 144 actions: an Atari game's minimal set
  (`atari_minimal_mask`, what CleanRL's agents play) or every action that presses only the
  game's mapped slots (`distinct_actions_mask`: the rest repeat one of them). `game_of_env`
  gives each environment's game, which is its head, unless `ActorCritic(head_of_game=...)` lets games share
  heads. Masked logits are -1e9, not -inf, so the entropy stays finite.
- **No RAM in the policy's input.** Game RAM reaches the trainer only as `info["ram"]`, read
  for life loss and the readouts; observations are frames only.
- **What runs where.** The harness does frameskip, the max over the last two frames, no-op
  starts, sticky actions, grey and resizing (`retro_env`'s arguments). `FireOnReset` is the
  only wrapper, applied as CleanRL does: where the minimal action set starts NOOP, FIRE
  (`cleanrl_fire_on_reset`), pressing the minimal set's actions 1 and 2 (Pong's FIRE and
  RIGHT). Frame stacking, life loss as an episode end and reward clipping are the
  trainer's (`PPOConfig.frame_stack`, `life_loss_ends_episode`, `reward_clip`), so the
  environments report whole games and raw scores, which the episode statistics record.
- **Distillation.** A `Teacher` is a frozen policy, a weight, a temperature and a map from the
  student's game indices to its heads. During the rollout each teacher sees the same stacked
  observations (with its own LSTM state) and its logits are stored; the update adds `weight *
  KL(softmax(teacher / T) || student)` averaged over the environments of the games it covers.
  The student acts, so PPO's data stays on-policy (as in kickstarting, Schmitt et al. 2018).
  The weight is a number or a `LinearDecay` over the run's agent steps, read at the start of each
  iteration and logged (`distill_weight_<k>`); once it is 0 the teacher isn't run, and the
  update is plain PPO's.
- **The overlapped rollout** (`overlap.py`). `OverlapTrainer` steps the environments in groups
  (`make_groups`), so one group steps while the policy acts for another; on TheaterPC that is
  faster than `Trainer`'s lockstep. The buffers, the update and the checkpoints are `Trainer`'s.
  torch's generator is drawn from once per group, so the two don't play the same games from
  the same seed.
- **Required arguments.** The encoder, the recurrent core (`recurrent_hidden=None` is a
  choice), the number of environments, `spin_wait`, the device, every PPO hyperparameter and
  every environment protocol choice have no defaults. `CLEANRL_ATARI` and `CLEANRL_ATARI_PPO`
  spell CleanRL's values out once.
- **Own encoders.** gthrl has its own Nature and IMPALA CNNs rather than importing
  `lib/gthbaselines`, which wraps GPL code and keeps it apart.

### What differs from CleanRL

| CleanRL ppo_atari.py | gthrl | Why |
|---|---|---|
| gym `NoFrameskip-v4` + wrappers in each env | the harness's `RetroEnv` (ALE core) + `FireOnReset`; stacking, life loss and clipping in the trainer | the harness is the environment for every game; raw returns stay visible |
| on life loss, `EpisodicLifeEnv`'s reset steps NOOP, then `FireResetEnv` presses the minimal set's actions 1 and 2 | the episode ends for GAE, the LSTM and the frame stack only; no extra steps | the game goes on; Pong has no lives (ALE's `lives()` is 0), so the Pong check is unaffected |
| gym's `SyncVectorEnv`/`AsyncVectorEnv` | `ProcessVecEnv`, same-step autoreset (the terminal step returns the next episode's first frame, as gym 0.26's vector envs did for CleanRL) | the harness's vector env, shared memory |
| one policy, one game | heads per game, masks over 144 actions | multi-game training; Pong's mask is its minimal set, so the Pong policy has CleanRL's 6 actions |
| statistics `.item()` per minibatch | summed on the device, read once per update | each `.item()` synchronises the GPU |
| truncation treated as termination | the same | kept |

## Frames nobody sees

With frame skip 4 and max-pool a step uses its last two frames, so `envs.retro_env` has the core not draw the first
two, for the games the harness lists as looking and playing the same that way (its docs/libretro.md, "Hidden frames";
Gunbird is one, the Atari games aren't). A recorded episode draws everything, which a recording needs. It is
automatic, since it changes nothing a policy or a reward sees; `hide_unseen_frames=False` turns it off. On the Mac it
took a Gunbird step from 1,069 to 957 CPU-microseconds (the harness's docs/performance.md).

## Acting

`acting.py` makes a rollout's forward passes, 256 an iteration over 8 observations each in the Gunbird
runs. Launched kernel by kernel they took two thirds of a rollout on TheaterPC while the GPU was 94% idle;
copying frames to the GPU and actions back took 2%. On CUDA a pass is recorded once as a CUDA graph and
replayed, for the policy and for the teachers.

- **The sampling is recorded too.** `torch.multinomial` is about a dozen small kernels on CUDA (its checks
  for NaN and for rows that sum to 0, an exponential draw, a division and an argmax). A recording draws as many
  numbers from torch's generator, at the same place in its sequence, as the call (`tests/test_acting.py`).

- **Same bits** as `ActorCritic.act`: actions, log-probabilities, values, states and what is drawn from
  torch's generator (`tests/test_acting.py`, after weight changes too). So it has no setting. To compare
  by hand, set `record` to False on the trainer's `acting` and each of its `teaching` before training.
- **That holds where it was tested.** A new kind of machine (another GPU, driver or PyTorch build, a rented
  one included) must pass `check.sh --cuda` before its first run: these tests are part of it.
- **What it returns is overwritten by the next call** of the same batch size; the trainers copy it into
  the rollout's buffers at once.
- **Weights may change in place** (the optimizer, `load_state_dict`). If they move, it records again.
- **One upload a step.** With the groups of `overlap.py`, a step's frames, rewards and ended flags go to the GPU in one copy from
  pinned memory that the main thread doesn't wait for (`device.Upload`), so reading the action back is the step's only wait.
  Four ordinary copies each waited until the GPU had done everything before them, and beside another run's update such a
  wait can cost a time slice: with two stack-kick runs on TheaterPC a rollout went from 1.65 to 1.21 s and the two from 1,479
  to 1,715 steps/s in all; one run alone gained 1%. The same bits. The copy lands in the same GPU memory every time, so
  what `Upload` returns is overwritten by its next call. It keeps where each array goes, and the views on both sides,
  from call to call: working them out took about half of its 215 microseconds a call on TheaterPC.
- **A group's step is recorded whole.** On CUDA `OverlapTrainer` records each group's two halves of a step as CUDA graphs:
  what follows the games' answer (the rewards into the buffers, the start flags, the frame stack) and what leads to the next
  action (the observation and flags into the buffers, the policy's pass and its sampling, each teacher's pass, the LSTM
  states, the values, actions and log-probabilities into the buffers). A step is then one upload, two replays and the
  action read back, where it was about thirty launches. Everything they touch stays in place:
  the frame stack is pushed in place, and the row of the buffers is a counter on the GPU, `g_row`, that the first half
  moves on. Before each rollout the trainer looks where all of it is (weights, buffers, states, stacks) and records again
  if anything moved, and after every new start of the games (each `train` call, a resume included), which makes new
  stacks; the uploads' memory is in the recordings' keys. The rollout's end, the bootstrap value and GAE
  (about 800 small kernels, 33 ms a rollout on TheaterPC), is a third recording, whose advantages and returns are copied out.
  With the sampling's recording and `Upload`'s kept layout, on TheaterPC (2026-12-17, two rounds in alternating order,
  `--take-turns --encoder-kernels fused`, from the speed work's checkpoints): one stack-kick run went from 1,185 and 1,174
  to 1,282 and 1,278 steps/s, one lstm-kick run from 1,109 and 1,105 to 1,190 and 1,191, two stack-kick runs from 1,727 and
  1,716 to 1,922 and 1,910 in all. A rollout took 0.91 s alone and 1.21 s beside a second run, now 0.77 and 0.89, of which
  0.49 is waiting for the games: they are now the larger part. GPU memory held is 0.02 GB more. The recordings share one memory pool. The same bits
  as the same work launched op by op, which is what runs where nothing is recorded (`tests/test_acting.py`, a rollout
  with and without). Under `speed/profile_run.py` the spans "policy forward", "teacher forward" and "frame stack" are
  then only in the first pass; the replays' time is in "act: the rest" and "finish: the rest".
- **When it records:** at the first pass of each shape in a process, so in a run's first iteration and again after
  a resume; the same holds for the core's update below. Python's garbage collector is off meanwhile: an older
  recording it frees in that moment breaks the new one. A recording that fails ends the run, with nothing trained on it.

## The core's update

The update steps the LSTM over the rollout's 128 steps, forward and backward. Launched step by step that
left the GPU half idle (an lstm-kick update took 2.8 s on TheaterPC, a stack-kick one 1.8). On CUDA
`unroll.py` records both passes as CUDA graphs the first time a minibatch's shape is seen and replays
them: the output, the core's gradients and the one handed back to the encoder are the same bits
(`tests/test_unroll.py`), so it has no setting either; the trainer's `core.record` turns it off by hand.
Weights may change in place, as in "Acting".

The same tests train whole runs with both kinds of recording and with neither, on CUDA at the runs' size (16 x
128 steps, hidden size 256): a fading teacher, and a checkpoint loaded over live recordings. Weights, Adam's
state, the log and the random numbers are the same bits. Their encoder has no max-pool, whose backward on CUDA
doesn't repeat to the bit even without recordings.

## TF32

On CUDA PyTorch by default lets convolutions round their inputs to TF32, about 3 decimal digits where fp32 has 7
(matrix products have a switch of their own, which is off). On TheaterPC that is slower: the IMPALA encoder's forward
and backward on made-up frames of Gunbird's size take 1,394 ms without it and 1,708 with it (16 minibatches of 512),
for a gradient that differs by 0.009%.

- **Off unless a run asks for it:** `Trainer(..., conv_tf32=False)`, and the same for phase 1's `kickstart.Imitation`.
  torch's own switch is the whole process's, so it is set while they train and put back afterwards.
- **What it covers:** `Trainer.train` (the rollout's acting and the updates) and `Imitation.step` (one update). Everything
  else a run computes has the process's default, TF32 on: an experiment's own passes between those calls, such as
  picking phase 1's best update on held-out recordings and judging it, and the evaluator. So a run recorded as
  `conv_tf32: false` may still choose its phase 1 weights and be evaluated with TF32; that changes rounding only.
- **A run keeps the setting it began with.** The checkpoint and each iteration's log row (phase 1: each update's) have it
  as `conv_tf32`, and `load` goes on with the checkpoint's, whatever the constructor was given. A checkpoint from before
  it was recorded was trained with TF32 on. Phase 1 and PPO are two trainers: an experiment that wants TF32 gives it to both.
- **A new seed for a finished experiment:** one whose runs began before the setting existed trained with TF32 on, but its
  code doesn't name it, so a new run of it now gets it off. To match its older seeds, pass `conv_tf32=True` to both trainers.
- `profile_run.py --conv-tf32 on` measures PPO with it, from any checkpoint, and with `--demos` phase 1 too.

## Stages

`encoders.Staged(in_channels, obs_hw, stages=[...], out_dim=...)` builds an encoder from a list of stages, so that
attention can be tried at any depth of the convolutions. No architecture is chosen here: the list is the experiment's.

```python
from gthrl.encoders import Attention, Conv, Norm, Project, Staged

encoder = Staged(12, (160, 112), out_dim=256, stages=[
    Conv(16), Conv(32), Conv(32),          # IMPALA's three stages: a 20 x 14 grid of 32 channels
    Project(64),                           # a linear layer on each cell
    Attention(width=64, heads=4, mlp=128, activation="gelu", norm="layer", position="learned"),
    Attention(width=64, heads=4, mlp=128, activation="gelu", norm="layer", position="none"),
    Norm("layer"),
])
```

| Stage | What it is | Works on |
|---|---|---|
| `Conv(channels)` | IMPALA's stage: a 3x3 convolution, a 3x3 max-pool with stride 2, two residual blocks | the grid [B, C, H, W], which it halves (rounding up) |
| `Project(width)` | a linear layer on each cell | the cells [B, H * W, C] |
| `Attention(width, heads, mlp, activation, norm, position)` | a pre-norm block (`encoders.Block`): `x += position`, `x += out(attention(qkv(norm(x))))`, `x += fc1(activation(fc0(norm(x))))` | the cells |
| `Norm(kind)` | each cell's channels normalized | the cells |

- **Every field is required.** `activation`: `"gelu"` or `"relu"`. `norm`: `"layer"` (PyTorch's LayerNorm) or `"rms"`
  (`x / sqrt(mean(x^2) + eps)` times a learned gain, written out in `encoders.Rms`); both with `eps` 1e-5. `position`,
  what a block adds to its input: `"learned"` (a vector per cell, drawn at 0.02), `"sine"` (fixed sines and cosines of
  the cell's row in the first half of the channels and of its column in the second) or `"none"`. Attention alone
  can't tell cells apart by place, so the first block of a run of them wants a position and the others usually
  `"none"`. A block needs its `width` from the stage before; where it differs, `Staged` raises and names `Project`.
- **Any order.** Where a `Conv` follows cells, or cells follow a grid, `trunk` gets an adapter without parameters
  (`_Cells`, `_Grid`), so a convolution stage can also come after attention.
- **The ending is IMPALA's:** everything flattened, a ReLU, a linear layer to `out_dim`, a ReLU. Attention's output
  goes through that ReLU as a `Conv` stage's does.
- **`impala` is unchanged.** `ImpalaCNN` is `Staged` with three `Conv` stages: the same modules under the same
  names, made in the same order, so a seed gives the same weights, an old checkpoint loads, and features and
  gradients are the same bits (`tests/test_staged.py`, against a copy of the class as it was).
- **Initialization** of the new layers is PyTorch's default. Nothing starts as the identity: an experiment that
  wants a block to start as "no change" zeroes `out` and `fc1` itself.
- **Not here:** positions relative to something in the picture (the ship), which need a second input, and a learned
  bias on the attention scores by the cells' offset.
- **Tested** (`tests/test_staged.py`): each norm, position and activation against the formulas in fp64 and by finite
  differences, on the CPU, MPS and CUDA; the stage orders; and a short PPO training with a mixed encoder.

## Squares and a game token

`squares.Squares` is a transformer without convolutions that is told which game it sees, to be compared with
`impala`. It can copy teachers, and `ppo` trains it from reward, though as it is
it has learned only a made-up task so far, and no real game ("almost blind" below). Acting records it as it does the others. Our kernels
don't take it yet: `encoder_kernels="fused"` raises.

```python
from gthrl.squares import Squares

net = Squares(12, (160, 112), square=8, width=128, blocks=4, head_width=16, games=3, own_vectors=True)
features = net(frames, game)              # uint8 [N, 12, 160, 112] and int64 [N] -> [N, 128] (net.out_dim)
net(frames, game, scale_game=other)       # the token of one game, the scales and shifts of another
```

In a policy it is an encoder like the others, and each environment's entry in `game_of_env` is the game it is told:

```python
policy = ActorCritic(net, recurrent_hidden=None, heads=[head], head_of_game=(0, 0, 0))     # three games, one head
policy = ActorCritic(net, recurrent_hidden=None, heads=[head_a, head_b, head_c])           # or a head each
trainer = OverlapTrainer(envs, policy, cfg, game_of_env=[0] * 16 + [1] * 4 + [2] * 4, ...)
```

- **Where the game goes:** `ActorCritic` passes it on to any encoder with `takes_game = True`, so it reaches the rollout (recorded
  on CUDA too), the update, the value after the rollout, a teacher (the game that its `heads` names) and the test games
  (`evaluate`'s `game`). An encoder without it is called with the frames alone, as before.
- **One head or several:** with one head for all games the token and the game's vector are all that tells them apart. That is a
  choice of the experiment: `head_of_game` has to spell it out, and names every game.
- **The numbers of games must agree:** a `Squares` for 3 games in a policy for another number raises when it is made, since
  a wrong number can't be seen on a GPU. An agent that will meet more games later is made for all of them at once; the
  vectors of a game nobody has played yet get no gradient.

```mermaid
flowchart LR
  F["frames [N, C, H, W]"] --> S["squares, each one<br/>linear layer + position"]
  T["the game's token"] --> B
  S --> B["blocks"]
  V["the game's vector,<br/>length 1"] -->|"scales and shifts<br/>both norms"| B
  B --> R["the token's state,<br/>LayerNorm"] --> O["features [N, width]"]
```

- **The game enters twice:** as the token, whose final state is all that is read out, and through a second vector of
  `game_vector` numbers that scales and shifts both normalizations of every block (`ScaledBlock`). `scale_game` hands
  the second path another game, to see what a wrong one does on each.
- **`own_vectors=False`** has the same paths and one token and vector for all games, so it isn't told anything: the
  comparison that shows whether being told helps. A seed gives both kinds the same other weights: the vectors are
  drawn last, and the shared pair is the first game's.
- **Squares:** the picture must divide evenly; 160 x 112 gives 20 x 14 = 280 at 8 pixels and 10 x 7 = 70 at 16. Anything
  else is refused, not padded or cropped, so no bullet at an edge is lost unseen. A square holds all stacked frames
  and colours (12 x 8 x 8 = 768 numbers).
- **Size:** 993,632 weights as above, of which a game's own are 160 (128 + 32).
- **The blocks are `encoders.Block`'s** layers: pre-norm, GELU, and a hidden layer 4 times the width, the ratio of ViT
  ([[dosovitskiy2021image]], Table 1). Positions are learned, one vector a square, added once: kinds of position barely
  differed there, and adding them at every layer changed little ([[dosovitskiy2021image#C11]]).
- **The game's vector has length 1** whatever its weights are, as limiting it helped a network over 80 tasks
  ([[hansen2024tdmpc2#C6]], where the length is at most 1).
- **The last normalization** is a plain LayerNorm on the token: in pre-norm blocks the sum of all blocks' outputs is
  never normalized otherwise, and the heads would see its size grow. No ReLU follows, unlike `impala`'s features.
- **Initialization:** PyTorch's default for the linear layers, as in "Stages"; the token and the positions are normal
  draws of 0.02; the scales and shifts start at zero, so every game starts with plain normalization. The vectors
  behind them therefore get no gradient in the very first update, and do from the second on. No paper in the
  knowledge base compares these starts: they are a choice, not a finding.
- **The token starts faint** beside the squares, so another game changes an untrained network's features by only 5 to
  7%; if telling the game brings no gain, this start is one untested reason why.
- **It starts almost blind to small changes in a picture.** Untrained, on random play, the spread of the features over one game's pictures, as a share of their size:

  | Game, and the network's size | `Squares` | `impala` | Nature | `Staged` |
  |---|---|---|---|---|
  | Pong, small (84 x 84, 12-pixel squares, width 64, 2 blocks) | 0.5% | 4% | 4% | |
  | Demon Attack, small | 21 to 31% | 16 to 25% | 84 to 89% | |
  | Gunbird, full (160 x 112, 8-pixel squares, width 128, 4 blocks) | 6 to 9% | 21 to 26% | 31 to 45% | 3 to 6% |
  | Strikers 1945, full | 11 to 14% | 27 to 33% | 51 to 57% | 5 to 8% |

  The likely reason, which wasn't measured: the token averages over all squares, and what is the same in every picture outweighs what moves.
- **In Pong the small one stayed blind and didn't learn** in 1.5M steps (one seed each, on a Mac, 2027-01-01; mean score of the last 20 games):

  | Nature | `Squares` | its pictures centred | `qkv`'s weights start 4 times larger | learning rate 0.001 |
  |---|---|---|---|---|
  | +13.0 | -20.2 | **+4.4** | -0.5, uneven | -20.4 |

  Centred means two things at once: less each pixel's mean over random play, **and divided by one spread for all pixels**, which made Pong's
  pictures 55 times larger. Untrained, the mean alone takes the features' spread from 0.5% to 4%, both together to 11 to 17%. Whether the mean alone
  is enough to learn wasn't tried. Centring is there to ask for ("Centred pictures"); larger starting weights aren't built. Whether our own games' pictures need either hasn't been tested.
- **The game's vector of 32 numbers hardly turned** in a small trial (120 updates): what a game's scales become is
  learned in the shared layer behind it, so don't read anything into how alike the games' vectors end up.
- **Attention on MPS is written out** (two products and a softmax, `squares.written_out`), as it is faster there than
  PyTorch's `scaled_dot_product_attention`, which runs everywhere else. In our run on MPS (torch 2.10) the two gave the
  same bits; the test allows features 1e-5 of their size and gradients 1e-4, on the CPU and CUDA too.
- **Speed and memory** on the development Mac's GPU, 2026-12-30, two runs each with `speed/squares.py`: 8-pixel squares,
  256 pictures forward and back, with a third of the optimizer's step (an update is 256 of each of 3 games):

  | | 256 pictures | Process at most | Moves for 8 pictures |
  |---|---|---|---|
  | `Squares`, written out, parts of 64 | 0.78 and 0.81 s | 2.8 GB | 9.6 and 10.0 ms |
  | `Squares`, PyTorch's attention, parts of 64 | 0.98 and 0.98 s | 3.0 GB | 13.6 and 13.4 ms |
  | `impala`, all at once | 0.19 and 0.20 s | 4.0 GB | 2.1 and 2.3 ms |

  Measure again when torch changes: `python -I -B -u -X utf8 lib/gthrl/speed/squares.py --device mps`.
- **Memory grows with the pictures in one pass,** so learn in parts and add the gradients up: no layer looks across
  pictures, so the gradient is the same but for rounding. With reward the trainer does it ("Learning in parts").
- **In a trace** (`torch.profiler`) the parts are `squares/cut`, `squares/block0` and on, and `squares/read`:
  21 us of the CPU's time a pass (`speed/squares.py` measures it), too little to see in an update.
- **An empty batch** is refused, since MPS can't do attention over nothing. **A game out of range** raises on the CPU. On a GPU it isn't checked, since that would wait for the device in every pass.
- **Tested** (`tests/test_squares.py`): the network against its formulas in fp64, both attentions, learning in parts,
  `own_vectors=False` against equal vectors, a wrong game on each path, a gradient for every weight, how it starts,
  seeds, the plan's size, what is refused, and the speed script. In training (`tests/test_told.py`): the stored rollout and the
  update's first look at it against the network asked with each environment's own game and with a wrong one, with both
  trainers; a teacher; test games; a resume; and two games with the same pictures and one head, where shooting pays in
  one and costs in the other, which it learns. Acting's tests (`tests/test_acting.py`) include it.

## Centred pictures

An encoder divides its pictures by 255. With a `centre.Centre` it also takes a fixed mean picture away and divides by one
spread: `(x / 255 - mean) / spread`. What never changes is then 0, what moves is all that the first layer sees, and where little moves it also
becomes much larger (55 times in Pong). The Pong run that learned had both parts.
It is off unless a run asks for it, and every encoder here takes it (`nature`, `impala`, `Staged`, `Squares`):

```python
from gthrl.centre import Centre

net.centre = Centre(12, (160, 112))      # before the policy goes to its device and the trainer is made
net.centre.measure(pictures)             # uint8 [N, 12, 160, 112]: stacked as the policy sees them, of random play
```

- **Measured once, before training, and fixed.** The mean has a number for each pixel of each stacked channel; the spread is one
  number, the root of the mean squared distance from the mean. Nothing updates them, since a change would move every feature
  under the policy. A `Centre` that was never measured raises at the first pass.
- **Which pictures is the experiment's choice**, and part of its method: how many, how far apart, from how many games. Random play sees the
  first stage only, so later backgrounds are centred on the first one's mean. The Pong runs took 128 pictures, 25 decisions apart.
- **One mean for all games** of a policy. Another game's pictures are centred on it too, so for several games measure on pictures of each.
- **In the state:** both are buffers, so checkpoints, snapshots and copies carry them, and a policy made with a `Centre` loads them
  without measuring. A state with a centre doesn't load into a policy without one, nor the other way round: it raises.
- **Not with our kernels:** `encoder_kernels="fused"` raises, since the first kernel divides by 255 itself. On CUDA `impala` and `Staged`
  therefore train centred on PyTorch's kernels, which are slower ("Our kernels and PyTorch's").
- **Off, every encoder gives the bits it gave before.**
- **Why it exists:** "Squares and a game token", on starting almost blind. Only `Squares` in Pong was trained with it, one seed.
- **Tested** (`tests/test_centre.py`): against the formula, off against the plain division, what loads into what, a training saved and resumed,
  acting against the update, and what is refused. On the CPU and MPS; it hasn't run on CUDA yet.

## Learning in parts

`Trainer(..., pass_size=64)` sends at most 64 decisions through the network at once in the update and adds the parts'
gradients up before the one step of the optimizer. Without it (None) a minibatch goes through whole, as before. It is for a
network whose kept maps don't fit on the card: it saves memory and costs a little time.

- **The same gradient as the whole minibatch's,** but for rounding: the advantages are normalised over the whole minibatch
  beforehand, a part counts by its share of the decisions, so the last one may be smaller, and a teacher's term is
  divided by the whole minibatch's count of the decisions that the teacher knows. The log's numbers add up the same way.
- **With an LSTM** a part is whole environments, each over the whole rollout, so `pass_size` must be at least `num_steps`.
- **Each iteration's log row and the header of `times.jsonl` have it.** It changes rounding only, so the checkpoint doesn't
  hold it, and a run may go on with another size on another card.
- **Only the update is in parts.** The rollout's passes are as large as its groups, and the value after it takes every
  environment at once.
- **Not in phase 1:** `kickstart.Imitation` still learns its minibatches whole.
- **An experiment's own trainer** that replaces `_epochs` (the several-games learners do, with parts of their own, `at_once`)
  doesn't get it: `pass_size` raises there, as it would be logged and do nothing.
- **Tested** (`tests/test_parts.py`): every weight's gradient and every logged number against the whole minibatch's, to
  1e-4 of its size, for stacked frames, an LSTM and `Squares`, with uneven parts and two teachers that each know some
  of the games; short trainings with both trainers; and a resume with another size. `impala` and `Staged` are compared by the whole gradient
  as one vector, as rounding moved one layer's by 2e-4 of its size. All of it ran on the CPU and MPS. **None of it has run on CUDA yet**, where
  that last comparison takes our own kernels.

## The encoder's kernels

In the update PyTorch runs each small step of the IMPALA encoder as a kernel of its own over whole feature maps:
convolution, bias, ReLU, pooling, residual sum, and the same again backward. With `encoder_kernels="fused"` the
encoder's three stages run in kernels of our own (`fused.py`, `fused.cu`), which do a layer's steps in one pass. All
of it is fp32, so TF32 plays no part in the update's stages. Acting, the evaluator and passes without gradients keep
PyTorch's kernels, and so do the two ReLUs and the linear layer after the stages.

| Kernel | Computes | Instead of PyTorch's |
|---|---|---|
| `entry` | a stage's first convolution, its bias and the 3x3 max-pool with stride 2; also which of its window's 9 pixels each pooled value took, a byte each | scaling the frames, convolution, pooling with 8-byte indices |
| `entry_weights` | the gradient of that convolution's weights and bias. Only a pixel the pooling took has a gradient, so only those are visited: at most one in four | the pooling's backward, the convolution's over every pixel |
| `entry_input` | the gradient of the stage's input (stages 2 and 3) | the same |
| `conv` | a block's convolution of relu(x), its bias, and for the second one the sum with the block's input. Backward, as the transposed convolution, the input's gradient: zero where the ReLU was shut, plus the block's own gradient | ReLU, convolution, sum, and their backwards |
| `conv_weights` | the gradient of a block convolution's weights and bias | the convolution's backward |

`_Trunk` strings them together as one autograd function with its backward written out. It keeps each layer's input and
the pooling's bytes, so a run also needs less GPU memory.

- **A setting, recorded.** `Trainer(..., encoder_kernels="torch")` is the default, and the same for `kickstart.Imitation`.
  The log rows and the checkpoint have it, `load` goes on with the checkpoint's, and a checkpoint from before it was
  recorded used PyTorch's. `profile_run.py --encoder-kernels fused` measures with it, from any checkpoint, and
  with `--demos` phase 1 too.
- **Same method, other rounding.** Features differ from fp64's by 2e-7 to 7e-7 (relative norm), as PyTorch's do. Two passes
  over the same data give the same bits, which the backward of PyTorch's pooling on CUDA doesn't. A NaN or an infinity goes
  where it goes with PyTorch's own convolutions (a ReLU and its gradient keep a NaN, the pooling takes the last NaN of a
  window, and the first pixel of one that is all -infinity), so a run's check for non-finite losses and weights sees an
  overflow (tested). cuDNN's weight gradients can leave single entries finite (0) where the products give a NaN, so
  against PyTorch's default only whether a tensor has a non-finite value agrees.
- **Ties.** Where a ReLU's input is 0 but for rounding, or two pixels of a pooling window are equal but for it, fp32 can decide
  otherwise than fp64, and that sample's gradient jumps to the neighbouring piece's. On 16 real minibatches of 512 this
  moved single parameters' gradients by 6e-5 to 3.4e-3, and PyTorch's fp32 kernels did the same to 3.5e-3: of 59.6
  million pooled values ours decided 21 to 56 otherwise and PyTorch's 25 to 64, and of the ReLUs 0 to 26 and 1 to 12. It is
  harmless because such a tie is closer than fp32 can tell: rounding picks the side with PyTorch's kernels too, about as
  often (ours flipped more ReLUs on the LSTM run's early weights, 21 to 26 against 2 to 8), and the gradient taken is
  the exact one of a point a rounding error away. Told to decide as the kernels did, fp64 agrees
  with every parameter's gradient to 1.7e-6 (PyTorch's: 4.8e-6). `tests/test_fused.py` compares that way, and checks
  that every decision that differs from fp64's is a near-tie there (within 1e-5 of the map's largest value, at most one
  in 10^4). For pixels that are equal to the bit, the first wins, as in PyTorch (tested on frames of one-colour blocks).
- **Sums.** The weight gradients are added up in parts whose size affects the rounding, so those tiles are fixed. The other
  kernels' tiles only affect the speed, and a card with less shared memory gets smaller ones (the same bits, tested).
- **Compiled at run time** for the card by the NVRTC that PyTorch brings (`nvrtc.py`), when the trainer is made; no CUDA toolkit
  is needed. It goes through functions private to PyTorch, so a new PyTorch may break it; the tests show that.
- **Where they can't run they raise:** not on CUDA, an encoder that isn't `impala` or another `Staged` starting with three `Conv` stages, channels not in
  fours, too little shared memory. A run that asked for them never goes on with other kernels.
- **Not tested:** any card but an RTX 3080 (the sizes were also tuned on it, so another may prefer others), Linux, and
  a whole training to its end: learning curves with these kernels haven't been compared with PyTorch's.

## The attention block's kernels

With `encoder_kernels="fused"`, an `encoders.Staged` that starts with three `Conv` stages runs those in fused.cu's
kernels, as `impala` does, and attention itself, in each `Attention` block after them, in `attention.cu`'s. The
block's norms, linear layers and activation, `Project` and `Norm` stages, the positions' sum and the ending stay
PyTorch's; `Conv` stages anywhere else raise. Same rules as above: PyTorch is the default, the setting is recorded,
fp32 throughout, compiled at run time, and where they can't run they raise. As with the convolution kernels, a
trainer uses them in the update only: acting stays with PyTorch's kernels, recorded.

| Kernel | One launch does |
|---|---|
| `attend` | for one head of one sample in a block of threads: the scores, their softmax and the weighted sum of the values, with the head's keys and values in shared memory. The cells x cells weights are never written to the card's memory |
| `attend_back` | the gradients of the queries, keys and values. The weights are computed again, from each row's largest score and sum |

**Measured (an RTX 3080, 2026-12-30; made-up frames of Gunbird's size, IMPALA's three stages, then two blocks of
width 64 with 4 heads over the 20 x 14 grid; TF32 off).** A forward and backward pass of the encoder:

| The encoder's pass, 512 samples | ms | Card memory at most |
|---|---|---|
| IMPALA's stages alone, PyTorch | 91.2 | 3.4 GB |
| IMPALA's stages alone, fused.cu | 46.8 | 1.8 GB |
| with two attention blocks, PyTorch | 153.1 | 4.3 GB |
| with two attention blocks, fused.cu and PyTorch's attention | 106.9 | 2.5 GB |
| with two attention blocks, fused.cu and attention.cu | 76.4 | 2.5 GB |

- **Attention itself is about 3.6 times faster than PyTorch's**, for fp32, 280 cells, 4 heads of 16 channels and
  512 samples on an RTX 3080. For fp32 PyTorch chose its memory-efficient kernel (`torch._fused_sdp_choice`, and
  the trace names `PyTorchMemEffAttention`'s fp32 kernels). On the same inputs, for both blocks, the card worked
  38.6 ms a pass in it and 10.8 ms in `attend` and `attend_back` (2.7 forward, 8.1 backward), in traces whose
  busy time fits in their pass. The two blocks alone take 58.1 ms with PyTorch and 28.1 ms with ours; PyTorch's
  plain attention (two matrix products and a softmax) takes 69.4 ms and 4.1 GB against 1.3 GB.
- **What that is worth for the encoder:** 1.4 times against today's kernels (106.9 to 76.4 ms), 2.0 times against
  PyTorch for everything (153.1 to 76.4 ms), of which fused.cu's convolution kernels are the larger part.
- **Just as exact.** Against the same pass in fp64 (64 samples), the largest relative error of the output and of
  any gradient is 6.8e-7 with ours and 6.7e-7 with PyTorch's for the blocks alone. For the whole encoder it is
  3.6e-4 with our kernels and 6.3e-4 with PyTorch's, in both at a convolution's weights, where ReLUs and max-pools
  decide; the encoder's output when acting (16 pictures) is 4.4e-7 to 4.6e-7 from fp64's with each of the three.
  `tests/test_attention.py` holds every gradient to
  fp64 at five sizes on the card.
- **The same bits twice.** Our kernels give the same bits from one pass to the next, also replayed from a CUDA graph;
  PyTorch's memory-efficient attention and cuDNN's gradients don't (their plain attention does).
- **Recording the update's encoder as CUDA graphs gains nothing**, with any kernels: at these sizes the card works
  98 to 99% of a pass already. At 256 samples PyTorch takes 76.5 ms in 325 launches and 76.2 ms in 8 when recorded;
  ours 39.4 and 39.2. So the trainers don't record it.
- **Acting is where the card waits, and there recording is what helps.** The encoder's forward pass alone, each
  waited for, as when the agents play. A pass takes one group's pictures: 8 for a run of 16 games in 2 groups (the
  Gunbird runs), 24 for 48 games.

  | The encoder's pass when acting, ms, by pictures a pass | 8 | 16 | 24 | 48 |
  |---|---|---|---|---|
  | PyTorch (94 to 103 launches) | 3.59 | 3.49 | 3.44 | 5.39 |
  | PyTorch, recorded (2 launches): what the trainers do | 1.05 | 1.79 | 2.63 | 5.21 |
  | fused.cu and attention.cu (60 launches) | 5.45 | 5.36 | 5.42 | 5.29 |
  | fused.cu and attention.cu, recorded | 1.06 | 1.36 | 1.85 | 3.17 |

  With 8 pictures PyTorch's kernels work 1.1 ms of the 3.6: recording removes the wait. Recorded, our kernels gain
  nothing at 8 pictures and 24%, 30% and 39% at 16, 24 and 48; launched one by one they are slower than PyTorch's,
  since each launch of ours goes through Python. They are not used for acting today; that would be a change to
  `acting`, and at the Gunbird runs' 8 pictures it would gain nothing. IMPALA's stages alone, PyTorch recorded
  against fused.cu recorded: 0.63 and 0.76 ms at 8 pictures (ours slower), 1.07 and 0.87 at 16, 1.59 and 1.14 at
  24, 3.27 and 1.88 at 48.
- **Kernels for the linear layers were written, measured and taken out.** A kernel that did a layer's norm or
  activation, its product, bias and skip in one pass, with two more for its gradients, lost to cuBLAS: the two
  blocks' pass took 64.3 ms with them against 58.3 with PyTorch's layers, and 33.7 against 28.1 beside `attend`
  (all of a block but attention: 22.8 ms against 16.6). They are
  in this repository's history (the commit that took `dense` out of `attention.cu`).
- **Limits.** A head's width in fours. `attend_back` needs four times cells x head width floats of shared memory,
  72 KB for 280 cells and 16 channels a head: more than 48 KB needs a card that allows it (an RTX 3080: 99 KB),
  else it raises. A block of threads takes a whole head of a sample, so the cells' number is bounded by that memory.
- **Non-finite values** go where they go in PyTorch: a NaN in a sample makes that sample's output NaN and no other's.
- **Tests** (`tests/test_attention.py`, on the card): every gradient against fp64; twice the same bits, and a
  sample alone the same bits as in a minibatch; NaN and overflow; a card without the shared memory; other thread
  counts, the same bits; recorded as CUDA graphs against launched one by one; a short training against PyTorch's.
  NVRTC fuses multiply-adds by default, which is within the tests' bounds.
- **What PyTorch has there** (PyTorch 2.10's documentation and source, read 2026-12-29):
  `scaled_dot_product_attention` chooses on CUDA between FlashAttention, a memory-efficient kernel and its plain
  implementation. FlashAttention takes 16-bit floats only. That was not tried: "Precision" ruled 16-bit maps out
  for IMPALA's stages, and says nothing about bf16 attention inside an fp32 block.

### Measuring it

```sh
python -I -B -u -X utf8 lib/gthrl/speed/attention.py --out <folder> --scope encoder   # the whole encoder
python -I -B -u -X utf8 lib/gthrl/speed/attention.py --out <folder> --scope blocks    # the attention blocks alone
python ... attention.py --out <folder> --scope encoder --mode act --samples 8         # acting: forward alone
python ... attention.py --out <folder> --scope encoder --blocks 0                     # IMPALA's stages alone
```

The numbers above are this script's. Each variant's pass: PyTorch as it comes (`torch`), PyTorch with plain
attention (`torch-math`), fused.cu with PyTorch's attention (`cnn`), with attention.cu too (`ours`), and these
recorded as CUDA graphs (`-recorded`). It reports the time of a pass, which implementation PyTorch's attention
chose, the launches a pass, the time in which the card ran a kernel or a copy (from a torch.profiler trace) and so
the card's idle share of an unprofiled pass, the memory at most and kept, each variant's distance from the first
and with `--exact` from fp64, and whether it gives the same bits twice. TF32 is off throughout.

- The idle share is good to a few points: the busy time is read under the profiler, and came out up to 17%
  above the unprofiled pass's time. The profiled passes' own idle share is far too large for small batches.
- A variant that runs out of memory is reported and the rest go on: all chosen variants stay loaded and a
  recording keeps a pass's maps, so on 10 GB the whole encoder at 512 samples takes few variants a run
  (`--variants`, `--samples`, `--card-gb`). The recorded update variants above were measured at 256 samples.
- A run stops after `--seconds` (240), so it fits a block of five minutes on a shared PC.

## Our kernels and PyTorch's

What of a network has a kernel of ours, and what was tried. "Measured" is on an RTX 3080.

| Part of the network | PyTorch's | Ours | State |
|---|---|---|---|
| IMPALA stage: convolution, bias, max-pool | cuDNN convolution, pooling | `fused.cu` `entry`, `entry_weights`, `entry_input` | in use for the update; about 2 times faster ("The encoder's kernels") |
| Residual block: ReLU, convolution, bias, sum | cuDNN convolution, elementwise kernels | `fused.cu` `conv`, `conv_weights` | in use for the update |
| Feature maps in 16 bits | autocast | `fused.cu`'s `Map` | measured, ruled out ("Precision") |
| Attention: scores, softmax, weighted sum | `scaled_dot_product_attention` (memory-efficient kernel for fp32) | `attention.cu` `attend`, `attend_back` | in use for the update; about 3.6 times faster at our sizes ("The attention block's kernels") |
| A block's linear layers with their norm, activation, bias and skip | cuBLAS product, elementwise kernels, LayerNorm | none: written, the blocks' pass 10 to 20% slower than with cuBLAS, taken out | PyTorch's |
| LayerNorm or RMS norm alone, a projection (`Norm`, `Project` stages) | LayerNorm, cuBLAS | none | PyTorch's |
| `Squares`: cutting, linear layers, norms with the game's scales, attention | cuBLAS, elementwise kernels, `scaled_dot_product_attention` (written out on MPS) | none | PyTorch's; not measured on CUDA ("Squares and a game token") |
| The last linear layer and its ReLUs | cuBLAS, elementwise | none | PyTorch's |
| LSTM core | `lstm_cell` step by step, recorded as CUDA graphs ("The core's update") | none | PyTorch's, recorded |
| Acting (forward passes of a rollout) | PyTorch's kernels, recorded as CUDA graphs ("Acting") | none in use; recorded, ours gain nothing at 8 pictures a pass and up to 39% at 48 ("The attention block's kernels"; measured, not wired in) | PyTorch's, recorded |
| The update's encoder as CUDA graphs | `make_graphed_callables` | works with our kernels (same bits) | measured: no gain, not used |
| Heads, losses, optimizer | PyTorch's | none | PyTorch's |

### How much is ours

The share of the card's time that runs in our kernels, for the three network types as a trainer runs them, and what is
still PyTorch's or its libraries'. `speed/kernel_coverage.py` writes both tables from traces:

<!-- speed/kernel_coverage.py writes from here -->
| Network | Pass | Ours | Still PyTorch's, largest first | Traced |
|---|---|---|---|---|
| `impala` | update | **96%** | sums and norms 1.1%, matrix products 1.1% | RTX 3080, 512 pictures |
| `impala` | acting | not traced yet | | |
| `Staged`: IMPALA's stages and two attention blocks | update | **73%** | matrix products 14%, layer norms 5.2%, sums and norms 2.3%, sums and products by element 2.2%, GELU 1.4% | RTX 3080, 512 pictures |
| `Staged`: IMPALA's stages and two attention blocks | acting | not traced yet | | |
| `Squares` | update | **0%** | attention 62%, matrix products 19%, sums and products by element 6.1%, copies and fills 3.7%, GELU 3.4%, sums and norms 2.9%, layer norms 2.3% | RTX 3080, 512 pictures |
| `Squares` | acting | not traced yet | | |

| Operation | Forward | Backward | Measured at | Speed against PyTorch | Largest error against fp64 (PyTorch's) |
|---|---|---|---|---|---|
| A stage's convolution, bias and max-pool | `entry` | `entry_weights`, `entry_input` | 160 x 112 x 12, 80 x 56 x 16, 40 x 28 x 32 | 2.0 times, all of IMPALA's stages together | features up to 7e-7 (PyTorch's alike); gradients up to 1.7e-6 (4.8e-6), ties decided alike |
| A residual block's ReLU, convolution, bias and sum | `conv` | `conv`, `conv_weights` | 80 x 56 x 16, 40 x 28 x 32, 20 x 14 x 32 | in the row above | in the row above |
| Attention: scores, softmax, weighted sum | `attend` | `attend_back` | 280 cells, 4 heads of 16 | 3.6 times | up to 6.8e-7 (6.7e-7), output and gradients |
<!-- to here -->

- **What is traced:** three passes on made-up frames of Gunbird's size: an update is a forward and backward pass of the encoder
  and one layer behind it, the gradient's clip and Adam's step; acting is the forward pass alone. PPO's loss isn't in it.
- **Only kernels count,** not copies to and from the card or the gaps between launches, and a share of the time isn't a share
  of the work: our kernels are faster, so replacing one of PyTorch's lowers its share by more than it adds to ours.
- **To bring it up to date** after a new kernel: a row in the tool's `OPERATIONS` (a test fails until every kind of kernel in
  our .cu files has one), the network's entry in `NETWORKS` if it now trains with our kernels, then on the card
  `python -I -B -u -X utf8 lib/gthrl/speed/kernel_coverage.py trace --out <folder>` and, in the checkout,
  `python3 lib/gthrl/speed/kernel_coverage.py read <folder>/kernel_coverage.json`. `... left squares/update` lists all that is left.

## Precision

`Fused(encoder, obs_chw, device, maps=..., grad_maps=...)` can keep the feature maps between its kernels in 16 bits:
`maps` for the activations, which are also what the backward keeps, and `grad_maps` for the backward's gradient
maps. Each is `"fp32"` (the default), `"bf16"` or `"fp16"`. The arithmetic stays fp32, and so do the weights, the
biases and the weight gradients. A map is rounded to the nearest when it is written (PTX `cvt.rn`: a NaN stays a NaN,
and a value beyond fp16's range becomes an infinity) and read back as fp32. fp16 gradient maps are scaled: the
stages' output gradient by the power of two that brings its largest value to between 512 and 1024
(`fused.GRAD_RANGE`), and the weights' gradients back by its inverse, both exact. That leaves a factor of 64 for the
gradient to grow through the stages; where it grows more, a map overflows, and the backward is done again with the
scale divided by 2^8, up to 4 times (`fused.BACK_OFF`, `BACK_OFFS`; one synchronisation per backward, fp16 gradient
maps only), then gives the non-finite gradients as fp32 would. bf16 maps need compute capability 8.0 or later (PTX
`cvt.rn.bf16x2.f32`): on an older card `Fused` fails to compile them and raises. No trainer setting uses these yet.

- **Tested as the rounded computation.** Each kept map is its layer's fp64 result from the kept inputs, rounded to
  the nearest, except within fp32's rounding of a midpoint. Given those maps and the kernels' decisions, the gradients
  are fp64's to 2e-5 with fp32 gradient maps (`test_16_bit_maps_are_the_layers_rounded`). The back-off gives the
  usual scale's gradients where the first scale overflows (`test_fp16_gradient_maps_back_off_where_they_overflow`).
- **Far from fp32's, on made-up data.** With an untrained encoder on noise frames the 16-bit maps move the gradients by
  2% to 13% (relative norm; bf16 the most) against fp32, and against PyTorch fp32 that rounds the same maps by about as
  much. A rounding that goes the other way changes the next layer's input, then the next one's, so differences of one
  unit in the last place spread through the stages. What that does on real minibatches is the audit's question below.
- **The audit**: `speed/precision.py` (its docstring has the commands) compares candidates on real minibatches at
  fixed weights, with rules written down before any result (`precision.RULES`).

**Result (TheaterPC, an RTX 3080, 2026-12-17): every candidate is ruled out.** Gunbird, stack-kick and lstm-kick, each
with its early and late weights, 64 minibatches each. Time and live memory per minibatch, saved against the baseline
(the kernels in fp32, 49 to 57 ms and 1.8 to 1.9 GB); the gradient error as a share of the difference between two
minibatches; the PPO ratio error against 1% of the clip range (0.1).

| Candidate | Time saved | Memory saved | Worst layer's gradient error | Ratio samples over | Ruled out by |
|---|---|---|---|---|---|
| kernels, bf16 maps | 3 to 4% | 30 to 32% | 49% | 49% | zeros, gradient, ratio |
| kernels, fp16 maps | 3 to 4% | 30 to 32% | 13% | 4.6% | gradient, ratio |
| kernels, bf16 maps and gradient maps | 5 to 6% | 42 to 44% | 47% | 49% | zeros, gradient, ratio |
| kernels, fp16 maps and gradient maps | 5% | 42 to 44% | 13% | 4.6% | gradient, ratio |
| PyTorch fp32 | -73 to -86% | -61% | 0.4% | 0 | time |
| PyTorch TF32 | -97 to -125% | -61% | 0.4% | 0 | time |
| PyTorch autocast bf16 | -32 to -45% | -5 to 4% | 257% | 88% | all but NaN |
| PyTorch autocast fp16 | -25 to -30% | -5 to 4% | inf | 22% | all (its overflows: below) |

- **The forward pass decides it.** The maps are the activations each layer passes on, so rounding them changes the
  policy's output: the ratio is off by up to 6e-3 with fp16 and 5.5e-2 with bf16, where the rule allows 1e-3. The gradient
  maps add nothing visible: the errors are the same with and without them.
- **Late weights are hit hardest.** fp16 maps fail on lstm-kick late (21 of 64 minibatches with a layer over 5%, 18% of
  ratios over) and stack-kick late (0.6% of ratios); with the early weights they stay under both limits but for 2
  stack-kick minibatches.
- **bf16's zeros are few:** over 1% of a layer's values became 0 in 6 of 256 minibatches (7 layers, 5 of them weights;
  the worst 1 of a 16-value bias), none with fp16. The gradient and ratio rules rule bf16 out without them.
- **Autocast fp16's overflows are the audit's own.** It scales the loss by a fixed 2^16 (`precision.LOSS_SCALE`,
  GradScaler's first scale) with no back-off, where GradScaler would skip the step and halve the scale. So the 92
  minibatches and the infinite error don't show that fp16 autocast overflows in training; its time rules it out anyway.
- **The yardsticks:** fp32 is within 1.4e-5 to 9.2e-5 of fp64 (relative, whole gradient). PyTorch with TF32 allowed,
  which every earlier run was trained with, passes every error rule, but that says little about TF32 itself: its PPO
  ratios are bit-identical to PyTorch fp32's in all 256 minibatches and its gradients almost so, so cuDNN most likely
  didn't use TF32 in the forward convolutions for these shapes (`allow_tf32` only permits it; not checked). On this
  card the setting was slower than fp32 in PyTorch's path.
- **Not tried:** a forward pass in fp32 that keeps only the backward's copy in 16 bits, which would leave the ratio
  exact and save most of the memory. Its gradient error is unknown.

## Taking turns

Runs that share a GPU drift into step: they update at the same moments, each at half speed, then collect steps
together while the GPU idles. With one update at a time two stack-kick runs made 880 steps/s in all instead of 662,
and two lstm-kick runs 882 instead of 656 (Gunbird on TheaterPC, an RTX 3080, one measurement of 90 s each).
`turns.py` does that for any number of runs:

```python
turns = Turns(gpu_path(dev), max_turn_s=60, log=log)      # gthrl.turns
trainer = OverlapTrainer(..., turns=turns)                # or Trainer
```

- **Opt-in, and the same training.** It changes when an update runs, not what it computes: the same bits with and
  without (`tests/test_turns.py`, whole trainings). The log gets `turn_wait_s`, which `update_s` leaves out. A run
  alone doesn't wait.
- **In order.** The runs form a line, so none is passed over: a lock they only polled for made one of six small runs
  wait for 35 updates, the line 6.
- **One line per GPU and user** (`gpu_path`, from the user's id and the GPU's UUID, in the system's temporary folder):
  runs of any experiment under the same user and temporary folder share it; those of two users, or in separate
  containers, don't see each other.
- **Only a trainer's update, and only if it was given `turns`.** A run without them on the same GPU, or one still in
  a phase of its own such as phase 1 on the recordings, overlaps the others' updates as before.
- **Nobody is held up by a dead or stuck run.** The system frees a dead process's place. If no turn has begun for
  `max_turn_s`, those waiting log it and go ahead, and don't wait again until turns are being taken again. Make it
  far more than an update takes; the number of runs doesn't matter.

## How many runs

`speed/count_runs.py` finds how many runs to start side by side on a machine (its docstring has the command):

1. **It measures one run of each cell alone**, on that machine, so a first guess needs nothing from another one.
2. **It guesses** with `speed/share.py`: how many fit in the GPU memory and the RAM, and how many the CPU feeds at the
   speed each has alone. Only the threads the process may use count: a container's quota, not the host's.
3. **It tries the guess, then one more or one fewer** until the total speed stops rising, a few minutes each. One
   more run must gain over 3%. The memory is a hard limit, the CPU isn't: with a stand-in for a GPU 4 times
   faster, TheaterPC's 16 threads fed one run at full speed, yet three together beat two, and two beat one.

- **The answer** is a line of JSON. `start` has one `{"cell", "gpu_cap_gb"}` per run, as a trainer's job takes them
  (0: no cap). **The number holds only with those caps:** two Gunbird runs without them take more than a 10 GB card has. The
  rest says what limits it (GPU memory, RAM, GPU or CPU), and for each number tried the steps/s, how busy the GPU and the
  CPU were, and the share of the time spent waiting for games and turns.
- **The machine must be idle.** It looks at what others use of the GPU, the CPU and the RAM, and measures nothing if that
  is over `IDLE`. It looks again after each trial: if others are there then, the answer lists its `doubts`, isn't kept, and
  the exit code is 3. During a trial it sees only the others' CPU use, so **somebody who uses the GPU and leaves before
  the trial ends isn't noticed**, and the speed is too low. In a container with part of a machine's CPUs the others' CPU
  use can't be told either.
- **A known answer is checked against the machine as it is now**, and not measured again: it has `doubts`, and the exit code
  is 3, if others use it, if its runs no longer fit in the GPU memory, or if their caps add up to more than is free. The
  caps leave 0.2 GB free where there is that much to spare (`share.KEPT_FREE`), because a desktop's use moves by that much.
- **Only running out of memory means "doesn't fit".** A trial that fails for another reason is tried once more, and
  then the command stops with that reason and keeps nothing.
- **It is cached** under `--cache` by all that can change it: the machine, its GPU driver and torch, what this process may
  use of it, the game, its `game.toml` and the protocol, the core's build, the networks and their checkpoints, the code (gthrl, gthrun, the
  experiment, the harness) and every option but paths. A known answer is printed with those parts; `--again` measures anew.
- **Time:** a trial takes a few minutes. One that hangs takes about 25 and is tried twice, so 50. `--max-minutes` starts no more after that long and
  answers with the best so far, which isn't kept.
- **It is advice.** The experiment's plan says what runs. The number of runs changes nothing a run learns; the number of
  games inside a run does, so it is the experiment's and isn't searched.
- **Several cells** are run in turn (stack-kick, lstm-kick, stack-kick, ...). Give the mix that will really be trained.
  Each run counts by its speed against that of its cell alone, so a slow network weighs as much as a fast one.
- **It counts for one card**, the first visible one. Cards in one machine share its CPU, so the number can't be used
  for each of them.
- **One update at a time** (`--take-turns`) is the only way of sharing that is tried. Whether one update fills a much
  larger card is an open question for the first rented one.

## Readouts

Each game that ends in a rollout reaches `log` in the iteration's `episodes` as a dict:
`env`, `game` (its head) and `gthrl.readouts.readout`'s fields, and the iteration's dict has
`reward_terms`, per head, each reward term's unweighted count summed over the rollout
(`{head: {term: count}}`; a term's share of that game's reward is its count times its weight
over the game's weighted total, so games with different `[reward]` weights stay apart). An experiment logs its
curves from these; nothing in them names a game.

| Field | From |
|---|---|
| `return`, `length` | the raw rewards the environment returned (before `reward_clip`), agent steps |
| `frames` | `info["episode_frame"]` at the end: emulated frames, the reset's included |
| `terminated`, `truncated` | how the game ended (`truncated`: `max_episode_frames`) |
| `score`, `stage` | RAM `score` and `stage` (stages cleared) at the end; None where the game lacks them |
| `cleared` | RAM `cleared` at the end, as a bool; None where the game lacks it |
| `lives_lost` | the `life_loss` term's sum (the harness's `lost_a_life` rule); None without it |
| `terms` | each `GameReward` term's summed count; empty with another reward (`score_delta`) |

With same-step autoreset, the step that ends a game already returns the next game's reset
info, so the end's RAM and terms come from `infos["final_info"]` (gymnasium-batched, with
`_key` masks: `readouts.unbatch`); `VecReadouts` raises if an ended environment has none. The
weighted term sums equal the return: `tests/test_readouts.py` checks it across resets.

## Evaluation

```python
import functools
from gtharness.record import Record
from gthrl.evaluate import EvalProcess

make_env = functools.partial(envs.retro_env, game_id, data_dir, rom_dir, reward=GameReward(config),
                             credits=1, **training_protocol)     # called with record=
make_policy = functools.partial(build_policy, arm)               # untrained, same architecture
with EvalProcess(threads=2) as proc:
    future = proc.submit(snapshot, make_policy=make_policy, make_env=make_env, game=0,
                         frame_stack=4, life_loss_ends_episode=False, greedy=False,
                         seeds=range(1000, 1030), record=None)
    result = future.result()   # {"games": [readout + seed], "summary": {...}}
# Leaving the block waits for every submitted evaluation (an exception cancels the unstarted).
```

- **One game per seed, fresh environment.** Each seed gets its own environment from
  `make_env`, reset with that seed, and a `torch.Generator` seeded with it samples the
  actions (`greedy=True` takes the arg-max instead), so a seed replays the same game
  whatever ran before it, in any process. Same torch, harness and CPU kind give the same
  games; across machines torch's CPU kernels may differ in the last bits.
- **The training settings.** `make_env` is the caller's: the training protocol with
  `credits=1`, so an evaluation game is one credit, as a training episode is (`evaluate`
  raises ValueError for any other `credits`). `frame_stack`
  and `life_loss_ends_episode` repeat the trainer's (`PPOConfig`): with the latter a lost
  life restarts the frame stack and the LSTM state, as in training.
- **CPU, its own process.** `evaluate` loads the checkpoint's `policy` onto the CPU
  (`gthrun.resume.load_ckpt`), whatever device wrote it; `EvalProcess` runs it in one spawned
  process with `torch.set_num_threads(threads)` and `CUDA_VISIBLE_DEVICES=""`, so a training
  run's device and main process are not involved. `close(cancel_pending=)` says whether
  evaluations not yet started still run; `with` runs them all unless the block raises, and
  even then waits for the one running (up to a whole evaluation) before the exception goes on.
- **A snapshot, not the live checkpoint.** Pass a file the trainer won't replace while the
  evaluator reads it (for example a copy per evaluation): on Windows, `save_ckpt`'s
  `os.replace` onto a file another process has open fails, and `Trainer.save` would raise. `make_env` and `make_policy` must pickle (`functools.partial` of module-level
  functions).
- **Readouts.** Each game gives `gthrl.readouts.readout` plus `seed`, and with `record=` a
  `gtharness.record.Record` (every field required: recorder, player, license) its
  `.gthrec` path as `recording` (`gthrl.clips` renders it). `summarize` gives `clear_rate`,
  `stage_mean`, `score_mean`, `frames_mean`, `past_stage1_rate` (`stage` at least 1),
  `lives_lost_mean` and `truncated_rate`, None where a game lacks the RAM variable.
- Recordings and clips show ROM output: keep them under `runs/`, never in git.

### Workers that die

Evaluation workers have died silently on TheaterPC (2026-12-12, cause unknown), and a
`ProcessPoolExecutor` never recovers from that. `evalpool.EvalPool` does:

```python
with EvalPool(workers=1, initializer=init, initargs=(threads,), tries=3, timeout_s=3600,
              log_dir=logs, memory=private_bytes, out_of_memory=torch_out_of_memory) as pool:
    for seed in seeds:
        pool.submit((run, seed), play_one, job(seed), priority=1)   # a module-level function
    while pool.pending():
        for key, kind, value in pool.pump(wait_s=1.0):              # "done", "failed" or "raised"
            save(key, kind, value)
```

- **One game per task.** A dead worker is replaced and only its unfinished task runs again; the
  seed fixes the game, so the retry gives the same one. After ``tries`` deaths the task comes
  back as "failed" and the others go on.
- **What counts as a death:** the process ending, for whatever reason, the memory running out
  (a MemoryError, or what ``out_of_memory`` recognises: torch raises a plain RuntimeError), or
  silence for ``timeout_s`` (it is killed). A task that *raises* is different: it would raise
  again, so it isn't retried and comes back as "raised" with a `TaskError`. A caller must stop
  on a wrong checkpoint.
- **Evidence.** Each worker's `faulthandler` writes to its own file in ``log_dir``, and
  ``deaths.jsonl`` there gets each death's time, exit code, task, try and the memory in use.
- `pump` with the default ``wait_s=0`` returns at once, so a training loop can call it between
  iterations. Saving results is the caller's.

### Distance

In a scrolling shooter frames survived isn't distance: the stage stops for a boss fight.
Two wrappers for an evaluation environment count only the frames in which the stage advances.
They read the core's RAM for the results only, never for a policy:

| Clock | Counts an observation's frames when | `clock_kind` | For |
|---|---|---|---|
| `ScrollClock` | the game is in play, no boss is up and the stage moved since the last observation | `scroll` | a game in `distance.SCROLLS`, today Gunbird |
| `StageClock` | the game is in play and no boss is up | `no_boss` | a game whose scroll position isn't known |

```python
distance.ScrollClock(env, boss=demos.GAMES["gunbird"].boss, scroll=distance.SCROLLS["gunbird"], ships=3)
distance.StageClock(env, boss=..., ships=3)
```

The caller picks the clock by name, and nothing falls back from one to the other. After a game,
`summary()` gives

- `ships`: the clock's value when each ship was lost, or at the end for those never lost. A
  ship the game gave on the way is one more;
- `distance`: their mean;
- `clock`: its last value;
- `bosses`: the clock, the stage and the ships left at each boss's entrance;
- `clock_kind`: which clock it was. Don't compare distances of different kinds without the table
  below. Results without this key are from `StageClock`.

Both start at the reset script's end, so they show the same point of a stage in every game: 36
games of random play met Gunbird's first boss at 2,325 to 2,328 frames, one 4-frame observation apart.
Neither can see damage done to a boss.

**Why "no boss" isn't enough.** Gunbird holds a boss back while a bomb is still going off or a
new ship is on its way, though the stage has stopped. `StageClock` runs on through the wait: up to
128 frames with Marion's bomb in stage 1, up to 184 with another character's. An agent that saves
its bombs looks better than it is. `ScrollClock` stops with the stage, so a ship lost during the wait
scores the stage's end.

**The stage's position** is three words of system RAM in Gunbird: one background layer's y
(0x218), the other's y (0x21C) and its x (0x21E). The stage moves when any of them changes, in either
direction (some stages go back a little, or sideways). Checked in 54 recordings, 32 of a
person's play frame by frame and 22 of agents' at 4 frames an observation. They cover all 7
stages of loop 1, with each of the 4 early ones that the game draws 3 from:

- While a stage scrolls, one of the words changes at least every 4 frames. Before the fifth
  stage's boss the screen also shakes for 240 frames, one pixel there and back every 4 frames,
  while the stage goes nowhere. So an observation must be a multiple of 4 frames
  (`Scroll.every`): shorter ones miss the slowest scrolling, and ones of 5 or 6 count the shake.
  `ScrollClock` refuses any other `frameskip`.
- One word isn't enough: only 0x218 moves in the fourth stage, and it stands still for most of the
  fifth to seventh.
- Each stage takes the same path whoever plays. The words go back to 0 in the scene between two
  stages, which neither clock counts. A ship lost in play doesn't stop the stage; a continue
  screen does.
- They don't replace the boss byte: the background goes on scrolling in most boss fights, up to 6
  pixels a frame.
- The boss byte never rises in the sixth stage, so `bosses` has no entry for it. The stage stands
  still in that fight, so `ScrollClock` leaves it out, and `StageClock` counts it as distance.
- Not seen: loop 2 beyond its first seconds, where the words move as in loop 1.

**A `ScrollClock` distance beside a `StageClock` one** of the same Gunbird game, at 4 frames an
observation:

| Part of the game | `ScrollClock` gives |
|---|---|
| Stage 1 from the reset, boss on time | the same |
| Stage 1, boss late | less, by the wait: one game went from 2,334.0 to 2,248.7, what it scores without its late bomb |
| The second to fourth stage | the same, less any wait for a boss, or one observation less where a stage begins |
| The fifth stage | 312 to 324 less: it stands still as it begins, and stands or shakes before its boss |
| The sixth stage | 5,400 and 7,100 less in the two games that finished it: its boss fight and the scenes that hold it |
| The seventh stage | 296 to 356 less, before its first boss |

A game that never leaves stage 1 and meets no late boss can be compared with older results as it
is. For a new game, find its position words in recordings of every stage, and check the same points.

## Clips

```python
from gthrl.clips import write_game_clip

info = write_game_clip(result["games"][0]["recording"], "runs/<exp>/clips/run-step.mp4",
                       data_dir=data_dir, rom_dir=rom_dir, fps=30, last_seconds=90, crf=23)
# {"path", "frames", "fps", "width", "height", "start_frame", "end_frame"}
```

- **The clip is the recording.** The harness's `Replayer` replays the `.gthrec` (verifying
  its checks, so a desync raises rather than showing another game) and the clip takes every
  `round(core fps / fps)`-th emulated frame of the last `last_seconds` (the whole game when
  shorter), ending on the game's last frame. Its real rate is the core's divided by that
  whole step (Psikyo's 59.3 fps at `fps=30`: 29.65), so it plays in real time.
- **Full resolution, upright.** Frames are the core's own (`Replayer.native_frame`), cropped
  and rotated clockwise as the recording's `game.toml` says (`crop`, `orientation`), as the
  harness's observations are (`upright`; `tests/test_clips.py` checks it against the
  harness's pipeline), and padded with black to even sizes for 4:2:0.
- **Encoder.** H.264 (libx264, yuv420p, `+faststart` so a page can start playing it before it
  has loaded) through imageio-ffmpeg 0.6.0's own ffmpeg binary (7.1), pinned in
  `lib/gthrun/requirements.in` (gthrl uses gthrun's venv), so no system ffmpeg is needed. `crf` is
  required: it trades size for sharpness (23 is x264's default). The file is written under a
  temporary name and renamed, so a reader never sees half a clip; a failed clip leaves
  neither.
- `write_clip` takes the core, content and BIOS directory itself; `write_game_clip` finds them
  as `RetroEnv.from_game` does, from a data directory and a ROM directory. Like the harness's
  `gtharness.dump.open_replay`, it looks up content only when the recording's `meta.toml` has
  some and falls back to the directory's name for a missing `game_id`, but it sets none of
  the dump's framing core options, so the clip shows the frames as recorded. It takes no
  `core_path` override: for a core outside the data directory, call `write_clip`.

## Demonstrations

`export_demos.py` turns a person's `.gthrec` recordings into a **demo set** that a policy trained
in an experiment's environment can load: observations byte-identical to the environment's,
its flat actions, its reward, one-credit episodes, and savestates to start training from.

```sh
runs/gthrl/.venv/bin/python -I lib/gthrl/export_demos.py <recordings>/*.gthrec --out runs/gunbird-demos \
    --env experiments/2026-12-09-first-loop/src/games.py --game gunbird \
    --data-dir <harness data> --rom-dir <ROMs> \
    --start-every-s 10 --boss-lead-s 2 --chunk-samples 256 --jobs 3
```

```python
from gthrl.demos import DemoSet

demos = DemoSet("runs/gunbird-demos")
for batch in demos.batches(256, frame_stack=4, rng=rng, recordings_in_memory=4, scenes=False, characters=["Marion"]):
    batch["obs"], batch["action"]       # uint8 [n, 4, 160, 112]; the flat action, int64
point = demos.start_points(safe_only=True, kinds=["pre_boss"])[0]
env.reset(options={"state": demos.state(point)})
```

The set is for **kickstarting** (Zoey, 2026-12-12: her play isn't optimal): imitation pretraining
or start points, and any term that pulls toward her actions decays to zero. Nothing in it
assumes a lasting one.

Sets hold ROM output (frames, savestates): keep them under `runs/`, never in git. The
recordings are only read. Gunbird's are the user's own play, not third-party data; their player and
licence (CC-BY-NC-4.0) are in the manifest.

| In the set | Holds |
|---|---|
| `manifest.json` | the environment's protocol, the action mask, each recording (exported, or the reason it isn't; characters, stages, score, ships lost, continues, where play begins, how often the action was ambiguous), the episodes, the game events, the start points, totals by character and stage |
| `shards/<recording>.npz` | the harness's training shard (`gtharness.shards`): the frames |
| `labels/<recording>.npz` | one row per sample of the shard: `gthrl.demos.LABELS` |
| `starts/<recording>-f<frame>.state.zst` | savestates |

**Use `labels/`, not the shard's own labels.** The shard's action is the first frame's, and its RAM
columns come from the `game.toml` stored in the recording, which for recordings made before a
RAM map was corrected reads the wrong bytes (Gunbird's `stage` before December 2026).
The exporter reads RAM again with today's. As everywhere, RAM is for labels, never a
policy's input.

- **Observations.** The harness's exporter renders them; the environment's own core then replays
  the same inputs and every one must match byte for byte, or the recording is refused.
- **Actions.** One action is held for a whole step (4 frames), and a person's input changes
  inside it. The direction is the one held longest (the latest of equals) and a bomb
  on any frame counts. The shot follows *fresh presses*: a step with a new press shoots if the
  previous action didn't hold the shot, and lets go if it did, so the next press is fresh
  again. Gunbird fires on fresh presses, and Zoey mostly plays with a 2-on 2-off autofire, for
  which "the first frame" or "most frames" gives whatever the phase is and "any frame" a
  button held for ever. Measured by playing each shot rule's actions from 298 of her states for
  75 steps (5 s), mean points scored, hers being 3208:

  | Shot rule | Fresh press | Most frames | First frame | Last frame | Any frame |
  |---|---|---|---|---|---|
  | Points | 2985 | 2147 | 1945 | 1927 | 1241 |

  That comparison used another direction rule (the net displacement per axis) for all five. The
  rule shipped here, fresh presses with the longest-held direction, scored **2965**; the
  direction rules were within noise of each other. The states come from 6 of the 16
  recordings, in windows where she lost no ship; the shipped actions lost one in 8.4% of them.
  The labels are a re-timing, not a copy: a 4-frame step allows half her autofire's presses.

  `varies` says which parts changed inside each step, `firing` whether the shot was held at all,
  and `window` keeps every frame's input, so another rule needs no new export.
- **Steps.** `valid` marks those to learn from. Coin and Start are no actions: a step that
  holds one is not valid (or not in the shard). `scene` marks the scenes between stages, which the
  environment plays through too and where her presses mean nothing (3.8% of the Gunbird set's
  valid steps): `batches` and `Demo.steps` make the caller choose, with `scenes=`. Steps while
  a hit ship flies back in (3.1%) are kept either way; `ram`'s `y` tells them.
- **Episodes** are single credits, as the environment's are: from the frame the ship answers the
  stick (after the select screen, or a continue) to GAME OVER. One can span recordings: the
  recorder cuts a sitting every five minutes, and recordings that join (equal RAM) are
  labelled as one. Credits after the first begin mid-game.
- **Rewards** are the game's own, over the frames each step covers (`covers`): normally 4, more
  where observations are missing. Start skips the scenes after a boss just as `stage` goes
  up, so eight of 29 stage clears would otherwise be lost. The export fails unless each
  episode's terms sum to its RAM's.
- **Start points**: each stage's start, every `--start-every-s` of play, and `--boss-lead-s` before
  each boss. `RetroEnv.reset(options={"state": ...})` takes them as they are; with
  `credits=1` the game starts on credit 1 wherever she was. The environment's no-op start
  runs first, and `survives_noops` is false where the longest one loses the ship.
- **Another game** needs an entry in `gthrl.demos.GAMES`: where its RAM says the character and the
  boss, and how long its starts take.

## Kickstart

`kickstart.py` pretrains a policy on a demo set, and PPO then goes on from it with a pull toward a
frozen copy that fades to nothing. It doesn't treat the play as expert play.

```python
reward = functools.partial(kickstart.score_rise_rewards, score_rise=1.0, life_loss=-1.0, stage_bonus=1.0)
chosen = kickstart.select(demos, drop_before_loss=30, reward=reward, gamma=0.995, unknown_weight=0.01)
steps = kickstart.Steps(demos, training_recordings, chosen, frame_stack=4, device=device)
imitation = kickstart.Imitation(policy, steps, config, updates=1952, learning_rate=lr_at, seed=1, log=log)
while not imitation.done:
    imitation.step()                                  # save(path) and load(path) in between

trainer = OverlapTrainer(envs, policy, ppo, teachers=[Teacher(frozen_copy, LinearDecay(0.5, 500_000, 2_500_000), 1.0, {0: 0})], ...)
trainer.count_pretraining(imitation.steps)            # whole rollouts; they count in total_steps
```

- **What is learned from** (`select`). Left out: the ``drop_before_loss`` steps up to each lost
  ship, counted in frames across the recordings of a sitting, so a ship lost just after a join
  reaches back into the recording before; scenes; steps while a new ship flies in; and invalid
  steps. On the Gunbird set 45,428 of 54,139 valid steps are left at 30 steps.
- **The critic's targets** are the discounted returns of the recorded play under the caller's
  reward. Where a recording stops inside an episode the rest of the return is unknown: targets
  in which it would weigh more than ``unknown_weight`` are left out (the actor still learns
  from those steps).
- **The critic can't shape the features.** The encoder, the core and the policy heads learn from the
  actions alone; the critic heads learn the returns from the features as they are, with a gradient
  clip of their own. Trained together under one clip, the value loss's gradient in the encoder was
  over a hundred times the imitation's on the Gunbird set, whose returns reach 30.
- **Batches.** Without a core, shuffled steps. With one, ``batch_size / sequence_length``
  streams walk whole runs with the core's state carried from batch to batch, so dropped steps
  are seen and only masked from both losses. A batch is a function of the seed and the update's
  number, so a resumed run goes on exactly where it stopped.
- **Memory.** `Steps` keeps every frame on the device as uint8: about 18 KB a step at 112x160
  grey, 1 GB for the Gunbird set. Drop it before making the environments.
- **`held_out`** compares the network on unseen recordings with always predicting
  `action_frequencies`. A network that doesn't beat that has learned nothing from the frames.
  ``margin_interval`` says how sure that is (a bootstrap over blocks of steps), and ``parts``
  gives the same for a part of the action, such as its direction.
  Beating those frequencies isn't enough when the best of several looks is kept: on the Gunbird set
  a network that saw one unchanging frame did so too. Pick on one recording and judge on another,
  against ``ce_constant`` (no constant guess does better there) and a blind control: the same
  training on `Steps.blind`, compared by `against_blind`. ``value_error`` is the critic's.

### Saturated gates

The encoders end in a ReLU without normalisation, so nothing bounds the size of the features. In
phase 1 on the Gunbird set the features an LSTM read grew from an RMS of 0.12 to 37 to 58, 97 to 99%
of its gates saturated, and it learned nothing. ``ActorCritic(core_norm=True)`` puts a LayerNorm
between the encoder and the core. It is off by default, which is what earlier checkpoints have.

## Resuming

`Trainer.save` writes (through `gthrun.resume.save_ckpt`, atomically) the policy, the
optimiser, the iteration and step counts, the config, the seed, the total steps, each
invocation's start and env seed, and the RNG states: gthrun's (CPU torch, numpy, Python, CUDA)
plus the MPS generator's. `Trainer.load` refuses a checkpoint whose config, seed or total
steps differ, and goes on with its TF32 setting ("TF32"). Emulator states aren't saved: a resumed run starts new episodes (reset with a
seed derived from the run's seed and the iteration), so a resumed run isn't bit-identical to an
uninterrupted one, and the episode in progress at the stop is lost from the statistics.
`train_atari.py` writes a checkpoint every `--checkpoint-every` iterations, at the end, and
when the memory guard trips (exit code 3, gthrun's `GUARD_EXIT`); rerun it with `--resume`,
which first drops the lines of `curve.jsonl` and `episodes.jsonl` past the checkpoint (written
before a crash or kill between checkpoints), so the logs hold each iteration once.

## Memory

RL here has no dataset, so there are no shard caches to size: memory is the main process
(torch, the policy, the rollout buffers: `num_steps x num_envs` stacked uint8 frames on the
device, 128 x 8 x 4 x 84 x 84 = 29 MB for CleanRL's settings) and one process per environment.
The guard (`gthrun.memguard.MemoryGuard`) measures the private memory of the whole process
tree, environment processes included, and `train_atari.py` takes the cap as the required
`--ram-cap-gb`; the hard ceiling is gthrun's default (1.25 x cap + 1.5 GB). Measured on the
Mac (M-series, 16 GB, MPS), 8 Pong environments, 4096 steps:

| Arm | Peak private (tree) | Peak resident (tree) | Steps/s |
|---|---|---|---|
| Nature CNN, 4 frames | 1.84 GB | 0.89 GB | 973 |
| IMPALA CNN, LSTM 128, 1 frame | 1.91 GB | 0.92 GB | 429 |

(Short runs: the first iteration's start-up is in the rate. While every environment process
still imported torch (below), the rows read 2.85 GB, 2.00 GB, 479 steps/s and 2.93 GB, 2.15 GB,
246 steps/s.)

On Windows (TheaterPC, RTX 3080, CUDA) the guard's private memory is the commit charge, which
CUDA torch inflates: the main process alone commits about 6.5 GB at start while 1.1 GB is
resident. Nature CNN, 8 Pong environments, 8192 steps: peak private 7.74 GB, peak resident
2.08 GB, 1193 steps/s. So `check.sh --cuda`'s smoke caps at 10 GB, not 4.

**Keep torch out of the environment processes.** `ProcessVecEnv` spawns them, and spawn
imports the parent's main script in each (as `__mp_main__`), so a script's module-level imports
load into every environment. `train_atari.py` imports torch and the gthrl modules that use it
inside `parse()` and `main()`: with them at module level, each environment process held 511 MB
resident instead of 45 MB, and the run above peaked at 14.77 GB private and 5.83 GB resident.
A script that drives `ProcessVecEnv` should do the same; `test_environment_processes_stay_free_of_torch`
runs `train_atari.py` as `__mp_main__` and fails if it loads torch.

On Linux the guard's private memory is the anonymous resident set, which leaves out the shared
memory that `ProcessVecEnv` passes observations through. **CUDA on Linux hasn't been measured
yet**, so `check.sh --cuda` keeps the 10 GB cap there.

**In a container** (a rented machine, [docs/pods.md](../../docs/pods.md)):

- `/proc` shows the whole host's memory and CPUs. `memguard.caps` uses the container's own memory
  limit where there is one, but give a run on a shared machine an explicit `--ram-cap-gb` all the
  same, and set thread counts by hand (`torch.set_num_threads`, `OMP_NUM_THREADS`): nothing here
  reads the CPU limit.
- `/dev/shm` is often only 64 MB, and the environments' observations live there. Check it before a
  run (`df -h /dev/shm`): when it is full, a process dies with a bus error, not with a message.

## Where the time goes

Every training logs where each iteration's time went, in `times.jsonl` beside its checkpoint (`timing.py`). Nothing has
to be switched on, and it changes no bit of what is learned (`tests/test_timing.py`, whole trainings with and without).
`python3 lib/gthrl/speed/times.py <run folder>` prints the split over the run and names what takes the most;
`speed.times.status(<run folder>)` gives an experiment's scheduler the same for its `status.json`.

The file starts with a header (`"kind": "header"`): what the run is (`about=`, the trainer's argument), its seed and
settings, the commits of this repo and the harness, the machine, the card, its driver, CUDA and torch, and a schema number.
Each start of the training adds one. Then a line per iteration:

| Field | What it holds |
|---|---|
| `t` | When it ended, in Unix seconds; in the header, when the training started |
| `wall_s` | From the start of this iteration to the start of the next |
| `cpu` | The main thread's time by what it did, in seconds. They add up to `wall_s`: time goes to one name at a time |
| `gpu` | The card's own time by phase, `idle` between them, and `span`, which they add up to. Null except on CUDA |
| `gpu_timed` | Per sampled phase: launches timed, launches made |
| `workers` | The environments' processes in the rollout: busy, idle, waiting for their group's slowest, CPU time, resets. Only with `overlap.make_groups` |
| `teachers` | How many teachers were at work |
| `cut` | True for an iteration that an exception ended, such as an experiment's stop |

The main thread's names:

| Name | Time |
|---|---|
| `games` | Waiting for the environments (with the lockstep `Trainer`, their whole step) |
| `act`, `act_wait` | Launching the policy's and the teachers' passes; waiting for the action to arrive from the card |
| `send`, `store` | Sending the actions; reading the results, uploading them and launching what stores them |
| `record` | Recording the rollout's launches as CUDA graphs, in a start's first iteration and when a teacher fades out |
| `returns` | Launching the bootstrap value and the advantages |
| `turn` | Waiting for this run's turn on the card ("Taking turns") |
| `update`, `update_wait` | Launching the update, which also waits whenever the card's queue is full; waiting for it to end |
| `details` | "What the update did" |
| `log`, `save` | The `log` callback, with all the experiment does there (snapshots, checks); the checkpoint |
| `timing`, `other` | Reading the clocks and events; the rest |

- **Evaluation runs in processes of its own** ("Evaluation") and isn't in the split. An experiment that evaluates
  in the training process can give it a name: `with trainer.times.span("evaluation"):`.
- **The card's times come from CUDA events** around each phase: `act`, `store`, `returns`, `update` (with its `epochs`)
  and `details`. They are read once the next iteration is over and the card says they are done, never waited for, so a
  line is written one iteration late, and a kill loses up to two. `finish`, at the end of the training, waits for the last.
- **Acting and storing are sampled:** about 8 of an iteration's launches of each are timed, others every time, and the
  mean counts for all of them. `idle`, the rest of `span`, is as much an estimate. The line's `gpu_timed` says how many
  of how many were timed; a traced iteration times every launch and has none. **Read these over at least 33 iterations**,
  after which each launch was timed once: one slow launch counts 32 times in its line, whose `idle` can even be negative.
  Against iterations that timed every launch, on the RTX 3080: the same within 0.5% for one run, 2 to 4% higher for two
  that share the card (over about 180 iterations each).
- **A phase counts from just before its first launch to its last kernel's end.** With `OverlapTrainer` acting is one launch,
  storing two and the returns three, so that is their kernels' time with the short gaps between them and, when the
  card was idle, the time a launch takes to reach it. On the RTX 3080 acting and storing read 191 ms an iteration where
  a trace has 154 ms of kernels: take them as upper bounds too. The lockstep `Trainer` launches kernel by kernel, and the update is thousands: there
  the gaps between them count too, and the times are upper bounds. `speed/profile_run.py`
  tells kernels from gaps: in a traced update of stack-kick with the fused kernels 708 ms were kernels and 135 gaps,
  and the events gave the same sum within 1%. Tracing itself adds about 50 ms to that update. Another process's work on the card counts in whatever phase it interrupts.
- **A teacher's time isn't told apart under `OverlapTrainer`**: it is recorded in one launch with the policy's pass. `act`
  before and after its weight reaches 0 shows what it costs. The lockstep `Trainer` has it as `teach`.
- **A time line:** `trainer.times.trace("trace.json", 3)` before or during `train` writes the next three iterations
  for ui.perfetto.dev: the main thread, the card and each environment.
- **A full disk doesn't stop a training:** it warns once and logs no more to that file.
- **The header names the computer** (`machine`): leave it out of anything copied into this public repo.
- **What it costs:** `measure=False` turns all of it off, to measure that. On the RTX 3080 under Windows (stack-kick, fused
  kernels, measuring switched while it trained, 2026-12-22), in time per iteration, with 95% intervals:

  | | One run | Two runs taking turns, each |
  |---|---|---|
  | As it is | +0.1% (-0.3 to +0.4) | +0.4% (-0.1 to +0.8), +0.5% (-0.2 to +1.1) |
  | Every act and store timed | +0.6% (+0.2 to +0.9) | +5.2% (+4.7 to +5.8), +5.4% (+4.7 to +6.1) |

  So don't put events around something that runs hundreds of times an iteration without `calls=`. The clock in the
  environments' processes was on throughout; it takes 1.5 us of a step of about 6 ms.

## What the update did

`details.jsonl`, beside `times.jsonl` and with the same header, has a line per iteration (`details.py`):

| Field | What it holds |
|---|---|
| `epochs` | `approx_kl`, `clipfrac` and `grad_norm`, each the mean of an epoch's minibatches |
| `advantage` | Its smallest, 5%, median, 95% and largest value, before the minibatches normalise it |
| `actions` | How often each action was chosen, by head |
| `value_error` | By head and by how far into its game a step is (`details.PHASES`, in agent steps): the steps, the squared error of the values against the returns, and the returns' variance |
| `weight_norm`, `update_norm` | Each parameter's norm after the update, and that of its change in it |
| `dead_units` | Every 16 iterations, for each ReLU of the encoder: how many channels or features are 0 everywhere on 256 of the rollout's observations |

The `log` callback's row also gets `grad_norm` and `grad_norm_max` (before clipping), `grad_clipped` (the share of
minibatches whose gradient was clipped), `adv_mean` and `adv_std`. It all only reads the training: the card's part
joins the update's one synchronisation, and dead units take a small forward pass with PyTorch's kernels.
A resumed run logs again what lay past its checkpoint: of two lines for an iteration the later one counts.

## Profiling a run

`speed/profile_run.py` trains N real runs side by side, warmed up and with the evaluator busy, and
writes where the time and the memory go. It starts 2026-12-12-gunbird-2x2's own trainer processes
(that experiment's `src/` must be in the checkout), so what is measured is the code that trains. Its
docstring has a full command; N is whatever the cases say:

```sh
python -I -B -u -X utf8 lib/gthrl/speed/profile_run.py --out <new folder> --scale full --device cuda \
    --data-dir <harness data> --rom-dir <ROMs> --networks <copies of finished runs> --at checkpoint \
    --cases stack-kick lstm-kick 'stack-kick*2' stack-kick+lstm-kick 'stack-kick*3' \
    --ram-cap-gb 26 --card-cap-gb 9 --gpu-cap-gb 0
```

Each case goes through these phases, every run in the same one at the same time:

| Phase | Gives |
|---|---|
| `plain` | With nothing slowed down: steps/s, the rollout, the update and the wait for environments per iteration; CPU use per thread, core and kind of process, over time; RAM per kind of process, and the trainer's after each stage of its start; how long finished environments wait for their group's slowest and for the main thread; the GPU's busy share, memory and clock from `nvidia-smi` |
| `cprofile` | `cprofile.txt`: the main thread's Python calls |
| `trace` | `trace.json` (for Perfetto) and `operators.txt`. From the trace: the GPU's busy share, what the main thread does in each part of the loop, and every copy between CPU and GPU, with the copying told apart from the waiting for earlier kernels |
| `memory` | What is live on the GPU at the peak of one minibatch, by owner, beside the allocator's reserved total and the whole card's use. On the CPU and MPS, which keep no such history, only what autograd saves |

- **Results.** `report.md` has the tables, `<case>/report.json` everything, and `needs.json` what
  one run of each cell needs (GPU memory, RAM, busy cores, CPU and GPU time per 1,000 steps) and the
  machine it was measured on, for a program that decides how many runs go where. A cell's needs come
  from its cases alone (the mean, with each case's steps/s beside it), so measure each alone too.
- **A case that doesn't fit** (the RAM guard or the GPU memory) is reported with its reason, and the
  next one starts. "Fits" is unknown when something else stopped the case (a trainer's death, a missing
  network) or `nvidia-smi` never gave the card's memory.
- **Read the tracing phases for shares, not speed.** Only `plain` gives steps/s. With several runs a
  kernel's interval can include time the GPU spent on another process. On CUDA autograd works on its
  own thread while the main thread waits, so the backward's row counts that thread's CUDA calls.
- **Memory comes from the undisturbed phase only**, from the runs' start to its end: the tables' peaks,
  "Fits" and `needs.json`. The later phases' own records take gigabytes, so each has its own peak in
  `report.json` (`peaks`), and a case that hits a cap in one of them still fits.
- **Side by side, cap each trainer.** PyTorch keeps 5.3 GB for a Gunbird run's 3.2, and on Windows two
  runs past the card's end don't fail: on TheaterPC (an RTX 3080, 10 GB) two stack-kick runs fell from 631
  steps/s in all to 362, or stalled. `speed/share.py` gives each run its cap from `needs.json` and what the
  card and the RAM have free (at least `--margin` over what is live, and an even part of what is left over
  but for 0.2 GB: a cap with nothing to spare ended runs at the next small change), refuses runs that can't fit, and says how many fit and what stops one more;
  `profile_run.py --needs <needs.json> --margin 0.12` uses it in place of `--gpu-cap-gb`. A run alone gets
  no cap. On Windows the GPU memory PyTorch holds counts against the RAM cap
  too, so a cap saves both.
- **The margin.** 12% over the live peak is the lowest that worked for every case on TheaterPC (one seed and
  one try each, then three more minutes): lstm-kick ran out of memory at 10%, with phase 1 and from a
  checkpoint; stack-kick at 6% from a checkpoint, though it passed at 2% with phase 1, since what fits depends
  on how the memory happened to be cut up. It cost no speed. Measure it again when the network or the batch changes.
- **What the needs cover.** With `--demos` a kickstarted run first trains a short phase 1 with all it keeps on
  the GPU, with the case's `--conv-tf32` and `--encoder-kernels`, as PPO. On the Gunbird recordings with PyTorch's
  kernels phase 1 took 2.6 GB live, below PPO's 3.2, so PPO set the cap (measured before the TF32 setting, with it on;
  PPO's 3.2 holds without it too). With `--encoder-kernels fused` PPO takes 2.0 GB live (stack-kick, measured),
  which is below phase 1's 2.6 with PyTorch's: phase 1 with ours isn't measured yet, so a kickstarted run's cap
  for the fused kernels has to come from a case with `--demos`. Phase 1's part grows with the recordings.
  Without `--demos`, phase 1 isn't in them. They also leave out the snapshots and the
  evaluator's recorded games, and they come from minutes of training on Windows, not from a whole run.
- **What a faster GPU would do:** `--update-share 0.5` or `0.25` trains each update on that part of its
  minibatches, so the CPU launches as much while the GPU computes less. For speed only; such a case gives
  no needs. Each case also reports its CPU thread-seconds per 1,000 steps.
- **`--take-turns`** lets one run update at a time ("Taking turns"); the tables show the wait for it.
- **`--at`** matters: `start` has the teacher's network at work in every step, `checkpoint` has what
  its weight was there. Untrained networks (no `--networks`) lose their ships soon, so resets are too frequent.
- `tests/test_speed.py` checks that a measured run trains to the same weights, bit for bit (on the CPU).

## Psikyo's games

Called "Strikers 1945" before Samurai Aces joined it, which is how the 2026-12-31-family-psikyo experiment refers to it.

The games' entries live in each experiment's own `scoring/game.py`, and finished experiments are
frozen. So a game that no experiment has trained on yet is prepared here, as Strikers 1945 was and
Samurai Aces is: `strikers.py` and `samurai.py` hold what each entry needs, `psikyo.py` what the two
share, and `strikers_look.py` checks either on the real game with an experiment's training code. An
experiment that trains on one adds a line to its `scoring/game.py`,
`SAMURAI = samurai.add(sys.modules[__name__])` (from `gthrl import samurai`) or
`STRIKERS = strikers.add(...)`, and its name to its settings' games. It also has to choose what its
per-game tables say of the game: three-games' `boss/shared.py` names each game's measure for stopping
a pair (Gunbird's is ships lost a minute in stage 1, the others' over the whole game) and has no line
for these.

**The harness.** Samurai Aces needs a harness with games/samuraia, its [ram] as the README there
has it, and `samuraia` in `cores.HIDES_FRAMES`: later than `HARNESS_COMMIT` in `check.sh`, which
has to move before an experiment can train on it. Strikers 1945 works with the pinned one.

**What the games are to the training code.** The same as Gunbird wherever it was checked: the Psikyo
board and FBNeo, a picture of 224 by 320 turned upright, the same two buttons and so the same 36
actions, a shot that has to be tapped (held, it fires once), three ships, an episode that ends at
GAME OVER, and the ship's x and y in the same pixels. The harness lists all three under
`cores.HIDES_FRAMES`, so a step's unseen frames aren't drawn.

**What differs, and what the entries do about it** (the harness's games/s1945/README.md and
games/samuraia/README.md have the evidence for every address):

| | Gunbird | Strikers 1945 | Samurai Aces | The entry |
|---|---|---|---|---|
| A boss is on screen | one byte | no byte: the stage's script has come to its boss's step | no byte: an object runs a script that only bosses run | `boss` reads the scripts' addresses from the 128 object slots |
| The background in a fight | stands | runs on, over the same rows | runs on; the front layer also jumps to 0 in three of the eight stages' fights, and goes back in some | `scroll` is 0 in a fight and while its boss falls, as Batsugun's is in a fight |
| The background elsewhere | stands at a mini-boss | runs on at three places where the script waits for large enemies (stages 6 to 8 of a loop, 1,300 to 3,200 frames each) | runs on at two such places (1,372 to 2,710 frames), and for 388 frames before one stage's boss, the second half of them backwards | `scroll` is 0 at `WAITS`, so they are stops of the stage like a mini-boss's |
| Where a stage starts | | | the layers hold the last stage's end for 1 to 2 frames after the stage count rises, then jump to 0 | `scroll` is 0 until the new stage's script runs. If that is within the unit in which the layers jump, its first ground is paid, 4 frames at most |
| The shot's level | mapped | not mapped | mapped, 0 to 3 | `power` reads 0, one level, in Strikers 1945 |
| A boss killed or outlasted | a kill's points | not known | no one threshold: a boss shot down pays 25,000 to 60,000, one of them in small parts; one outlasted pays 0 | no clear counts as a kill (`kill_points=None`); the reward's rules "BEFORE" pay every clear alike |
| A bomb | the ship stands still | the same | the bomb carries the ship about, by 52 and 74 pixels from the start | none needed; `buttons` measures the ways beside it |
| Items on screen | a table of 32 slots | not mapped | not mapped | none |
| A new ship's bombs | | 2, which are no pickup | 2 | `refills=True` |
| Ground paid between a fight's last unit and the clear | 4 frames at each of 2 clears | 32 to 92 frames at each of 8 clears: 0.3 to 0.9 of reward, beside 10 for the clear | none at any of 8 clears | `scroll` is 0 while the boss falls, which doesn't cover all of that time in Strikers 1945; left so, and bounded at 120 frames by `alive` |

Ground is paid by the frame in which the background moved, whatever the distance, and never taken
back. So a jump of 13,000 pixels can't be charged, but without the entry's rule a layer that goes back
would be paid as if it went on.

**What that leaves unpaid.** In Strikers 1945 the three waits: without the rule the kept-alive game
below would have been paid for about 5,900 frames of ground there, a quarter of the game's 22,108. In
Samurai Aces the middle boss of the harness's stage F, the ninjas before E's boss, and the 388 frames
before D's boss. Of those last, the first 197 frames show new ground, which would be worth 2.0 of
reward a loop; they are given up because the way back, over the same 190 pixels, has the same script.
In both games the unit of 4 frames in which the script comes to a wait still pays its 4 frames: the
position goes to 0 on it, with no boss up.

**Sprite labels.** `sprite_hw = "psikyo"` gives Strikers 1945 the same raw sprite lists and owner
planes as Gunbird (the harness's docs/recording-format.md, "Sprite labels", and
docs/sprite-boards/psikyo.md, where 30.3% of its measured sprites show no pixel, against 8.7% of
Gunbird's). They say where sprites are, not what they are: every experiment that used them for
Gunbird brought a table of its own (which codes are bullets, a role per code and palette), and
those tables, the bullets' place in the memory and the ship's hit box would have to be made anew
for this game. Samurai Aces' labels haven't been looked at. The harness has no object lists or graphs of another kind.

**The checks on the real game** (`strikers_look.py`; it needs the ROMs, so CI runs none of it):

```
python -I -B lib/gthrl/strikers_look.py --data-dir <the harness's data> --rom-dir <the ROMs> [--game samuraia] [--parts ...] [--out found.json]
```

It copies an experiment's `src` (`--src`, by default 2026-12-29-three-games') to
`runs/strikers-look-<experiment>/src` (`samurai-look-` for the other), adds the entry to the copy and runs these parts with the
copy's code, each in a process of its own (`--has-entry` for a src that has the entry itself):

| Part | What must hold, or what is measured | On the Mac: Strikers 1945, 2026-12-31 | Samurai Aces, 2027-01-01 |
| --- | --- | --- | --- |
| `pay` | In random games to their end, the training's lost ships, stage clears and points are the harness's own reward terms (`GameReward`) in every unit of 4 frames; the pay returned is the weights on those; a planted miscount shows | 6 games, 0 differences | 6 games, 0 differences |
| `alive` | The same in a game whose ship is kept alive through 8 stages (Strikers 1945's loop 1; Samurai Aces' loop 1 and the next stage, by which the front layer has jumped in all three fights where it does): 8 clears, each with its boss seen before; no ground paid in a fight, or at a wait past the unit that came to it, and at most 120 frames between a fight and its clear; in Samurai Aces none in a unit where a layer goes back or is set anew, but a new stage's first 4 frames, with at least so many such units as `BACKWARDS` says. Beside it a Gunbird game of 2 stages, for the 120 | 16,711 units, 153 ships lost, 0 differences; the layers moved in 8,430 units of fights and 1,486 of 1,532 units at waits | 18,879 units, 164 ships lost, 0 differences, nothing paid between a fight and its clear; the layers moved in 8,113 units of fights and 1,320 of 1,364 at waits; they went back or were set anew in 3 units of fights, 47 before a fight and 13 around a stage's start, all unpaid. Through both loops (14 stages, by hand): the same, but 12 frames paid as three stages began |
| `picture` | The mean of the pictures cut out around the ship's place by the memory shows the ship only if the picture is upright and half the screen's size; the same rule holds in Gunbird, and both pictures are 160 by 112 | sharpness 1.43 upright against 0.38 at most otherwise (Gunbird: 0.87 against 0.38, 2.3 times where the rule asks 2: a harness change that blurs Gunbird's ship a little would fail the part for Gunbird's sake) | sharpness 1.34 upright against 0.37 at most otherwise |
| `buttons` | The actions are Gunbird's 36 and press the same buttons; held on the real game, each moves the ship its way (beside where the bomb alone carries it) and takes a bomb exactly when it holds the bomb; the tapped shot scores more than the held one | 36 actions, 18 bombs, 3,500 points tapped and 0 held | 36 actions, 18 bombs, 1,900 points tapped and 200 held |
| `ends` | With no button pressed, three ships are lost, only the third ends the game, with one game over, and the next game starts with three: the same in Gunbird | the same events in both | the same events as Gunbird |
| `replay` | A stored game played again from its seed and decisions gives the same pictures and pay, a changed decision doesn't, and the experiment's video check (`boss.look.filmed`) plays it back | 504 decisions, identical | 626 decisions, identical |
| `speed` | A measurement, which fails only if a game doesn't run: frames a second of one environment as training makes it, memory reads and resets included | three runs on a busy Mac (load 14): 1,154 to 1,591, Gunbird 1,358 to 1,736, Batsugun 1,718 to 2,067; the best rounds 1,782, 1,822 and 2,155. Not told apart from Gunbird's; 109 MB a process | three runs of three rounds, each game alone but on a Mac in use (load 6 to 7): 1,609 to 1,890, Gunbird 2,714 to 2,946, Batsugun 1,904 to 2,037. About two thirds of Gunbird's and near Batsugun's; 86 MB a process |
| `train` | The experiment's short training on real games (`boss.look.together`): the real scheduler, trainer and environments on the CPU, one network on the game, Gunbird and Batsugun | 100 iterations, every game played and was paid for ground and for scores | 100 iterations, every game played and was paid for ground and for scores |

The guards were taken out one by one in Samurai Aces' `alive`. Without D's wait 188 frames of ground
were paid in units where the front layer goes back; with the layers as they are, those, 52 frames
around the stages' starts and 5,280 at the waits; without the boss sign the part fails at every stage.

**A layer that goes back in Strikers 1945** is paid for, and stays so: the stored agents
learnt with it, and both sides of every comparison had it. Samurai Aces' entry doesn't do it. It is
352 frames in the game above, worth 3.5 beside 221 for all its ground. 348 of them are in the stage whose
script starts at 0x40638, where the front layer swings back by 1 to 4 pixels a frame while the back
layer goes on. The rest are single units in which a layer is set anew. Another 60 are paid
around the stages' starts.

Reading a row of Strikers 1945's entry takes 25 microseconds against 3 for Gunbird's (the object slots are
read twice), and Samurai Aces' takes about as long (18 to 30 on a busy Mac), about 1% of the 2.2 to 3.5 ms that 4 frames of the game took. No part uses a GPU: the speed on a
card, and whether a network that knows Gunbird loads with new action and value layers, belong to
the experiment's own checks on that card. A part that breaks counts as failed and the others still
run, so `--out` always has what was found; on Windows nothing has been run.

`tests/test_strikers.py` and `tests/test_samurai.py` check the readings on made-up memory, the entry in three-games' code (a
made-up game with a wait, a fight, a boss's fall and lost ships, paid as the rules say), the copy,
and that each part's judgement notices planted faults; with `GTHRL_DATA_DIR` and `GTH_ROM_DIR`
(holding `gunbird.zip` and `s1945.zip` or `samuraia.zip`) set the first also runs `pay`, `picture`, `buttons` and `ends`.

## MPS

- **No float64.** MPS has no double type; the vector env's rewards are float64, so the
  trainer converts them to float32 before they reach the device.
- **The MPS generator isn't in `gthrun.resume.rng_state`** (CPU, numpy, Python and CUDA only).
  `gthrl.device.rng_state` saves it beside gthrun's; a gthrun change could fold it in.
- **`nn.LSTM`'s backward aborts on MPS** (torch 2.10, macOS 26) when it's stepped one time step
  at a time with batch size 1 (a recurrent minibatch of one environment): a Metal assertion,
  `[MPSNDArrayDescriptor sliceDimension:withSubrange:] subRange.start (15) is not less than
  length of dimension[2] (1)`, kills the process. The core steps `torch.lstm_cell` on the
  LSTM's own parameters instead (the same computation; `test_core_equals_nn_lstm`).
- **Every `.item()` synchronises.** Per-minibatch statistics stay on the device and are read
  once per update; the rollout's one synchronisation a step is the sampled action going to the
  environments.
- **Shared-memory observations.** With `copy=False` the vector env's observations are a view of
  shared memory that the next step overwrites. The trainer copies them out at once: under `OverlapTrainer` on CUDA
  into a pinned buffer of its own (`device.Upload`), from which a copy the main thread doesn't wait for goes to the
  GPU; otherwise to the device, blocking (a non-blocking copy could read the next step's frame). On the CPU device
  `.to(copy=True)` is needed, since `.to("cpu")` would alias the buffer.
- **The GPU slot.** Tests that take the `device` fixture run on every device the machine has,
  MPS included, so `check.sh` on the Mac uses its GPU: run it under the Mac's GPU slot.

## Testing

`check.sh` (no flags) builds the venv (gthrun's pins), the harness at `HARNESS_COMMIT` and its
test core under `runs/gthrl/`, then runs `tests/`: the encoders and the policy (masks, head
routing, the LSTM's resets), GAE against its definition, the distillation KL, life loss, the
frame stack, the transformer over squares ("Squares and a game token"), a minibatch learned in parts ("Learning in parts"), the overlapped rollout (the same buffers as the lockstep one's, with a policy that
draws nothing at random), a teacher's falling weight, the kickstart (what is dropped, the critic's targets, both
networks learning a made-up set, the carried core state, resuming), and PPO end to end on the harness's test core through `ProcessVecEnv` (it learns
to hold the scoring button; recurrent and multi-head runs; distillation pulls toward a
teacher; checkpoint and resume), and the readouts on a test-core game with lives and a
`[reward]` table (`tests/rl_support.py`, `rewarded_env`: the weighted term sums equal the
return, across same-step resets and in the trainer's log), and the evaluator (a seed plays
the same game whatever ran before it and in a spawned process; recordings; the summary), the evaluation pool (workers killed, crashed, hung
or out of memory lose no game), the distance clocks, and
clips (a recording to MP4 and back: frame count, size, rate and which frames it shows), Strikers 1945's and Samurai Aces' readings and entries ("Psikyo's games"), and the
demo set's rules and a whole export of test-core recordings, the profiling ("Profiling a run"), and the time split and the update's details ("Where the time goes"). CI runs it on macOS and, with the Linux CUDA venv,
on Ubuntu 24.04, both on the CPU (`.github/workflows/lib-gthrl.yml`).

`check.sh --mps` (or `--cuda` on TheaterPC or a Linux GPU machine) adds the Pong smoke: `train_atari.py` for 4096
steps under CleanRL's protocol, a 4 GB cap (10 GB with CUDA: "Memory"), the summary in
`runs/gthrl/pong-smoke-*`. It needs
`GTHRL_DATA_DIR` (the harness's data directory, with `cores/ale_libretro.<ext>`) and
`GTH_ROM_DIR` (a directory holding `pong.bin`: ale-py 0.12.1's `ale_py/roms`, installed in a
venv; the harness's docs/roms.md, "Atari ROMs").

With `GTHRL_DEMOS=<an exported Gunbird set>`, `GTHRL_DATA_DIR` and `GTH_ROM_DIR` (here holding
`gunbird.zip`) set, `check.sh` also runs `tests/test_demos_gunbird.py`, which holds the set against
first-loop's environment and networks; without them those tests are skipped, so run them after
each export.

`GTHRL_HARNESS_DIR=<a harness checkout>` builds that checkout as it stands instead of the pin,
for work against harness branches not yet on main; the committed pin is always a main commit.

## The Pong check (stage 2)

CleanRL's protocol at 10M steps, for comparison with its published range: frameskip 4 with the
max over the last 2 frames, no sticky actions, up to 30 no-op starts, fire on reset, life loss
as an episode end (for this check only: the shmup experiments treat a lost life as a penalty,
plan D13), rewards clipped to their sign, 84x84 grey through the harness's resize (area
interpolation), 4 stacked frames, 8 environments, and ppo_atari.py's hyperparameters
(`CLEANRL_ATARI_PPO`).

**The reference.** CleanRL's PPO page gives `ppo_atari.py` on PongNoFrameskip-v4
**20.36 ± 0.20** (3 seeds; openai/baselines' PPO 20.512 ± 0.50):
<https://docs.cleanrl.dev/rl-algorithms/ppo/#experiment-results_1>. The page says "average
episodic returns" without saying over which episodes, and doesn't state the steps; 10M is
`ppo_atari.py`'s `total_timesteps` default
(<https://github.com/vwxyzjn/cleanrl/blob/master/cleanrl/ppo_atari.py>). Our measure is the
mean return of the last 100 finished games (Pong has no lives, so a game is an episode), and a
run passes when it falls in or above the range, 20.16 to 20.56. One seed against a 3-seed
spread is a weak test: a seed that passes is evidence, one that falls short is a curve to
read, not a verdict.

**Results** (December 2026, seed 1, harness `a9d071a`). Both runs used gthrl at the commit
"lib/gthrl: keep torch out of the environment processes; Windows smoke cap" as it was when they
ran (`773a357`, the TheaterPC run directory's name, `run-773a357`); the review folded a test and
README text into it since, and the commits after it change only docs and `results/`. Each run's
`summary.json`, `episodes.jsonl` and `log.txt`, every tenth curve row, and `check.json` (every
number below) are in `results/pong-cuda/` and `results/pong-mps/`, written by
`results/summarize.py` (its docstring defines each number):

| | TheaterPC, CUDA (RTX 3080, Windows 11) | Mac, MPS (Apple silicon, 16 GB, macOS 26) |
|---|---|---|
| Last-100 mean return | **20.88** (± 0.32, min 20): pass | **18.63** (± 3.14, min 3): short |
| Mean return per 1M steps | −14.8, 6.9, 10.9, 16.6, 19.2, 19.8, 20.1, 20.4, 20.6, 20.9 | −14.5, 6.8, 11.0, 11.5, 11.1, 11.2, 12.0, 13.2, 15.5, 18.3 |
| Steps/s | 1356 | 1132, 1090, 1126 (three invocations) |
| Wall clock | 2 h 3 min (7374 s), one invocation | 2 h 30 min running (about 8990 s) over three invocations |
| Rollout / update time | 6005 s / 1358 s (update 18%) | 6225 s / 2743 s (update 31%) |
| Peak memory | 7.75 GB private (commit charge), 2.08 GB resident, 0.21 GB VRAM; 45 MB per environment process | 6.00 GB footprint (the cap) in the first two invocations, 2.98 GB in the 1.2M-step last; 1.27 GB resident |

(The CUDA `log.txt` opens with two lines from an earlier attempt in the same directory that
stopped at start on a 6 GB cap, before the Windows cap was raised: "Memory".)

The Mac run falls short. It rose with the CUDA run to 3M steps, then held at about 11 until
7M before climbing again, and was still climbing at 10M (96 of its last 500 games scored below
15; the CUDA run's none). Its PPO statistics track the CUDA run's (approximate KL and clip fraction per 1M
steps within 0.01, explained variance within 0.1; entropy lower from 4M, 1.02 to 1.19 against
1.22 to 1.33), so nothing points at the update: what differs is the device's kernels
(MPS against cuDNN, so a different trajectory from the same seed) and the two resumes at 4.39M
and 8.79M steps (a resume reseeds the environments, `invocations` in its summary). One seed
can't tell a plateau of this seed's trajectory from a device effect: that needs more seeds on
the Mac (and on CUDA), not tuning.

**MPS footprint grows.** On MPS the process's physical footprint grows about 1 MB per
iteration (1024 steps) while `torch.mps.current_allocated_memory()` and
`driver_allocated_memory()` stay flat; on the CPU device it doesn't. From 1.6 GB at start it
reaches a 6 GB cap after about 4.3M steps, which is what stopped the first two invocations
(the guard writes a checkpoint, and `--resume` continues). Policy forward, sampling and the
`.cpu()` of the action account for a fraction of it (about 1.7 KB a call); the rest is in the
update. A Mac run longer than about 4M steps needs a higher cap or resumes.

**What it means for throughput.** The curve splits each iteration into the rollout (the
environments' steps plus the policy's inference, a device round trip every step) and the
update. On CUDA the rollout ran at 1665 steps/s and the Nature CNN's update at about 7400 steps/s
of experience (MPS: 1606 and 3650), and a run's rate is about `1 / (1/rollout + 1/update)`: with
this encoder a game reaches 1000 steps/s on CUDA when its rollout runs at about 1160 steps/s or
faster. The environments alone are much faster than the rollout: `results/envrate.py` (the same
8 environments and protocol, random actions, no policy) stepped Pong at 11,900 steps/s on the
Mac, so there about 86% of the rollout's time is the policy's per-step inference and its
synchronisation, not emulation. A slower emulator adds its own time per step to that: a game
whose 8 environments alone step at E steps/s rolls out at about `1 / (1/E + 1/R)`, with R the
inference-only rate (about 1860 steps/s on the Mac, from these two). The split on TheaterPC
comes from first-loop's measure stage, on Gunbird itself.
