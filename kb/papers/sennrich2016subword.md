---
id: sennrich2016subword
title: "Neural Machine Translation of Rare Words with Subword Units"
authors: [Rico Sennrich, Barry Haddow, Alexandra Birch]
year: 2016
venue: ACL 2016
url: https://aclanthology.org/P16-1162/
arxiv: 1508.07909
doi: 10.18653/v1/P16-1162
pdf_sha256: ebf5b38456ca47ca5e8dc194e9df50ba6dda5fa5a841c8b6de18741774ecd9ce
tags: [tokenization, byte-pair-encoding, subword, machine-translation, open-vocabulary]
area: representation-learning
area2:
status: read
read: 2026-12-17
---

# Neural Machine Translation of Rare Words with Subword Units

## TL;DR

Learns a subword vocabulary by repeatedly merging the most frequent symbol pair (byte pair
encoding), so a translation model covers rare and unseen words without a dictionary fallback:
ensembles beat that baseline by 0.3 to 1.3 BLEU on English to German and Russian.

## Problem

Neural translation models use a fixed vocabulary of 30,000 to 50,000 words, and translation is
open-vocabulary. Earlier work backed off to a dictionary, which assumes one-to-one word
correspondences and cannot generate unseen words (Sec. 1, p. 1).

## Method

### Setup

- WMT 2015 English to German (4.2M sentence pairs, about 100M tokens) and English to Russian
  (2.6M pairs, about 50M tokens); Moses tokenisation and truecasing; newstest2013 for
  development, newstest2015 for the reported tables (Sec. 4, p. 4).
- Metrics: BLEU, chrF3, and unigram F1 for all, rare (outside the 50,000 most frequent) and
  unseen (OOV) words (Sec. 4, Table 2, pp. 4-6).

### Architecture and sizes

- BPE: start from characters plus an end-of-word symbol; count adjacent symbol pairs over the
  word-frequency dictionary (never across words); merge the most frequent pair; the number of
  merges is the only hyperparameter. At test time the learned merges are replayed in order on
  characters (Sec. 3.2, Alg. 1, pp. 3-4).
- Joint BPE learns one set of merges on the union of source and target vocabularies; Russian is
  transliterated to Latin for this and the merges transliterated back (Sec. 3.2, p. 4).
- Translation model: Bahdanau-style GRU encoder-decoder with attention, hidden size 1000,
  embedding 620, shortlist of 30,000 in memory; beam 12 (Sec. 2, Sec. 4, pp. 2, 5).

### Objective

