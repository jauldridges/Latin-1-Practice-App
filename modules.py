"""
Self-paced lessons: a day's class, as screens a student clicks through alone.

For a day the teacher is out, and for a student catching up on a missed
lesson. One YAML file per lesson in modules/ (see modules/README.md for the
format). A lesson is sections in order -- new words, the grammar, the
story, the exit ticket -- and each section is screens: a page to read, or a
check for understanding.

  page      text (a little markdown), optional audio and image
  check     choice | type | tap | written
  words     generated from vocab.yaml: the week's new words, five at a time,
            each then checked (Latin -> English, and English -> Latin as the
            "new one" after a miss)
  line      a sentence of a Reader story, read in the lesson (tap a word for
            its gloss); the model translation comes in a few seconds later
  translate a Core sentence of a story: the student writes a translation
            (something real: "idk" or keyboard-mashing is sent back), then
            compares it with the model
  review    after the exit ticket: each answer beside the right one
  story     (old) a Reader passage read in the Reader itself

A miss on a check outside the exit ticket shows the right answer and a
one-line reason, then a new question of the same kind (the check's `again`,
or the same question with its choices reshuffled) before the student moves
on. The exit ticket gives no help: answers are saved and scored, and its
written question goes to the teacher.

"Show my progress" is a page a student can open at any point: each section
done or not, how the checks went, the exit ticket, and a short code, for a
screenshot emailed to the teacher. The code is worked out from the student,
the lesson and the results, so a doctored screenshot shows the wrong code;
the teacher's page shows the right one.

What a student did lives in two places: every answer is an event (context
"module", left out of homework and every class figure), and the run itself
-- where they are, what they answered -- is the setting
"module_run:<student>:<lesson>".
"""

import hashlib
import hmac
import html
import json
import os
import random
import re
import time

import yaml

import answercheck
import lessons

ROOT = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.join(ROOT, "modules")
CONTEXT = "module"
WORDS_PER_PAGE = 5

SECTION_KINDS = ("vocab", "learn", "reading", "exit")
SECTION_NAMES = {"vocab": "New words", "learn": "Learn", "reading": "Read", "exit": "Exit ticket"}
# What a student does in each kind of section, when the lesson file doesn't say.
SECTION_DO = {
    "vocab": "One screen for each new word: say it, then press Show me to see what it means and an example. "
             "After every five words, one question on each.",
    "learn": "Read each page, then answer the questions after it.",
    "reading": "Read the story one sentence at a time. Tap any word you don't know, and answer every question.",
    "exit": "Answer on your own, with no help. Your answers go to your teacher.",
}
GREETING = "Salvēte, discipulī meī!"
CHECK_TYPES = ("choice", "type", "tap", "written", "match")
U_OPEN, U_CLOSE = "\u27e6", "\u27e7"   # ⟦ ⟧ around the underlined words of a check's Latin
LINE_EN_AFTER = 5000      # a story sentence that isn't Core: its English comes in this long after


# --------------------------------------------------------------------------
# Markdown, the little that slides need
# --------------------------------------------------------------------------

