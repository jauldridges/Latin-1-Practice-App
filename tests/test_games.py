"""Games: links to the teacher's games on the student home screen."""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import store  # noqa: E402

TITLE = "Condenda Roma: Help Romulus Build Rome"
URL = "https://jauldridges.github.io/build-rome-game/latin.html"


class TestGames(unittest.TestCase):
    def setUp(self):
        os.environ.pop("LATIN_PUBLIC", None)
        os.environ["LATIN_TEACHER_PASSWORD"] = "teacherpw"
        self.dir = tempfile.mkdtemp()
        os.environ["LATIN_DB"] = os.path.join(self.dir, "t.sqlite")
        sys.modules.pop("server", None)
        import server
        server.app.config["TESTING"] = True
        self.server = server
        store.add_student(store.connect(os.environ["LATIN_DB"]), "403217", "Block 3")
        self.student = server.app.test_client()
        self.student.post("/signin", data={"step": "id", "student_id": "403217", "next": "/"})
        self.student.post("/signin", data={"step": "pin", "student_id": "403217",
                                           "pin": "1234", "pin2": "1234", "next": "/"})

    def tearDown(self):
        for k in ("LATIN_DB", "LATIN_TEACHER_PASSWORD"):
            os.environ.pop(k, None)
        sys.modules.pop("server", None)

    def test_the_first_game_is_on_the_student_home_screen(self):
        body = self.student.get("/").data.decode()
        self.assertIn("<h2>Games</h2>", body)
        self.assertIn('<a href="%s" target="_blank" rel="noopener">%s</a>' % (URL, TITLE), body)

    def test_only_titled_https_links_get_through(self):
        path = os.path.join(self.dir, "games.yaml")
        with open(path, "w") as f:
            f.write('games:\n'
                    '  - {title: "Good", url: "https://example.org/g.html"}\n'
                    '  - {title: "Plain http", url: "http://example.org/g.html"}\n'
                    '  - {title: "Script", url: "javascript:alert(1)"}\n'
                    '  - {url: "https://example.org/untitled.html"}\n')
        self.assertEqual([g["title"] for g in self.server.load_games(path)], ["Good"])

    def test_verbum_is_served_by_the_app_and_listed(self):
        resp = self.server.app.test_client().get("/static/games/verbum.html")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("<title>Verbum</title>", resp.data.decode())
        resp.close()
        urls = [g["url"] for g in self.server.load_games()]
        self.assertIn("https://magisters-practice-app.onrender.com/static/games/verbum.html", urls)

    def test_serpens_is_served_by_the_app_and_listed(self):
        resp = self.server.app.test_client().get("/static/games/serpens.html")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("<title>Serpens Grammaticus</title>", resp.data.decode())
        resp.close()
        urls = [g["url"] for g in self.server.load_games()]
        self.assertIn("https://magisters-practice-app.onrender.com/static/games/serpens.html", urls)

    def test_ab_urbe_condita_is_served_with_its_pictures_and_listed(self):
        client = self.server.app.test_client()
        resp = client.get("/static/games/ab-urbe-condita/index.html")
        self.assertEqual(resp.status_code, 200)
        page = resp.data.decode()
        self.assertIn("<title>Ab Urbe Condita</title>", page)
        resp.close()
        import re
        for name in sorted(set(re.findall(r'"file":"img/([a-z]+\.jpg)"', page))):
            pic = client.get("/static/games/ab-urbe-condita/img/" + name)
            self.assertEqual(pic.status_code, 200, name)
            pic.close()
        self.assertEqual(len(set(re.findall(r'"file":"img/([a-z]+\.jpg)"', page))), 7)
        urls = [g["url"] for g in self.server.load_games()]
        self.assertIn("https://magisters-practice-app.onrender.com/static/games/ab-urbe-condita/index.html", urls)

    def test_provinciae_is_served_by_the_app_and_listed(self):
        resp = self.server.app.test_client().get("/static/games/provinciae.html")
        self.assertEqual(resp.status_code, 200)
        page = resp.data.decode()
        self.assertIn("<title>", page)
        self.assertIn("Mauret", page)
        # Each button id appears once (a repeated id broke "Next province").
        import re
        ids = re.findall(r'id="([^"]+)"', page)
        self.assertEqual(len(ids), len(set(ids)), "an id is used twice")
        resp.close()
        urls = [g["url"] for g in self.server.load_games()]
        self.assertIn("https://magisters-practice-app.onrender.com/static/games/provinciae.html", urls)

    def test_coniunctiones_is_served_and_listed(self):
        client = self.server.app.test_client()
        for path in ("/static/games/coniunctiones.html", "/static/games/coniunctiones-puzzles.json"):
            resp = client.get(path)
            self.assertEqual(resp.status_code, 200, path)
            resp.close()
        urls = [g["url"] for g in self.server.load_games()]
        self.assertIn("https://magisters-practice-app.onrender.com/static/games/coniunctiones.html", urls)

    def test_every_coniunctiones_puzzle_is_well_formed(self):
        import json
        import re
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            "static", "games", "coniunctiones-puzzles.json")
        with open(path, encoding="utf-8") as f:
            puzzles = json.load(f)["puzzles"]
        self.assertTrue(puzzles)
        dates = [p["date"] for p in puzzles]
        self.assertEqual(len(dates), len(set(dates)), "two puzzles share a date")
        for p in puzzles:
            self.assertRegex(p["date"], r"^\d{4}-\d{2}-\d{2}$")
            self.assertIn(p["approved"], (True, False), p["date"])
            self.assertEqual(len(p["groups"]), 4, p["date"])
            words = []
            for g in p["groups"]:
                self.assertTrue(g["la"].strip() and g["en"].strip(), p["date"])
                self.assertEqual(len(g["words"]), 4, (p["date"], g["en"]))
                words += g["words"]
                # What each word means, in the same order: shown once the group is found.
                self.assertEqual(len(g["means"]), 4, (p["date"], g["en"]))
                for m in g["means"]:
                    self.assertTrue(m.strip(), (p["date"], g["en"]))
                    self.assertFalse(re.search(r"[<>&\"]", m), m)
            self.assertEqual(len(set(words)), 16, "%s repeats a word" % p["date"])
            for w in words:
                self.assertFalse(re.search(r"[<>&\"]", w), w)

    def test_no_file_means_no_section(self):
        self.assertEqual(self.server.load_games(os.path.join(self.dir, "missing.yaml")), [])


if __name__ == "__main__":
    unittest.main()
