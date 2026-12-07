"""corpus.py, rank.py, `kb.py related` and `kb.py pairs`."""

from unittest import mock

from kb import corpus, glossary, rank, related
from kb.repo import Repo
from kb.tests.helpers import RepoTest, derived_note

C1 = "Run time is linear in the number of grid cells, for a fixed dimension"


class CorpusTest(RepoTest):
    def records(self):
        return corpus.records(Repo(self.root))

    def test_tokens(self):
        self.assertEqual(corpus.tokens("The Students' loss on Q*bert, and policy-distillation#C2 is"),
                         ["student", "loss", "q", "bert", "policy", "distillation", "c2"])

    def test_one_record_per_live_claim(self):
        ids = [r.id for r in self.records()]
        self.assertEqual(ids[:3], ["example2000jittered#C1", "example2000jittered#C2", "example2000jittered#C4"])
        self.assertEqual(len(ids), 9)  # three notes, C3 withdrawn in each; the `_` example is not a note
        r = self.records()[0]
        self.assertEqual((r.note_id, r.num, r.text, r.ref), ("example2000jittered", 1, C1, "Sec. 3, p. 3"))
        self.assertEqual((r.status, r.area, r.area2, r.tags), ("read", "graphics", "", ["sampling", "blue-noise", "example"]))
        self.assertEqual(r.assumptions, [("A1", "The dimension is fixed, so a cell's neighbourhood has a "
                                          "constant number of cells")])
        self.assertTrue(r.tldr.startswith("Places one random point per cell"))
        self.assertIsNone(r.verdict)
        self.assertEqual(self.records()[1].assumptions, [])  # `[]`: none, and recorded as none

    def test_unread_assumptions_are_none_not_empty(self):
        self.skim("kb/papers/sample2001hashing.md")
        self.assertEqual(self.messages(), [])
        by_id = {r.id: r for r in self.records()}
        self.assertIsNone(by_id["sample2001hashing#C2"].assumptions)
        self.assertIsNone(by_id["sample2001hashing#C2"].assumption_ids)
        self.assertEqual(by_id["sample2001hashing#C2"].status, "skimmed")


