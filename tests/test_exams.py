"""Exam study pages (exams.py, exams/*.yaml)."""

import os
import re
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import dataio  # noqa: E402
import exams  # noqa: E402
import modules  # noqa: E402
import practice  # noqa: E402
import store  # noqa: E402
import yaml  # noqa: E402

EXAMS, PROBLEMS = exams.load_all()
LESSONS, _ = modules.load_all(dataio.load_drill_words())
UNIT2 = EXAMS["unit-2"]


def finished(m, right):
    """A finished run of lesson m: right(check) says which first answers were right."""
    run = modules.new_run()
    for c in m["screens"]:
        if c["kind"] == "check":
            run["answers"][c["id"]] = {"first": bool(right(c)), "given": "x"}
    run["pos"] = run["reached"] = len(m["screens"])
    run["finished"] = time.time()
    return run


class TestTheFile(unittest.TestCase):
    def test_it_loads_and_its_lessons_exist(self):
        self.assertEqual(PROBLEMS, {})
        self.assertEqual(exams.problems(UNIT2, LESSONS), [])
        self.assertEqual(UNIT2["date"], "2026-12-10")
        self.assertEqual([p["id"] for p in UNIT2["parts"]], ["A", "B", "C", "D"])
        self.assertEqual(sum(p["questions"] for p in UNIT2["parts"]), 40)
        skills = [s["n"] for p in UNIT2["parts"] for s in p["skills"] if s["n"]]
        self.assertEqual(skills, list(range(1, 10)))

    def test_its_topics_are_real_and_follow_the_study_guide(self):
        spec = {n["id"]: n for n in yaml.safe_load(open(os.path.join(exams.ROOT, "latin1-spec.yaml"),
                                                       encoding="utf-8"))["nodes"]}
        nodes = {n for p in UNIT2["parts"] for s in p["skills"] for n in s["nodes"]}
        self.assertTrue(nodes <= set(spec))
        self.assertIn("MS-052", nodes)                    # the genitive, taught the week of October 12
        self.assertIn("MS-097", nodes)                    # sum, past and future
        self.assertIn("MS-100", nodes)
        self.assertNotIn("MS-099", nodes)                 # 3rd/4th conjugation future: not on the exam

    def test_the_calendar_moved(self):
        spec = {n["id"]: n for n in yaml.safe_load(open(os.path.join(exams.ROOT, "latin1-spec.yaml"),
                                                       encoding="utf-8"))["nodes"]}
        taught = practice.taught_nodes(spec, "2026-12-10")
        self.assertIn("MS-097", taught)                   # sum: taught Monday December 7
        self.assertIn("MS-100", taught)
        for nid in ("MS-091", "MS-092", "MS-093"):        # ablative of manner, time: not before the exam
            self.assertNotIn(nid, taught)


