---
id: wang2025kblam
title: "KBLaM: Knowledge Base augmented Language Model"
authors: [Xi Wang, Taketomo Isazawa, Liana Mikaelyan, James Hensman]
year: 2025
venue: ICLR 2025
url: https://arxiv.org/abs/2410.10450
arxiv: 2410.10450
doi:
pdf_sha256: 2a65ba1faeb92c666c5c82bd9417cc7e7b8ba61e36443905e58155bd0b92d496
tags: [knowledge-base, knowledge-tokens, key-value-memory, adapters, attention]
area: memory
area2:
status: read
read: 2026-12-20
---

# KBLaM: Knowledge Base augmented Language Model

## TL;DR

Encodes each (name, property, value) triple as one key/value "knowledge token" per layer through a
sentence encoder and linear adapters, which a frozen Llama3-8B attends to; scales to over 10K triples
with memory linear in their number, comparable to in-context answers on synthetic data, weaker on Enron.

## Problem

RAG needs a separate retriever, in-context learning's cost grows quadratically with the knowledge
in the prompt, and fine-tuning must be repeated when knowledge changes (Sec. 1, pp. 1-2).

## Method

### Setup

- Input: a question and a KB of triples; output: the answer text. The KB is built beforehand by
  other tools; building it is out of scope (Sec. 3, pp. 3-4).
- KBs: a GPT-generated synthetic one (45K names, three properties, about 135K triples) and triples
  extracted from Enron email (Sec. 5, p. 7, Sec. 6.1, p. 8).

### Architecture and sizes

- Key = sentence embedding of "The <property> of <name>", value = that of <value>; per-layer linear
  adapters map them to the LLM's key and value size (Eq. 4-7, p. 4).
- "Rectangular attention": prompt queries attend to all knowledge tokens and earlier prompt tokens;
  knowledge tokens attend to nothing. A new query head per layer, initialised from the LLM's, scores
  the knowledge tokens (Eq. 9-10, p. 5).
- Backbone Llama3-8B-Instruct (32 layers), encoder OpenAI ada-002 (1536-d) (Sec. 6.1, p. 8).
- At inference the KB scores are shifted by `log C - log M`, C = 100, for M triples (Eq. 11, p. 6).

### Objective

- Maximise `log p(answer | question, KB)` over the adapters and added query heads only (Eq. 12, p. 6).

### Training and compute

- 20K iterations of 400 QA pairs (20 micro-batches of 20), AdamW 5e-4 with cosine decay to 5e-6,
  bfloat16, one 80GB A100; each sample's KB is 10 to 100 triples drawn from 120K (Sec. 6.1, p. 8).
- About 24 to 48 hours, once (App. D, p. 16).
- Training mix per batch of micro-batches: simple, two-entity and open-ended QA 6 each, unanswerable
  2 (Sec. 6.1, p. 8).

### Design choices

- One fixed-length token per triple, with independent triples and no self-attention among them (C1).
- Instruction-tune on synthetic data only, keep the LLM frozen (C3, C5).
- Inject at every layer (C8); encoder capacity (C9); add the KB-size score shift (Sec. 4, p. 6, no ablation).

## Assumptions

- A1: Knowledge is a set of independent (name, property, value) triples, built beforehand (Sec. 3, p. 3, Sec. 4, p. 4)
- A2: A pretrained sentence encoder that captures the triple's text is available (Sec. 4, p. 4)
- A3: Adapters and query heads are instruction-tuned for one frozen LLM on QA about KBs (Sec. 5, pp. 6-7)
- A4: Questions ask about named entities in the KB, with one or a few triples relevant; no multi-hop reasoning is tested (Sec. 5, p. 7, Sec. 8, p. 10)
- A5: Answers tolerate paraphrase: exact names and numbers are not needed (Sec. 8, p. 10)
- A6: The tested properties are description, purpose and objectives (Sec. 6.1, p. 8)

## Claims