def md(text):
    """Paragraphs, "- " lists, "| a | b |" tables, "## " headings, with
    **bold** and *Latin*. Everything else is escaped."""
    out = []
    # a "## " heading is a block of its own, even with a line right under it
    text = re.sub(r"(?m)^(## .*)$", "\\1\n", str(text or "").strip())
    blocks = re.split(r"\n\s*\n", text)
    for block in blocks:
        lines = [l.rstrip() for l in block.strip().split("\n") if l.strip()]
        if not lines:
            continue
        if lines[0].lstrip().startswith("- "):
            # a list; a line that doesn't start with "- " carries on the item above it
            items = []
            for l in lines:
                if l.lstrip().startswith("- ") or not items:
                    items.append(l.lstrip()[2:] if l.lstrip().startswith("- ") else l.strip())
                else:
                    items[-1] += " " + l.strip()
            out.append("<ul>%s</ul>" % "".join("<li>%s</li>" % lessons.inline(i) for i in items))
        elif all(l.lstrip().startswith("|") for l in lines):
            rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lines
                    if not re.match(r"^\|?\s*:?-{2,}", l.strip())]
            head, body = rows[0], rows[1:]
            out.append('<table class="mod-table"><tr>%s</tr>%s</table>' % (
                "".join("<th>%s</th>" % lessons.inline(c) for c in head),
                "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % lessons.inline(c) for c in r) for r in body)))
        elif lines[0].startswith("## ") and len(lines) == 1:
            out.append("<h3>%s</h3>" % lessons.inline(lines[0][3:]))
        elif all(l.lstrip().startswith(">") for l in lines):
            # "> **Why it matters:** ..." : a box of its own
            out.append('<blockquote class="mod-quote">%s</blockquote>' % lessons.inline(
                " ".join(l.lstrip()[1:].strip() for l in lines)))
        else:
            # a paragraph written over several lines is one paragraph, as in Markdown
            out.append("<p>%s</p>" % lessons.inline(" ".join(l.strip() for l in lines)))
    # a check's underlined word or phrase (see _check: underline)
    return "".join(out).replace(U_OPEN, "<u>").replace(U_CLOSE, "</u>")


def inline(text):
    return lessons.inline(str(text or ""))


# --------------------------------------------------------------------------
# Loading a lesson
# --------------------------------------------------------------------------

def _check(raw, sid, n, where):
    """A check, normalized: {id, kind: check, type, ask, show, options,
    answer, explain, again}."""
    t = raw.get("check")
    if t not in CHECK_TYPES:
        raise ValueError("%s: check must be one of %s" % (where, ", ".join(CHECK_TYPES)))
    c = {"id": "%s-%d" % (sid, n), "kind": "check", "type": t, "ask": raw.get("ask") or "",
         "show": raw.get("show") or raw.get("latin") or "", "latin": bool(raw.get("latin")),
         "explain": raw.get("explain") or "", "audio": raw.get("audio") or raw.get("latin") or "",
         "lead": raw.get("lead") or "", "focus": str(raw.get("focus") or ""), "note": ""}
    # "Mātrem ______ laudāmus.  (good)": the bracket is a hint in English, not Latin
    m_note = re.match(r"^(.*\S)\s+\(([^()]+)\)\s*$", c["show"]) if c["latin"] else None
    if m_note:
        c["show"], c["note"] = m_note.group(1), m_note.group(2)
    under = str(raw.get("underline") or "")
    if under:
        if under not in c["show"]:
            raise ValueError("%s: the underlined %r isn't in the sentence" % (where, under))
        c["show"] = c["show"].replace(under, U_OPEN + under + U_CLOSE, 1)
    elif "underlined" in c["ask"]:
        raise ValueError("%s: the question says “underlined”: add underline: with the word(s)" % where)
    if t == "match":
        # pairs: [[left, right], ...] in the right order; the rights are the
        # choices for every row, shuffled per student (plus any `extra`)
        pairs = raw.get("pairs") or []
        if len(pairs) < 2 or any(len(p) != 2 for p in pairs):
            raise ValueError("%s: a match needs pairs: [[left, right], ...], at least two" % where)
        c["left"] = [str(p[0]) for p in pairs]
        # each choice once, though two rows can share it ("future")
        c["options"] = list(dict.fromkeys([str(p[1]) for p in pairs] + [str(x) for x in raw.get("extra") or []]))
        c["answer"] = ["|".join(str(p[1]) for p in pairs)]
    elif t == "choice":
        opts = [str(o) for o in raw.get("options") or []]
        ans = raw.get("answer")
        if isinstance(ans, int) and 0 <= ans < len(opts):
            ans = opts[ans]
        if str(ans) not in opts:
            raise ValueError("%s: the answer %r isn't one of the options" % (where, ans))
        c["options"], c["answer"] = opts, [str(ans)]
    elif t == "type":
        ans = raw.get("answer")
        c["answer"] = [str(a) for a in (ans if isinstance(ans, list) else [ans])] if ans else []
        if not c["answer"]:
            raise ValueError("%s: a typed check needs an answer" % where)
    elif t == "tap":
        words = (raw.get("latin") or raw.get("show") or "").split()
        if not words:
            raise ValueError("%s: a tap check needs the sentence in latin:" % where)
        want = raw.get("answer")
        want = want if isinstance(want, list) else [want]
        idx = [i for i, w in enumerate(words) if _bare(w) in {_bare(a) for a in want}]
        if not idx:
            raise ValueError("%s: none of %r is in the sentence" % (where, want))
        c["words"], c["answer"] = words, [str(i) for i in idx]
        c["show"] = ""
    else:                                                # written: read by the teacher
        c["answer"] = []
        c["model"] = raw.get("model") or ""
        # A translation can carry machine translations to flag: what Google
        # Translate or an AI writes, which a Latin I student wouldn't.
        c["also"] = [str(x) for x in raw.get("also") or []]          # other fine student versions
        c["flag"] = [str(x) for x in raw.get("flag") or []]
        c["tells"] = [str(x).lower() for x in raw.get("tells") or []]
    if raw.get("again"):
        again = dict(raw["again"])
        again.setdefault("check", t)
        c["again"] = _check(again, sid, n, where + " (again)")
        c["again"]["id"] = c["id"] + "-again"
    return c


REVEAL_EN_AFTER = 3500        # ms after the Latin before its English slides in beside it
REVEAL_NEXT_AFTER = 4000      # ms after one piece before the next


def _reveal(raw, where):
    """A page's pieces that come in one at a time once the student presses
    Show me: a Latin passage with its English beside it ({la, en, source}),
    or a paragraph ({text}). Each gets the moment it appears (ms), unless
    the file gives `after`."""
    out, t = [], 0
    for item in raw or []:
        if "la" in item:
            piece = {"kind": "pair", "la": str(item["la"]), "en": str(item.get("en") or ""),
                     "source": str(item.get("source") or "")}
            piece["after"] = int(item.get("after", t))
            piece["en_after"] = piece["after"] + int(item.get("en_after", REVEAL_EN_AFTER))
            t = piece["en_after"] + REVEAL_NEXT_AFTER
        elif "text" in item:
            piece = {"kind": "text", "text": str(item["text"]), "after": int(item.get("after", t))}
            t = piece["after"] + REVEAL_NEXT_AFTER
        else:
            raise ValueError("%s: a reveal piece is {la, en} or {text}" % where)
        out.append(piece)
    return out


def _bare(word):
    return answercheck.strip_macrons(re.sub(r"[^\wĀ-ſ]", "", word)).lower()


def _vocab_screens(sid, words, all_words, examples=None):
    """A screen for each word -- its dictionary entry first; the meaning, an
    example sentence and the words that come from it appear one at a time --
    five words at a time, then a check on each of those five. The "new one"
    after a miss is the same word the other way round. examples: {latin: {la,
    en_ex, from}}, a word's example sentence and derivatives from the slides."""
    examples = examples or {}
    out = []
    pool = [w for w in all_words if w.get("en")]
    for start in range(0, len(words), WORDS_PER_PAGE):
        chunk = words[start:start + WORDS_PER_PAGE]
        for k, w in enumerate(chunk):
            out.append({"id": "%s-w%d" % (sid, start + k), "kind": "word", "n": start + k + 1, "of": len(words),
                        "last_in_group": k == len(chunk) - 1, "group_size": len(chunk),
                        "word": dict({"latin": w["latin"], "entry": w.get("entry") or w["latin"],
                                      "en": ", ".join(w["en"][:3])}, **(examples.get(w["latin"]) or {}))})
        for k, w in enumerate(chunk):
            rnd = random.Random("%s|%s" % (sid, w["latin"]))
            others = [o for o in pool if o["en"][0] != w["en"][0] and o["latin"] != w["latin"]]
            same_week = [o for o in others if o.get("week") == w.get("week")]
            picks = rnd.sample(same_week, 2) if len(same_week) >= 2 else rnd.sample(others, 2)
            entry = w.get("entry") or w["latin"]
            check = {"id": "%s-v%d" % (sid, start + k), "kind": "check", "type": "choice",
                     "ask": "What does it mean?", "show": "*%s*" % entry, "latin": True,
                     "options": [w["en"][0]] + [p["en"][0] for p in picks], "answer": [w["en"][0]],
                     "explain": "*%s* means **%s**." % (entry, ", ".join(w["en"][:3])), "audio": w["latin"],
                     "word": w["latin"]}
            check["again"] = {"id": check["id"] + "-again", "kind": "check", "type": "choice",
                              "ask": "Which Latin word means “%s”?" % w["en"][0], "show": "", "latin": False,
                              "options": [entry] + [p.get("entry") or p["latin"] for p in picks],
                              "answer": [entry], "explain": "“%s” is *%s*." % (w["en"][0], entry),
                              "audio": w["latin"], "word": w["latin"]}
            out.append(check)
    return out


def line_id(sid, slug, n):
    return "%s-%s-s%d" % (sid, slug, n)


def _story_words(r):
    """Every English word in a story's glosses and model translations: what a
    real attempt at translating one of its sentences is mostly made of."""
    en, glosses, latin = set(), set(), set()
    for s in r.get("sentences") or []:
        en |= set(_words(s.get("en")))
        latin |= set(_words(s.get("text")))
        for key in ("new", "words"):
            for v in (s.get(key) or {}).values():
                glosses |= set(_words(v))
    # a gloss says "from regō", but the Latin copied back is no translation
    return sorted(en | (glosses - latin))


def _story_screens(sid, r):
    """A Reader story in the lesson, one sentence to a screen (tap a word for
    its gloss, as in the Reader), each question right after the last sentence
    it asks about."""
    slug = r["slug"]
    after = {}
    for q in r.get("questions") or []:
        look = q.get("look") or [r["sentences"][-1]["n"]]
        after.setdefault(max(look), []).append(q)
    out, total = [], len(r["sentences"])
    by_n = {s["n"]: s for s in r["sentences"]}
    known = _story_words(r)
    for i, s in enumerate(r["sentences"]):
        line = {"id": line_id(sid, slug, s["n"]), "kind": "line", "story": slug, "title": r["title"],
                "n": s["n"], "of": total, "core": bool(s.get("core")), "text": s["text"],
                "en": str(s.get("en") or ""), "first": i == 0, "en_after": LINE_EN_AFTER}
        if line["core"] and line["en"]:
            # a Core sentence: the student translates it before going on
            line.update(kind="check", type="translate", ask="Translate sentence %d." % s["n"], show="",
                        latin=False, audio="", lead="", answer=[], model=line["en"], explain="", known=known)
        out.append(line)
        for q in after.get(s["n"], []):
            hint = q.get("hint") or {}
            where = "; ".join("sentence %s: *%s*" % (k, v) for k, v in hint.items())
            look = q.get("look") or []
            refs = [{"n": n, "text": by_n[n]["text"], "en": str(by_n[n].get("en") or ""),
                     "line": line_id(sid, slug, n), "core": bool(by_n[n].get("core"))} for n in look if n in by_n]
            c = {"id": "%s-%s-%s" % (sid, slug, q["id"]), "kind": "check", "ask": q["ask"], "show": "",
                 "latin": False, "audio": "", "lead": "", "story_q": True, "look": look, "refs": refs}
            if q.get("options"):
                opts = q["options"]
                c.update(type="choice", options=[str(v) for v in opts.values()], answer=[str(opts[q["answer"]])],
                         explain=("The answer is in %s." % where) if where else "")
            else:
                c.update(type="written", answer=[], model=q.get("model") or "", also=[], flag=[], tells=[],
                         explain="")
            out.append(c)
    return out


def build(raw, words_by_week=None, all_words=(), stories=None):
    """A lesson file -> {slug, title, date, sections: [{id, kind, title,
    why, screens}], screens: [every screen in order]}."""
    words_by_week = words_by_week or {}
    m = {"slug": str(raw["slug"]), "title": raw.get("title") or raw["slug"],
         "date": str(raw.get("date") or ""), "week": str(raw.get("week") or ""),
         "intro": raw.get("intro") or "", "source": raw.get("source") or "", "sections": [],
         "goal": raw.get("goal") or raw.get("intro") or "", "greeting": raw.get("greeting") or GREETING,
         "teacher": raw.get("teacher") or "your teacher",
         # lessons that belong together (a unit's review) list under one heading, in `order`
         "group": str(raw.get("group") or ""), "order": int(raw.get("order") or 0)}
    for si, sraw in enumerate(raw.get("sections") or []):
        kind = sraw.get("kind") or "learn"
        if kind not in SECTION_KINDS:
            raise ValueError("section %d: kind must be one of %s" % (si + 1, ", ".join(SECTION_KINDS)))
        sid = "s%d" % (si + 1)
        sec = {"id": sid, "kind": kind, "title": sraw.get("title") or SECTION_NAMES[kind],
               "why": sraw.get("why") or "", "do": sraw.get("do") or SECTION_DO[kind],
               "minutes": sraw.get("minutes"), "stories": [], "inline": [], "screens": []}
        if kind == "vocab":
            spec = sraw.get("words")
            if isinstance(spec, str):                   # a week key: every word that week
                chosen = list(words_by_week.get(spec, []))
            else:
                by_latin = {w["latin"]: w for w in all_words}
                chosen = [by_latin[x] for x in spec or [] if x in by_latin]
                missing = [x for x in spec or [] if x not in by_latin]
                if missing:
                    raise ValueError("%s: not in vocab.yaml: %s" % (sid, ", ".join(missing)))
            if not chosen:
                raise ValueError("%s: no words found for %r" % (sid, spec))
            sec["screens"] += _vocab_screens(sid, chosen, all_words, sraw.get("examples"))
        n = 0
        for scr in sraw.get("screens") or []:
            n += 1
            where = "%s screen %d" % (sid, n)
            if "page" in scr:
                sec["screens"].append({"id": "%s-%d" % (sid, n), "kind": "page", "text": scr["page"],
                                       "audio": scr.get("audio") or "", "image": scr.get("image") or "",
                                       "reveal": _reveal(scr.get("reveal"), where),
                                       "show_button": scr.get("show_button") or "Show me"})
            elif "check" in scr:
                c = _check(scr, sid, n, where)
                if kind == "exit":
                    c.pop("again", None)
                sec["screens"].append(c)
            else:
                raise ValueError("%s: a screen is a page: or a check:" % where)
        if kind == "reading":
            for slug in sraw.get("stories") or []:
                if stories is None:
                    import readings
                    stories = readings.load_all()
                if slug not in stories:
                    raise ValueError("%s: there is no Reader story %r" % (sid, slug))
                sec["inline"].append(slug)
                sec["screens"] += _story_screens(sid, stories[slug])
        if not sec["screens"]:
            raise ValueError("%s has no screens" % sid)
        if kind == "exit" and any(c["kind"] == "check" for c in sec["screens"]):
            # once every answer is in: theirs beside the right ones
            sec["screens"].append({"id": "%s-review" % sid, "kind": "review"})
        m["sections"].append(sec)
    # Two screens before step 1, in every lesson: the greeting and today's goal,
    # then the plan and how a self-paced lesson works.
    m["start"] = {"id": "s0", "kind": "start", "title": "Start", "why": "", "do": "", "stories": [],
                  "screens": [{"id": "s0-welcome", "kind": "welcome"}, {"id": "s0-plan", "kind": "plan"}]}
    if raw.get("plan") is False:
        # a lesson whose own first page says how it works (the Unit 2 Check-up)
        m["start"]["screens"].pop()
    for i, sec in enumerate(m["sections"]):
        sec["step"] = i + 1
        # each step opens on a screen of its own: Step 3 of 5, what to do, why
        sec["screens"].insert(0, {"id": "%s-step" % sec["id"], "kind": "step"})
    m["screens"] = [dict(s, section="s0") for s in m["start"]["screens"]] + \
        [dict(s, section=sec["id"]) for sec in m["sections"] for s in sec["screens"]]
    m["by_id"] = {s["id"]: s for s in m["screens"]}
    for s in m["screens"]:
        if s.get("again"):
            m["by_id"][s["again"]["id"]] = dict(s["again"], section=s["section"])
    return m


def load_all(words, folder=FOLDER, stories=None):
    """{slug: lesson} for every modules/*.yaml; a file with a problem is
    reported in problems, not loaded."""
    by_week = {}
    for w in words:
        by_week.setdefault(w.get("week"), []).append(w)
    out, problems = {}, {}
    if not os.path.isdir(folder):
        return out, problems
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".yaml"):
            continue
        try:
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                raw = yaml.safe_load(f)
            m = build(raw, by_week, words, stories)
            out[m["slug"]] = m
        except Exception as exc:                        # noqa: BLE001
            problems[name] = str(exc)
    return out, problems


# --------------------------------------------------------------------------
# A student's run
# --------------------------------------------------------------------------

def run_key(student, slug):
    return "module_run:%s:%s" % (student, slug)


def new_run():
    return {"v": 1, "pos": 0, "reached": 0, "pending": None, "answers": {}, "written": {},
            "started": time.time(), "finished": None}


def options_for(check, student, stage="screen"):
    """A check's choices in an order fixed per student (and a different order
    when the same question comes back after a miss)."""
    opts = list(check.get("options") or [])
    random.Random("%s|%s|%s" % (student, check["id"], stage)).shuffle(opts)
    return opts


def current(m, run):
    """(screen, stage) to show: stage is "screen", "explain" (after a miss),
    "again" (the new question), or "end"."""
    p = run.get("pending")
    if p:
        c = m["by_id"][p["check"]]
        return c, p["stage"]
    if run["pos"] >= len(m["screens"]):
        return None, "end"
    return m["screens"][run["pos"]], "screen"


# --------------------------------------------------------------------------
# Machine translations
# --------------------------------------------------------------------------

FLAG_AT = 0.82            # this close to a machine translation...
FLAG_MARGIN = 0.12        # ...and this much closer to it than to our model answer
TELL_AT = 0.6             # with a tell-tale word, a looser match is enough


def _words(text):
    t = answercheck.strip_macrons(str(text or "")).lower().replace("’", "'")
    return re.sub(r"[^a-z' ]+", " ", t).split()


def _sim(a, b):
    import difflib
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a, b).ratio()