class RankTest(RepoTest):
    def test_order_ties_and_limit(self):
        records = corpus.records(Repo(self.root))
        ranked = rank.rank(corpus.tokens("accepted points apart"), records)
        # C2 holds all three words; the notes are copies, so ties go by claim id.
        self.assertEqual([r.id for _, r in ranked[:3]],
                         ["example2000jittered#C2", "sample1999grid#C2", "sample2001hashing#C2"])
        self.assertEqual(ranked[0][0], ranked[2][0])
        self.assertGreater(ranked[2][0], ranked[3][0])
        self.assertEqual(len(rank.rank(corpus.tokens("accepted points apart"), records, 2)), 2)
        self.assertEqual(rank.rank(corpus.tokens("zebra"), records), [])
        self.assertEqual(rank.rank([], records), [])
        self.assertEqual(rank.rank(corpus.tokens("grid"), []), [])

    def test_bm25_ranks_a_rare_word_above_two_common_ones_where_overlap_does_not(self):
        """Six notes: five C2s hold `accepted` and `apart`; one claim alone holds `zebra`.
        Term overlap puts the six C2s first (two words against one); BM25 weighs the rare word
        above the two common ones."""
        for paper_id, year in (("other2002a", 2002), ("other2003b", 2003), ("other2004c", 2004)):
            self.write("kb/papers/%s.md" % paper_id, derived_note(paper_id, year))
        self.edit("kb/papers/other2004c.md", "Every pair of accepted points is at least r apart",
                  "Zebra stripes stay sharp")
        self.index()
        records = corpus.records(Repo(self.root))
        self.assertEqual(len({r.note_id for r in records}), 6)
        query = corpus.tokens("zebra accepted apart")
        overlap = sorted(records, key=lambda r: (-len(set(query).intersection(r.tokens)), r.note_id, r.num))
        self.assertEqual(overlap[0].id, "example2000jittered#C2")
        self.assertEqual([r.id for r in overlap].index("other2004c#C2"), 5)
        ranked = [r.id for _, r in rank.rank(query, records)]
        self.assertEqual(ranked[0], "other2004c#C2")
        self.assertEqual(len(ranked), 6)  # the five C2s and the zebra: no shared word, no hit

    def test_claim_text_outranks_shared_assumptions(self):
        """Two notes with the same assumption list, whose A1 says the query's words twice. The
        claim saying them in its own text (and citing nothing) ranks above every claim that only
        cites A1, so a note's shared assumptions don't make its claims win as a block. With the
        assumptions in the claim's field (weighted like it), the citing claims came first."""
        a1 = "The dimension is fixed, so a cell's neighbourhood has a constant number of cells"
        slots = "Each slot binds one object, and every object keeps its slot"
        for paper_id, year in (("other2002a", 2002), ("other2003b", 2003)):
            self.write("kb/papers/%s.md" % paper_id, derived_note(paper_id, year))
            self.edit("kb/papers/%s.md" % paper_id, a1, slots)
        self.edit("kb/papers/other2002a.md", "Every pair of accepted points is at least r apart []",
                  "Training keeps one slot for each object in the scene, across all frames []")
        self.edit("kb/papers/other2003b.md", "at least r apart []", "at least r apart [A1]")
        self.edit("kb/papers/other2003b.md", "over 10 runs [A2, A3]", "over 10 runs [A1, A2, A3]")
        self.index()
        records = corpus.records(Repo(self.root))
        ranked = [r.id for _, r in rank.rank(corpus.tokens("object slots"), records)]
        self.assertEqual(ranked[0], "other2002a#C2")
        self.assertEqual(sorted(ranked[1:]),
                         ["other2002a#C1", "other2003b#C1", "other2003b#C2", "other2003b#C4"])

    def test_a_whole_tag_in_the_query_lifts_each_claim_of_the_note_once(self):
        """other2002a alone has `poisson-disk`; every note has `blue-noise`. The query holding
        `poisson disk` whole adds the same amount to each of other2002a's claims, and holding a
        second, commoner tag too (`blue noise`) adds nothing more: the best tag counts, once.
        `poisson` alone isn't the tag, so it adds nothing."""
        self.write("kb/papers/other2002a.md", derived_note("other2002a", 2002))
        self.edit("kb/papers/other2002a.md", "tags: [sampling, blue-noise, example]",
                  "tags: [sampling, blue-noise, poisson-disk]")
        self.index()
        records = corpus.records(Repo(self.root))

        def tag_part(query):
            scores = []
            for w in (0.0, 1.0):
                with mock.patch.object(rank, "W_TAG", w):
                    scores.append({r.id: s for s, r in rank.rank(corpus.tokens(query), records)})
            return {i: round(scores[1][i] - scores[0][i], 9) for i in scores[1]}

        one = tag_part("poisson disk")
        two = tag_part("poisson disk blue noise")
        own = {i for i in one if i.startswith("other2002a#")}
        self.assertEqual(own, {"other2002a#C1", "other2002a#C2", "other2002a#C4"})
        self.assertEqual(len({one[i] for i in own}), 1)
        self.assertGreater(one["other2002a#C1"], 0)
        self.assertEqual({i: two[i] for i in own}, {i: one[i] for i in own})
        self.assertEqual(set(one.values()) - {one["other2002a#C1"]}, set())  # only its claims hit
        self.assertEqual(set(tag_part("poisson").values()), {0.0})
        ranked = [r.id for _, r in rank.rank(corpus.tokens("poisson disk"), records)]
        self.assertEqual(sorted(ranked[:3]), sorted(own))

    def test_a_claim_saying_a_word_outranks_claims_that_only_carry_it_as_a_tag(self):
        """other2002a alone has the tag `zebra`; one long claim of other2003b says "zebra"
        once. That claim ranks above every other2002a claim: the tag's gain is capped below the
        weakest score a claim's own text gives the word. (Uncapped, the rare tag's idf put the
        three tagged claims first.)"""
        for paper_id, year in (("other2002a", 2002), ("other2003b", 2003)):
            self.write("kb/papers/%s.md" % paper_id, derived_note(paper_id, year))
        self.edit("kb/papers/other2002a.md", "tags: [sampling, blue-noise, example]",
                  "tags: [sampling, blue-noise, zebra]")
        self.edit("kb/papers/other2003b.md", "Every pair of accepted points is at least r apart []",
                  "Every pair of accepted points is at least r apart, measured on a torus with "
                  "wrap-around distances, for each of the ten point sets, the sparse and the dense "
                  "ones alike, with the zebra pattern as the one structured input and the "
                  "uniform, jittered and stratified inputs as the unstructured ones []")
        self.index()
        records = corpus.records(Repo(self.root))
        ranked = [r.id for _, r in rank.rank(corpus.tokens("zebra"), records)]
        self.assertEqual(ranked[0], "other2003b#C2")
        self.assertEqual(sorted(ranked[1:]), ["other2002a#C1", "other2002a#C2", "other2002a#C4"])

    def test_a_tag_doesnt_add_to_assumptions_that_already_say_its_word(self):
        """other2002a alone has the tag `zebra`, and its A1 (cited by C1 only) says "zebra"
        twice. The tag lifts the score a claim gets from the word through its assumptions, tags
        and TL;DR up to the tag's gain; it doesn't add to it. So other2003b's claim saying the
        word still ranks first, C1 keeps its own score (its A1 gives more than the gain), and
        C2 and C4 rise to the gain. (With the gain added on top, C1 came first.)"""
        a1 = "The dimension is fixed, so a cell's neighbourhood has a constant number of cells"
        for paper_id, year in (("other2002a", 2002), ("other2003b", 2003)):
            self.write("kb/papers/%s.md" % paper_id, derived_note(paper_id, year))
        self.edit("kb/papers/other2002a.md", "tags: [sampling, blue-noise, example]",
                  "tags: [sampling, blue-noise, zebra]")
        self.edit("kb/papers/other2002a.md", a1, "The zebra dimension is fixed, so a zebra "
                  "cell's neighbourhood has a constant number of cells")
        self.edit("kb/papers/other2003b.md", "Every pair of accepted points is at least r apart []",
                  "Every pair of accepted points is at least r apart, measured on a torus with "
                  "wrap-around distances, with the zebra pattern as the one structured input []")
        self.index()
        records = corpus.records(Repo(self.root))

        def scores(w_tag):
            with mock.patch.object(rank, "W_TAG", w_tag):
                return {r.id: s for s, r in rank.rank(corpus.tokens("zebra"), records)}

        without, with_tag = scores(0.0), scores(1.0)
        self.assertEqual(max(with_tag, key=lambda i: (with_tag[i], i)), "other2003b#C2")
        self.assertEqual(with_tag["other2002a#C1"], without["other2002a#C1"])
        self.assertGreater(with_tag["other2002a#C2"], without["other2002a#C2"])
        self.assertAlmostEqual(with_tag["other2002a#C2"], with_tag["other2002a#C4"])
        self.assertLess(with_tag["other2002a#C2"], without["other2002a#C1"])

    def test_the_claim_outweighs_the_tldr(self):
        """`linear` is in C1 and in every claim's TL;DR (via the note): C1 ranks first."""
        records = corpus.records(Repo(self.root))
        ranked = rank.rank(corpus.tokens("linear"), records)
        self.assertEqual(len(ranked), 9)
        self.assertEqual([r.num for _, r in ranked[:3]], [1, 1, 1])


