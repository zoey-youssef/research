---
id: wang2023describe
title: "Describe, Explain, Plan and Select: Interactive Planning with Large Language Models Enables Open-World Multi-Task Agents"
authors: [Zihao Wang, Shaofei Cai, Guanzhou Chen, Anji Liu, Xiaojian Ma, Yitao Liang]
year: 2023
venue: NeurIPS 2023
url: https://arxiv.org/abs/2302.01560
arxiv: 2302.01560
doi:
pdf_sha256: 67ecbecab28d74f399eb932d40d60bd3c58dda27f2020db06363d0715d20915f
tags: [llm-planner, goal-conditioned, replanning, hierarchical, minecraft]
area: llm-agents
area2: hierarchical-rl
status: read
read: 2026-12-20
---

# Describe, Explain, Plan and Select: Interactive Planning with Large Language Models Enables Open-World Multi-Task Agents

## TL;DR

An LLM plans language sub-goals for a learned goal-conditioned Minecraft controller; on a failed
goal it gets a text description of the state, explains the error and replans, and a learned selector
picks the nearest of parallel goals. Average success about doubles over one-shot and feedback planners.

## Problem

In open worlds, long tasks need many dependent sub-goals, so one-shot LLM plans fail, and plans that
ignore what is near the agent are slow or infeasible (Sec. 1, pp. 1-2).

## Method

### Setup

- Input: a task instruction; the planner outputs sub-goals `g1..gK` in language, the controller
  `π(a | s, g)` executes them one at a time (Sec. 2, p. 3, Sec. 3.1, p. 4).
- Tasks: Minecraft SkillForgeChain tasks from an empty inventory (plus an axe), in 8 groups MT1-MT8,
  3000 to 12000 steps at 20 Hz; success rate over at least 30 runs (Table 1, p. 7, Sec. 4.2, p. 7, App. B, p. 18, App. F, p. 25).

### Architecture and sizes

- Planner and explainer: an LLM with no weight updates (Codex `code-davinci-02` planner,
  `text-davinci-03` explainer), prompted with two demonstrations; plans are code-like lines with
  preconditions (Prompt 1, p. 5, App. C.3, p. 22, App. C.4, p. 23, Table 17, p. 20).
- Descriptor: game symbols (inventory, biome, failed step) turned into text; not a VLM in
  practice (Sec. 3.2, p. 5, Table 17, p. 20).
- Selector: predicts the steps remaining to finish each candidate goal from the state and picks the
  smallest via a softmax; goal-sensitive Impala CNN, can share the controller's backbone (Sec. 3.3, Eq. 2, p. 6).
- Controller: behaviour-cloned, goal-sensitive Impala CNN, MineDojo observations (RGB, yaw/pitch,
  GPS, 3×3 nearby blocks), 42 discrete actions, 262 goals (App. C.1, pp. 20-21).
- Plan text is mapped to controller goals by an LLM parser plus Sentence-BERT similarity (App. C.4, p. 23).

### Objective

- Selector: minimise `-log μ(h_t(g) | s_t, g)` for the true remaining horizon (Sec. 3.3, p. 6).
- LLM: no training. Controller: imitation learning of its cited method (App. C.1, p. 21).

### Training and compute

- not stated

### Design choices

- Replan with a self-explanation on failure instead of one plan (C3, C4).
- Choose among parallel goals by predicted horizon instead of a fixed or CLIP-scored order (C6).
- Event-triggered LLM calls: the description is sent when a goal fails (Sec. 3.1, p. 4).

## Assumptions

- A1: A goal-conditioned controller exists that can execute each language sub-goal (Sec. 2, p. 3, App. C.1, pp. 20-21)
- A2: The environment exposes symbolic state (inventory, biome) to describe it and detect success (Sec. 3.2, p. 5, App. C.4, p. 23)
- A3: The LLM already knows the game's recipes and preconditions from pretraining (App. C.2, p. 22)
- A4: The prompt carries worked demonstrations for the domain (App. C.4, p. 23)
- A5: Failed sub-goals can be retried within the episode budget (reader's inference, Table 1, p. 7)
- A6: Offline trajectories with goal-completion times exist to train the selector (Sec. 3.3, p. 6)
- A7: The task tolerates the planner's latency; the game is not said to run during LLM calls (reader's inference)

## Claims

