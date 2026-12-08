"""Self-paced lessons (modules.py, modules/*.yaml)."""

import os
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import dataio  # noqa: E402
import modules  # noqa: E402
import readings  # noqa: E402
import store  # noqa: E402

WORDS = dataio.load_drill_words()
STORIES = readings.load_all()
LESSONS, FILE_PROBLEMS = modules.load_all(WORDS)


def right(c):
    if c["type"] == "written":
        return "My translation."
    if c["type"] == "translate":
        return c["model"]
    return c["answer"][0]


def wrong(c, student="x", stage="screen"):
    if c["type"] == "choice":
        return next(o for o in modules.options_for(c, student, stage) if o not in c["answer"])
    if c["type"] == "tap":
        return next(str(i) for i in range(len(c["words"])) if str(i) not in c["answer"])
    if c["type"] == "type":
        return "zzzzzzzzzz"
    return ""


def walk(m, run=None, miss=lambda scr, stage: False):
    run = run or modules.new_run()
    for _ in range(500):
        scr, stage = modules.current(m, run)
        if scr is None:
            return run
        v = "next"
        if scr["kind"] == "check" and stage != "explain":
            v = wrong(scr, stage=stage) if miss(scr, stage) else right(scr)
        run, _ = modules.answer(m, run, v)
    raise AssertionError("never finished")


class TestEveryLessonFile(unittest.TestCase):
    def test_every_file_loads(self):
        self.assertEqual(FILE_PROBLEMS, {})
        self.assertIn("sample-ablative", LESSONS)

    def test_every_lesson_has_an_exit_ticket_and_real_stories(self):
        for slug, m in LESSONS.items():
            self.assertEqual(modules.problems(m, STORIES), [], slug)

    def test_every_lesson_can_be_finished(self):
        for slug, m in LESSONS.items():
            run = walk(m)
            self.assertTrue(run["finished"], slug)
            answered = [{"item_id": q["item_id"], "result": "right", "context": "reading", "timestamp": 1}
                        for sec in m["sections"] for st in sec["stories"] for q in STORIES[st]["questions"]]
            pr = modules.progress(m, run, answered, STORIES)
            self.assertTrue(all(s["state"] == "done" for s in pr["sections"]), slug)
            # without the story's questions answered, the story isn't done
            if answered:
                pr = modules.progress(m, run, [], STORIES)
                self.assertEqual([s["state"] for s in pr["sections"] if s["kind"] == "reading"], ["started"])


class TestTheStart(unittest.TestCase):
    def test_every_lesson_opens_with_the_greeting_then_the_plan(self):
        for slug, m in LESSONS.items():
            if slug == "2026-12-08-unit-2-check-up":                    # plan: false
                self.assertEqual([s["kind"] for s in m["screens"][:2]], ["welcome", "step"])
                continue
            self.assertEqual([s["kind"] for s in m["screens"][:2]], ["welcome", "plan"], slug)
            self.assertTrue(m["goal"], slug)
            self.assertEqual([s["step"] for s in m["sections"]], list(range(1, len(m["sections"]) + 1)))
            self.assertTrue(all(s["do"] for s in m["sections"]), slug)

    def test_mondays_lesson_starts_with_the_do_now(self):
        m = LESSONS["2026-11-30-imperfect"]
        self.assertEqual(m["sections"][0]["title"], "Do Now: vocab review")
        self.assertEqual(m["teacher"], "Magister Sullivan")
        self.assertEqual(sum(s["minutes"] for s in m["sections"]), 42)

    def test_the_do_now_asks_about_every_word_in_the_packets_do_now(self):
        m = LESSONS["2026-11-30-imperfect"]
        asks = [s["ask"] for s in m["sections"][0]["screens"] if s["kind"] == "check"]
        packet = ["portō, portāre", "habeō, habēre", "dūcō, dūcere", "veniō, venīre",
                  "rēx, rēgis, m.", "patria, patriae, f.", "sed"]
        self.assertEqual(len(asks), len(packet))
        for word, ask in zip(packet, asks):
            self.assertTrue(ask.startswith("*%s*" % word), (word, ask))

    def test_the_start_is_not_a_step_on_the_progress_page(self):
        m = LESSONS["2026-11-30-imperfect"]
        pr = modules.progress(m, modules.new_run(), [], STORIES)
        self.assertEqual([s["title"] for s in pr["sections"]][0], "Do Now: vocab review")
        self.assertEqual(pr["here"], "Start")