class SummaryTest(RepoTest):
    """The title and TL;DR signal: the query against each note's title and TL;DR, added to
    the note's best claim alone."""

    TLDR = "Places one random point per cell of a grid"

    def setUp(self):
        super().setUp()
        self.write("kb/papers/other2002a.md", derived_note("other2002a", 2002))
        self.index()

    def ranked(self, query, **kw):
        index = rank.Index(corpus.records(Repo(self.root)))
        return [(s, r.id) for s, r in index.search(corpus.tokens(query), **kw)]

    def test_a_title_word_gives_the_note_one_row(self):
        """`zebra` is only in other2002a's title: its first claim is the one hit (no claim
        scores, so the first in claim order gets the signal), not all three."""
        self.edit("kb/papers/other2002a.md", 'title: "Jittered Grids', 'title: "Zebra Grids')
        self.assertEqual([i for _, i in self.ranked("zebra")], ["other2002a#C1"])
        self.assertEqual(self.ranked("zebra", summary=False), [])

    def test_the_tldr_lifts_the_notes_best_claim_only(self):
        """`zebra` in other2002a's TL;DR and in its C4: the signal goes to C4 (its best claim
        for the query), and the note's other claims keep their scores."""
        self.edit("kb/papers/other2002a.md", self.TLDR, "Zebra-proof, places one random point per cell of a grid")
        self.edit("kb/papers/other2002a.md", "over 10 runs [A2, A3]", "over 10 zebra runs [A2, A3]")
        without = dict((i, s) for s, i in self.ranked("zebra", summary=False))
        with_it = dict((i, s) for s, i in self.ranked("zebra"))
        self.assertEqual(set(with_it), {"other2002a#C1", "other2002a#C2", "other2002a#C4"})
        self.assertGreater(with_it["other2002a#C4"], without["other2002a#C4"])
        for i in ("other2002a#C1", "other2002a#C2"):  # they hold the word through the TL;DR field
            self.assertEqual(with_it[i], without[i])
        with mock.patch.object(rank, "W_TLDR", 0.0):
            self.assertEqual(dict((i, s) for s, i in self.ranked("zebra")), without)

    def test_the_signal_goes_to_a_claim_that_may_be_a_hit(self):
        """With C1 filtered out the title's signal goes to C2; with the note left out, to
        none of its claims."""
        self.edit("kb/papers/other2002a.md", 'title: "Jittered Grids', 'title: "Zebra Grids')
        self.assertEqual([i for _, i in self.ranked("zebra", keep=lambda r: r.num != 1)], ["other2002a#C2"])
        self.assertEqual(self.ranked("zebra", leave_out="other2002a"), [])

    def test_a_claim_that_says_the_word_outranks_a_title_that_does(self):
        """SUMMARY_CAP: `zebra` is in other2002a's title and in example2000jittered's C4. One
        summary word is worth at most SUMMARY_CAP of the weakest claim saying it, so the claim
        that states the topic stays first, however heavy the title."""
        self.edit("kb/papers/other2002a.md", 'title: "Jittered Grids', 'title: "Zebra Grids')
        self.edit("kb/papers/example2000jittered.md", "over 10 runs [A2, A3]", "over 10 zebra runs [A2, A3]")
        with mock.patch.object(rank, "W_TITLE", 10.0):
            ranked = self.ranked("zebra")
            self.assertEqual([i for _, i in ranked], ["example2000jittered#C4", "other2002a#C1"])
            with mock.patch.object(rank, "W_ASSUMPTIONS", 0.0), mock.patch.object(rank, "W_CONTEXT", 0.0):
                claim_text = self.ranked("zebra", summary=False)[0][0]  # the only claim saying it
            self.assertAlmostEqual(ranked[1][0], rank.SUMMARY_CAP * claim_text)
            with mock.patch.object(rank, "SUMMARY_CAP", 1e9):
                self.assertGreater(self.ranked("zebra")[1][0], ranked[1][0])

    def test_only_a_text_query_gets_the_signal(self):
        """`kb.py pairs`, `--note` and a claim-id query rank a claim against claims, not a
        description of a paper: they search with summary=False; a text query with it on."""
        seen = []
        search = rank.Index.search

        def spy(index, *args, **kw):
            seen.append(kw.get("summary", True))
            return search(index, *args, **kw)

        repo = Repo(self.root)
        with mock.patch.object(rank.Index, "search", spy):
            for run in (lambda: related.pairs(repo),
                        lambda: related.related(repo, note="other2002a"),
                        lambda: related.related(repo, "other2002a#C2")):
                del seen[:]
                run()
                self.assertTrue(seen)
                self.assertNotIn(True, seen)
            del seen[:]
            related.related(repo, "grid cells")
            self.assertEqual(seen, [True])


