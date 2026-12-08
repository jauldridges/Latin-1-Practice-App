"""
An exam's study page: what's on it, part by part, and where each student
stands, in the words of the study guide and the students' paper tracker.

One YAML file per exam in exams/ (see exams/2026-12-10-unit-2.yaml): the
date, what's not on it, and its parts. A part lists the words it covers
(vocabulary weeks), or its skills (each with its Review lessons and the
grammar topics its practice questions come from), or the weeks whose Reader
stories to practice on.

A skill's tracker mark comes from two places, the latest winning:
  - the Check-up lesson: two questions per skill (their `lead` says
    "Skill N: ..."); ✗ if either was missed, ✓ if both were right;
  - the skill's Review lesson exit ticket, once finished: ✓ if every
    answer was right, ✗ if not.

The exam shows on students' home screens from three weeks before its date
until the day itself.
"""

import os
import re
import time

import yaml

ROOT = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.join(ROOT, "exams")
SHOW_DAYS_BEFORE = 21


def load_all(folder=FOLDER):
    """({slug: exam}, {file: problem})."""
    out, problems = {}, {}
    if not os.path.isdir(folder):
        return out, problems
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".yaml") or name == "units.yaml":
            continue
        try:
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                raw = yaml.safe_load(f) or {}
            e = build(raw)
            out[e["slug"]] = e
        except Exception as exc:                        # noqa: BLE001
            problems[name] = str(exc)
    return out, problems


def build(raw):
    e = {"slug": str(raw["slug"]), "title": str(raw.get("title") or raw["slug"]),
         "date": str(raw["date"]), "about": str(raw.get("about") or ""),
         "checkup": str(raw.get("checkup") or ""), "guide": str(raw.get("guide") or ""),
         "not_on_exam": [str(x) for x in raw.get("not_on_exam") or []], "parts": []}
    time.strptime(e["date"], "%Y-%m-%d")
    for p in raw.get("parts") or []:
        part = {"id": str(p.get("id") or ""), "title": str(p.get("title") or ""),
                "questions": p.get("questions"), "about": str(p.get("about") or ""),
                "words": [str(w) for w in p.get("words") or []],
                "stories": [str(w) for w in p.get("stories") or []], "skills": []}
        for s in p.get("skills") or []:
            part["skills"].append({"n": s.get("n"), "title": str(s.get("title") or ""),
                                   "lessons": [str(x) for x in s.get("lessons") or []],
                                   "nodes": [str(x) for x in s.get("nodes") or []]})
        e["parts"].append(part)
    return e


def lesson_slugs(e):
    """Every lesson the exam page points to, the Check-up first."""
    out = [e["checkup"]] if e["checkup"] else []
    for p in e["parts"]:
        for s in p["skills"]:
            out += [x for x in s["lessons"] if x not in out]
    return out


def problems(e, lessons):
    """What's wrong with an exam file against the lessons that exist."""
    return ["%s: there is no lesson %r" % (e["title"], slug) for slug in lesson_slugs(e) if slug not in lessons]


_SKILL = re.compile(r"Skill\s+(\d+)", re.I)


def checkup_results(m, run):
    """{skill number: (right first time, questions)} from the Check-up run."""
    out = {}
    answers = (run or {}).get("answers") or {}
    for c in m["screens"]:
        if c["kind"] != "check":
            continue
        hit = _SKILL.search(c.get("lead") or "")
        if not hit:
            continue
        n = int(hit.group(1))
        right, total = out.get(n, (0, 0))
        a = answers.get(c["id"])
        out[n] = (right + (1 if a and a.get("first") else 0), total + 1)
    return out, all(c["id"] in answers for c in m["screens"] if c["kind"] == "check")


def mark(checkup, review):
    """A skill's tracker mark: "✓", "✗" or "" (no evidence yet).

    checkup: (right, total) or None, from a finished Check-up;
    review: (right, answered, total) for its Review lessons' exit tickets, or
    None, counted only once all of them are answered."""
    if review and review[2] and review[1] == review[2]:
        return "✓" if review[0] == review[2] else "✗"
    if checkup and checkup[1]:
        return "✓" if checkup[0] == checkup[1] else "✗"
    return ""


def upcoming(exams, today=None):
    """The exams to show on the home screen: today through three weeks out, soonest first."""
    today = today or time.strftime("%Y-%m-%d")
    t = time.mktime(time.strptime(today, "%Y-%m-%d"))
    out = []
    for e in exams.values():
        d = time.mktime(time.strptime(e["date"], "%Y-%m-%d"))
        days = int(round((d - t) / 86400.0))
        if 0 <= days <= SHOW_DAYS_BEFORE:
            out.append((days, e))
    return [dict(e, days=days) for days, e in sorted(out, key=lambda x: x[0])]


# --------------------------------------------------------------------------
# Units: words and grammar topics grouped as the course groups them
# --------------------------------------------------------------------------

def load_units(path=os.path.join(FOLDER, "units.yaml")):
    """[{name, from, exam}] in order."""
    try:
        with open(path, encoding="utf-8") as f:
            raw = yaml.safe_load(f) or {}
    except FileNotFoundError:
        return []
    out = [{"name": str(u["name"]), "from": str(u["from"]), "exam": str(u.get("exam") or "")}
           for u in raw.get("units") or []]
    return sorted(out, key=lambda u: u["from"])


def unit_of(date, units):
    """The unit a date (YYYY-MM-DD) falls in, or None before the first."""
    hit = None
    for u in units:
        if str(date) >= u["from"]:
            hit = u
    return hit


def skills_of(unit, exams_):
    """A unit's skills [{n, title, nodes, lessons}] from its exam, or []."""
    e = exams_.get(unit.get("exam") or "")
    if not e:
        return []
    return [s for p in e["parts"] for s in p["skills"] if s["nodes"]]


def node_units(spec, units):
    """{node id: unit name}, by the week each topic was taught. (A unit's exam
    skills can also take in earlier topics: the genitive, say, under Unit 2's
    skill 1. Those stay listed in their own unit too.)"""
    out = {}
    for nid, n in spec.items():
        u = unit_of(str(n.get("week") or n.get("day") or ""), units)
        if u:
            out[nid] = u["name"]
    return out
