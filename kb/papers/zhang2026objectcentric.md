---
id: zhang2026objectcentric
title: "Object-Centric World Models from Few-Shot Annotations for Sample-Efficient Reinforcement Learning"
authors: [Weipu Zhang, Adam Jelley, Trevor McInroe, Amos Storkey, Gang Wang]
year: 2026
venue: ICLR 2026
url: https://arxiv.org/abs/2501.16443
arxiv: 2501.16443
doi:
pdf_sha256: 57b7d3b0ca875e2c5f62e77cde2c63d5cb2c59b11577a7c4ce1f1cd653e039d9
tags: [world-model, object-centric, boss-fights, reward-design, atari-100k, hollow-knight]
area: model-based-rl
area2: object-centric
status: read
read: 2026-12-21
---

# Object-Centric World Models from Few-Shot Annotations for Sample-Efficient Reinforcement Learning

## TL;DR

OC-STORM adds object features from a frozen video segmenter, prompted with a few annotated frames,
to a world model. At 100k samples it raises Atari mean human-normalised score (median barely) and
returns on six Hollow Knight bosses, though one boss's win rate falls and one stays unbeaten.

## Problem

World models trained to reconstruct pixels spend capacity on large backgrounds and miss small
objects that decide the game, such as the boss in Hollow Knight (Sec. 1, p. 1, Fig. 1, p. 2). Earlier
object-centric RL needed game memory, task-specific training or simple scenes (p. 9).

## Method

### Setup

- Input: the current frame, resized to 64×64 for the visual branch, and K object feature vectors from
  SAM2 or Cutie; K is set by hand per environment (Sec. 3.1, p. 3).
- 6 annotated mask frames per Atari game, 12 per Hollow Knight boss (App. G.1, p. 24).
- Hollow Knight: screen captured at 9 FPS, keyboard signals sent, hit and hit-by events logged by a
  game modding plugin; actions are 8 keys, each pressed or not (App. E.3, App. E.4, p. 19).

### Architecture and sizes

- Object latents 16×16 categoricals (MLP VAE), visual latents 32×32 (CNN VAE) (Sec. 3.2, p. 4).
- Spatial-temporal transformer over K object tokens and one visual token: 2 layers, width 256,
  4 heads, dropout 0.1 (Sec. 3.3, p. 4, Table 7, p. 25).
- A DreamerV3 (recurrent) backbone variant is also tested (Sec. 3.3, p. 4).

### Objective

- World model: reconstruction, symlog two-hot reward, termination BCE and two KL losses with free
  bits, the representation one weighted 0.5 (App. B.1, p. 15).
- Actor-critic on imagined rollouts as in DreamerV3; γ 0.985, λ 0.95, entropy 1e-3, critic EMA 0.98
  (App. B.2, p. 16, Table 7, p. 25).
- Hollow Knight reward: +1 for a hit on an enemy, scaled by damage over the base attack; being hit
  gives no penalty but a virtual termination in the training targets while play goes on (App. E.5,
  p. 20).

### Training and compute

- 100k samples per game or boss (about 3.1 h of play at 9 Hz for Hollow Knight); train ratio 1; batch
  32 of length 32; 512 imagination starts, context 4, horizon 16 (Sec. 4.1, p. 5, Sec. 4.2, p. 6,
  Table 7, p. 25).
- Atari, RTX 3090: 6.27 h per run with both modules and 3 objects, against 3.67 h for STORM
  (Table 5, p. 23).
- Atari: 5 seeds, 20 evaluation episodes each. Hollow Knight: 3 seeds, 20 runs each (Sec. 4.1, p. 5,
  Sec. 4.2, p. 6, Table 4, p. 18).

### Design choices

- Feature vectors over segmentation masks, and Cutie over SAM2: higher Atari scores (C2) (Sec. 4.1,
  p. 6).
- Keep the pixel branch beside the objects: the authors say objects don't encode walls and
  navigable space (C6) (Sec. 7, p. 9).
- Termination on being hit instead of a -1 penalty (C4) (App. E.5, p. 20).
- MLP actor and critic, not attention: the attention policy was slower to move from returning the
  ball to scoring in Pong (App. F.1, p. 22).

## Assumptions

- A1: The policy is learned in imagination from a world model, with the sample budget at about 100k
  (400k for one boss run) (Sec. 4.1, p. 5, Table 4, p. 18).
- A2: The decision-relevant objects can be found and tracked by the pretrained segmenter from a few
  hand-annotated frames (Sec. 3.1, p. 3, Sec. 7, p. 9).
- A3: The reward and the being-hit signal are exact game events, read by a mod (App. E.3, p. 19).
- A4: One agent per game or boss, each trained from scratch with its own annotations (reader's
  inference, App. G.1, p. 24).