- C1: On Minecraft groups MT1-MT8, DEPS averages 48.56% success against 25.77% for the best baseline (Code as Policies), and 39.36% without the selector, with the same controller, demonstrations and OpenAI LLM family [A1, A2, A3, A4, A5, A6, A7] (Sec. 4.1, p. 7, Table 2, p. 8)
- C2: Baseline LLM planners score 0 or near 0 on MT6 to MT8 [A1, A2, A3, A4, A7] (Sec. 4.2, p. 7, Table 2, p. 8)
- C3: Success rises with the maximum number of replanning rounds; with no replanning against unlimited it is 28.6 vs 79.8 on MT1, 37.1 vs 79.5 on MT2 and 0.6 vs 12.6 on MT7 [A1, A2, A3, A4, A5, A6, A7] (Sec. 4.3, Table 4, p. 9)
- C4: The authors report that DEPS over Codex, GPT-3, ChatGPT and GPT-4 reaches "almost identical" success although GPT-4's one-shot plans are about twice as accurate as the other LLMs' [A1, A2, A3, A4, A5, A6, A7] (App. C.2, Table 19, p. 22)
- C5: The selector raises average success from 39.36% to 48.56%, up to 2.7x on efficiency-sensitive MT7 (4.60 to 12.56) [A1, A2, A3, A4, A5, A6, A7] (Sec. 4.2, Table 2, p. 8)
- C6: With 2, 3 and 4 parallel candidate goals, the horizon-predicting selector gains +22.3%, +29.2% and +32.6% success over a fixed order, and beats CLIP and MineCLIP goal selectors [A1, A2, A3, A4, A6, A7] (Sec. 4.3, Fig. 4, pp. 8-9)
- C7: DEPS plans also run with another controller and game version: with STEVE-1 on MineRL it gets 84.05 (MT1), 80.32 (MT2), 24.25 (MT3), 9.16 (MT5) and 1.84 (MT8), against 79.77, 79.46, 62.40, 29.24 and 0.59 with the MineDojo controller [A1, A2, A3, A4, A5, A6, A7] (Sec. 4.2, Table 3, p. 8)
- C8: In a text world with the game's recipes and no controller, DEPS gets 100 (MT1) to 50 (MT8), so the authors attribute the drop on MT6-MT8 mainly to the controller [A2, A3, A4, A5] (Sec. 4.2, Table 3, p. 8)
- C9: ObtainDiamond succeeds 0.59% of the time within 10 minutes without task-specific fine-tuning [A1, A2, A3, A4, A5, A6, A7] (Sec. 4.4, p. 9)
- C10: With an oracle controller DEPS reaches 60% on ObtainDiamond, against 0.6% with the cloned one, so the controller is the main bottleneck [A1, A2, A3, A4, A5, A6, A7] (App. E, p. 24)
- C11: On diamond-run milestones, success falls from 96.7% (logs) through 31.6% (iron ore) to 8.7% (iron pickaxe) and 0.6% (diamond) [A1, A2, A3, A4, A5, A6, A7] (App. E, Fig. 9, p. 25)
- C12: On 10 ALFWorld tasks (5 runs each) DEPS without selector gets 76.0% against 52.0% for zero-shot planning with replanning, 30.0% Inner Monologue and 10.0% zero-shot; all fail Pick Two & Place [A1, A2, A3, A4, A5] (App. A.1.2, Table 6, p. 16)
- C13: On five tabletop tasks DEPS without selector ties the one-shot zero-shot planner (80.0% each; Inner Monologue 56.4%) [A1, A2, A3, A4, A5] (App. A.2.2, Table 8, p. 17)
- C14: A LLaMA2-13B finetuned on Minecraft web text plans better than pretrained LLaMA2-70B (90/80/70/80 vs 60/50/40/50% on four tasks) and is close to Codex [A1, A2, A3, A4, A5, A6, A7] (App. C.2, Table 20, p. 22)
- C15: The authors claim DEPS is the first zero-shot multi-task agent that can robustly accomplish 70+ Minecraft tasks [A1, A2, A3, A4, A5, A6, A7] (Abstract, Sec. 7, p. 10)

## Implementation notes

- A sub-goal runs until the success detector (inventory change, or the LLM asked about the state) or its step limit (600 steps for most skills, 3000 iron, 12000 diamond) (source: App. C.4, p. 23, Table 18, p. 21)
- Codex's token limit caps replanning at about 7 to 8 rounds (source: Table 4, p. 9)
- LLM settings (temperature and the like) are OpenAI defaults (source: Sec. 4.1, p. 7)
- How often the selector re-scores during a sub-goal is not stated (source: Sec. 3.3, p. 6)
- Code is released at github.com/CraftJarvis/MC-Planner (source: Abstract)

## Limitations / open questions

- Relies on closed LLMs (Sec. 6, p. 10)
- Step-by-step planning is a bottleneck to scaling; dead ends may not occur in these environments and could be overlooked (Sec. 6, p. 10)
- LLM latency, call counts and cost are not reported
- Internal inconsistencies: the text says 71 tasks, the result tables cover 69 (Table 1 and Table 21, p. 7, p. 26), and the appendix task lists number 76 with 13 in MT4 where Table 1 says 6 (p. 19, p. 7); DEPS's 48.56 average matches a 69-task weighting of Table 2 (reader's arithmetic), though the same weighting gives 38.80 for DEP (printed 39.36) and 25.84 for Code as Policies (printed 25.77); Table 6's BUTLER average (37.0%) does not match its rows (p. 16)
- The paper says the planner can finish all tasks (p. 3), but Table 21 has DEPS at 0.0 on iron_chestplate and hopper_minecart (p. 26)
- Table 19 does not bear out "almost identical" on hard groups: DEPS on MT6 ranges from 6.0 (ChatGPT) to 16.19 (GPT-4) (p. 22)
- Open question: the baselines were re-implemented for Minecraft by the authors (Sec. 4.1, p. 7), and DEPS uses Codex where three baselines use text-davinci-03

## Related

- uses [[lifshitz2023steve1]]: the controller for DEPS's MineRL results (Table 3).
- related [[wang2024voyager]]: also an LLM planner with error feedback in Minecraft, acting through code and a skill library instead of a learned controller.
- related [[tan2025cradle]]: LLM planning over screen input with reflection on failures, pausing the game while it reasons.
- related [[shridhar2021alfworld]]: DEPS evaluates on ALFWorld against its BUTLER agent (App. A.1).
- related [[simateam2024instructable]]: a language-goal low-level agent that could sit under such a planner; SIMA's goals come from humans.
- related (our setting), untested: a slow model could issue a goal to our small shmup policy and replan on a detected event (life lost, boss arrival); this paper's gain needs an LLM that already knows the game (A3, learned from plentiful game text, which an obscure shmup may not have), symbolic state for the description (A2), a controller per goal (A1) and calls the game can wait for (A7). The controller was the main bottleneck (C8, C10). The selector is learned and needs no LLM call to rank the plan's parallel goals; its speed is not reported.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