- C1: Memory and time of the added attention grow linearly in the number of triples (in-context learning quadratically), and triples can be added, changed or removed without retraining [A1, A2, A3] (Sec. 1, p. 2, Sec. 4, pp. 5-6, Fig. 3)
- C2: Integrates more than 10K triples into an 8B LLM with an 8K context window on one A100 80GB, where in-context learning was limited to 200 triples by memory [A1, A2, A3] (Abstract, Sec. 6.1, p. 8, Fig. 3, p. 6)
- C3: On synthetic data, BERT score on one- and two-entity questions is comparable to in-context learning where both run and far above zero-shot; read off the figure it falls from about 0.92 to 0.76 as the KB grows past 10K triples, with in-context above it on one-entity questions [A1, A2, A3, A4, A5, A6] (Sec. 6.2, p. 9, Fig. 6a, p. 10)
- C4: The averaged attention score of layer 15 retrieves the relevant triple: read off, as triples grow, top-1 falls from about 0.97 to 0.67 and top-5 from about 1.0 to 0.95 on synthetic data; on Enron top-1 falls from about 0.86 to 0.42 and top-5 from about 0.97 to 0.69 [A1, A2, A3, A4, A6] (Sec. 6.2, pp. 8-9, Fig. 5)
- C5: Adapters trained only on synthetic data transfer to the Enron KB with lower quality, which the authors report is still above zero-shot [A1, A2, A3, A4, A5, A6] (Sec. 6.2, p. 9, Sec. 8, p. 10)
- C6: With unanswerable questions, refusal precision falls as the KB grows (the model over-refuses) but more slowly than in-context learning's, while recall stays roughly constant [A1, A2, A3, A4, A6] (Sec. 6.2, p. 9, Fig. 6c, p. 10)
- C7: Top-5 retrieval accuracy on synthetic data is comparable to BM25 (top-1 slightly worse, and BM25 degrades less on Enron); when the question's entity name no longer matches exactly, KBLaM beats BM25 at all KB sizes [A1, A2, A3, A4, A6] (App. C, pp. 15-16, Fig. 10)
- C8: Injecting every 3 layers keeps BERT score near every-layer but lowers refusal precision; every 10 layers drops performance on synthetic data (yet is best of the three on Enron at the largest KBs, read off) and stops refusals [A1, A2, A3, A4, A5, A6] (App. B, p. 15, Fig. 8)
- C9: Open-source sentence encoders also work; the OpenAI encoder and higher dimensions do better [A1, A2, A3, A4, A5, A6] (App. B, p. 14, Fig. 7, p. 15)
- C10: Time to first token and memory stay below RAG with 5 retrieved triples (retriever cost excluded) for KBs up to about 512 triples in memory and all tested sizes in latency [A1, A2, A3] (App. C, p. 16, Fig. 11, p. 17)
- C11: On open-ended questions over synthetic data, the GPT-4 score is comparable to in-context learning where both run; read off, it falls from about 4.6 to 2.6 as the KB grows and stays above zero-shot (about 1) [A1, A2, A3, A4, A5, A6] (Sec. 6.2, p. 9, Fig. 6b, p. 10)

## Implementation notes

- "Frozen LLM" still learns new weights: key and value adapters of size L×D×P and a D×D query head per layer (source: Eq. 5, p. 4, Sec. 5, p. 6)
- The encoder is run offline and tokens are stored on disk (source: Fig. 2a, p. 5)
- Limiting the training KB size was needed for convergence (source: Sec. 6.1, p. 8)
- Code and data at github.com/microsoft/KBLaM (source: Abstract)

## Limitations / open questions

- One fixed-length vector loses detail; word-for-word output, names and numbers can fail (Sec. 8, p. 10)
- Degrades out of distribution (Enron) and only simple instruction types are tuned (Sec. 8, p. 10)
- One-time training cost and the need for triples (App. D, p. 16)
- Internal inconsistency: the text says Enron open-ended answers stay above zero-shot, but read off Fig. 6b the GPT score drops below the zero-shot line beyond about 1K triples (p. 9, p. 10)
- Open question: the baselines have no retriever-plus-short-context quality comparison; RAG appears only in the latency figure

## Related

- related [[lewis2020retrieval]]: RAG is the retrieval alternative it compares against on latency and memory (App. C).
- related [[wu2022memorizing]]: the closest key-value memory, but with keys from past tokens and a model trained from scratch (App. A).
- related [[mu2023learning]]: compresses text into a few tokens a model attends to, by fine-tuning the model (App. A).
- related (our setting), untested: a per-game knowledge store (enemy types, patterns, pickups) could be turned into a few key/value tokens our policy attends to; this paper has a text LLM answering questions, not a policy acting at 15 decisions/s, its tokens come from a text encoder, a small policy has no language space to project into, and nothing shows such tokens change behaviour.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