def machine_match(text, check, extra=()):
    """{"flagged", "score", "match", "model_score"} for a written answer.

    Flagged when the answer is nearly word for word one of the machine
    translations (Google Translate's, an AI's) and clearly closer to it than
    to our model answer and the other versions a student might write; or when
    it has one of the check's tell-tale words (an English word a Latin I
    student wouldn't reach for) and still follows a machine translation. A
    student's own messy version, or ours, is never flagged."""
    flags = list(check.get("flag") or []) + [f for f in extra if f]
    ans = _words(text)
    out = {"flagged": False, "score": 0.0, "match": "", "model_score": 0.0}
    if len(ans) < 4 or not flags:
        return out
    ours = [check.get("model") or ""] + list(check.get("also") or [])
    out["model_score"] = max(_sim(ans, _words(o)) for o in ours)
    best = max(flags, key=lambda f: _sim(ans, _words(f)))
    out["score"], out["match"] = _sim(ans, _words(best)), best
    joined = " " + " ".join(ans) + " "
    tell = any((" %s " % " ".join(_words(t))) in joined for t in check.get("tells") or [])
    if out["score"] >= FLAG_AT and out["score"] >= out["model_score"] + FLAG_MARGIN:
        out["flagged"] = True
    elif tell and out["score"] >= TELL_AT and out["score"] > out["model_score"]:
        out["flagged"] = True
    return out


