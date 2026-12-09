---
id: cowling2012information
title: "Information Set Monte Carlo Tree Search"
authors: [Peter I. Cowling, Edward J. Powley, Daniel Whitehouse]
year: 2012
venue: IEEE Transactions on Computational Intelligence and AI in Games 2012
url: https://eprints.whiterose.ac.uk/id/eprint/75048/
arxiv:
doi: 10.1109/TCIAIG.2012.2200894
pdf_sha256: 411bfea5fc255992417246fd2f016459196c92f4aa46ae2ff5fcb1029171f563
tags: [mcts, ismcts, determinization, hidden-information, simultaneous-moves, games]
area: model-based-rl
area2:
status: read
read: 2026-12-08
---

# Information Set Monte Carlo Tree Search

<!-- Read: the White Rose Research Online copy (University of York deposit), all 25 pages. PDF
     page 1 is the repository cover, so printed page N is PDF page N - 118. The record calls it
     the submitted version; the pages carry the journal's typesetting. -->

## TL;DR

Searches one tree of information sets, sampling a determinization per iteration, instead of one
tree per sampled world. At 10,000 iterations it beats determinized UCT in LOTR: The Confrontation,
only partly in Phantom (4,4,4), and is on a par in the card game Dou Di Zhu.

## Problem

Determinization (searching sampled perfect-information states) splits the budget over trees,
duplicates work, and suffers strategy fusion: it assumes different actions can be chosen in states
the player cannot tell apart (Sec. I, p. 2, Sec. III-B, p. 5). Nonlocality is a further weakness
named in prior work.

## Method

### Setup

- Games of imperfect information with an environment player for chance; three kinds of
  imperfection: hidden state (information sets), partially observable moves and simultaneous moves
  (Sec. I, p. 2, Sec. II, pp. 3-4).
