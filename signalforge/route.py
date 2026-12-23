"""One route through every path, so there is always exactly one next step.

The paths (Barclays, Maths for AI, AI builder, Maths foundations, the 90-session course) are different views of the
learning. The route is the order to do it in:

1. Python first: ten chapters from zero (python_first.py), with the calculator, a first project and an AI call
2. The Phase 0 gate of Maths for AI, which those chapters already cover
3. Barclays B1-B2: the same basics at interview speed, with monitoring data
4. Barclays B3-B12, with one maths practice after each stage so the maths never stops
5. The year: the rest of Maths for AI and AI builder, in plan-week order (maths first in each week)

Units already done, or in stages passed through the test-out rule, are skipped. Maths foundations and the
90-session course aren't in the route: the shared maths lessons are completed through it, and the course is optional.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from .paths import PATHS, UNITS

if TYPE_CHECKING:
    from .portal import Portal

BY_PATH = {p.id: p for p in PATHS}


def _stage(path_id: str, stage_id: str):
    p = BY_PATH.get(path_id)
    return next((s for s in p.stages if s.id == stage_id), None) if p else None


def _ids(path_id: str, stage_id: str, kinds=None, skip=()) -> list[str]:
    s = _stage(path_id, stage_id)
    return [u.id for u in s.units if (kinds is None or u.kind in kinds) and u.id not in skip] if s else []


def sections() -> list[dict]:
    out = []
    py = BY_PATH.get("python")
    if py:
        out.append({"id": "python", "title": "Python first: 10 chapters", "when": "Start here (about 12 hours)",
                    "why": "Python from zero, one idea at a time, following AI Python for Beginners with monitoring "
                           "examples. Chapter 7 ends with your calculator; chapter 9 is your first real project; "
                           "chapter 10 calls your own AI model. After this you write programs yourself.",
                    "steps": [u.id for s in py.stages for u in s.units]})
    gate = [i for i in ("y.p0.lesson", "y.p0.checkpoint") if i in UNITS]
    if gate:
        out.append({"id": "gate", "title": "Switch over: the Phase 0 gate", "when": "After chapter 10",
                    "why": "Tick Phase 0 of Maths for AI: your calculator (chapter 7) and the AI call (chapter 10) "
                           "are already its checkpoint and AI exercise. Then the other paths open up.",
                    "steps": gate})
    out.append({"id": "b12", "title": "Barclays B1–B2: the basics at interview speed", "when": "Barclays Day 1",
                "why": "The same ideas as the ten chapters, faster, on monitoring data. This time you write each one "
                       "as a project and ship it, the way you'll be asked to talk about it in the interview.",
                "steps": _ids("barclays", "b1") + _ids("barclays", "b2")})
    maths = _ids("yearmaths", "y1", kinds={"maths"})
    steps = []
    for k, sid in enumerate(f"b{n}" for n in range(3, 13)):
        steps += _ids("barclays", sid)
        if k < len(maths):
            steps.append(maths[k])           # 30 minutes of maths a day, even in interview week
    out.append({"id": "barclays", "title": "Barclays B3–B12, with daily maths", "when": "Barclays Days 2–7",
                "why": "The interview path, in order. After each stage comes one maths practice, so the maths "
                       "habit keeps going through the interview week (LEARNING_PLAN's bad-day rule).",
                "steps": steps})
    done_ids = {i for s in out for i in s["steps"]}
    year = []
    for p, order in ((BY_PATH.get("yearmaths"), 0), (BY_PATH.get("aibuild"), 1)):
        for s in (p.stages if p else []):
            year.append(((s.weeks or (99, 99))[0], order, p.id, s))
    year.sort(key=lambda t: t[:2])
    for week, _, pid, s in year:
        ids = [u.id for u in s.units if u.id not in done_ids]
        if ids:
            out.append({"id": f"{pid}.{s.id}", "title": s.title, "when": f"Plan week {week}",
                        "why": ("Maths for AI · year: " if pid == "yearmaths" else "AI builder · year: ") + s.summary
                               + (f". Passed automatically by Barclays {' and '.join(c.upper() for c in s.credit)}."
                                  if s.credit else ""),
                        "steps": ids})
    return out


def route(app: Portal) -> dict:
    secs, nxt, position, total, done_total = [], None, 0, 0, 0
    for sec in sections():
        steps = []
        for uid in sec["steps"]:
            path, stage, u = UNITS[uid]
            done = app.unit_done(u) or app.stage_done(stage)        # test-out counts
            unlocked = app.stage_unlocked(path.id, stage.id)
            total += 1
            done_total += done
            if not done and nxt is None:
                position = total
                nxt = {"unit": uid, "title": u.title, "kind": u.kind, "path": path.id, "path_title": path.title,
                       "stage": stage.title, "section": sec["title"], "why": sec["why"], "locked": not unlocked}
            steps.append({"unit": uid, "title": u.title, "kind": u.kind, "path": path.id, "done": done,
                          "locked": not unlocked})
        secs.append({"id": sec["id"], "title": sec["title"], "when": sec["when"], "why": sec["why"], "steps": steps,
                     "done": sum(s["done"] for s in steps), "total": len(steps)})
    if nxt:
        nxt["position"] = position
    return {"next": nxt, "sections": secs, "done": done_total, "total": total}