# Words in any honest English translation of a Latin I sentence, whatever the sentence.
COMMON_EN = set("""a an the and but or so not no nor of to in on at by for from with without into onto
up down out over under after before against about as than then there here this that these those
is are was were be been being am has have had having do does did done will would shall should can
could may might must used use i me my we us our you your he him his she her it its they them their
himself herself itself themselves who whom whose what which where when why how all any each every
few many much more most some other another one two three first new old own still also very too
now once long ago alone only just even again because if while yet make makes made give gives gave
given call calls called say says said tell tells told keep kept get got go went come came take took
people person man men woman women thing things time times year years day days name way""".split())
GIVE_UP = ("idk", "i dont know", "i do not know", "dont know", "dunno", "no idea", "no clue", "idc",
           "i dont get it", "i dont understand", "i have no idea", "not sure", "help", "pass", "skip",
           "nothing", "none", "na", "n a", "no", "yes", "ok", "okay", "lol", "hi", "hello", "test")


def real_attempt(text, check):
    """Is this a real try at translating the sentence? Not "idk", not
    keyboard-mashing, not the Latin copied back. A rough, misspelt try that's
    mostly English words, some of them from the glosses, counts: this checks
    that they tried, not that they're right."""
    ws = [w.replace("'", "") for w in _words(text)]
    ws = [w for w in ws if w]
    if not ws:
        return False
    joined = " ".join(ws)
    if joined in GIVE_UP or any((" %s " % g) in (" %s " % joined) for g in GIVE_UP[:9]):
        return False
    if len(ws) < 3:
        return False
    import difflib
    story = set(w.replace("'", "") for w in check.get("known") or []) | set(_words(check.get("model")))
    story = {w for w in story if w}
    long_story = [w for w in story if len(w) >= 4]

    def from_story(w):
        if w in story or w.rstrip("s") in story or (w + "s") in story:
            return True
        return len(w) >= 4 and bool(difflib.get_close_matches(w, long_story, n=1, cutoff=0.75))
    known = [w for w in ws if w in COMMON_EN or from_story(w)]
    content = [w for w in ws if w not in COMMON_EN and from_story(w)]
    return len(content) >= 1 and len(known) >= 0.5 * len(ws)