class TestChecks(unittest.TestCase):
    def setUp(self):
        self.m = LESSONS["sample-ablative"]

    def first(self, kind, typ=None):
        return next(s for s in self.m["screens"] if s["kind"] == kind and (typ is None or s.get("type") == typ)
                    and modules.m_section(self.m, s["section"])["kind"] != "exit")

    def go_to(self, scr):
        run = modules.new_run()
        run["pos"] = self.m["screens"].index(scr)
        return run

    def test_a_miss_explains_then_asks_the_new_one(self):
        c = next(s for s in self.m["screens"] if s.get("again") and s["section"] == "s2")
        run = self.go_to(c)
        run, out = modules.answer(self.m, run, wrong(c))
        self.assertEqual(out["result"], "wrong")
        self.assertEqual(modules.current(self.m, run), (self.m["by_id"][c["id"]], "explain"))
        run, _ = modules.answer(self.m, run, "next")
        scr, stage = modules.current(self.m, run)
        self.assertEqual((scr["id"], stage), (c["again"]["id"], "again"))
        pos = run["pos"]
        run, out = modules.answer(self.m, run, right(scr))
        self.assertEqual(out["result"], "right")
        self.assertEqual(run["pos"], pos + 1)
        self.assertEqual(run["answers"][c["id"]], {"first": False, "given": wrong(c), "again": True})

    def test_missing_the_new_one_too_explains_and_moves_on(self):
        c = next(s for s in self.m["screens"] if s.get("again"))
        run = self.go_to(c)
        pos = run["pos"]
        run, _ = modules.answer(self.m, run, wrong(c))
        run, _ = modules.answer(self.m, run, "next")
        scr, stage = modules.current(self.m, run)
        run, _ = modules.answer(self.m, run, wrong(scr, stage="again"))
        self.assertEqual(modules.current(self.m, run)[1], "explain")
        run, _ = modules.answer(self.m, run, "next")
        self.assertEqual(run["pos"], pos + 1)
        self.assertIsNone(run["pending"])
        self.assertFalse(run["answers"][c["id"]]["again"])

    def test_no_again_means_the_same_question_reshuffled(self):
        m = modules.build({"slug": "t", "sections": [
            {"kind": "learn", "screens": [{"check": "choice", "ask": "Pick b", "options": ["a", "b", "c", "d"],
                                            "answer": "b", "explain": "It's b."}]},
            {"kind": "exit", "screens": [{"check": "written", "ask": "Write"}]}]})
        c = next(s for s in m["screens"] if s["kind"] == "check")
        run = modules.new_run()
        run["pos"] = m["screens"].index(c)
        run, _ = modules.answer(m, run, "a")
        run, _ = modules.answer(m, run, "next")
        scr, stage = modules.current(m, run)
        self.assertEqual((scr["id"], stage), (c["id"], "again"))
        orders = {tuple(modules.options_for(c, s, "screen")) != tuple(modules.options_for(c, s, "again"))
                  for s in ("1", "2", "3", "4", "5")}
        self.assertIn(True, orders)

    def test_the_exit_ticket_gives_no_help(self):
        ex = next(s for s in self.m["screens"] if modules.m_section(self.m, s["section"])["kind"] == "exit"
                  and s.get("type") == "choice")
        run = self.go_to(ex)
        pos = run["pos"]
        run, out = modules.answer(self.m, run, wrong(ex))
        self.assertEqual(out["result"], "saved")
        self.assertIsNone(run["pending"])
        self.assertEqual(run["pos"], pos + 1)
        self.assertFalse(run["answers"][ex["id"]]["first"])

    def test_a_written_answer_must_say_something(self):
        w = next(s for s in self.m["screens"] if s.get("type") == "written")
        run = self.go_to(w)
        run, out = modules.answer(self.m, run, "   ")
        self.assertEqual(out["result"], "blank")
        run, out = modules.answer(self.m, run, "Octavius fights with swords.")
        self.assertEqual(run["written"][w["id"]], "Octavius fights with swords.")

    def test_typing_is_forgiving(self):
        c = self.first("check", "type")
        run = self.go_to(c)
        run, out = modules.answer(self.m, run, "With Friends")
        self.assertEqual(out["result"], "right")
        run = self.go_to(c)
        run, out = modules.answer(self.m, run, "with freinds")
        self.assertEqual(out["result"], "close")
        self.assertEqual(run["answers"], {})

    def test_tap_accepts_any_listed_word(self):
        ex = next(s for s in self.m["screens"] if s.get("type") == "tap" and len(s["answer"]) == 2)
        self.assertEqual([ex["words"][int(i)] for i in ex["answer"]], ["gladiīs", "hastīs"])

    def test_vocab_checks_come_from_vocab_yaml(self):
        v = [s for s in self.m["screens"] if s["section"] == "s1" and s["kind"] == "check"]
        self.assertEqual(len(v), 8)
        for c in v:
            self.assertEqual(len(set(c["options"])), 3)
            self.assertIn(c["answer"][0], c["options"])
            self.assertIn(c["again"]["answer"][0], c["again"]["options"])

    def test_back_goes_back_but_not_mid_correction(self):
        run = modules.new_run()
        run, _ = modules.answer(self.m, run, "next")
        self.assertEqual(modules.back(self.m, run)["pos"], 0)
        c = next(s for s in self.m["screens"] if s.get("again"))
        run = self.go_to(c)
        run, _ = modules.answer(self.m, run, wrong(c))
        self.assertEqual(modules.back(self.m, run)["pos"], self.m["screens"].index(c))

    def test_a_screen_per_word_then_a_check_on_each_five(self):
        m = LESSONS["2026-11-30-imperfect"]
        vocab = next(s for s in m["sections"] if s["kind"] == "vocab")
        kinds = [("W" if s["kind"] == "word" else "C") for s in vocab["screens"] if s["kind"] in ("word", "check")
                 and (s["kind"] == "word" or s["id"].split("-")[1].startswith("v"))]
        self.assertEqual("".join(kinds), "WWWWWCCCCCWWWWCCCC")
        self.assertEqual(vocab["screens"][0]["kind"], "step")             # the step's own screen first
        words = [s for s in vocab["screens"] if s["kind"] == "word"]
        first = words[0]
        self.assertEqual((first["n"], first["of"], first["word"]["entry"]), (1, 9, "prīnceps, prīncipis, m."))
        self.assertEqual(first["word"]["la"], "Augustus est prīnceps Rōmae.")
        self.assertTrue(words[4]["last_in_group"])

    def test_the_ovid_quote_comes_in_a_piece_at_a_time(self):
        m = LESSONS["2026-11-30-imperfect"]
        page = next(s for s in m["screens"] if s.get("reveal"))
        self.assertIn("The following quote comes from a poem by the Roman poet Ovid.", " ".join(page["text"].split()))
        self.assertNotIn("vindice nūllō with", page["text"])                # no glosses
        la, note = page["reveal"]
        self.assertEqual((la["kind"], note["kind"]), ("pair", "text"))
        self.assertTrue(la["after"] < la["en_after"] < note["after"])
        self.assertEqual(page["show_button"], "Show me the quote")
        self.assertIn(modules.clip_key(la["la"]), {c["key"] for c in modules.clips(m)})   # the Latin can be recorded

    def test_how_english_shows_time_comes_first(self):
        m = LESSONS["2026-11-30-imperfect"]
        sec = next(s for s in m["sections"] if s["title"] == "The imperfect tense")
        kinds = [(s["kind"], s.get("type")) for s in sec["screens"]]
        start = kinds.index(("check", "match"))
        first = sec["screens"][start]
        self.assertEqual(first["lead"], "Think about it: How does our language capture time?")
        self.assertEqual(first["left"], ["Past tense", "Present tense", "Future tense"])
        asks = [s["ask"] for s in sec["screens"][start + 1:start + 7]]
        self.assertEqual(asks, ["What tense is “%s”?" % p for p in ("I ate", "I eat", "I was eating", "I will eat",
                                                                   "I am eating", "I am going to eat")])
        recap = sec["screens"][start + 7]
        self.assertEqual(recap["reveal"][0]["text"], "**Notice:** there is more than one way to express every tense.")
        aspect = sec["screens"][start + 8]
        self.assertEqual(aspect["type"], "match")
        self.assertIn("shows an ongoing action in the past", aspect["options"])

    def test_a_match_is_right_only_when_every_row_is(self):
        c = modules._check({"check": "match", "ask": "?", "pairs": [["a", "1"], ["b", "2"]]}, "s", 1, "t")
        self.assertEqual(modules.judge(c, "1|2"), "right")
        self.assertEqual(modules.judge(c, "2|1"), "wrong")
        self.assertEqual(modules.judge(c, "1|"), "blank")

    def test_the_story_is_in_the_lesson_a_sentence_at_a_time(self):
        m = LESSONS["2026-11-30-imperfect"]
        sec = next(s for s in m["sections"] if s["kind"] == "reading")
        lines = [s for s in sec["screens"] if s["kind"] == "line" or s.get("type") == "translate"]
        self.assertEqual([s["n"] for s in lines], list(range(1, 12)))
        self.assertFalse(any(s["kind"] == "story" for s in sec["screens"]))     # no trip to the Reader
        ids = [s["id"] for s in sec["screens"]]
        # each question right after the last sentence it asks about
        self.assertEqual(ids.index("s4-augustus-q1"), ids.index("s4-augustus-s5") + 1)
        self.assertEqual(ids.index("s4-augustus-p3"), ids.index("s4-augustus-s10") + 1)
        q1 = m["by_id"]["s4-augustus-q1"]
        self.assertEqual(q1["answer"], ["the Republic, to the Senate and the people"])

    def test_a_written_story_answer_is_compared_with_the_model(self):
        m = LESSONS["2026-11-30-imperfect"]
        p1 = m["by_id"]["s4-augustus-p1"]
        run = modules.new_run()
        run["pos"] = m["screens"].index(p1)
        run, out = modules.answer(m, run, "two consuls, chosen by the people")
        self.assertEqual(modules.current(m, run)[1], "explain")          # shows the model
        run, _ = modules.answer(m, run, "next")
        self.assertEqual(run["pos"], m["screens"].index(p1) + 1)

    def test_core_sentences_are_translated_the_rest_show_the_english(self):
        m = LESSONS["2026-11-30-imperfect"]
        sec = next(s for s in m["sections"] if s["kind"] == "reading")
        core = [s["n"] for s in sec["screens"] if s.get("type") == "translate"]
        self.assertEqual(core, [1, 2, 3, 8, 9])                     # the packet's red boxes
        plain = [s for s in sec["screens"] if s["kind"] == "line"]
        self.assertTrue(all(s["en"] and s["en_after"] >= 3000 for s in plain))
        s1 = m["by_id"]["s4-augustus-s1"]
        self.assertTrue(s1["model"].startswith("Long ago two consuls"))

    def test_a_translation_must_be_a_real_try(self):
        c = LESSONS["2026-11-30-imperfect"]["by_id"]["s4-augustus-s9"]
        for t in ("idk", "IDK!!", "asd;oifahrowgh", "asdf jkl qwer", "i dont know", "I don't know what this means",
                  "the the the the", "i like pizza a lot", "ruled", "no",
                  "Itaque Augustus sōlus Rōmam regēbat: nōmen erat prīnceps, sed imperium erat rēgis."):
            self.assertEqual(modules.judge(c, t), "nonsense", t)
        self.assertEqual(modules.judge(c, "   "), "blank")
        for t in (c["model"], "and so augustus ruled rome alone",
                  "so agustus aloan was rulling rome, his name was prinseps but his power was a kings",
                  "Augustus ruled alone. title princeps power king", "augustus was the king"):
            self.assertEqual(modules.judge(c, t), "right", t)

    def test_a_translation_then_the_model_then_on(self):
        m = LESSONS["2026-11-30-imperfect"]
        c = m["by_id"]["s4-augustus-s1"]
        run = modules.new_run()
        run["pos"] = m["screens"].index(c)
        run, out = modules.answer(m, run, "asdfgh")
        self.assertEqual(out["result"], "nonsense")
        self.assertEqual((run["pos"], run["pending"], run["written"]), (m["screens"].index(c), None, {}))
        run, out = modules.answer(m, run, "next")                   # no skipping past it
        self.assertEqual(out["result"], "nonsense")
        run, _ = modules.answer(m, run, "two consuls ruled rome and the people elected them")
        self.assertEqual(modules.current(m, run), (m["by_id"][c["id"]], "explain"))
        self.assertEqual(run["written"][c["id"]], "two consuls ruled rome and the people elected them")
        run, _ = modules.answer(m, run, "next")
        self.assertEqual(modules.current(m, run)[0]["id"], "s4-augustus-p1")
        p1 = m["by_id"]["s4-augustus-p1"]
        self.assertEqual([(r["n"], r["core"], r["line"]) for r in p1["refs"]], [(1, True, c["id"])])
        pr = modules.progress(m, run, [], STORIES)
        story = next(s for s in pr["sections"] if s["kind"] == "reading")
        self.assertEqual((story["translated_done"], story["translated_total"]), (1, 5))

    def test_the_exit_ticket_is_checked_once_it_is_all_in(self):
        m = LESSONS["2026-11-30-imperfect"]
        sec = next(s for s in m["sections"] if s["kind"] == "exit")
        self.assertEqual(sec["screens"][-1]["kind"], "review")
        checks = [s for s in sec["screens"] if s["kind"] == "check"]
        run = modules.new_run()
        run["pos"] = m["screens"].index(m["by_id"][checks[0]["id"]])
        for i, c in enumerate(checks):
            self.assertFalse(run["finished"])
            run, _ = modules.answer(m, run, wrong(c) if i == 0 else right(c))
        self.assertEqual(modules.current(m, run)[0]["kind"], "review")
        self.assertTrue(run["finished"])                            # finished with the last answer
        rows = modules.exit_review(sec, run)
        self.assertEqual(len(rows), len(checks))
        self.assertIs(rows[0]["right"], False)
        self.assertEqual(rows[0]["correct"], checks[0]["answer"][0])
        self.assertIs(rows[1]["right"], True)
        written = [r for r in rows if r["type"] == "written"]
        self.assertTrue(written and all(r["right"] is None and r["correct"] for r in written))
        pr = modules.progress(m, run, [], STORIES)
        self.assertEqual(pr["exit"]["state"], "done")
        run, _ = modules.answer(m, run, "next")
        self.assertEqual(modules.current(m, run), (None, "end"))

    def test_a_derivative_question_shows_the_english_word_big(self):
        m = LESSONS["2026-11-30-imperfect"]
        focus = [s for s in m["screens"] if s.get("focus")]
        self.assertEqual([s["focus"] for s in focus], ["principal", "empire", "temporary", "regent"])
        self.assertEqual(focus[0]["again"]["focus"], "urban")
        self.assertTrue(all(s["show"].startswith("Latin you know") for s in focus))

    def test_an_underlined_word_and_a_hint_after_the_latin(self):
        c = modules._check({"check": "choice", "ask": "What does the underlined word mean?",
                            "latin": "Fīlia agricolae equum spectat.  (spectat = looks at)", "underline": "agricolae",
                            "options": ["of the farmer", "the farmers"], "answer": "of the farmer"}, "s", 1, "t")
        self.assertEqual(c["note"], "spectat = looks at")
        self.assertIn("<u>agricolae</u>", modules.md("*" + c["show"] + "*"))
        self.assertEqual(modules.plain(c["show"]), "Fīlia agricolae equum spectat.")     # what's recorded
        with self.assertRaisesRegex(ValueError, "underline"):
            modules._check({"check": "choice", "ask": "What does the underlined word mean?", "latin": "Puella venit.",
                            "options": ["a", "b"], "answer": "a"}, "s", 1, "t")
        with self.assertRaisesRegex(ValueError, "isn't in the sentence"):
            modules._check({"check": "choice", "ask": "?", "latin": "Puella venit.", "underline": "puer",
                            "options": ["a", "b"], "answer": "a"}, "s", 1, "t")

    def test_a_why_box_and_a_heading_with_a_line_under_it(self):
        out = modules.md("## 1. Where the Gods Came From\n*Fābula dē Deīs Prīmīs*\n\n> **Why it matters:** Romans told it.")
        self.assertTrue(out.startswith("<h3>1. Where the Gods Came From</h3><p>"))
        self.assertIn('<blockquote class="mod-quote"><strong>Why it matters:</strong> Romans told it.</blockquote>', out)

    def test_two_rows_can_match_the_same_choice(self):
        c = modules._check({"check": "match", "ask": "?", "pairs": [["portābit", "future"], ["portat", "present"],
                                                                     ["erit", "future"]]}, "s", 1, "t")
        self.assertEqual(c["options"], ["future", "present"])
        self.assertEqual(modules.judge(c, "future|present|future"), "right")

    def test_the_unit_2_review_lessons(self):
        slugs = [s for s in LESSONS if s.startswith("2026-12-08-")]
        self.assertEqual(len(slugs), 12)
        self.assertEqual([m["title"].split(":")[0] for m in modules.ordered(LESSONS[x] for x in slugs)],
                         ["Unit 2 Check-up"] + ["Review %s" % n for n in "1 2 3 4 5 6 7 8 9A 9B 10".split()])
        check = LESSONS["2026-12-08-unit-2-check-up"]
        exit_ = next(s for s in check["sections"] if s["kind"] == "exit")
        checks = [c for c in exit_["screens"] if c["kind"] == "check"]
        self.assertEqual(len(checks), 18)
        self.assertTrue(all(c["lead"].startswith("Skill ") for c in checks))
        run = modules.new_run()
        for c in checks:
            run["answers"][c["id"]] = {"first": True, "given": c["answer"][0]}
        rows = modules.exit_review(exit_, run)
        self.assertEqual(rows[0]["lead"], "Skill 1: The genitive")
        comics = [s for s in LESSONS["2026-12-08-review-roman-world-a"]["screens"] if s.get("image")]
        self.assertEqual(len(comics), 10)

    def test_review_lessons_start_with_three_worked_examples(self):
        for slug in ("genitive", "dative", "third-declension", "adjectives", "commands", "conjugations",
                     "ablative", "past-future", "derivatives"):
            m = LESSONS["2026-12-08-review-%s" % slug]
            first = m["sections"][0]["screens"]
            examples = [s for s in first if s["kind"] == "page" and s["text"].startswith("## Worked example")]
            self.assertEqual(len(examples), 3, slug)
            for i, ex in enumerate(examples, 1):
                self.assertIn("Worked example %d of 3" % i, ex["text"])
                self.assertEqual(ex["show_button"], "Show me how")
                self.assertEqual([p["kind"] for p in ex["reveal"]][-1], "pair", slug)     # the answer comes last
                self.assertGreaterEqual(len(ex["reveal"]), 3)
            # before any question: the practice section's ids don't move
            self.assertEqual(m["sections"][1]["title"], "Practice")
            self.assertTrue(m["sections"][1]["screens"][1]["id"].startswith("s2-"))

    def test_bad_files_say_what_is_wrong(self):
        with self.assertRaisesRegex(ValueError, "isn't one of the options"):
            modules.build({"slug": "t", "sections": [{"kind": "learn", "screens": [
                {"check": "choice", "ask": "?", "options": ["a", "b"], "answer": "c"}]}]})
        with self.assertRaisesRegex(ValueError, "not in vocab.yaml"):
            modules.build({"slug": "t", "sections": [{"kind": "vocab", "words": ["nonsuchword"]}]}, {}, WORDS)


