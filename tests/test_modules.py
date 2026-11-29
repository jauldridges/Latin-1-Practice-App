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
            pr = modules.progress(m, run, [], STORIES)
            self.assertTrue(all(s["state"] == "done" for s in pr["sections"]), slug)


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
        c = m["screens"][0]
        run, _ = modules.answer(m, modules.new_run(), "a")
        run, _ = modules.answer(m, run, "next")
        scr, stage = modules.current(m, run)
        self.assertEqual((scr["id"], stage), (c["id"], "again"))
        orders = {tuple(modules.options_for(c, s, "screen")) != tuple(modules.options_for(c, s, "again"))
                  for s in ("1", "2", "3", "4", "5")}
        self.assertIn(True, orders)

    def test_the_exit_ticket_gives_no_help(self):
        ex = next(s for s in self.m["screens"] if modules.m_section(self.m, s["section"])["kind"] == "exit"
                  and s["type"] == "choice")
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

    def test_bad_files_say_what_is_wrong(self):
        with self.assertRaisesRegex(ValueError, "isn't one of the options"):
            modules.build({"slug": "t", "sections": [{"kind": "learn", "screens": [
                {"check": "choice", "ask": "?", "options": ["a", "b"], "answer": "c"}]}]})
        with self.assertRaisesRegex(ValueError, "not in vocab.yaml"):
            modules.build({"slug": "t", "sections": [{"kind": "vocab", "words": ["nonsuchword"]}]}, {}, WORDS)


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