class TestTheTracker(unittest.TestCase):
    def setUp(self):
        self.checkup = LESSONS[UNIT2["checkup"]]

    def test_the_checkup_fills_it_in(self):
        run = finished(self.checkup, lambda c: not c["lead"].startswith("Skill 2"))
        res, done = exams.checkup_results(self.checkup, run)
        self.assertTrue(done)
        self.assertEqual(sorted(res), list(range(1, 10)))
        self.assertEqual(res[2], (0, 2))
        self.assertEqual(res[1], (2, 2))

    def test_the_latest_word_wins(self):
        self.assertEqual(exams.mark(None, None), "")
        self.assertEqual(exams.mark((1, 2), None), "✗")
        self.assertEqual(exams.mark((2, 2), None), "✓")
        self.assertEqual(exams.mark((1, 2), (3, 3, 3)), "✓")       # the Review fixed it
        self.assertEqual(exams.mark((2, 2), (2, 3, 3)), "✗")
        self.assertEqual(exams.mark((1, 2), (1, 1, 3)), "✗")       # a Review half done doesn't count yet

    def test_it_shows_for_three_weeks_before(self):
        self.assertEqual([e["days"] for e in exams.upcoming(EXAMS, "2026-12-08")], [2])
        self.assertEqual(exams.upcoming(EXAMS, "2026-12-11"), [])
        self.assertEqual(exams.upcoming(EXAMS, "2026-11-01"), [])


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
        # the exam two days from now, whatever today is
        server._EXAMS["unit-2"] = dict(server._EXAMS["unit-2"],
                                       date=time.strftime("%Y-%m-%d", time.localtime(time.time() + 2 * 86400)))
        self.db = store.connect(self.db_path)
        store.add_student(self.db, "403217", "Block 3")
        self.teacher = server.app.test_client()
        self.teacher.post("/login", data={"password": "teacherpw", "next": "/teacher"})
        self.teacher.post("/teacher/self-paced", data={"slug": UNIT2["checkup"], "publish": "yes"})
        self.teacher.post("/teacher/self-paced", data={"slug": "2026-12-08-review-dative", "publish": "yes"})
        self.student = server.app.test_client()
        self.student.post("/signin", data={"step": "id", "student_id": "403217", "next": "/"})
        self.student.post("/signin", data={"step": "pin", "student_id": "403217",
                                           "pin": "1234", "pin2": "1234", "next": "/"})

    def tearDown(self):
        for k in ("LATIN_DB", "LATIN_TEACHER_PASSWORD"):
            os.environ.pop(k, None)
        sys.modules.pop("server", None)

    def test_the_home_screen_leads_with_the_exam(self):
        home = self.student.get("/").get_data(as_text=True)
        self.assertIn("Unit 2 Exam", home)
        self.assertIn("in 2 days", home)
        self.assertIn('href="/exam/unit-2"', home)
        self.assertLess(home.index("Study for it"), home.index("<h2>Practice</h2>"))
        self.assertNotIn("lesson-card", home)                    # the exam page leads to its lessons

    def test_the_exam_page(self):
        page = self.student.get("/exam/unit-2").get_data(as_text=True)
        for text in ("Part A", "Part B", "Part C", "Part D", "Your tracker", "Skill 9", "Drill the Unit 2 words",
                     "Take the Check-up", "Not on the exam", "Study guide (PDF)"):
            self.assertIn(text, page)
        self.assertIn("Review 2: The dative", page)               # published
        self.assertNotIn("Review 1: The genitive", page)          # not published: not offered
        checkup = LESSONS[UNIT2["checkup"]]
        store.set_setting(self.db, modules.run_key("403217", checkup["slug"]),
                          finished(checkup, lambda c: not c["lead"].startswith("Skill 2")))
        page = self.student.get("/exam/unit-2").get_data(as_text=True)
        self.assertIn("Check-up: done ✓", page)
        marks = re.findall(r'exam-mark exam-mark-(\w+)" href="#skill-(\d)"', page)
        self.assertEqual(dict((n, k) for k, n in marks)["2"], "no")
        self.assertEqual(dict((n, k) for k, n in marks)["1"], "ok")
        dative = LESSONS["2026-12-08-review-dative"]
        store.set_setting(self.db, modules.run_key("403217", dative["slug"]), finished(dative, lambda c: True))
        page = self.student.get("/exam/unit-2").get_data(as_text=True)
        marks = re.findall(r'exam-mark exam-mark-(\w+)" href="#skill-(\d)"', page)
        self.assertEqual(dict((n, k) for k, n in marks)["2"], "ok")
        self.assertIn("exit ticket 3 of 3", page)

    def test_lessons_list_under_the_unit_in_order(self):
        for slug in [s for s in LESSONS if s.startswith("2026-12-08-review")]:
            self.teacher.post("/teacher/self-paced", data={"slug": slug, "publish": "yes"})
        page = self.student.get("/lessons").get_data(as_text=True)
        self.assertIn('<h2 class="lesson-group">Unit 2 review</h2>', page)
        titles = re.findall(r"<h2>((?:Unit 2 Check-up|Review [^<:]+))", page)
        self.assertEqual(titles, ["Unit 2 Check-up"] + ["Review %s" % n for n in "1 2 3 4 5 6 7 8 9A 9B 10".split()])

    def test_the_tabs(self):
        home = self.student.get("/").get_data(as_text=True)
        nav = home.split('<nav class="tabs">')[1].split("</nav>")[0]
        self.assertEqual(re.findall(r">(\w+)</a>", nav), ["Home", "Practice", "Reading", "Lessons", "Homework", "Progress"])
        self.assertNotIn(">Vocabulary</a>", nav)
        self.assertNotIn(">NLE</a>", nav)
        self.assertNotIn("Teacher sign-in", home)               # the teacher's door isn't on a student's home
        study = self.student.get("/study").get_data(as_text=True)
        for text in ("Practice NLE", 'href="/drill"', 'href="/practice"', "Unit 2 Exam"):
            self.assertIn(text, study)
        self.assertIn('class="on">Practice', self.student.get("/nle").get_data(as_text=True).replace("\n       ", ""))

    def test_start_mixes_what_is_due(self):
        import drill
        # nothing due: Start says so
        r = self.student.get("/study/next")
        self.assertIn("/study?done=1", r.headers["Location"])
        self.assertIn("All caught up", self.student.get("/study?done=1").get_data(as_text=True))
        # a word last seen a month ago: due
        server = self.server
        word = server._DRILL_WORDS[0]
        month = time.time() - 30 * 86400
        store.record_event(self.db, "403217", drill.item_id_for(word, "la_en"), None, "x", "right",
                           timestamp=month, rating=3)
        due = server.due_today(self.db, "403217")
        self.assertGreaterEqual(due["vocab"], 1)
        seen = set()
        for _ in range(2):
            loc = self.student.get("/study/next").headers["Location"]
            seen.add("drill" if "/drill/session" in loc else ("practice" if "/practice/session" in loc else loc))
            self.assertIn("go=1", loc)
            page = self.student.get(loc)
            self.assertEqual(page.status_code, 200)
            if "/drill/session" in loc:
                self.assertIn('name="week" value="mix"', page.get_data(as_text=True))
        self.assertIn("drill", seen)
        # grading a mixed card goes back to the mix, not to more of the same
        r = self.student.post("/drill/grade", data={"week": "mix", "direction": "both", "latin": word["latin"],
                                                    "ask": "la_en", "response": word["en"][0], "rating": 3})
        self.assertIn("/drill/session", r.headers["Location"])
        self.assertIn("/study/next", self.student.get(r.headers["Location"]).headers["Location"])
        self.assertIn("/study/next", self.student.get("/practice/session?node=mix").headers["Location"])

    def test_progress_and_menus_by_unit(self):
        page = self.student.get("/drill/progress").get_data(as_text=True)
        self.assertIn("Words by unit", page)
        self.assertIn("Grammar by unit", page)
        self.assertIn("Unit 2 <span", page)
        self.assertIn("Drill the Unit 2 words", page)
        drill_page = self.student.get("/drill").get_data(as_text=True)
        weeks = "week_of_oct_19,week_of_oct_26,week_of_nov_2,week_of_nov_9,week_of_nov_16,week_of_nov_30,"
        self.assertIn('value="%s">Unit 2 words (97)' % weeks, drill_page)
        self.assertIn('<optgroup label="Unit 1, one week">', drill_page)

    def test_students_only(self):
        anon = self.server.app.test_client()
        self.assertIn("/signin", anon.get("/exam/unit-2").headers.get("Location", ""))
        self.assertEqual(self.student.get("/exam/nonesuch").status_code, 404)


if __name__ == "__main__":
    unittest.main()