class TestMachineTranslations(unittest.TestCase):
    def setUp(self):
        m = LESSONS["2026-11-30-imperfect"]
        written = [s for s in m["screens"] if s.get("type") == "written"
                   and modules.m_section(m, s["section"])["kind"] == "exit"]
        self.short, self.long = written[0], written[1]

    def test_our_model_and_messy_student_work_pass(self):
        for t in ("And so Augustus alone was ruling Rome: his title was princeps, but his power was a king's.",
                  "and so augustus was ruling rome alone, the name was princeps but the power was the kings",
                  "Augustus alone was ruling rome. name was prince, power was king",
                  "So augustus by himself ruled rome, his name was princeps but his power was of a king"):
            self.assertFalse(modules.machine_match(t, self.long)["flagged"], t)
        for t in ("The poets were praising the princeps.", "the poets praised the prince",
                  "poets were praising the first citizen"):
            self.assertFalse(modules.machine_match(t, self.short)["flagged"], t)

    def test_machine_translations_are_flagged_even_a_little_changed(self):
        for t in ("Therefore Augustus alone ruled Rome: the name was prince, but the empire was the king's.",
                  'And so, Augustus ruled Rome alone: his title was "princeps," but his power was that of a king.',
                  "Thus Augustus alone ruled Rome; his title was princeps, but his power was that of a king."):
            self.assertTrue(modules.machine_match(t, self.long)["flagged"], t)
        self.assertTrue(modules.machine_match("The poets praised the emperor.", self.short)["flagged"])

    def test_the_teachers_pasted_versions_count(self):
        pasted = "In this way Augustus by himself reigned over Rome, called princeps but with the power of a monarch."
        self.assertFalse(modules.machine_match(pasted, self.long)["flagged"])
        self.assertTrue(modules.machine_match(pasted, self.long, extra=[pasted])["flagged"])

    def test_a_flag_is_kept_shown_and_changes_the_code(self):
        m = LESSONS["2026-11-30-imperfect"]
        run = modules.new_run()
        run["pos"] = m["screens"].index(self.long)
        run, out = modules.answer(m, run, "Therefore Augustus alone ruled Rome: the name was prince, but the empire was the king's.")
        self.assertTrue(out["flagged"])
        self.assertIn(self.long["id"], run["flags"])
        self.assertEqual(run["pos"], m["screens"].index(self.long) + 1)        # no second try
        pr = modules.progress(m, run, [], STORIES)
        row = next(w for s in pr["sections"] for w in s.get("written") or [] if w["id"] == self.long["id"])
        self.assertTrue(row["flagged"])
        clean = dict(run, flags={})
        self.assertNotEqual(modules.code("k", "1", m["slug"], pr),
                            modules.code("k", "1", m["slug"], modules.progress(m, clean, [], STORIES)))


