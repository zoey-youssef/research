---
id: llm-search-turn-based-games
title: What does a reasoning LLM add to search in turn-based games with hidden information and simultaneous moves, such as Pokémon VGC doubles?
areas: [llm-agents, game-agents, model-based-rl, offline-in-context-rl]
queries: [llm prior search game tree minimax opponent model, monte carlo tree search hidden information determinization, pokemon battle agent win rate ladder, llm agent game failure long-term planning, learned policy prior tree search action space, simultaneous moves nash equilibrium mixed strategy]
updated: 2026-12-19
---

# What does a reasoning LLM add to search in turn-based games with hidden information and simultaneous moves, such as Pokémon VGC doubles?

## Question

When both sides choose at once and each hides part of its team, what does a reasoning LLM add inside MCTS or minimax (as
policy, prior, opponent model, value or world model), how often, at what cost, and does it beat a search-free learned
policy? Ours: VGC doubles with an exact simulator.

## Short answer

- **Where the LLM sits.** As the whole policy, GPT-4 with retrieved knowledge, voting over three answers, won 64%
  against a heuristic bot in random singles ([[hu2024pokellmon#C5]]). Inside minimax over a battle simulator, proposing
  actions, predicting the opponent's and scoring leaves, GPT-4o won 84% against the Abyssal bot in Gen 9 OU, against 44%
  for one-step lookahead and 40% for the LLM-only agent ([[karten2025pokechamp#C1]]). As world model, action and reward
  source in MCTS with 20 iterations, a 33B model beat GPT-4 chain-of-thought in Blocksworld ([[hao2023reasoning#C1]]).
  No paper ablates the LLM out of a fixed search.
- **Cost.** No LLM Pokémon paper counts calls, tokens or seconds per decision; under the ladder clock, about a third of
  the minimax agent's games were lost on time ([[karten2025pokechamp#C8]]). A non-LLM search agent's win rate rose an
  estimated 0.59 points per doubling of its iterations, interval including zero ([[almamun2026placement#C12]]).
- **Hidden information.** The minimax agent fills hidden stats from usage statistics and LLM predictions
  ([[karten2025pokechamp#A3]]) and predicts opponents' replay actions at 13-16% top-1 ([[karten2025pokechamp#C14]]).
  MO-ISMCTS (one tree per player) beat determinization at a fixed iteration budget in two of three games; none infers
  beliefs ([[cowling2012information#C16]]).
- **A learned model, no LLM.** In Gen 4 singles against its own family, a search agent gained 9.8 points from it over a
  scripted prior at the root, less clearly inside the tree ([[almamun2026placement#C7]]); better offline accuracy did
  not carry over to win rate ([[almamun2026placement#C5]]).
- **Simultaneous moves.** The minimax agent picks a pure max-min move ([[karten2025pokechamp#A5]]). Information-set MCTS
  seeks a mixed policy with EXP3 at its one simultaneous step, LOTR:C combat ([[cowling2012information]]).
- **Singles vs doubles.** One VGC doubles policy with open team sheets and no LLM (cloning, then PPO) wins about 55%
  against a scripted heuristic bot ([[li2026teams#C1]]); adding depth-1 equilibrium search, with an over-predicting
  damage estimator ([[li2026teams#C12]]), in a separate test lowered win rate from 60% to 30-36% in all eight variants
  ([[li2026teams#C10]]).
- **The non-LLM baseline.** Metamon, offline RL without search, is estimated at the 89th-96th percentile of active Gen
  1-4 singles players ([[grigsby2025pokemon#C8]]), beat or drew a search bot ([[grigsby2025pokemon#C4]]) and beat the
  LLM-only agent 69-6 or better per generation ([[grigsby2025pokemon#C5]]); it never met the minimax agent. In Gen 9 OU
  a learned-model search agent won 48.8% [44.4, 53.2] against Metamon's Kakuna ([[almamun2026placement#C2]]).
- **Failure modes.** Panic switching, stall, switch-baiting, exploits; odd Metamon play on rare teams (table below).

## Evidence

### Where the LLM sits, what it adds and what it costs

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[hu2024pokellmon#C5]] | On top of ICRL and KAG (58%, 100 battles per row), CoT lowers the win rate to 54%, SC (k=3) raises it to 64% (above the human 59.84%) and ToT (k=3) gives 60% | [[hu2024pokellmon#A1]], [[hu2024pokellmon#A2]], [[hu2024pokellmon#A3]], [[hu2024pokellmon#A4]], [[hu2024pokellmon#A5]], [[hu2024pokellmon#A6]] | read | - |
| [[karten2025pokechamp#C1]] | In Gen 9 OU with Terastallization and custom teams, win rate against Abyssal / arena Elo / mean turns: PokéChamp GPT-4o 84% / 1268 / 15.7; PokéChamp Llama 3.1 8B 56 / 1204 / 16.9; PokéLLMon GPT-4o 40 / 1020 / 22.6; Abyssal - / 1117 / 17.9; one-step lookahead 44 / 1107 / 17.9; max power 16 / 885 / 19.5; random 0 / 399 / 21.2; at least 25 matches per pair and 100 games per method | [[karten2025pokechamp#A1]], [[karten2025pokechamp#A2]], [[karten2025pokechamp#A3]], [[karten2025pokechamp#A4]], [[karten2025pokechamp#A5]], [[karten2025pokechamp#A6]] | read | - |
| [[karten2025pokechamp#C2]] | In the same Gen 9 OU arena, PokéChamp GPT-4o beats PokéLLMon 76%, the Llama variant 56%, the one-step bot 76%, max power 80% and random 100%, with at least 25 matches per pair | [[karten2025pokechamp#A1]], [[karten2025pokechamp#A2]], [[karten2025pokechamp#A3]], [[karten2025pokechamp#A4]], [[karten2025pokechamp#A5]], [[karten2025pokechamp#A6]] | read | - |
| [[karten2025pokechamp#C11]] | PokéChamp-Fast, where the LLM picks between the one-step action and a truncated search, scored 1150-1310 ladder Elo without converging (3 March 2025); the authors attribute the drop to metagame shift after the LLM's data cutoff | [[karten2025pokechamp#A1]], [[karten2025pokechamp#A2]], [[karten2025pokechamp#A3]], [[karten2025pokechamp#A4]] | read | - |
| [[hao2023reasoning#C1]] | Blocksworld (at most 5 blocks) with LLaMA-33B and 4-shot prompts, success on 2/4/6-step cases (30/57/114): CoT 0.17/0.02/0.00, CoT pass@10 0.23/0.07/0.00, GPT-4 CoT 0.50/0.63/0.40, RAP with 10 iterations 1.00/0.86/0.26, RAP with 20 iterations 1.00/0.88/0.42 | [[hao2023reasoning#A1]], [[hao2023reasoning#A2]], [[hao2023reasoning#A3]], [[hao2023reasoning#A4]], [[hao2023reasoning#A5]] | read | - |
| [[karten2025pokechamp#C8]] | On the Gen 9 OU ladder against humans (1-7 September 2024; 150 s per player per game plus up to 15 s per turn; LLM not stated) about one third of games were lost on the clock; in the other two thirds PokéChamp won 76%, and after 50 games its Elo was above 1300 | [[karten2025pokechamp#A1]], [[karten2025pokechamp#A2]], [[karten2025pokechamp#A3]], [[karten2025pokechamp#A4]], [[karten2025pokechamp#A5]] | read | - |
| [[cowling2012information#C11]] | SO- and MO-ISMCTS are two to four times slower per iteration than determinized UCT | [[cowling2012information#A2]] | read | - |
| [[karten2025pokechamp#C6]] | Gen 8 random battles without Dynamax, win rate against Abyssal: PokéChamp GPT-4o 70%, Llama 64%, PokéLLMon GPT-4o 56%, one-step lookahead 44% | [[karten2025pokechamp#A1]], [[karten2025pokechamp#A2]], [[karten2025pokechamp#A3]], [[karten2025pokechamp#A4]], [[karten2025pokechamp#A5]], [[karten2025pokechamp#A6]] | read | - |

Rows 1-4, 6 and 8 are singles: 1-3 and 8 against bots and each other ([[hu2024pokellmon#A2]],
[[karten2025pokechamp#A6]]), 4 and 6 against ladder humans. In random battles the minimax agent won 70% against Abyssal
without Dynamax (row 8) and 56% with it, 14 and 20 points above the LLM-only agent ([[karten2025pokechamp#C7]]). Row 5
is fully observed and single-agent, the LLM predicting states ([[hao2023reasoning#A1]], [[hao2023reasoning#A2]]) and
scoring by token probabilities ([[hao2023reasoning#A5]]). The LLM-only agent's inference time is left out
([[hu2024pokellmon#A5]]).

### Hidden information and simultaneous moves

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[karten2025pokechamp#C14]] | Predicting the human action in replays, top-1 accuracy at Elo 1200 / 1400 / 1600 / 1800 is 30/26/27/30% for the player and 16/16/13/15% for the opponent, top-5 58/43/53/66% and 53/39/40/53%, against random baselines of 7% and under 1%; the replays are spectator views, reverse-engineered and padded with options by historical likelihood, and the paper gives neither the LLM nor the format | [[karten2025pokechamp#A3]], [[karten2025pokechamp#A4]] | read | - |
| [[cowling2012information#C2]] | In LOTR:C at 10,000 iterations, win rates averaged over both sides and all opponents are about 0.37 for determinized UCT (10x1000 as Dark, 1x10,000 as Light) against 0.46 SO-ISMCTS, 0.44 SO+POM and 0.47 MO-ISMCTS (read off); ISMCTS significantly beats determinized UCT | [[cowling2012information#A1]], [[cowling2012information#A2]], [[cowling2012information#A3]], [[cowling2012information#A4]], [[cowling2012information#A5]] | read | - |
| [[cowling2012information#C6]] | In Phantom (4,4,4) at 10,000 iterations the combined ranking, significant at 95%, is cheating ensemble, cheating single tree, MO-ISMCTS, determinized UCT (40x250), SO-ISMCTS, SO+POM; the authors argue strategy fusion is what matters there | [[cowling2012information#A1]], [[cowling2012information#A2]], [[cowling2012information#A3]], [[cowling2012information#A4]], [[cowling2012information#A5]] | read | - |
| [[cowling2012information#C7]] | In Dou Di Zhu over 5000 deals played 75 times each, playing Landlord against determinized-UCT non-Landlords, win rates are 43.6% determinized UCT (40x250), 42.3% SO-ISMCTS (10,000 iterations, the only variant tested) and 56.5% cheating UCT | [[cowling2012information#A1]], [[cowling2012information#A2]], [[cowling2012information#A3]], [[cowling2012information#A4]], [[cowling2012information#A5]] | read | - |
| [[cowling2012information#C8]] | On the 1421 deals where cheating beats determinization, ISMCTS is significantly better than determinized UCT; on the 3562 with no significant difference, determinization is better; in the remaining 17 determinized UCT beats cheating UCT | [[cowling2012information#A1]], [[cowling2012information#A2]], [[cowling2012information#A3]], [[cowling2012information#A5]] | read | - |
| [[cowling2012information#C13]] | In Phantom (4,4,4), above 1.5 s per move both ISMCTS variants get weaker relative to determinized UCT, which the authors attribute to deeper search under the assumption that the opponent sees hidden information, making losses look certain | [[cowling2012information#A1]], [[cowling2012information#A2]], [[cowling2012information#A4]], [[cowling2012information#A5]] | read | - |
| [[cowling2012information#C17]] | Branching factor permitting, ISMCTS searches deeper than determinized UCT for the same budget; it shows promise where deep search helps or strategy fusion hurts, and no immediate benefit where information sets hold very many legal moves | [[cowling2012information#A1]], [[cowling2012information#A2]], [[cowling2012information#A3]] | read | - |
| [[cowling2012information#C12]] | In LOTR:C by CPU time, MO-ISMCTS is slightly inferior to determinized UCT at 1 s per decision and significantly stronger at 3 s or more, the gap growing to 30 s (500 games per side) | [[cowling2012information#A1]], [[cowling2012information#A2]], [[cowling2012information#A3]], [[cowling2012information#A4]], [[cowling2012information#A5]] | read | - |

Rows 2-8 search with uniform hidden states and random rollouts ([[cowling2012information#A1]],
[[cowling2012information#A3]]); row 8 is LOTR:C by CPU time.

### Priors and models in search, outside Pokémon

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[hubert2021learning#C3]] | In Go (362 actions), K=50 samples already closely approach the baseline that searches all actions; K=15 is clearly worse; 1 seed per setting | [[hubert2021learning#A1]], [[hubert2021learning#A4]] | read | - |
| [[hansen2024tdmpc2#C6]] | In ablations on the 80-task 19M model, planning plus the policy prior scores 54.2 against 53.7 planning only and 42.2 policy only; LayerNorm plus SimNorm 54.2 vs SimNorm only 51.0 vs none 46.8; discrete regression 54.2 vs continuous 49.6; 2/5/10 Q-functions 53.5/54.2/57.0; normalized task embeddings 54.2 vs 46.6 | [[hansen2024tdmpc2#A1]], [[hansen2024tdmpc2#A2]], [[hansen2024tdmpc2#A3]], [[hansen2024tdmpc2#A5]], [[hansen2024tdmpc2#A6]] | read | - |
| [[kujanpaa2023hierarchical#C9]] | HIPS is limited by the generator's coverage and by the learned dynamics model: in Box-World HIPS (55.7) is far below HIPS-env (99.6), which the authors attribute to search exploiting dynamics-model inaccuracies | [[kujanpaa2023hierarchical#A1]], [[kujanpaa2023hierarchical#A2]], [[kujanpaa2023hierarchical#A3]], [[kujanpaa2023hierarchical#A4]], [[kujanpaa2023hierarchical#A5]], [[kujanpaa2023hierarchical#A6]], [[kujanpaa2023hierarchical#A7]] | read | - |
| [[schrittwieser2020mastering#C5]] | In Go, search with the learned model scales as well as with the real simulator, up to two orders of magnitude longer than the search used in training (about 0.1 s) | [[schrittwieser2020mastering#A1]], [[schrittwieser2020mastering#A2]] | read | - |

### The non-LLM baseline and how to read ratings

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[grigsby2025pokemon#C4]] | Against the Foul Play search engine on the Replay Team Set (300 battles per generation), SynRL-V2 outperforms the best version of the bot in Gens 1 and 2 and draws it in Gens 3 and 4 | [[grigsby2025pokemon#A1]], [[grigsby2025pokemon#A2]], [[grigsby2025pokemon#A3]] | read | - |
| [[grigsby2025pokemon#C5]] | Against PokéLLMon with a GPT-4o backend and custom Gen 1-4 prompts on the Competitive Team Set (75 battles per generation), wins-losses in Gens 1/2/3/4 are 61-14, 44-31, 46-29, 49-26 for Small-RL (15M) and 74-1, 72-3, 69-6, 70-5 for SynRL-V2 | [[grigsby2025pokemon#A1]], [[grigsby2025pokemon#A2]], [[grigsby2025pokemon#A3]] | read | - |
| [[grigsby2025pokemon#C6]] | On the public ladder (4-8 day periods) GXE in Gens 1/2/3/4 is: SynRL-V2 77/68/64/66, Large-RL 58/53/42/41, Large-IL 47/42/35/38, with the PokéEnv heuristic 27/none/22/32; Large-RL's 41-58% is called an intermediate player; values are those at each agent's final battle, Gen 1 for V1++ and V2 is deflated by a tournament, and the heuristic was run over fewer battles | [[grigsby2025pokemon#A1]], [[grigsby2025pokemon#A2]], [[grigsby2025pokemon#A3]], [[grigsby2025pokemon#A6]] | read | - |
| [[grigsby2025pokemon#C8]] | SynRL-V2 is estimated at the 95.8th, 90.9th, 90.1st and 88.7th percentile of known active players in Gens 1-4; the paper calls this the top decile across generations and says the best agents climb into the top 10%. The population is usernames from Feb-Mar 2025 replays with a Glicko-1 deviation of at most 100: 2,661, 1,227, 8,944 and 5,170 players in Gens 1-4 | [[grigsby2025pokemon#A1]], [[grigsby2025pokemon#A2]], [[grigsby2025pokemon#A3]], [[grigsby2025pokemon#A6]] | read | - |
| [[grigsby2025pokemon#C20]] | A raw ladder win rate near 50% is expected in modern generations through matchmaking unless a player is well below human level, so win rates without Glicko-1 or GXE do not control for it | none | read | - |

### Failure modes

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[hu2024pokellmon#C6]] | CoT causes panic switching: facing a powerful opponent it switches in consecutive turns. Share of active switches whose previous action was also a switch (CS1) is 10.77% with CoT, 6.21% for the ICRL+KAG baseline, 5.88% ToT and 1.99% SC; switch rates are 26.15%, 17.05%, 19.70% and 16.00% | [[hu2024pokellmon#A1]], [[hu2024pokellmon#A2]], [[hu2024pokellmon#A3]], [[hu2024pokellmon#A4]], [[hu2024pokellmon#A6]] | read | - |
| [[hu2024pokellmon#C9]] | The agent is weak to attrition play (boosted defence and repeated recovery): it wins 18.75% of 16 ladder battles where the human used it against 53.93% of 89 where not (where, the authors say, it outperforms ladder players); they attribute the weakness to keeping no long-term plan across turns | [[hu2024pokellmon#A1]], [[hu2024pokellmon#A7]] | read | - |
| [[hu2024pokellmon#C10]] | Experienced humans can bait the agent with switches, because it decides from the current state without predicting the opponent's next action (one illustrated battle) | [[hu2024pokellmon#A1]], [[hu2024pokellmon#A7]] | read | - |
| [[karten2025pokechamp#C12]] | PokéChamp struggles against stall teams, switching often, which the authors attribute to limited lookahead and a value function that undervalues status and passive damage | [[karten2025pokechamp#A1]], [[karten2025pokechamp#A2]], [[karten2025pokechamp#A5]] | read | - |
| [[karten2025pokechamp#C13]] | It also struggles against frequent switching, repeating a move as the opponent switches in resisters, which the authors attribute to weak opponent modelling, shallow search and overcommitment; humans who knew they played it exploited this | [[karten2025pokechamp#A1]], [[karten2025pokechamp#A2]], [[karten2025pokechamp#A5]] | read | - |
| [[karten2025pokechamp#C20]] | Better performance is limited by opponent-model accuracy and the online compute budget, the authors expect wider and deeper search to help, and the static opponent model can be exploited | [[karten2025pokechamp#A5]] | read | - |
| [[grigsby2025pokemon#C13]] | The agents sometimes make nonsensical decisions in long battles, particularly against rare teams or uncommon strategies | [[grigsby2025pokemon#A1]], [[grigsby2025pokemon#A3]] | read | - |

### Compatibility: which kind of agent is stronger

Conjecture: in doubles, both an LLM inside minimax ([[karten2025pokechamp#C2]]) and a search-free offline-RL policy
([[grigsby2025pokemon#C5]]) beat an LLM-only agent, and their order is unknown; both claims conflict with S1, as each
was tested in singles only.

Assume:
- S1: the format is VGC doubles: two active Pokémon per side, team preview, four of six brought

| Claim | Assumptions |
|---|---|
| [[karten2025pokechamp#C2]] | [[karten2025pokechamp#A1]], [[karten2025pokechamp#A2]], [[karten2025pokechamp#A3]], [[karten2025pokechamp#A4]], [[karten2025pokechamp#A5]], [[karten2025pokechamp#A6]] |
| [[grigsby2025pokemon#C5]] | [[grigsby2025pokemon#A1]], [[grigsby2025pokemon#A2]], [[grigsby2025pokemon#A3]] |

Union: S1, [[karten2025pokechamp#A1]], [[karten2025pokechamp#A2]], [[karten2025pokechamp#A3]], [[karten2025pokechamp#A4]], [[karten2025pokechamp#A5]], [[karten2025pokechamp#A6]], [[grigsby2025pokemon#A1]], [[grigsby2025pokemon#A2]], [[grigsby2025pokemon#A3]]

| Pair | Status | Gap | What would close it |
|---|---|---|---|
| [[karten2025pokechamp#A1]] / S1 | conflicts | singles, one active Pokémon per side | paper: an LLM-in-search agent evaluated in doubles |
| [[grigsby2025pokemon#A1]] / S1 | conflicts | Gen 1-4 singles without team preview | paper: an offline-RL agent evaluated in doubles with team preview |
| [[karten2025pokechamp#A1]] / [[grigsby2025pokemon#A1]] | unverified | Gen 9 OU against Gen 1-4 OU; the two agents never met, and their ratings are Elo against GXE | paper: the two agents played against each other in one format |
| [[karten2025pokechamp#A3]] / S1 | unverified | hidden sets come from singles usage statistics | paper: set inference measured in doubles |
| [[karten2025pokechamp#A4]] / S1 | unverified | the LLM's pre-trained Pokémon knowledge may cover doubles strategy less well | paper: an LLM's action prediction measured on doubles replays |
| [[karten2025pokechamp#A6]] / [[grigsby2025pokemon#A1]] | unverified | the LLM-only reference is the same agent, but run with custom Gen 1-4 prompts in one paper | paper: one LLM-only reference agent run in both formats |
| [[grigsby2025pokemon#A2]] / S1 | unverified | offline RL needs many human replays of the format | paper: replay counts for VGC formats |

### Compatibility: an LLM prior, called rarely, in search over the exact simulator

Conjecture: in doubles, search over the exact simulator with a prior from an LLM called a few times per battle beats it
with a uniform prior. No cited claim compares a prior with uniform: the minimax agent has no uniform arm
([[karten2025pokechamp#C1]]), [[hubert2021learning#C3]] compares sample counts, [[kujanpaa2023hierarchical#C9]] and
[[schrittwieser2020mastering#C5]] compare learned with real models, and a prior added little in one study
([[hansen2024tdmpc2#C6]]).

Assume:
- S1: the format is VGC doubles: two active Pokémon per side, team preview, four of six brought
- S2: the LLM is called a few times per battle, not at every node
- S3: transitions come from the exact game simulator, with hidden sets sampled

| Claim | Assumptions |
|---|---|
| [[karten2025pokechamp#C1]] | [[karten2025pokechamp#A1]], [[karten2025pokechamp#A2]], [[karten2025pokechamp#A3]], [[karten2025pokechamp#A4]], [[karten2025pokechamp#A5]], [[karten2025pokechamp#A6]] |
| [[hubert2021learning#C3]] | [[hubert2021learning#A1]], [[hubert2021learning#A4]] |
| [[kujanpaa2023hierarchical#C9]] | [[kujanpaa2023hierarchical#A1]], [[kujanpaa2023hierarchical#A2]], [[kujanpaa2023hierarchical#A3]], [[kujanpaa2023hierarchical#A4]], [[kujanpaa2023hierarchical#A5]], [[kujanpaa2023hierarchical#A6]], [[kujanpaa2023hierarchical#A7]] |
| [[hansen2024tdmpc2#C6]] | [[hansen2024tdmpc2#A1]], [[hansen2024tdmpc2#A2]], [[hansen2024tdmpc2#A3]], [[hansen2024tdmpc2#A5]], [[hansen2024tdmpc2#A6]] |
| [[schrittwieser2020mastering#C5]] | [[schrittwieser2020mastering#A1]], [[schrittwieser2020mastering#A2]] |

Union: S1, S2, S3, [[karten2025pokechamp#A1]], [[karten2025pokechamp#A2]], [[karten2025pokechamp#A3]], [[karten2025pokechamp#A4]], [[karten2025pokechamp#A5]], [[karten2025pokechamp#A6]], [[hubert2021learning#A1]], [[hubert2021learning#A4]], [[kujanpaa2023hierarchical#A1]], [[kujanpaa2023hierarchical#A2]], [[kujanpaa2023hierarchical#A3]], [[kujanpaa2023hierarchical#A4]], [[kujanpaa2023hierarchical#A5]], [[kujanpaa2023hierarchical#A6]], [[kujanpaa2023hierarchical#A7]], [[hansen2024tdmpc2#A1]], [[hansen2024tdmpc2#A2]], [[hansen2024tdmpc2#A3]], [[hansen2024tdmpc2#A5]], [[hansen2024tdmpc2#A6]], [[schrittwieser2020mastering#A1]], [[schrittwieser2020mastering#A2]]

| Pair | Status | Gap | What would close it |
|---|---|---|---|
| [[karten2025pokechamp#A1]] / S1 | conflicts | singles; a doubles turn is a joint choice for two Pokémon | paper: LLM-guided search evaluated in doubles |
| [[karten2025pokechamp#A2]] / S2 | unverified | the LLM works throughout the search and its call count is not reported | experiment: the ablation in "What it means for us", named here, not proposed |
| [[karten2025pokechamp#A2]] / S3 | conflicts | its search uses expected values for misses and damage rolls, not sampled outcomes | paper: the same search stepping the simulator with sampled outcomes |
| [[karten2025pokechamp#A3]] / S3 | conflicts | hidden stats come from usage statistics and LLM estimates, not sets sampled from a belief | paper: the same in doubles; [[almamun2026placement]] samples sets from usage statistics in mostly singles ([[almamun2026placement#A8]]) |
| [[karten2025pokechamp#A5]] / S1 | unverified | a pure max-min choice over two Pokémon's joint actions against two | paper: pure against mixed strategies at simultaneous nodes in doubles |
| [[hubert2021learning#A1]] / S2 | unverified | the prior is sampled at every expanded node; a rare LLM prior needs caching or a cheap stand-in | paper: sampled search with an expensive prior queried at few nodes |
| [[hubert2021learning#A1]] / S1 | conflicts | samples came from one player's prior in Go, fully observed and sequential; ours are joint and simultaneous with hidden sets | paper: sampled search over joint, simultaneous actions with hidden information |
| [[hubert2021learning#A4]] / S3 | unverified | the search stepped a learned model, the simulator only gave training data; ours steps the simulator | paper: sampled search over an exact simulator |
| [[kujanpaa2023hierarchical#A1]] / S1 | conflicts | fully observed states; ours hide the opponent's sets | paper: a learned against exact model in search under hidden information |
| [[hansen2024tdmpc2#A1]] / S1 | conflicts | continuous actions planned by sampling trajectories | paper: a prior ablation in discrete game search |
| [[schrittwieser2020mastering#A2]] / S3 | unverified | deterministic learned dynamics in fully observed Go; ours are stochastic with hidden sets | paper: a learned against exact model in a stochastic hidden-information game |
| [[schrittwieser2020mastering#A1]] / S1 | conflicts | a fully observed MDP; ours hide sets and move simultaneously | paper: a learned model in search under hidden information and simultaneous moves |

## Conflicts

- **Human parity from raw win rate.** The LLM-only agent's 48.57% ladder win rate is called human- parity
  ([[hu2024pokellmon#C7]]); near 50% is expected from matchmaking ([[grigsby2025pokemon#C20]]), and the agent is
  uncompetitive in Gen 1-4 ([[grigsby2025pokemon#C19]]).
- **One number, two values.** The minimax agent's small-model win over the LLM-only agent is 64% in the text and 83% in
  the Gen 9 OU matrix ([[karten2025pokechamp#C3]]).
- **Information sets or determinizations.** At a fixed budget MO-ISMCTS beat determinization in LOTR:C and Phantom
  ([[cowling2012information#C2]], [[cowling2012information#C6]]), its Phantom edge shrinking with time
  ([[cowling2012information#C13]]); in Dou Di Zhu SO-ISMCTS, the only variant tested, was level
  ([[cowling2012information#C7]]) but better where hidden information matters ([[cowling2012information#C8]]).

## Gaps

- paper: VGC search over an exact simulator; the only in-battle result uses a damage estimator ([[li2026teams#C10]]).
- paper: an ablation of the LLM's roles in game search, and an LLM prior against a learned one.
- paper: LLM calls, tokens and seconds per decision for an LLM-in-search game agent.
- paper: opponent-set inference with a learned or LLM belief inside information-set search.
- paper: mixed against pure strategies at in-battle turns; the doubles preview's matrix game showed no clear effect
  ([[almamun2026placement#C17]]) with a leaf blind to reserves ([[almamun2026placement#C16]]).
- experiment: the ablation in "What it means for us", under the research hold: named, not proposed.

## What it means for us

The parked idea, separate from the shmup agent, ablates one search over the exact simulator with an LLM prior, a
learned-network prior and a uniform prior, calling the LLM rarely. The claims show search helping an LLM in singles, but
none removes the LLM from a fixed search or counts its calls. A learned root prior beat a scripted one in Gen 4 singles,
and shallow search hurt a doubles policy, so a learned prior, or no search, is the bar to beat.

<!-- kb:written-against
almamun2026placement status=read tldr=012bcdf4 related=7c74e638 limitations=7d77b9cc experiments=d789759b C1=2b52be09 C2=eab7b42c C3=48999556 C4=12cc5f9e C5=cbc1d074 C6=f2f9e762 C7=2ba43569 C8=1d27789e C9=785e89af C10=3a3a0c9c C11=63969bbd C12=0c38d692 C13=2fc8dab8 C14=5e5c4880 C15=42777375 C16=ff4cc8c4 C17=5948250d C18=874f37b3 A1=98b91db9 A2=97c7bb0a A3=506dda90 A4=2acda842 A5=a61b0771 A6=b034da09 A7=c5ab6635 A8=1c1b191f
cowling2012information status=read tldr=58a558d9 related=8b95010a limitations=c47caacb experiments=d789759b C1=4f0142cb C2=be9bd328 C3=14bbb2e2 C4=d2c498d4 C5=d7217dae C6=2d70f16d C7=d9d8dc6a C8=7ba348fa C9=38a24d1b C10=fb54462b C11=0b45f1b3 C12=acc63439 C13=bd122c8e C14=f66cc2e9 C15=d0576c2c C16=50b87696 C17=3a484d8a C18=8ef7d702 A1=8b2f00f4 A2=ca9c27f9 A3=d03f91df A4=3d41e9a6 A5=81f6933c
grigsby2025pokemon status=read tldr=1a42ae02 related=dfa3d58d limitations=e703f2c9 experiments=d789759b C1=bf626629 C2=63a3b629 C3=00cddb03 C4=3cd7e902 C5=201268c1 C6=c506b0d7 C7=3ca46c82 C8=4c1a23ea C9=6e26c80e C10=3bfd9454 C11=d8914544 C12=599d1acf C13=8f57bf34 C14=3ef37a18 C15=b4ed04ae C16=8ced0fc5 C17=69f91d75 C18=2174c400 C19=10380cfb C20=d2f5222f C21=841b8637 C22=b502cd3e C23=77929c08 A1=9aff4289 A2=1868dde4 A3=da088668 A4=195c286a A5=046272f0 A6=fd30bda7
hansen2024tdmpc2 status=read tldr=e89c42ba related=b43277a6 limitations=4336dab5 experiments=d789759b C1=d3cbf453 C2=80f3ff92 C3=68566495 C4=e9abd5d6 C5=a5996850 C6=e6463c38 C7=980a8134 C8=8bb77133 C9=1997b32d C10=71843a77 C11=0b0cd9b6 C12=29cc4ed4 A1=42031f2d A2=8f821082 A3=6f4cc8df A4=ff784bc7 A5=b5d014ce A6=f7750ed0 A7=07707ca2
hao2023reasoning status=read tldr=845e5078 related=8ca9a4ec limitations=8120003c experiments=d789759b C1=8689c3f0 C2=b7eb8196 C3=ffe318b0 C4=422e60ae C5=f0eb5d87 C6=dec77b4c C7=df257a1a C8=2b96e8e9 C9=e75bea35 C10=d7a70868 C11=96ead2e0 A1=f83cd087 A2=0a94eb42 A3=d8cd5188 A4=759b997d A5=aee52724
hu2024pokellmon status=read tldr=c6e1fb5e related=6ad02999 limitations=6cfa4ae4 experiments=d789759b C1=02a50207 C2=fd055bc6 C3=afe7b3a2 C4=df0c5026 C5=32dc0fd3 C6=e33c44a9 C7=e3d2c777 C8=24aa0a8e C9=df7ca078 C10=90a94148 C11=a1b12144 C12=ddb9ce3d A1=bb85aa52 A2=777b553f A3=535601c3 A4=c2ae228e A5=eac2cfa5 A6=e0e2fb9c A7=c6d969ed
hubert2021learning status=read tldr=098e0b93 related=ad8c7c1c limitations=61dce927 experiments=d789759b C1=09de9a47 C2=afa4eed5 C3=60889f72 C4=9f231c6a C5=5ae4d7bb C6=c257b117 C7=1ffc02b3 C8=539bc608 C9=92ee36ae C10=bfaf0126 C11=2987e6b9 C12=07f8bd8b A1=f3001112 A2=cc8dbebe A3=65d96448 A4=aec2c719 A5=ec39e829 A6=60a42038
karten2025pokechamp status=read tldr=1a7f1dad related=85e3a3f0 limitations=114ff559 experiments=d789759b C1=2cf98fd6 C2=5b4184a0 C3=d6e76866 C4=a649e313 C5=cc4e787f C6=7b9753ca C7=02219abf C8=d2a0e89a C9=119cdbee C10=c471aa0a C11=5935dcd4 C12=86227570 C13=ac49fb98 C14=8e041de2 C15=df0295fb C16=46fa5645 C17=b9b6e21f C18=9e4f5b4b C19=202f4b44 C20=266b576a C21=b077a6ea A1=5deb4318 A2=3e649f79 A3=22579646 A4=aa6f5871 A5=404f2068 A6=2744150c
kujanpaa2023hierarchical status=read tldr=851c1e3b related=c26dbfd5 limitations=862c7749 experiments=d789759b C1=60d6a60b C2=f9bc5eca C3=982d53a1 C4=dd7e2ce8 C5=4218856f C6=43ce2aa6 C7=c118df5c C8=51eb98b0 C9=437f0657 A1=0bfe7191 A2=a63d676b A3=3cb8bc58 A4=18f44589 A5=5b664b42 A6=ebea77fc A7=ba06f3f0
li2026teams status=read tldr=06f43615 related=1c5973a7 limitations=a37aaae5 experiments=d789759b C1=59a138b1 C2=f0ee26f8 C3=bbfa05d8 C4=3017605e C5=6045ab9a C6=331cd2e4 C7=e7c6d02f C8=99759e0c C9=7590a5ad C10=ac9b5241 C11=f069ab18 C12=182b6508 C13=a76fa57f C14=3b483a6a C15=12268cdd A1=f0c90eee A2=60be4815 A3=9cd61382 A4=a53858b3 A5=6189f115 A6=4437d973 A7=62072404 A8=00202e41
schrittwieser2020mastering status=read tldr=1fac835b related=60e977dd limitations=4570035f experiments=d789759b C1=3fe6b849 C2=03993e78 C3=2539ef40 C4=025baeab C5=aadd6665 C6=0f8d356b C7=bdea3c70 C8=eb9a4707 C9=5878aa02 C10=58aa30bf C11=2cf7d019 C12=978faa3b A1=a6011510 A2=28ff6be4 A3=2c4c8d31 A4=68e16502 A5=af0480c2 A6=55bffaa7
query "llm prior search game tree minimax opponent model": almamun2026placement cowling2012information karten2025pokechamp
query "monte carlo tree search hidden information determinization": almamun2026placement cowling2012information dick2013quasi kajiya1986rendering lee2020randomization ye2021mastering
query "pokemon battle agent win rate ladder": almamun2026placement grigsby2025pokemon hu2024pokellmon karten2025pokechamp li2026teams
query "llm agent game failure long-term planning": cheng2025jointly cobbe2020procedural delfosse2023continuity gaina2019audio gao2025adaworld grigsby2024amago grigsby2025pokemon hu2024pokellmon hu2026memory jiang2023importance maharana2024evaluating ni2023decoupling sen2026chronos shinn2023reflexion tan2025cradle wang2023describe wang2024voyager yao2023react zhang2026gameverse zhao2024expel
query "learned policy prior tree search action space": almamun2026placement baker2022video chen2021embeddings cheng2025jointly cowling2012information gupta2022metamorph hansen2024tdmpc2 hu2026memory hubert2021learning levine2016visuomotor lifshitz2023steve1 machado2018revisiting schrittwieser2020mastering vandenoord2017discrete
query "simultaneous moves nash equilibrium mixed strategy": almamun2026placement anil2022path bai2019equilibrium cowling2012information elsayed2022savi hart2000adaptive hu2024pokellmon karten2025pokechamp li2026teams magne2026nitrogen tang2026koopman
-->