GLOSSARY = """# Glossary

## Terms

- DQN | deep-Q: Deep Q-Network: a value network
- grid cell | cell: a square of the grid
- ZZ [notes: sample1999grid]: Zebra Zone: a scoped meaning
- MTBC: Baseline: a one-word long form
- COIN: a large dataset of instructional videos
"""


class GlossaryExpansionTest(RepoTest):
    """related.expand: the words the glossary adds to a text query, at W_GLOSS."""

    def setUp(self):
        super().setUp()
        self.write(glossary.GLOSSARY_PATH, GLOSSARY)

    def expand(self, text):
        g = glossary.load(self.root)
        self.assertEqual(g.issues, [])
        return related.expand(g, text)

    def test_a_name_adds_the_other_names_and_the_long_form(self):
        w = rank.W_GLOSS
        self.assertEqual(self.expand("DQN replay"), {"deep": w, "q": w, "network": w})
        self.assertEqual(self.expand("cells"), {"grid": w})  # plurals, as the glossary matches

    def test_a_long_form_adds_the_names(self):
        self.assertEqual(self.expand("a Deep Q-network agent"), {"dqn": rank.W_GLOSS})
        self.assertEqual(self.expand("network of deep q"), {})  # not consecutive
        # A one-word long form is often a common word: it doesn't add the name.
        self.assertEqual(self.expand("a strong baseline"), {})
        self.assertEqual(self.expand("MTBC"), {"baseline": rank.W_GLOSS})
        # A meaning that starts with an article is a description, not a long form.
        self.assertEqual(self.expand("COIN"), {})
        self.assertEqual(self.expand("a large dataset of instructional videos"), {})

    def test_case_scope_and_no_glossary(self):
        self.assertEqual(self.expand("dqn"), {})  # a name with a capital matches exactly
        self.assertEqual(self.expand("ZZ in the Zebra Zone"), {})  # scoped entries are left out
        self.assertEqual(self.expand("the Zebra Zone"), {})
        self.assertEqual(related.expand(None, "DQN"), {})

    def test_a_tag_held_through_added_words_lifts_by_their_weight(self):
        """other2002a alone has the tag `dqn`; the query names it in full, so the tag is held
        through an added word, and its lift scales with W_GLOSS."""
        self.write("kb/papers/other2002a.md", derived_note("other2002a", 2002))
        self.edit("kb/papers/other2002a.md", "tags: [sampling, blue-noise, example]",
                  "tags: [sampling, blue-noise, dqn]")
        self.index()
        records = corpus.records(Repo(self.root))
        g = glossary.load(self.root)

        def tag_part(w_gloss):
            scores = []
            with mock.patch.object(rank, "W_GLOSS", w_gloss):
                extra = related.expand(g, "Deep Q-Network")
                for w_tag in (0.0, 1.0):
                    with mock.patch.object(rank, "W_TAG", w_tag):
                        index = rank.Index(records)
                        scores.append({r.id: s for s, r in index.search(
                            corpus.tokens("Deep Q-Network"), extra=extra, summary=False)})
            return scores[1]["other2002a#C1"] - scores[0]["other2002a#C1"]

        self.assertGreater(tag_part(1.0), 0.0)
        self.assertAlmostEqual(tag_part(0.5), tag_part(1.0) / 2)

    def test_an_added_word_scores_its_weight_of_a_said_word(self):
        """Every score an added word gives (claim fields and the title and TL;DR signal) is
        its weight times what the word gives when the query says it."""
        self.write("kb/papers/other2002a.md", derived_note("other2002a", 2002))
        self.edit("kb/papers/other2002a.md", 'title: "Jittered Grids', 'title: "Zebra Grids')
        self.edit("kb/papers/example2000jittered.md", "over 10 runs [A2, A3]", "over 10 zebra runs [A2, A3]")
        self.index()
        index = rank.Index(corpus.records(Repo(self.root)))
        said = {r.id: s for s, r in index.search(["zebra"])}
        added = {r.id: s for s, r in index.search([], extra={"zebra": 0.25})}
        self.assertEqual(set(said), {"example2000jittered#C4", "other2002a#C1"})
        self.assertEqual(set(added), set(said))
        for i, s in said.items():
            self.assertAlmostEqual(added[i], 0.25 * s)

    def test_related_finds_a_claim_through_the_long_form(self):
        """Only other2002a's C2 says "DQN"; the query names it in full."""
        self.write("kb/papers/other2002a.md", derived_note("other2002a", 2002))
        self.edit("kb/papers/other2002a.md", "Every pair of accepted points is at least r apart",
                  "A DQN accepts every point")
        self.index()
        code, out, _ = self.cli("related", "Deep Q-Network")
        self.assertEqual(code, 0)
        self.assertEqual([line.split(" ")[0] for line in out.strip().split("\n")], ["other2002a#C2"])
        self.assertEqual(self.cli("related", "other2002a#C2")[0], 0)  # a claim query adds nothing
        self.assertEqual(related.resolve_query(Repo(self.root), corpus.records(Repo(self.root)),
                                               "other2002a#C2")[2:], ({}, False))