def judge(check, value):
    t = check["type"]
    if t == "match":
        picked = str(value or "").split("|")
        if len(picked) != len(check["left"]) or not all(picked):
            return "blank"
        return "right" if "|".join(picked) == check["answer"][0] else "wrong"
    if t in ("choice", "tap"):
        return "right" if str(value) in check["answer"] else "wrong"
    if t == "type":
        return answercheck.check(value or "", check["answer"])
    if t == "translate":
        if not (value or "").strip():
            return "blank"
        return "right" if real_attempt(value, check) else "nonsense"
    return "right" if (value or "").strip() else "blank"     # written: anything they write


def answer(m, run, value, extra_flags=None):
    """Apply an answer (or "next") to the run. Returns (run, outcome) with
    outcome {"result", "check", "event", "flagged"}. extra_flags: {check id:
    [machine translations]} the teacher pasted in on the lesson's page."""
    scr, stage = current(m, run)
    if scr is None:
        return run, {"result": "next", "event": None}
    if stage == "explain":                              # read the explanation, then...
        p = run["pending"]
        if p.get("then") == "again":
            # the check's own "new one", or the same question with its choices in a new order
            run["pending"] = {"stage": "again", "check": scr["again"]["id"] if scr.get("again") else scr["id"],
                              "base": p["base"]}
        else:
            run["pending"] = None
            _advance(m, run)
        return run, {"result": "next", "event": None}
    if scr["kind"] != "check":
        _advance(m, run)
        return run, {"result": "next", "event": None}
    res = judge(scr, value)
    if res in ("close", "blank", "nonsense"):
        return run, {"result": res, "event": None}
    right = res == "right"
    in_exit = m_section(m, scr["section"])["kind"] == "exit"
    event = {"check": scr["id"], "right": right, "type": scr["type"], "given": str(value)[:1000],
             "stage": stage, "section": scr["section"]}
    if stage == "again":
        rec = run["answers"].setdefault(run["pending"]["base"], {})
        rec["again"] = right
        if right:
            run["pending"] = None
            _advance(m, run)
        else:
            run["pending"] = {"stage": "explain", "check": scr["id"], "then": "next", "base": run["pending"]["base"]}
        return run, {"result": res, "event": event}
    # a first answer
    flagged = None
    if scr["type"] == "written":
        run["written"][scr["id"]] = str(value)[:2000]
        mm = machine_match(value, scr, (extra_flags or {}).get(scr["id"], ()))
        if mm["flagged"]:
            flagged = mm
            run.setdefault("flags", {})[scr["id"]] = {"match": mm["match"], "score": round(mm["score"], 2)}
            event["flagged"] = True
    run["answers"][scr["id"]] = {"first": right, "given": str(value)[:200]}
    if scr["type"] == "translate":
        run["written"][scr["id"]] = str(value)[:2000]
    if scr["type"] in ("written", "translate") and not in_exit and scr.get("model"):
        # nothing to mark: the student compares theirs with a good answer
        run["pending"] = {"stage": "explain", "check": scr["id"], "then": "next", "base": scr["id"]}
    elif right or in_exit:
        _advance(m, run)
    else:
        run["pending"] = {"stage": "explain", "check": scr["id"], "then": "again", "base": scr["id"]}
    return run, {"result": res if not in_exit else "saved", "event": event, "flagged": flagged}