class TestRecordings(unittest.TestCase):
    def test_every_page_and_latin_sentence_can_be_recorded(self):
        m = LESSONS["2026-11-30-imperfect"]
        keys = {c["key"] for c in modules.clips(m)}
        for s in m["screens"]:
            if s["kind"] == "page":
                self.assertIn(modules.clip_key(s["text"]), keys)
            if s["kind"] == "check" and s.get("latin") and s.get("show"):
                self.assertIn(modules.clip_key(s["show"]), keys)
        self.assertEqual(len(keys), len(modules.clips(m)))


class TestProgressAndCode(unittest.TestCase):
    def setUp(self):
        self.m = LESSONS["sample-ablative"]

    def test_the_code_follows_the_results(self):
        a = modules.progress(self.m, walk(self.m), [], STORIES)
        b = modules.progress(self.m, walk(self.m, miss=lambda s, st: st == "screen" and s["section"] == "s2"),
                             [], STORIES)
        self.assertNotEqual(modules.code("k", "403217", "sample-ablative", a),
                            modules.code("k", "403217", "sample-ablative", b))
        self.assertEqual(modules.code("k", "403217", "sample-ablative", a),
                         modules.code("k", "403217", "sample-ablative", a))
        self.assertNotEqual(modules.code("k", "403217", "sample-ablative", a),
                            modules.code("k", "403218", "sample-ablative", a))
        self.assertTrue(re.match(r"^[A-Z2-9]{6}$", modules.code("k", "403217", "sample-ablative", a)))

    def test_sections_count_first_tries(self):
        run = walk(self.m, miss=lambda s, st: st == "screen" and s["section"] == "s2" and s["type"] == "tap")
        pr = modules.progress(self.m, run, [], STORIES)
        s2 = next(s for s in pr["sections"] if s["id"] == "s2")
        self.assertEqual((s2["right"], s2["checks"]), (3, 4))

    def test_the_story_counts_from_the_readers_answers(self):
        r = STORIES["actium"]
        q = r["questions"]
        events = [{"item_id": q[0]["item_id"], "result": "wrong", "context": "reading", "timestamp": 1},
                  {"item_id": q[0]["item_id"], "result": "right", "context": "reading", "timestamp": 2},
                  {"item_id": q[1]["item_id"], "result": "right", "context": "reading", "timestamp": 3}]
        self.assertEqual(modules.story_results(events, "actium", len(q)), (2, 1, len(q)))

    def test_a_paragraph_can_run_onto_the_next_line(self):
        self.assertEqual(modules.md("one line\nand the next"), "<p>one line and the next</p>")

    def test_a_list_item_can_run_onto_the_next_line(self):
        html = modules.md("- one that is long\n  and goes on\n- two")
        self.assertEqual(html, "<ul><li>one that is long and goes on</li><li>two</li></ul>")

    def test_markdown_escapes_and_draws_tables(self):
        html = modules.md("| a | b |\n|---|---|\n| *x* | **y** |\n\n- one\n- two\n\n<script>")
        self.assertIn("<table", html)
        self.assertIn('<em class="la">x</em>', html)
        self.assertIn("<li>one</li>", html)
        self.assertNotIn("<script>", html)


