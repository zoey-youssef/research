"""corpus.py, rank.py and `kb.py related`. The stubbed flags are asserted in test_seams.py."""

from unittest import mock

from kb import corpus, rank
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