def exit_review(sec, run):
    """The exit ticket's answers, each beside the right one: [{"ask", "show",
    "type", "given", "correct", "right" (True, False, or None for a written
    answer, which the teacher reads), "flagged", "pairs"}]."""
    out = []
    flags = run.get("flags") or {}
    for c in sec["screens"]:
        if c["kind"] != "check":
            continue
        a = run["answers"].get(c["id"])
        given = (a or {}).get("given", "")
        row = {"id": c["id"], "ask": c["ask"], "show": c.get("show") or "", "latin": c.get("latin"),
               "lead": c.get("lead") or "", "explain": c.get("explain") or "", "note": c.get("note") or "",
               "type": c["type"], "answered": a is not None, "right": bool(a and a.get("first")),
               "flagged": c["id"] in flags, "pairs": []}
        if c["type"] == "written":
            row.update(given=run["written"].get(c["id"], given), correct=c.get("model") or "", right=None)
        elif c["type"] == "tap":
            word = lambda i: c["words"][int(i)].strip(",.;:!?“”") if str(i).isdigit() and int(i) < len(c["words"]) else ""
            row.update(given=word(given), correct=" or ".join(word(i) for i in c["answer"]))
        elif c["type"] == "match":
            picked = str(given).split("|")
            right = c["answer"][0].split("|")
            row["pairs"] = [{"left": l, "given": picked[i] if i < len(picked) else "", "correct": right[i]}
                            for i, l in enumerate(c["left"])]
            row.update(given="", correct="")
        else:
            row.update(given=given, correct=c["answer"][0] if c["answer"] else "")
        out.append(row)
    return out