class RelatedTest(RepoTest):
    def test_text_query_default_limit_and_no_hits(self):
        code, out, _ = self.cli("related", "accepted", "points", "apart")
        self.assertEqual(code, 0)
        self.assertEqual(out.split("\n")[0], "example2000jittered#C2 (read) []: Every pair of accepted points is at least r apart")
        self.assertEqual(len(out.strip().split("\n")), 9)  # under the default limit of 10
        self.assertEqual(self.cli("related", "accepted points apart", "--limit", "1")[1].count("\n"), 1)
        self.assertEqual(self.cli("related", "zebra")[:2], (0, "no related claims\n"))
        self.assertEqual(self.cli("related", "the")[:2], (0, "no related claims\n"))
        self.assertEqual(self.cli("related", "grid")[1], self.cli("related", "grid")[1])  # same tree, same output

    def test_claim_query_leaves_out_its_note(self):
        code, out, _ = self.cli("related", "sample1999grid#C1")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("example2000jittered#C1 (read) [A1]: " + C1 + "\n"))
        self.assertNotIn("sample1999grid#", out)

    def test_unknown_withdrawn_and_bad_limit(self):
        self.assertEqual(self.cli("related", "nobody2000x#C1"), (2, "", "kb.py related: unknown id: nobody2000x#C1\n"))
        self.assertEqual(self.cli("related", "sample1999grid#C9")[2], "kb.py related: unknown id: sample1999grid#C9\n")
        self.assertEqual(self.cli("related", "sample1999grid#C3"),
                         (2, "", "kb.py related: withdrawn claim: sample1999grid#C3\n"))
        self.assertEqual(self.cli("related", "grid", "--limit", "0")[0], 2)

    def test_exactly_one_of_a_query_and_note(self):
        self.assertEqual(self.cli("related"), (2, "", "kb.py related: give a query or --note <id>\n"))
        self.assertEqual(self.cli("related", "grid", "--note", "example2000jittered"),
                         (2, "", "kb.py related: give a query or --note <id>, not both\n"))
        self.assertEqual(self.cli("related", "--limit", "5")[0], 2)

    def test_limit_defaults_are_applied_by_related(self):
        from kb import related
        from kb.repo import Repo
        self.assertEqual((related.DEFAULT_LIMIT, related.NOTE_LIMIT), (10, 3))
        repo = Repo(self.root)
        self.assertEqual(len(related.related(repo, "grid")), 9)  # under the default of 10
        self.assertEqual(len(related.related(repo, "grid", 4)), 4)
        self.assertEqual(self.cli("related", "grid", "--limit", "10")[1], self.cli("related", "grid")[1])

    def test_unread_assumptions_show_as_not_read_yet(self):
        self.skim("kb/papers/sample2001hashing.md")
        out = self.cli("related", "accepted points apart")[1]
        self.assertIn("sample2001hashing#C2 (skimmed) [not read yet]: Every pair", out)

    def test_withdrawn_and_unknown_are_distinct(self):
        self.assertEqual(self.cli("related", "example2000jittered#C3")[2],
                         "kb.py related: withdrawn claim: example2000jittered#C3\n")
        self.assertEqual(self.cli("related", "example2000jittered#C5")[2],
                         "kb.py related: unknown id: example2000jittered#C5\n")