- Domains: Lord of the Rings: The Confrontation (LOTR:C: two players, 4x4 board, hidden piece
  identities, simultaneous combat cards, chance), Phantom (4,4,4) (neither sees the other's marks)
  and Dou Di Zhu (three-player card game) (Sec. V-A, pp. 11-12, Sec. VI-A, pp. 14-15, Sec. VII-A,
  pp. 16-17).

### Architecture and sizes

- Determinized UCT: sample states uniformly from the information set, build an independent UCT
  tree for each, play the root move with most visits summed over trees (Sec. IV-D, p. 8).
- Cheating UCT (benchmark only): sees the true state, as one tree or an ensemble (Sec. IV-C, p. 7).
- SO-ISMCTS: one tree whose nodes are the root player's information sets; each iteration samples a
  determinization and is restricted to the branches legal in it (Sec. IV-E, pp. 8-9, Alg. 1, p. 10).
- Availability counts replace the parent visit count in UCB1, since the legal actions at a node vary
  between iterations ("subset-armed bandit") (Sec. IV-B, p. 7).
- SO-ISMCTS+POM merges opponent actions the root player cannot tell apart into one move edge, which
  implies a random opponent choice among them (Sec. IV-F, p. 10).
- MO-ISMCTS keeps one tree per player, descended together, each over that player's information
  sets and moves (Sec. IV-G, p. 11, Alg. 2, p. 11).
- Simultaneous moves are modelled as sequential hidden choices; at those nodes the bandit is EXP3,
  not UCB (Sec. III-C, p. 6, Sec. IV-E, p. 9).
- Chance nodes (at most four equiprobable outcomes) are visited evenly (Sec. III-C, p. 6).
- Rollouts are uniformly random to the end of the game (App. A, p. 23). Exploration constant 0.7
  everywhere (Sec. IV-A, p. 7).

### Objective

- none

### Training and compute

- No learning. 10,000 iterations per decision by default; timing on a 2.53 GHz Intel Xeon E5630
  desktop with 6 GB RAM (Sec. V-B, p. 13, Sec. VIII, p. 20).

### Design choices

- One tree over information sets instead of one per determinization (C2, C7).
- A tree per player to model what the opponent can and cannot see (C6).
- No belief distributions: determinizations are uniform, on the view that robust strategies
  usually matter more than inference in these games (Sec. I, p. 3). Untested here.
- Determinization settings per side in LOTR:C chosen from C1: 10 determinizations of 1000
  iterations as Dark, one of 10,000 as Light; cheating ensemble 10x1000 (Sec. V-C, p. 13).

## Assumptions

- A1: Hidden states are sampled uniformly from those consistent with what the player has seen; no
  belief is inferred from the opponent's actions (Sec. I, p. 3, Sec. III-B, p. 6).
- A2: The rules are known and can be simulated from any sampled state (reader's inference,
  Sec. IV-E, pp. 8-9).
- A3: Random playouts reach the end of the game and give a usable value estimate (reader's
  inference, App. A, p. 23).
- A4: During search the opponent is treated as knowing the searcher's own hidden information
  (Sec. X, pp. 22-23).
- A5: Winning strength is measured between the paper's own search agents, mostly at a fixed
  iteration count (reader's inference, Sec. V-C, p. 13).

## Claims

- C1: In LOTR:C, with 10,000 total iterations, determinized UCT plays worse as determinizations
  increase: against a Dark 40x250 opponent, a Light 1x10,000 player significantly outperforms a
  Light 40x250 one, by 22.9%; the cause is fewer iterations per tree (tree depth 8.6 vs 4.1) [A1,
  A2, A3, A5] (Fig. 6, Sec. V-B, p. 13).
- C2: In LOTR:C at 10,000 iterations, win rates averaged over both sides and all opponents are about
  0.37 for determinized UCT (10x1000 as Dark, 1x10,000 as Light) against 0.46 SO-ISMCTS, 0.44 SO+POM
  and 0.47 MO-ISMCTS (read off); ISMCTS significantly beats determinized UCT [A1, A2, A3, A4, A5]
  (Sec. V-C, p. 13, Fig. 8, p. 14, Sec. IX, pp. 21-22).
- C3: In LOTR:C, as Dark, determinized UCT (10x1000) is beaten by all three ISMCTS variants (10,000
  iterations) by a large margin; as Light (1x10,000, a single tree) the gap to MO-ISMCTS is about
  4.4%, significant at 95% [A1, A2, A3, A4, A5]
  (Sec. V-C, pp. 13-14).
- C4: The three ISMCTS variants show no significant difference in LOTR:C, and results with random
  initial setups support the same conclusions [A1, A2, A3, A4, A5] (Sec. V-C, p. 14).
- C5: Against two expert and five intermediate humans in LOTR:C, MO-ISMCTS won 14 of 32 games as
  Light and 16 of 32 as Dark, from random initial setups (unlike the other LOTR:C runs), which the
  authors call evenly matched and strong; its weakest point
  is combat card play, wasting strong cards [A1, A2, A3, A4] (Sec. V-D, p. 14).
- C6: In Phantom (4,4,4) at 10,000 iterations the combined ranking, significant at 95%, is cheating
  ensemble, cheating single tree, MO-ISMCTS, determinized UCT (40x250), SO-ISMCTS, SO+POM; the
  authors argue strategy fusion is what matters there [A1, A2, A3, A4, A5]
  (Fig. 10, Sec. VI-B, pp. 15-16, Sec. IX, p. 22).
- C7: In Dou Di Zhu over 5000 deals played 75 times each, playing Landlord against determinized-UCT
  non-Landlords, win rates are 43.6% determinized UCT (40x250), 42.3% SO-ISMCTS (10,000 iterations,
  the only variant tested) and 56.5% cheating UCT [A1, A2, A3, A4, A5]
  (Sec. VII-B, p. 17, Sec. VIII, p. 20).
- C8: On the 1421 deals where cheating beats determinization, ISMCTS is significantly better than
  determinized UCT; on the 3562 with no significant difference, determinization is better; in the
  remaining 17 determinized UCT beats cheating UCT [A1, A2, A3, A5] (Fig. 11, Sec. VII-B, pp.
  17-18).
- C9: The authors attribute ISMCTS's lack of gain in Dou Di Zhu to an information-set tree whose
  branching is often an order of magnitude larger: opponents' leading plays number about 88 per
  determinization but 754 unique over 40 and 1500 over 1000 determinizations
  [A1, A2] (Table II, Sec. VII-C, pp. 18-19, Sec. IX, p. 22).
- C10: Against a commercial flat Monte Carlo agent (1000 games, two copies of it as opponents),
  determinized UCT (40x250) and ISMCTS (10,000) both win significantly more; with 100 times its
  usual simulations all three are not significantly different [A1, A2, A3]
  (Fig. 12, Sec. VII-D, p. 19).
- C11: SO- and MO-ISMCTS are two to four times slower per iteration than determinized UCT
  [A2] (Fig. 13, Sec. VIII, p. 20).
- C12: In LOTR:C by CPU time, MO-ISMCTS is slightly inferior to determinized UCT at 1 s per decision
  and significantly stronger at 3 s or more, the gap growing to 30 s (500 games per side)
  [A1, A2, A3, A4, A5] (Fig. 14, Sec. VIII, p. 20).
- C13: In Phantom (4,4,4), above 1.5 s per move both ISMCTS variants get weaker relative to
  determinized UCT, which the authors attribute to deeper search under the assumption that the
  opponent sees hidden information, making losses look certain [A1, A2, A4, A5]
  (Fig. 15, Sec. VIII, pp. 20-21).
- C14: In Dou Di Zhu, giving 0.25 to 8 s per decision does not significantly change the relative
  strength of ISMCTS and determinized UCT, though SO-ISMCTS appeared slightly weaker with less than
  1 s [A1, A2, A3, A5] (Sec. VIII, p. 20).
- C15: The algorithms are not very sensitive to the UCB1 exploration constant in these games, with
  performance falling outside 0.5-1 [A5] (Sec. IV-A, p. 7).
- C16: ISMCTS does not address nonlocality, and cannot exploit the opponent's lack of information;
  belief distributions are left as future work [A1, A4] (Sec. IX, p. 21, Sec. X, pp. 22-23).
- C17: Branching factor permitting, ISMCTS searches deeper than determinized UCT for the same
  budget; it shows promise where deep search helps or strategy fusion hurts, and no immediate
  benefit where information sets hold very many legal moves [A1, A2, A3] (Sec. IX, p. 22).
- C18: The algorithms are not designed explicitly to seek mixed policies, but they often act mixed
  anyway, choosing different actions in the same state because Monte Carlo simulation is random;
  MCTS often fails to find Nash policies in imperfect-information games, and convergence of
  MO-ISMCTS is unproven
  [] (Sec. I, p. 3, Sec. X, p. 22).

## Implementation notes

- EXP3: p(a) = γ/K + (1 - γ) / Σ_b exp((s(b) - s(a)) η), γ = min(1, sqrt(K ln K / ((e - 1) n))),
  η = γ/K, with s(a) the importance-weighted reward sum (source: Eq. 4-6, p. 6).
- Unvisited children are expanded at random; the final move is the root child with most visits
  (source: Alg. 1, p. 10).
- Dou Di Zhu moves with kickers are split into two decisions, base move then kicker, to cut the
  branching factor (source: Sec. VII-A, p. 17).
- LOTR:C experiments use one hand-designed initial setup; piece placement is not searched
  (source: Sec. V-A, p. 12).
- Determinizations in LOTR:C stay consistent with all identities revealed earlier (source:
  Sec. V-A, p. 12).

## Limitations / open questions

- The opponent is assumed to see the searcher's hidden information; randomising one's own as well
  would stop the search planning past the current move (Sec. X, pp. 22-23).
- Fig. 8's "Light" and "Dark" panels disagree with the text, which puts the large determinization
  gap on Dark; read off, the Light panel shows the large gap (about 0.34 vs 0.49) and the Dark panel
  the small one (about 0.40 vs 0.45). Fig. 7's heat map agrees with the text, so the panel titles
  look swapped; C3 follows the text (Fig. 7, p. 13, Fig. 8, p. 14, Sec. V-C, pp. 13-14).
- The abstract's claim of outperforming existing approaches does not hold for Dou Di Zhu, which
  the body calls on a par (Abstract, p. 2, Sec. IX, p. 22).
- Open question: all strength results use random playouts; whether a learned or LLM value or prior
  changes the comparison is not studied.
- Open question: Pokémon adds large simultaneous-move nodes at every turn; here simultaneity is one
  step of LOTR:C combat.

## Related

- related [[hao2023reasoning]]: MCTS with an LLM in a single-agent, fully observed setting, which
  has none of the hidden state handled here.
- related [[karten2025pokechamp]]: searches Pokémon with hidden stats filled from usage statistics
  and max-min over simultaneous choices, where this paper samples states per iteration.
- related [[schrittwieser2020mastering]]: MCTS with a learned model on perfect-information board
  games and Atari, with no hidden-information handling of this kind.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