- A5: A boss fight with dense feedback: hits on the boss are frequent rewards (reader's inference
  from the per-hit reward), and an episode lasts about 300 to 700 steps (App. E.5, p. 20, p. 21).

## Claims

- C1: At 100k frames on 26 Atari games, Cutie-feature OC-STORM has mean/median human-normalised score
  134.8%/43.8% against 114.2%/42.5% for STORM; with a DreamerV3 backbone, 119.4%/42.6% against
  106.6%/33.2% [A1, A2, A4] (Table 1, p. 5).
- C2: Cutie vector features give higher scores than SAM2 features (124.6%/35.0% mean/median) and
  than mask inputs (107.2%/35.5%), which are about on par with STORM [A1, A2, A4] (Sec. 4.1, p. 6,
  Table 1, p. 5).
- C3: On Atari games whose objects the segmenter finds reliably, the mean rises from 147.7% to 186.2%;
  on the others, from 80.8% to 83.4%, comparable to the baseline [A1, A2, A4] (Sec. 4.1, p. 6,
  Table 1, p. 5).
- C4: The paper says its reward (+1 per hit, virtual termination on being hit) is more robust than
  the +1 hit / -1 damage of earlier Hollow Knight work: on Mantis Lords its return ends higher, on
  Hornet Protector the two curves end about equal (read from the plots; two bosses only). The
  authors say neither qualitative nor quantitative results show the agent sacrificing itself to deal
  more damage; no numbers are given for that [A1, A3, A5] (App. E.5, p. 20, Fig. 6, p. 20).
- C5: Six Hollow Knight bosses at 100k samples, OC-STORM against STORM: mean return is higher on all
  six; win rate is higher on three (Hornet Protector 100 vs 66.7%, Mage Lord 48 vs 5%, Mantis Lords
  83.3 vs 71.7%), equal on two (Mawlek 98.3%, Pure Vessel 0%) and lower on God Tamer (55 vs 70%). A
  400k run beats Pure Vessel 13.3% of the time against STORM's 6.7% [A1, A2, A3, A4, A5]
  (Table 4, p. 18).
- C6: Two stated limitations: identical objects in one scene may not be tracked correctly, and object
  features encode walls and navigable space poorly [A2] (Sec. 7, p. 9).
- C7: With the object module alone (no visual input), zeroing object features at random to simulate
  segmentation failures lowers Boxing and Pong returns as the failure rate rises [A1, A2] (Sec. 5.2,
  pp. 7-8, Fig. 3, p. 7).
- C8: Against a public model-free Rainbow implementation on Hornet Protector, the method learns in
  fewer samples; the authors call the comparison not strictly fair [A1, A3] (App. E.6, Fig. 7,
  p. 21).
- C9: Against other published Atari 100k methods it is not the best: mean 134.8% is below DIAMOND's
  145.9% and Δ-IRIS's 138.3%, and median 43.8% is below Δ-IRIS's 59.4%, TWM's 50.5% and DreamerV3's
  48.7% [A1] (App. C, Table 2, p. 17).
- C10: On four Meta-World tasks OC-STORM is generally more sample-efficient than STORM, and on some
  also beats MWM, whose curves are taken from that paper. Its weakest result is pick-out-of-hole,
  ending near 7% success against MWM's roughly 24%; basketball stays under 20% too (read from the
  plots) [A2] (Sec. 5.3, p. 8, Fig. 4, p. 8).

## Implementation notes

- γ 0.985 at 9 FPS weighs about 7 s ahead (1/(1-γ) ≈ 67 steps), shorter than a 300 to 700 step
  episode (source: assumption, worked out from App. E.3 and Table 7).
- Charms are fixed in all boss runs to Unbreakable Strength, Quick Slash, Soul Catcher and Shaman
  Stone (source: App. E.3, p. 19).
- Object features are set to 0 when the segmenter loses an object (source: App. G.2, p. 24).
- Authors' page: oc-storm.weipuzhang.com, not opened (source: Abstract).

## Limitations / open questions

- The zeroing test (C7) used the object module only, so it doesn't show how the full method
  degrades when segmentation fails (reader's observation).
- Stated: duplicated instances and geometric structures (Sec. 7, p. 9).
- The Atari median moves little (42.5% to 43.8%), so the mean's gain comes from some games (C1).
- Open question: the reward comparison (C4) is two bosses and one of them shows no difference; no
  table or seed count is given for it.
- Open question: would termination on being hit and per-hit reward work for a model-free learner?
  Nothing here tests it.

## Related

- uses [[hafner2024mastering]]: its actor-critic, and DreamerV3 as one of the two world-model backbones.
- related [[alonso2024diffusion]]: DIAMOND, on the same 26-game benchmark, has the higher mean (C9).
- related [[ye2021mastering]]: an earlier method at the same 100k budget, with lookahead search.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