class RelatedNoteTest(RepoTest):
    def test_each_live_claim_with_its_hits_from_other_notes(self):
        code, out, _ = self.cli("related", "--note", "example2000jittered")
        self.assertEqual(code, 0)
        lines = out.rstrip("\n").split("\n")
        heads = [l for l in lines if not l.startswith("  ")]
        self.assertEqual(heads, ["example2000jittered#C1:", "example2000jittered#C2:", "example2000jittered#C4:"])
        self.assertEqual(len(lines), 3 + 3 * 3)  # NOTE_LIMIT hits per claim
        self.assertEqual(lines[1:3], ["  sample1999grid#C1 (read) [A1]: " + C1,
                                      "  sample2001hashing#C1 (read) [A1]: " + C1])
        self.assertNotIn("  example2000jittered#", out)
        self.assertEqual(self.cli("related", "--note", "example2000jittered")[1], out)  # same tree, same output

    def test_limit_is_per_claim(self):
        out = self.cli("related", "--note", "sample1999grid", "--limit", "1")[1]
        self.assertEqual(out.split("\n"), ["sample1999grid#C1:", "  example2000jittered#C1 (read) [A1]: " + C1,
                                           "sample1999grid#C2:", "  example2000jittered#C2 (read) []: Every pair "
                                           "of accepted points is at least r apart",
                                           "sample1999grid#C4:", out.split("\n")[5], ""])
        self.assertTrue(out.split("\n")[5].startswith("  example2000jittered#C4 "))

    def test_unknown_note(self):
        self.assertEqual(self.cli("related", "--note", "nobody2000x"), (2, "", "kb.py related: unknown id: nobody2000x\n"))
        self.assertEqual(self.cli("related", "--note", "_example")[0], 2)  # the example is not a note


class RelatedFilterTest(RepoTest):
    def setUp(self):
        super().setUp()
        self.edit("kb/papers/sample2001hashing.md", "area: graphics\narea2:", "area: rl-algorithms\narea2: graphics")
        self.edit("kb/papers/sample1999grid.md", "area: graphics\n", "area: rl-algorithms\n")
        self.skim("kb/papers/sample1999grid.md")

    def ids(self, *argv):
        code, out, err = self.cli(*argv)
        self.assertEqual((code, err), (0, ""))
        return [l.strip().split(" ")[0] for l in out.strip().split("\n")]

    def test_area_matches_area_or_area2(self):
        self.assertEqual(self.ids("related", "accepted points apart", "--area", "graphics", "--limit", "2"),
                         ["example2000jittered#C2", "sample2001hashing#C2"])
        self.assertEqual(self.ids("related", "accepted points apart", "--area", "rl-algorithms", "--limit", "2"),
                         ["sample1999grid#C2", "sample2001hashing#C2"])
        self.assertEqual(self.ids("related", "accepted points apart", "--area", "object-centric"), ["no"])

    def test_status_and_both_with_note(self):
        self.assertEqual(self.ids("related", "accepted points apart", "--status", "skimmed", "--limit", "5"),
                         ["sample1999grid#C2", "sample1999grid#C4", "sample1999grid#C1"])
        self.assertEqual(self.ids("related", "--note", "example2000jittered", "--status", "read",
                                  "--area", "rl-algorithms", "--limit", "1"),
                         ["example2000jittered#C1:", "sample2001hashing#C1", "example2000jittered#C2:",
                          "sample2001hashing#C2", "example2000jittered#C4:", "sample2001hashing#C4"])

    def test_bad_values_exit_2(self):
        self.assertEqual(self.cli("related", "grid", "--area", "graphic")[:2], (2, ""))
        self.assertIn("--area 'graphic' is not an area slug", self.cli("related", "grid", "--area", "graphic")[2])
        self.assertEqual(self.cli("related", "--note", "sample1999grid", "--status", "done")[2],
                         "kb.py related: --status 'done' is not one of skimmed, read, verified\n")