class TestRoutes(unittest.TestCase):
    def setUp(self):
        os.environ.pop("LATIN_PUBLIC", None)
        os.environ["LATIN_TEACHER_PASSWORD"] = "teacherpw"
        self.db_path = os.path.join(tempfile.mkdtemp(), "t.sqlite")
        os.environ["LATIN_DB"] = self.db_path
        sys.modules.pop("server", None)
        import server
        server.app.config["TESTING"] = True
        server._EXAMS = {}            # no exam coming up: the home screen's lesson card shows (tests/test_exams.py)
        self.server = server
        self.db = store.connect(self.db_path)
        store.add_student(self.db, "403217", "Block 3")
        self.teacher = server.app.test_client()
        self.teacher.post("/login", data={"password": "teacherpw", "next": "/teacher"})
        self.student = server.app.test_client()
        self.student.post("/signin", data={"step": "id", "student_id": "403217", "next": "/"})
        self.student.post("/signin", data={"step": "pin", "student_id": "403217",
                                           "pin": "1234", "pin2": "1234", "next": "/"})
        self.m = server._MODULES["sample-ablative"]

    def tearDown(self):
        for k in ("LATIN_DB", "LATIN_TEACHER_PASSWORD"):
            os.environ.pop(k, None)
        sys.modules.pop("server", None)

    def publish(self):
        r = self.teacher.post("/teacher/self-paced", data={"slug": "sample-ablative", "publish": "yes"})
        self.assertEqual(r.status_code, 302)

    def run_(self):
        return store.get_setting(self.db, modules.run_key("403217", "sample-ablative"))

    def post(self, v):
        run = self.run_()
        scr, stage = modules.current(self.m, run)
        return self.student.post("/lessons/sample-ablative/answer", data={"screen": scr["id"], "stage": stage, "v": v})

    def test_unpublished_is_hidden_from_students(self):
        self.assertEqual(self.student.get("/lessons/sample-ablative").status_code, 404)
        self.assertNotIn("Lessons</a>", self.student.get("/").get_data(as_text=True))
        self.publish()
        home = self.student.get("/").get_data(as_text=True)
        self.assertIn("Lessons</a>", home)
        self.assertIn("Start the lesson", home)
        self.assertEqual(self.student.get("/lessons/sample-ablative").status_code, 200)
        self.assertIn("Keep going", self.student.get("/").get_data(as_text=True))

    def test_the_teacher_can_try_it_unpublished(self):
        self.teacher.post("/teacher/student-mode")
        page = self.teacher.get("/lessons/sample-ablative").get_data(as_text=True)
        self.assertIn("Not published: only you can see this lesson", page)
        self.assertIn("Salvēte, discipulī meī!", page)
        self.assertIn("Goal for today", page)

    def test_teacher_pages_are_the_teachers(self):
        for url in ("/teacher/self-paced", "/teacher/self-paced/sample-ablative"):
            r = self.student.get(url)
            self.assertIn("/login", r.headers.get("Location", ""))
            self.assertEqual(self.teacher.get(url).status_code, 200)
        self.student.post("/teacher/self-paced", data={"slug": "sample-ablative", "publish": "yes"})
        self.assertNotIn("sample-ablative", store.get_setting(self.db, "modules_published") or [])

    def test_publish_from_the_approval_queue(self):
        page = self.teacher.get("/teacher/approve").get_data(as_text=True)
        self.assertIn("Self-paced lessons not published yet", page)
        self.assertIn("Read every screen", page)
        with self.server.app.test_request_context():
            self.server._approve_one(self.db, "selfpaced", "sample-ablative")
        self.assertIn("sample-ablative", store.get_setting(self.db, "modules_published"))

    def test_a_whole_lesson_through_the_app(self):
        self.publish()
        self.teacher.post("/teacher/self-paced", data={"email": "latin@school.org"})
        self.student.get("/lessons/sample-ablative")
        missed = False
        for _ in range(100):
            run = self.run_()
            scr, stage = modules.current(self.m, run)
            if scr is None:
                break
            v = "next"
            if scr["kind"] == "story":
                r = self.post("next")                                       # not yet: answer the story first
                self.assertIn("Answer every question in the story first", r.get_data(as_text=True))
                story = self.server._READINGS[scr["story"]]
                page = self.student.get("/read/%s?lesson=sample-ablative" % scr["story"])
                self.assertEqual(page.status_code, 200)                     # unpublished story, published lesson
                self.assertIn("Back to your lesson", page.get_data(as_text=True))
                for q in story["questions"]:
                    store.record_event(self.db, "403217", q["item_id"], None, "x", "right",
                                       context="reading", version="v1")
            elif scr["kind"] == "check" and stage != "explain":
                v = right(scr)
                if not missed and stage == "screen" and scr["section"] == "s2":
                    v, missed = wrong(scr, "403217"), True
            self.assertEqual(self.post(v).status_code, 302)
        self.assertTrue(self.run_()["finished"])
        page = self.student.get("/lessons/sample-ablative/progress").get_data(as_text=True)
        self.assertIn("✓ Finished", page)
        self.assertIn("latin@school.org", page)
        self.assertIn("My translation.", page)
        code = re.search(r'mod-code">(\w+)', page).group(1)
        tpage = self.teacher.get("/teacher/self-paced/sample-ablative").get_data(as_text=True)
        self.assertIn(code, tpage)
        self.assertIn("My translation.", tpage)
        events = [e for e in store.events_for_student(self.db, "403217") if e["context"] == "module"]
        self.assertTrue(events)
        self.assertIn("wrong", {e["result"] for e in events})

    def test_publish_automatically_at_a_time(self):
        self.teacher.post("/teacher/self-paced", data={"slug": "sample-ablative", "publish_at": "2099-01-01T08:00"})
        self.assertEqual(self.student.get("/lessons/sample-ablative").status_code, 404)
        page = self.teacher.get("/teacher/self-paced").get_data(as_text=True)
        self.assertIn("Publishes Thursday January 1, 8:00 am", page)
        self.assertNotIn("sample-ablative", str([s["items"] for s in self._queue()]))   # not "waiting"
        self.teacher.post("/teacher/self-paced", data={"slug": "sample-ablative", "publish_at": "2020-01-01T08:00"})
        self.assertEqual(self.student.get("/lessons/sample-ablative").status_code, 200)
        # unpublishing cancels the clock too
        self.teacher.post("/teacher/self-paced", data={"slug": "sample-ablative", "publish": "no"})
        self.assertEqual(self.student.get("/lessons/sample-ablative").status_code, 404)
        self.teacher.post("/teacher/self-paced", data={"slug": "sample-ablative", "publish_at": "2099-01-01T08:00"})
        self.teacher.post("/teacher/self-paced", data={"slug": "sample-ablative", "publish_at": ""})
        self.assertNotIn("sample-ablative", store.get_setting(self.db, "module_publish_at"))

    def _queue(self):
        with self.server.app.test_request_context():
            return self.server.approval_queue(self.db)

    def test_record_a_page_and_students_hear_it(self):
        self.publish()
        page = next(s for s in self.m["screens"] if s["kind"] == "page")
        key = modules.clip_key(page["text"])
        self.assertEqual(self.teacher.get("/teacher/self-paced/sample-ablative/audio").status_code, 200)
        wav = b"RIFF\x24\x00\x00\x00WAVEfmt " + b"\x00" * 200
        self.assertEqual(self.student.post("/teacher/self-paced/audio/save?key=" + key, data=wav).status_code, 302)
        self.assertEqual(self.teacher.post("/teacher/self-paced/audio/save?key=mod-nothing", data=wav).status_code, 404)
        self.assertEqual(self.teacher.post("/teacher/self-paced/audio/save?key=" + key, data=wav).status_code, 200)
        run = modules.new_run()
        run["pos"] = self.m["screens"].index(page)
        store.set_setting(self.db, modules.run_key("403217", "sample-ablative"), run)
        html = self.student.get("/lessons/sample-ablative").get_data(as_text=True)
        self.assertIn("/audio/" + key, html)
        self.assertIn("🔊 Listen", html)

    def test_a_flagged_translation_through_the_app(self):
        self.teacher.post("/teacher/self-paced", data={"slug": "2026-11-30-imperfect", "publish": "yes"})
        m = self.server._MODULES["2026-11-30-imperfect"]
        target = [s for s in m["screens"] if s.get("type") == "written"
                  and modules.m_section(m, s["section"])["kind"] == "exit"][1]
        mine = "In this way Augustus by himself reigned over Rome, called princeps but with the power of a monarch."
        self.teacher.post("/teacher/self-paced", data={"slug": m["slug"], "check": target["id"], "flags": mine})
        run = modules.new_run()
        run["pos"] = m["screens"].index(target)
        key = modules.run_key("403217", m["slug"])
        store.set_setting(self.db, key, run)
        self.student.post("/lessons/%s/answer" % m["slug"], data={"screen": target["id"], "stage": "screen", "v": mine})
        html = self.student.get("/lessons/%s" % m["slug"]).get_data(as_text=True)
        self.assertIn("Your last answer has been flagged", html)
        self.assertNotIn("Your last answer has been flagged", self.student.get("/lessons/%s" % m["slug"]).get_data(as_text=True))
        prog = self.student.get("/lessons/%s/progress" % m["slug"]).get_data(as_text=True)
        self.assertIn("Flagged: matches a machine translation", prog)
        tpage = self.teacher.get("/teacher/self-paced/%s" % m["slug"]).get_data(as_text=True)
        self.assertIn("machine translation?", tpage)
        self.assertIn(mine, tpage)

    def test_the_first_screens_say_what_to_do(self):
        self.teacher.post("/teacher/self-paced", data={"slug": "2026-11-30-imperfect", "publish": "yes"})
        url = "/lessons/2026-11-30-imperfect"
        page = self.student.get(url).get_data(as_text=True)
        self.assertIn("Salvēte, discipulī meī!", page)
        self.assertIn("imperfect tense", page)
        key = modules.run_key("403217", "2026-11-30-imperfect")
        m = self.server._MODULES["2026-11-30-imperfect"]
        for want in ("How a self-paced lesson works", "Step 1 of 5"):
            run = store.get_setting(self.db, key)
            scr, stage = modules.current(m, run)
            self.student.post(url + "/answer", data={"screen": scr["id"], "stage": stage, "v": "next"})
            page = self.student.get(url).get_data(as_text=True)
            self.assertIn(want, page)
        self.assertIn("Do Now: vocab review", page)
        self.assertIn("What to do:", page)
        self.assertIn("Start step 1: Do Now: vocab review", page)          # the step has its own screen
        run = store.get_setting(self.db, key)
        scr, stage = modules.current(m, run)
        self.student.post(url + "/answer", data={"screen": scr["id"], "stage": stage, "v": "next"})
        self.assertIn("Tap the right answer.", self.student.get(url).get_data(as_text=True))
        run = store.get_setting(self.db, key)
        run["pos"] = next(i for i, s in enumerate(m["screens"]) if s["kind"] == "word")
        store.set_setting(self.db, key, run)
        word = self.student.get(url).get_data(as_text=True)
        for want in ("New word 1 of 9", "prīnceps, prīncipis, m.", "Show me", "What it means", "In a sentence",
                     "Words that come from it", "Next word"):
            self.assertIn(want, word)

    def test_a_match_and_a_story_sentence_through_the_app(self):
        self.teacher.post("/teacher/self-paced", data={"slug": "2026-11-30-imperfect", "publish": "yes"})
        m = self.server._MODULES["2026-11-30-imperfect"]
        url = "/lessons/2026-11-30-imperfect"
        key = modules.run_key("403217", m["slug"])
        match = next(s for s in m["screens"] if s.get("type") == "match")
        run = modules.new_run()
        run["pos"] = m["screens"].index(match)
        store.set_setting(self.db, key, run)
        page = self.student.get(url).get_data(as_text=True)
        self.assertIn("Think about it: How does our language capture time?", page)
        right = match["answer"][0].split("|")
        data = {"screen": match["id"], "stage": "screen"}
        data.update({"m%d" % i: v for i, v in enumerate(right[:-1])})
        self.assertIn("Match every one first", self.student.post(url + "/answer", data=data).get_data(as_text=True))
        data["m%d" % (len(right) - 1)] = right[-1]
        self.student.post(url + "/answer", data=data)
        self.assertEqual(store.get_setting(self.db, key)["pos"], m["screens"].index(match) + 1)
        line = next(s for s in m["screens"] if s["kind"] == "line" and s["n"] == 5)
        run = store.get_setting(self.db, key)
        run["pos"] = m["screens"].index(line)
        store.set_setting(self.db, key, run)
        page = self.student.get(url).get_data(as_text=True)
        self.assertIn("sentence 5 of 11", page)
        self.assertIn('data-gloss="the Senate"', page)
        self.assertIn('id="glosspop"', page)
        c = next(s for s in m["screens"] if s.get("focus") == "principal")
        run["pos"] = m["screens"].index(c)
        store.set_setting(self.db, key, run)
        page = self.student.get(url).get_data(as_text=True)
        self.assertIn('<div class="mod-focus">principal</div>', page)
        self.assertIn("di-show  mod-hint", page)

    def test_translating_a_core_sentence_through_the_app(self):
        self.teacher.post("/teacher/self-paced", data={"slug": "2026-11-30-imperfect", "publish": "yes"})
        m = self.server._MODULES["2026-11-30-imperfect"]
        url = "/lessons/2026-11-30-imperfect"
        key = modules.run_key("403217", m["slug"])
        c = m["by_id"]["s4-augustus-s1"]
        run = modules.new_run()
        run["pos"] = m["screens"].index(c)
        store.set_setting(self.db, key, run)
        page = self.student.get(url).get_data(as_text=True)
        self.assertIn("Core sentence", page)
        self.assertIn("Check my translation", page)
        self.assertIn('data-gloss="', page)
        data = {"screen": c["id"], "stage": "screen", "v": ""}
        self.assertIn("Write your translation first", self.student.post(url + "/answer", data=data).get_data(as_text=True))
        data["v"] = "asd;oifahrowgh"
        page = self.student.post(url + "/answer", data=data).get_data(as_text=True)
        self.assertIn("No, seriously, try your best to write a translation. If you click on the words it tells you "
                      "what they mean. If you try it, you can learn it. You can&#39;t learn if you don&#39;t try.", page)
        self.assertIn(">asd;oifahrowgh</textarea>", page)          # what they wrote stays in the box
        self.assertEqual(store.get_setting(self.db, key)["pos"], m["screens"].index(c))
        data["v"] = "two consuls ruled rome, the people chose them"
        self.student.post(url + "/answer", data=data)
        page = self.student.get(url).get_data(as_text=True)
        self.assertIn("Check your translation", page)
        self.assertIn("two consuls ruled rome, the people chose them", page)
        self.assertIn(c["model"], page)
        self.student.post(url + "/answer", data={"screen": c["id"], "stage": "explain", "v": "next"})
        page = self.student.get(url).get_data(as_text=True)               # the question on sentence 1
        self.assertIn("For reference", page)
        self.assertIn("Your translation:</span> two consuls ruled rome, the people chose them", page)
        line = next(s for s in m["screens"] if s["kind"] == "line" and s["n"] == 4)
        run = store.get_setting(self.db, key)
        run["pos"] = m["screens"].index(line)
        store.set_setting(self.db, key, run)
        page = self.student.get(url).get_data(as_text=True)
        self.assertIn('data-auto="1"', page)
        self.assertIn("Now Octavius has the army, the provinces, and the money.", page)
        events = [e for e in store.events_for_student(self.db, "403217") if e["context"] == "module"]
        self.assertEqual([e["result"] for e in events], ["written"])

    def test_the_exit_ticket_review_through_the_app(self):
        self.teacher.post("/teacher/self-paced", data={"slug": "2026-11-30-imperfect", "publish": "yes"})
        m = self.server._MODULES["2026-11-30-imperfect"]
        url = "/lessons/2026-11-30-imperfect"
        key = modules.run_key("403217", m["slug"])
        sec = next(s for s in m["sections"] if s["kind"] == "exit")
        run = modules.new_run()
        run["pos"] = m["screens"].index(m["by_id"][sec["screens"][1]["id"]])
        store.set_setting(self.db, key, run)
        for c in [s for s in sec["screens"] if s["kind"] == "check"]:
            self.student.post(url + "/answer", data={"screen": c["id"], "stage": "screen", "v": right(c)})
        page = self.student.get(url).get_data(as_text=True)
        self.assertIn("Exit ticket: your answers, checked", page)
        self.assertIn("The right answer", page)
        self.assertIn("A good answer", page)
        self.assertIn("He kept the army and the money.", page)
        self.assertIn("Finish: show my progress", page)
        self.student.post(url + "/answer", data={"screen": sec["id"] + "-review", "stage": "screen", "v": "next"})
        r = self.student.get(url)
        self.assertIn("/progress?end=1", r.headers["Location"])
        self.assertIn("Finished! Bene fēcistī.", self.student.get(r.headers["Location"]).get_data(as_text=True))

    def test_a_comic_shows_once_its_picture_is_there(self):
        self.teacher.post("/teacher/student-mode")
        slug = "2026-12-08-review-roman-world-a"
        m = self.server._MODULES[slug]
        page_ = next(s for s in m["screens"] if s.get("image"))
        run = modules.new_run()
        run["pos"] = m["screens"].index(page_)
        store.set_setting(self.db, modules.run_key(store.DEMO_STUDENT, slug), run)
        html_ = self.teacher.get("/lessons/" + slug).get_data(as_text=True)
        self.assertNotIn("<img", html_.split('id="di-form"')[1])          # not there yet: just the text
        self.assertIn("Why it matters:", html_)
        folder = os.path.join(self.server.app.static_folder, "modules", os.path.dirname(page_["image"]))
        path = os.path.join(self.server.app.static_folder, "modules", page_["image"])
        existed = os.path.isdir(folder)
        os.makedirs(folder, exist_ok=True)
        try:
            open(path, "wb").close()
            html_ = self.teacher.get("/lessons/" + slug).get_data(as_text=True)
            self.assertIn('src="/static/modules/%s"' % page_["image"], html_)
        finally:
            os.remove(path)
            if not existed:
                os.removedirs(folder)
        self.assertEqual(self.server.mod_image("../../server.py"), "")

    def test_unit_2_words_can_be_drilled_on_their_own(self):
        page = self.student.get("/drill").get_data(as_text=True)
        weeks = "week_of_oct_19,week_of_oct_26,week_of_nov_2,week_of_nov_9,week_of_nov_16,week_of_nov_30"
        self.assertIn('value="%s,">Unit 2 words (97)' % weeks, page)
        r = self.student.get("/drill/session?week=%s&direction=la_en" % weeks)
        self.assertEqual(r.status_code, 200)

    def test_the_lesson_list_says_how_much_is_recorded(self):
        clips = modules.clips(self.m)
        page = self.teacher.get("/teacher/self-paced").get_data(as_text=True)
        self.assertIn("🎙 0 of %d recorded" % len(clips), page)
        store.save_word_audio(self.db, clips[0]["key"], "audio/wav", b"RIFF0000WAVEdata")
        page = self.teacher.get("/teacher/self-paced").get_data(as_text=True)
        self.assertIn("🎙 1 of %d recorded" % len(clips), page)

    def test_the_red_warning_only_where_students_write(self):
        self.teacher.post("/teacher/student-mode")
        for slug, shown in (("2026-11-30-imperfect", True), ("2026-12-08-unit-2-check-up", False)):
            m = self.server._MODULES[slug]
            run = modules.new_run()
            run["pos"] = m["screens"].index(m["by_id"][next(s for s in m["sections"] if s["kind"] == "exit")["id"] + "-step"])
            store.set_setting(self.db, modules.run_key(store.DEMO_STUDENT, slug), run)
            page = self.teacher.get("/lessons/" + slug).get_data(as_text=True)
            self.assertEqual("mod-step-note" in page, shown, slug)

    def test_a_stale_page_answers_nothing(self):
        self.publish()
        self.student.get("/lessons/sample-ablative")
        self.post("next")                                                   # past the words page
        before = self.run_()["pos"]
        self.student.post("/lessons/sample-ablative/answer", data={"screen": "s1-w0", "stage": "screen", "v": "next"})
        self.assertEqual(self.run_()["pos"], before)

    def test_lessons_are_not_homework_and_the_purge_forgets_them(self):
        import backup
        import rush
        import teacher
        self.assertIn("module", teacher.NOT_HOMEWORK)
        self.assertIn('"module"', open(rush.__file__, encoding="utf-8").read())
        self.publish()
        self.student.get("/lessons/sample-ablative")
        self.assertIsNotNone(self.run_())
        self.assertEqual(backup.purge_students(self.db)["lesson_runs"], 1)
        self.assertIsNone(self.run_())


if __name__ == "__main__":
    unittest.main()