- Standard conditional likelihood of the target sentence (reader's reading of Sec. 2, p. 2).

### Training and compute

- Adadelta, minibatch 80, about 7 days per network, then the last 4 saved models continued with
  fixed embeddings for 12 hours; two runs (gradient clipping 5.0 and 1.0); the single result is
  the best of 8 on development, and ensembles use all 8 (Sec. 4, p. 5).
- Hardware: not stated.

### Design choices

- BPE over character n-grams: shorter sequences and attention over variable-length units (C1).
- Character bigrams over unigrams, which did poorly in preliminary experiments (Sec. 4.1, p. 5).
- Joint over separate BPE for consistent segmentation across languages (C4).
- Linguistic segmenters (compound splitting, hyphenation, Morfessor) rejected: they reduce the
  vocabulary only moderately and leave unknown words (C1).

## Assumptions

- A1: Many rare words are translatable through smaller units (names, cognates and loanwords,
  compounds and inflections) (Sec. 3, p. 2).
- A2: The text is alphabetic and split into words first; symbols seen in training cover those at
  test time (Sec. 3.2, footnote 3, pp. 3-4).
- A3: Joint BPE needs the two languages in one alphabet, or a transliteration between them
  (Sec. 3.2, p. 4).

## Claims

- C1: On the German training corpus, BPE gives 112M tokens and 63,000 types with 0 unknown
  tokens in newstest2013 (joint: 111M, 82,000, 32), against 100M / 1,750,000 / 1079 for words,
  550M / 3000 / 0 for characters and 306M / 20,000 / 34 for character bigrams; compound
  splitting, Morfessor and hyphenation leave 643, 237 and 230 unknown [A2] (Table 1, p. 6).
- C2: All subword systems beat the dictionary back-off baseline on unigram F1 for rare words:
  English-German 36.8 to 40.5 / 40.9 / 41.8 (char-bigram shortlist / BPE / joint BPE),
  English-Russian 26.5 to 27.8 / 29.7 / 29.7 [A1, A2] (Table 2, Table 3, p. 6, p. 8).
- C3: Ensembled subword systems beat the back-off baseline by 0.3 to 1.3 BLEU and 0.6 to 2.0
  chrF3; the best English-German BLEU is 25.3 (char bigrams) and the best chrF3 54.1 (joint
  BPE), and English-Russian joint BPE gives 24.1 BLEU / 53.0 chrF3 against 22.8 / 51.0
  [A1, A2] (Table 2, Table 3, Sec. 4.2, p. 6, p. 8).
- C4: Joint BPE is more effective on unigram F1 than separate BPE and than character bigrams
  with a 50,000-word shortlist [A1, A2, A3] (Sec. 4.2, p. 6).
- C5: For unseen words, subword models help most when alphabets differ: English-Russian OOV F1
  6.6 (baseline) to 18.3 (joint BPE); in English-German the copying baseline is better, 36.8
  against 33.6 [A1, A2] (Table 2, Table 3, Sec. 5.1, pp. 6-8).
- C6: In English-German (ensembles, newstest2015), rare words that are in the vocabulary are also
  translated poorly by the word-level baseline; between frequency ranks 50,000 and 500,000 a system
  keeping those words whole (shortlist 500,000) degrades heavily while one splitting them (shortlist
  50,000) stays more stable, which the authors put down to subword units being less sparse [A1]
  (Fig. 2, p. 8, Sec. 5.1, Sec. 6, pp. 7-9).
- C7: The networks still translate correctly when a word is over-split or split off morpheme
  boundaries, but inconsistent segmentation between source and target causes transliteration
  errors [A1, A3] (Sec. 5.2, Table 4, Table 5, pp. 8-9).

## Implementation notes

- Network vocabularies are slightly smaller than the type counts because infrequent units are
  dropped as noise (source: Sec. 4.1, p. 5).
- Merge counts 59,500 (BPE) and 89,500 (joint) on German give the sizes in Table 1 (source:
  Sec. 4.1, p. 5).
- A symbol that only ever occurs merged in training can be unknown at test time; reversing
  specific merges recursively fixes it (source: footnote 3, p. 4).
- Authors' code: https://github.com/rsennrich/subword-nmt (source: footnote 14, p. 9).

## Limitations / open questions

- The BLEU gains are small and single models vary by up to 1 BLEU on development; in the
  English-German single-model column BPE-60k (21.5) is below the baseline (22.0) (Sec. 4.2,
  Table 2, pp. 6-7).
- Vocabulary size was chosen "somewhat arbitrary" by comparison with prior work; learning it is
  left open (Sec. 6, p. 9).
- C3's 0.3 to 1.3 BLEU is over ensembles; the abstract's "up to 1.1" for English-German is the
  character-bigram system, not BPE, whose ensembles gain 0.3 and 0.5 (Table 2, p. 6).

## Related

- related [[hutchins2022block]]: how much the choice of tokenizer alone moves a language model's
  perplexity.
- related [[guo2025discrete]]: applies byte pair encoding to discrete speech-codec tokens, which
  shortens semantic-token sequences more than acoustic ones (guo2025discrete#C8).
- related (our setting): no direct link to pixel game agents. The merge rule applies to any
  discrete stream, such as button presses or codebook indices, where it would give variable-length
  units (a macro-action vocabulary); this paper tests text only, and guo2025discrete#C8 reports it
  on speech tokens.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