def exit_score(m, run):
    """(right first time, answered, questions) on the lesson's exit ticket."""
    checks = [c for sec in m["sections"] if sec["kind"] == "exit"
              for c in sec["screens"] if c["kind"] == "check" and c["type"] not in ("written", "translate")]
    answers = (run or {}).get("answers") or {}
    got = [answers[c["id"]] for c in checks if c["id"] in answers]
    return sum(1 for a in got if a.get("first")), len(got), len(checks)


def ordered(lessons):
    """Newest class day first; on one day, a group's own order (Check-up, Review 1, 2, ...)."""
    out = sorted(lessons, key=lambda m: (m.get("order", 0), m["slug"]))
    return sorted(out, key=lambda m: m["date"], reverse=True)


def _advance(m, run):
    run["pos"] += 1
    run["reached"] = max(run.get("reached", 0), run["pos"])
    rest = m["screens"][run["pos"]:]
    # finished with the last answer: the exit ticket's review after it is to read
    if all(s["kind"] == "review" for s in rest) and not run.get("finished"):
        run["finished"] = time.time()


def back(m, run):
    """One screen back, to read a page again. Checks already answered stay
    answered (going back shows them, it doesn't re-ask)."""
    if run.get("pending"):
        return run
    run["pos"] = max(0, run["pos"] - 1)
    return run


def m_section(m, sid):
    if sid == "s0":
        return m["start"]
    return next(s for s in m["sections"] if s["id"] == sid)


# --------------------------------------------------------------------------
# Progress: what the student screenshots, and the teacher's page
# --------------------------------------------------------------------------

def story_results(events, slug, n_questions):
    """(answered, right first try) for a Reader story, from the reading events."""
    first = {}
    prefix = "read:%s:" % slug
    for e in sorted(events, key=lambda e: e["timestamp"]):
        if e.get("context") == "reading" and str(e["item_id"]).startswith(prefix):
            first.setdefault(e["item_id"], e["result"])
    return len(first), sum(1 for r in first.values() if r == "right"), n_questions


