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
| `device` | `resolve` a named device (or `"auto"`: CUDA, MPS, CPU) and refuse one the machine lacks; `describe` it; the MPS generator's state, which `gthrun.resume.rng_state` leaves out |
| `encoders` | `NatureCNN` (DQN's, CleanRL's), `ImpalaCNN` (Espeholt et al. 2018: three conv + max-pool + two residual block stages), `make_encoder(kind, in_channels=, obs_hw=)` |
| `policy` | `ActorCritic`: encoder, optional LSTM core (CleanRL's ppo_atari_lstm.py), one actor and critic per game (`Head`: a name and an action mask) |
| `envs` | `retro_env` (a picklable `RetroEnv` factory, every protocol choice required), `CLEANRL_ATARI`, `FireOnReset`, the masks `atari_minimal_mask` and `distinct_actions_mask`, `game_config` |
| `readouts` | `readout` (one game's score, stage, cleared, lives lost, frames and each reward term's sum, from RAM and `info["reward_terms"]`), `VecReadouts` (the same per environment of a same-step-autoreset vector env, plus per-iteration term sums per game) |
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
  gives each environment's head. Masked logits are -1e9, not -inf, so the entropy stays finite.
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

## Resuming

`Trainer.save` writes (through `gthrun.resume.save_ckpt`, atomically) the policy, the
optimiser, the iteration and step counts, the config, the seed, the total steps, each
invocation's start and env seed, and the RNG states: gthrun's (CPU torch, numpy, Python, CUDA)
plus the MPS generator's. `Trainer.load` refuses a checkpoint whose config, seed or total
steps differ. Emulator states aren't saved: a resumed run starts new episodes (reset with a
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
| Nature CNN, 4 frames | 2.85 GB | 2.00 GB | 479 |
| IMPALA CNN, LSTM 128, 1 frame | 2.93 GB | 2.15 GB | 246 |

(Short runs: the first iteration's start-up is in the rate.)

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
  shared memory that the next step overwrites. The trainer copies them to the device at once,
  blocking (a non-blocking copy could read the next step's frame); on the CPU device
  `.to(copy=True)` is needed, since `.to("cpu")` would alias the buffer.
- **The GPU slot.** Tests that take the `device` fixture run on every device the machine has,
  MPS included, so `check.sh` on the Mac uses its GPU: run it under the Mac's GPU slot.

## Testing

`check.sh` (no flags) builds the venv (gthrun's pins), the harness at `HARNESS_COMMIT` and its
test core under `runs/gthrl/`, then runs `tests/`: the encoders and the policy (masks, head
routing, the LSTM's resets), GAE against its definition, the distillation KL, life loss, the
frame stack, and PPO end to end on the harness's test core through `ProcessVecEnv` (it learns
to hold the scoring button; recurrent and multi-head runs; distillation pulls toward a
teacher; checkpoint and resume), and the readouts on a test-core game with lives and a
`[reward]` table (`tests/rl_support.py`, `rewarded_env`: the weighted term sums equal the
return, across same-step resets and in the trainer's log). CI runs it on macOS (`.github/workflows/lib-gthrl.yml`).

`check.sh --mps` (or `--cuda` on TheaterPC) adds the Pong smoke: `train_atari.py` for 4096
steps under CleanRL's protocol, a 4 GB cap, the summary in `runs/gthrl/pong-smoke-*`. It needs
`GTHRL_DATA_DIR` (the harness's data directory, with `cores/ale_libretro.<ext>`) and
`GTH_ROM_DIR` (a directory holding `pong.bin`: ale-py 0.12.1's `ale_py/roms`, installed in a
venv; the harness's docs/roms.md, "Atari ROMs").

`GTHRL_HARNESS_DIR=<a harness checkout>` builds that checkout as it stands instead of the pin,
for work against harness branches not yet on main; the committed pin is always a main commit.

## The Pong check (stage 2)

CleanRL's protocol at 10M steps, for comparison with its published range: frameskip 4 with the
max over the last 2 frames, no sticky actions, up to 30 no-op starts, fire on reset, life loss
as an episode end (for this check only: the shmup experiments treat a lost life as a penalty,
plan D13), rewards clipped to their sign, 84x84 grey through the harness's resize (area
interpolation), 4 stacked frames, 8 environments, and ppo_atari.py's hyperparameters
(`CLEANRL_ATARI_PPO`). Not run yet.