class PairsTest(RepoTest):
    CONTRADICTS = "- contradicts [[sample1999grid]]: C4 reports 0.6, against 0.9 (Table 1, p. 4)\n"

    def pairs(self, *argv):
        code, out, err = self.cli("pairs", *argv)
        self.assertEqual((code, err), (0, ""))
        blocks = out.split("\n\n")
        return [tuple(l.split(" ")[0] for l in b.split("\n")) for b in blocks[:-1]], blocks[-1]

    def test_copies_give_each_pair_once(self):
        found, last = self.pairs()
        # Each claim's top hit in another note is its own copy; ties go to the lower id.
        self.assertEqual(sorted(found), sorted([
            ("example2000jittered#C1", "sample1999grid#C1"), ("example2000jittered#C1", "sample2001hashing#C1"),
            ("example2000jittered#C2", "sample1999grid#C2"), ("example2000jittered#C2", "sample2001hashing#C2"),
            ("example2000jittered#C4", "sample1999grid#C4"), ("example2000jittered#C4", "sample2001hashing#C4")]))
        self.assertEqual(len(set(found)), len(found))
        self.assertEqual(last, "pairs: 6 of 6 (0 over the cap of 3 per paper pair; 0 shown share a quantity)\n")
        out = self.cli("pairs")[1]
        self.assertTrue(out.startswith("example2000jittered#C"))
        self.assertIn(" (read) [", out.split("\n")[1])  # related's line format
        self.assertEqual(self.cli("pairs")[1], out)  # same tree, same bytes

    def test_a_recorded_contradiction_leaves_its_notes_pairs_out(self):
        self.edit("kb/papers/example2000jittered.md", "## Related\n\n", "## Related\n\n" + self.CONTRADICTS)
        found, last = self.pairs("--limit", "2")
        self.assertTrue(found)
        for a, b in found:
            self.assertNotEqual({a.split("#")[0], b.split("#")[0]}, {"example2000jittered", "sample1999grid"})
        self.assertTrue([p for p in found if p[0].startswith("sample1999grid#")])  # with the third note: kept

    def test_since_keeps_pairs_with_a_newer_side(self):
        self.edit("kb/papers/sample2001hashing.md", "read: 2026-10-25", "read: 2026-11-30")
        found, last = self.pairs("--since", "2026-11-01", "--limit", "2")
        self.assertTrue(found)
        for a, b in found:
            self.assertIn("sample2001hashing", a.split("#")[0] + " " + b.split("#")[0])
        self.assertEqual(self.pairs("--since", "2026-12-01"),
                         ([], "pairs: 0 of 0 (0 over the cap of 3 per paper pair; 0 shown share a quantity)\n"))

    def test_max_cuts_and_the_last_line_counts_both(self):
        found, last = self.pairs("--max", "2")
        self.assertEqual(len(found), 2)
        self.assertEqual(last, "pairs: 2 of 6 (0 over the cap of 3 per paper pair; 0 shown share a quantity)\n")
        self.assertEqual(found, self.pairs()[0][:2])

    def test_bad_values_exit_2(self):
        self.assertEqual(self.cli("pairs", "--since", "yesterday"),
                         (2, "", "kb.py pairs: --since 'yesterday' is not a YYYY-MM-DD date\n"))
        self.assertEqual(self.cli("pairs", "--since", "2026-02-30")[0], 2)
        self.assertEqual(self.cli("pairs", "--limit", "0"), (2, "", "kb.py pairs: --limit is 1 or more, not 0\n"))
        self.assertEqual(self.cli("pairs", "--max", "-1"), (2, "", "kb.py pairs: --max is 1 or more, not -1\n"))
        self.assertEqual(self.cli("pairs", "--cap", "0"), (2, "", "kb.py pairs: --cap is 1 or more, not 0\n"))

    def test_defaults(self):
        self.assertEqual((related.PAIRS_MAX, related.PAIRS_CAP, related.PAIRS_LIMIT), (100, 3, 1))

    def test_cap_keeps_the_first_pairs_of_each_paper_pair(self):
        everything = self.pairs()[0]
        found, last = self.pairs("--cap", "1")
        self.assertEqual(last, "pairs: 2 of 6 (4 over the cap of 1 per paper pair; 0 shown share a quantity)\n")
        papers = [(a.split("#")[0], b.split("#")[0]) for a, b in found]
        self.assertEqual(len(set(papers)), 2)  # each claim's top hit is in example2000jittered
        firsts = []
        for p in everything:
            if (p[0].split("#")[0], p[1].split("#")[0]) not in [(a.split("#")[0], b.split("#")[0]) for a, b in firsts]:
                firsts.append(p)
        self.assertEqual(found, firsts)  # the cap keeps each paper pair's best, in the same order

    def test_a_pair_sharing_a_quantity_ranks_first(self):
        """A pair sharing a quantity (Quantities.shares, tested below) comes before pairs that
        score higher; the others keep their order."""
        plain, _ = self.pairs()
        pair = plain[-1]
        with mock.patch.object(related.Quantities, "shares", lambda self, a, b: (a.id, b.id) == pair):
            found, last = self.pairs()
        self.assertEqual(found, [pair] + plain[:-1])
        self.assertEqual(last, "pairs: 6 of 6 (0 over the cap of 3 per paper pair; 1 shown share a quantity)\n")

    def test_two_shared_values_in_the_claims_make_a_quantity(self):
        for rel in ("kb/papers/example2000jittered.md", "kb/papers/sample2001hashing.md"):
            self.edit(rel, "- C1: Run time is linear in the number of grid cells, for a fixed dimension",
                      "- C1: Run time is linear in the number of grid cells, for a fixed dimension: 84.3 ms over "
                      "22.1 thousand cells")
        found, last = self.pairs()
        self.assertEqual(found[0], ("example2000jittered#C1", "sample2001hashing#C1"))
        self.assertTrue(last.endswith("; 1 shown share a quantity)\n"))