def progress(m, run, events, stories):
    """{sections: [{title, kind, state, right, total, ...}], exit: {...},
    done, reached_title}. stories: {slug: reading} for question counts."""
    run = run or new_run()
    reached = run.get("reached", 0)
    index = {s["id"]: i for i, s in enumerate(m["screens"])}
    out = []
    for sec in m["sections"]:
        ids = [s["id"] for s in sec["screens"] if s["kind"] != "review"]
        first, last = index[ids[0]], index[ids[-1]]
        if reached > last:
            state = "done"
        elif reached >= first:
            state = "started"
        else:
            state = "not started"
        row = {"id": sec["id"], "title": sec["title"], "kind": sec["kind"], "state": state}
        checks = [s for s in sec["screens"] if s["kind"] == "check" and s["type"] not in ("written", "translate")]
        answered = [run["answers"][c["id"]] for c in checks if c["id"] in run["answers"]]
        row["checks"] = len(checks)
        row["answered"] = len(answered)
        row["right"] = sum(1 for a in answered if a.get("first"))
        if sec["kind"] == "reading":
            row["stories"] = []
            for slug in sec["stories"]:
                r = stories.get(slug) or {}
                n_q = len(r.get("questions") or [])
                a, rt, n = story_results(events, slug, n_q)
                row["stories"].append({"slug": slug, "title": r.get("title", slug), "answered": a, "right": rt,
                                       "total": n})
            # a story is done when its questions are, not when the screen is passed
            if row["stories"] and not all(s["answered"] >= s["total"] for s in row["stories"]):
                row["state"] = "started" if reached >= first else "not started"
        written = [s for s in sec["screens"] if s["kind"] == "check" and s["type"] == "written"]
        if written and sec["kind"] == "exit":
            row["written"] = [{"id": s["id"], "ask": s["ask"], "text": run["written"].get(s["id"], ""),
                               "flagged": s["id"] in (run.get("flags") or {})} for s in written]
        elif written:
            row["written_total"] = len(written)
            row["written_done"] = sum(1 for s in written if (run["written"].get(s["id"]) or "").strip())
        tr = [s for s in sec["screens"] if s["kind"] == "check" and s["type"] == "translate"]
        if tr:
            row["translated_total"] = len(tr)
            row["translated_done"] = sum(1 for s in tr if (run["written"].get(s["id"]) or "").strip())
        out.append(row)
    here = None
    if run["pos"] < len(m["screens"]):
        here = m_section(m, m["screens"][run["pos"]]["section"])["title"]
    exit_rows = [r for r in out if r["kind"] == "exit"]
    return {"sections": out, "done": bool(run.get("finished")), "here": here,
            "flagged": len(run.get("flags") or {}),
            "exit": exit_rows[-1] if exit_rows else None,
            "started": run.get("started"), "finished": run.get("finished"),
            "screens": len(m["screens"]), "reached": min(reached, len(m["screens"]))}


def summary_line(pr):
    """One line that the code is worked out from: what the screenshot claims."""
    bits = []
    for s in pr["sections"]:
        bits.append("%s:%s:%d/%d" % (s["id"], s["state"], s["right"], s["checks"]))
        for st in s.get("stories") or []:
            bits.append("%s:%d/%d" % (st["slug"], st["right"], st["total"]))
        for w in s.get("written") or []:
            bits.append("w:%d%s" % (len(w["text"].strip()), ":flag" if w.get("flagged") else ""))
        if s.get("written_total"):
            bits.append("wd:%d/%d" % (s["written_done"], s["written_total"]))
        if s.get("translated_total"):
            bits.append("tr:%d/%d" % (s["translated_done"], s["translated_total"]))
    return "|".join(bits)


def code(secret, student, slug, pr):
    """Six characters from the student, the lesson and their results."""
    msg = ("%s|%s|%s" % (student, slug, summary_line(pr))).encode("utf-8")
    key = secret if isinstance(secret, bytes) else str(secret).encode("utf-8")
    d = hmac.new(key, msg, hashlib.sha256).hexdigest().upper()
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"            # no 0/O or 1/I to misread
    n = int(d[:12], 16)
    out = ""
    for _ in range(6):
        n, r = divmod(n, len(alphabet))
        out += alphabet[r]
    return out


# --------------------------------------------------------------------------
# Recordings: the teacher reads each page, and each Latin sentence, aloud
# --------------------------------------------------------------------------

def plain(text):
    """A check's Latin without its underline marks."""
    return str(text or "").replace(U_OPEN, "").replace(U_CLOSE, "")


def clip_key(text):
    """A recording's key, from its exact text (edit the text, record again)."""
    return "mod-" + hashlib.sha1(str(text or "").strip().encode("utf-8")).hexdigest()[:20]


def clips(m):
    """[{"key", "text", "kind": page|latin, "section"}] in lesson order, each once."""
    out, seen = [], set()
    for sec in m["sections"]:
        for s in sec["screens"]:
            texts = []
            if s["kind"] == "line" or s.get("type") == "translate":
                texts.append(("latin", s["text"]))
            if s["kind"] == "page":
                texts.append(("page", s["text"]))
                for piece in s.get("reveal") or []:
                    if piece["kind"] == "pair":
                        texts.append(("latin", piece["la"]))
            elif s["kind"] == "check" and s["type"] != "translate":
                for c in [s] + ([s["again"]] if s.get("again") else []):
                    if c.get("latin") and c.get("show"):
                        texts.append(("latin", plain(c["show"])))
                    elif c["type"] == "tap":
                        texts.append(("latin", " ".join(c["words"])))
            for kind, text in texts:
                k = clip_key(text)
                if k not in seen:
                    seen.add(k)
                    out.append({"key": k, "text": str(text).strip(), "kind": kind, "section": sec["title"]})
    return out


def problems(m, stories):
    """What a teacher needs fixing before publishing, in plain words."""
    out = []
    for sec in m["sections"]:
        for slug in sec["stories"]:
            if slug not in stories:
                out.append("%s: there is no Reader story %r" % (sec["title"], slug))
    if not any(s["kind"] == "exit" for s in m["sections"]):
        out.append("There is no exit ticket section.")
    return out


def escape(text):
    return html.escape(str(text or ""))


def dumps(run):
    return json.dumps(run, ensure_ascii=False)