class QuantitiesTest(RepoTest):
    class Claim:
        def __init__(self, text, note_id="example2000jittered", num=1):
            self.id, self.note_id, self.text = "%s#C%d" % (note_id, num), note_id, text

    def test_values_need_three_significant_digits(self):
        q = related.Quantities(Repo(self.root))
        claim = self.Claim("Gains 84.3 and 0.603 (72.0.) with lr 0.1, gamma 0.99, scale 1.0, v1.2.3 and 10 runs")
        self.assertEqual(q.of(claim)[2], {"84.3", "0.603", "72.0"})

    def test_one_shared_value_is_not_a_quantity(self):
        q = related.Quantities(Repo(self.root))
        a, b = self.Claim("Reaches 84.3 and 22.1"), self.Claim("Reaches 84.3 and 22.4", "sample1999grid", 2)
        self.assertFalse(q.shares(a, b))
        self.assertTrue(q.shares(a, self.Claim("Reaches 22.1 then 84.3", "sample1999grid", 3)))

    def test_same_benchmark_and_metric(self):
        """Glossary entries name benchmarks and metrics by their description; METRIC_WORDS
        names metrics without one, matched like glossary names (a capital exactly)."""
        self.write("kb/glossary.md", "# Glossary\n\n## Terms\n\n"
                   "- GRB: Grid Benchmark: a benchmark of point sets on the unit square\n"
                   "- PCS: Point Count Score: how many points a sampler accepts\n"
                   "- jitter: a small random offset added to each point\n")
        q = related.Quantities(Repo(self.root))
        a = self.Claim("On GRB the PCS is 0.6")
        self.assertEqual(q.of(a)[:2], ({"grb"}, {"pcs"}))
        self.assertTrue(q.shares(a, self.Claim("GRB, PCS 0.9", "sample1999grid", 4)))
        self.assertFalse(q.shares(a, self.Claim("On GRB, jitter helps", "sample1999grid", 5)))  # no metric
        self.assertFalse(q.shares(a, self.Claim("The PCS is 0.9", "sample1999grid", 6)))  # no benchmark
        b = self.Claim("GRB top-1 accuracy is 0.6, mAP 0.3", num=2)
        self.assertEqual(q.of(b)[1], {"top-1", "accuracy", "map"})
        self.assertEqual(q.of(self.Claim("A map of GRB", num=3))[1], set())  # `mAP` matches exactly
        self.assertTrue(q.shares(b, self.Claim("On GRB, Accuracy drops", "sample1999grid", 7)))

    GLOSSARY = ("# Glossary\n\n## Terms\n\n"
                "- GRB: Grid Benchmark: a benchmark of point sets on the unit square\n"
                "- HUD: Heads-Up Display: the on-screen overlay of score and health in a game\n"
                "- LR: Learning rate: the step size of weight updates\n"
                "- PER: Point Error Rate: the share of misplaced points\n"
                "- spread: a score of how evenly points cover the square\n")

    def test_kinds_from_the_description_and_long_form(self):
        """A description opening with an article and a metric noun names a metric, also with no
        long form; a noun after `of` doesn't head the phrase; a long form ending in a bare
        `rate` is a setting, one ending in `error rate` a metric."""
        self.write("kb/glossary.md", self.GLOSSARY)
        q = related.Quantities(Repo(self.root))
        kinds = {e.term: q.kind(e) for e in q.gloss.entries_for(None)}
        self.assertEqual(kinds, {"GRB": "benchmark", "HUD": None, "LR": None, "PER": "metric",
                                 "spread": "metric"})
        self.assertEqual(q.of(self.Claim("On GRB the spread is even, the LR 3e-4 and the HUD shown"))[:2],
                         ({"grb"}, {"spread"}))

    def test_only_the_claim_text_counts_not_its_assumptions(self):
        """A note's assumptions are shared by its claims and name its setting: values or a
        benchmark and metric there make no quantity."""
        self.write("kb/glossary.md", self.GLOSSARY)
        a1 = "- A1: The dimension is fixed, so a cell's neighbourhood has a constant number of cells"
        for rel in ("kb/papers/example2000jittered.md", "kb/papers/sample1999grid.md"):
            self.edit(rel, a1, a1 + ", on GRB with a PER of 84.3 at 22.1 thousand cells")
        records = {r.id: r for r in corpus.records(Repo(self.root))}
        a, b = records["example2000jittered#C1"], records["sample1999grid#C1"]
        self.assertIn("84.3", a.own_text())
        self.assertIn("GRB", b.own_text())
        q = related.Quantities(Repo(self.root))
        self.assertFalse(q.shares(a, b))
        self.assertTrue(self.cli("pairs")[1].endswith("; 0 shown share a quantity)\n"))
