"""The Today view: one day that combines the Barclays plan with the one-year plan (Claude_project_Plan/).

Week numbers, the daily timetable and the job gates come from LEARNING_PLAN.md section 3 and CAREER_PLAN.md
sections 2a and 4. Where both plans teach the same thing, the day says so, so it's done once and counts twice.
"""
from __future__ import annotations

import datetime as dt
from typing import TYPE_CHECKING

from .paths import PATHS, Stage

if TYPE_CHECKING:
    from .portal import Portal

START = dt.date(2026, 12, 7)                    # Monday of week 1
SPRINT = [(dt.date(2026, 12, 7), dt.date(2026, 12, 11)), (dt.date(2026, 12, 19), dt.date(2026, 12, 31))]

# (time, what, slot). The slot links the row to the unit to do in it.
WEEKDAY = [("3:41 AM", "Read today's targets (this page)", ""),
           ("4:00–5:30", "Maths: 20 min concept, 40 min written problems, 30 min Python", "maths"),
           ("5:30–6:00", "AI track: read and code a small piece of the module", "ai"),
           ("9:35–9:55", "Interview drill: 5 questions out loud, timed", "interview"),
           ("7 PM on", "Family. No study.", ""),
           ("by 9:30 PM", "2-minute report, then sleep", "")]
SATURDAY = [("6:00–9:00", "Maths: mini project, harder problems, catch-up", "maths"),
            ("9:30–11:30", "AI track: the module's main build", "ai"),
            ("after AI", "Interview drill", "interview"),
            ("12:00–2:00", "Job search during the switch; otherwise extra AI or rest", "career")]
SUNDAY = [("6:00–9:00", "Maths: weekly review, written work, quiz or checkpoint", "maths"),
          ("9:30–12:00", "AI track: checkpoint, read the monthly update if new", "ai"),
          ("12:00–12:45", "Mock interview: 5 questions from the week's weakest areas", "interview")]
SPRINT_DAY = [("4:00–6:00", "Maths", "maths"),
              ("9:45–11:45", "Maths: written problems and Python", "maths"),
              ("12:30–2:30", "AI", "ai"),
              ("3:00–3:30", "Interview drill", "interview"),
              ("3:30–4:30", "CV, LinkedIn or applications", "career"),
              ("evening", "Family", "")]

# Barclays 7-day plan: which stages each day finishes.
BARCLAYS_DAYS = [["b1", "b2"], ["b3", "b4"], ["b5", "b6"], ["b7", "b8"], ["b9", "b10"], ["b11"], ["b12"]]

# CAREER_PLAN.md: what each gate needs. Stage lists are checked from your progress; the rest you tick.
GATES = [
    {"id": "step0", "title": "Step 0: a similar role now", "week": 16, "stages": [], "mocks": 0, "items": [
        "CV and LinkedIn updated, with \"currently upskilling in AI and LLM observability\"",
        "20 target companies listed (GCCs and product companies)",
        "3 to 5 trusted recruiters and former colleagues told",
        "Applying to 5 roles a week",
        "A written offer that meets my pay expectation, team checked (don't resign before signing)"]},
    {"id": "j1", "title": "Gate J1 (month 6)", "week": 26,
     "stages": [f"y{n}" for n in range(5)] + [f"a{n}" for n in range(7)], "mocks": 0, "items": [
        "3 projects on GitHub with clean READMEs: alert explainer, incident-history RAG, observability agent v1",
        "LinkedIn rewritten for \"Observability + AI\"",
        "4 public posts"]},
    {"id": "j2", "title": "Gate J2 (month 9)", "week": 39,
     "stages": ["y5", "y6"] + [f"a{n}" for n in range(7, 12)], "mocks": 10, "items": [
        "MCP server for a real monitoring tool published",
        "Eval report and LLM observability dashboard in the portfolio"]},
    {"id": "j3", "title": "Gate J3 (month 12)", "week": 52,
     "stages": [f"y{n}" for n in range(11)] + [f"a{n}" for n in range(15)], "mocks": 0, "items": [
        "Capstone deployed, with a demo video",
        "First course outline or lessons published"]},
]


def week_of(day: dt.date) -> int:
    """1 on 7 Dec 2026; 0 before the plan starts."""
    return 0 if day < START else (day - START).days // 7 + 1


def is_sprint(day: dt.date) -> bool:
    return any(a <= day <= b for a, b in SPRINT)


def timetable(day: dt.date) -> tuple[str, list[tuple[str, str, str]]]:
    if is_sprint(day):
        return "December sprint day", SPRINT_DAY
    return {5: ("Saturday", SATURDAY), 6: ("Sunday", SUNDAY)}.get(day.weekday(), ("Weekday", WEEKDAY))


def _path(pid: str):
    return next((p for p in PATHS if p.id == pid), None)


def _next(app: "Portal", pid: str) -> dict | None:
    """The next unit to do in a path, with its stage."""
    p = _path(pid)
    if not p:
        return None
    for s in p.stages:
        if not app.stage_unlocked(p.id, s.id):
            break
        if app.stage_done(s):
            continue
        u = next((u for u in s.units if not app.unit_done(u)), None)
        if u:
            return {"path": p.id, "stage": s.id, "stage_title": s.title, "unit": u.id, "title": u.title,
                    "kind": u.kind, "shared": u.kind == "maths"}
    return None


def pace(app: "Portal", pid: str, week: int) -> dict:
    p = _path(pid)
    if not p:
        return {}
    current: Stage | None = next((s for s in p.stages if not app.stage_done(s)), None)
    expected = next((s for s in p.stages if s.weeks and s.weeks[0] <= max(week, 1) <= s.weeks[1]), p.stages[-1])
    done = sum(app.stage_done(s) for s in p.stages)
    out = {"path": p.id, "title": p.title, "done": done, "total": len(p.stages),
           "current": current.title if current else "All done", "expected": expected.title}
    if current is None:
        out.update(status="ahead", weeks=0, text="Every stage complete.")
    elif week == 0:
        out.update(status="ontrack", weeks=0, text=f"Week 1 starts {START:%a %d %b}.")
    elif current.weeks and current.weeks[0] > week:
        n = current.weeks[0] - week
        out.update(status="ahead", weeks=n, text=f"{n} week{'s' if n > 1 else ''} ahead.")
    elif current.weeks and current.weeks[1] < week:
        n = week - current.weeks[1]
        out.update(status="behind", weeks=n, text=f"{n} week{'s' if n > 1 else ''} behind. Bad-day rule: add 1 "
                   "hour on Saturday first; never cut sleep or family time.")
    else:
        out.update(status="ontrack", weeks=0, text="On track.")
    return out


def barclays(app: "Portal") -> dict:
    p = _path("barclays")
    stages = {s.id: s for s in p.stages}
    day = next((i + 1 for i, ids in enumerate(BARCLAYS_DAYS) if not all(app.stage_done(stages[s]) for s in ids)), None)
    credits = {}
    for path in PATHS:
        for s in path.stages:
            for c in s.credit:
                credits.setdefault(c, []).append(s.title.split(":")[0])
    nxt = _next(app, "barclays")
    if nxt:
        nxt["counts_for"] = credits.get(nxt["stage"], [])
    return {"day": day, "days": len(BARCLAYS_DAYS), "next": nxt, "done": day is None,
            "stages_today": BARCLAYS_DAYS[day - 1] if day else [], "credits": credits}


def gates(app: "Portal", week: int, mocks_done: int) -> list[dict]:
    stages = {s.id: s for p in PATHS for s in p.stages}
    saved = app.prog.setdefault("gates", {})
    out = []
    for g in GATES:
        need = [stages[i] for i in g["stages"] if i in stages]
        passed = [s for s in need if app.stage_done(s)]
        ticked = (saved.get(g["id"]) or [])[:len(g["items"])]
        ticked += [False] * (len(g["items"]) - len(ticked))
        mocks_ok = mocks_done >= g["mocks"]
        out.append({"id": g["id"], "title": g["title"], "week": g["week"], "items": g["items"], "ticked": ticked,
                    "stages_done": len(passed), "stages_total": len(need), "mocks": g["mocks"],
                    "mocks_done": min(mocks_done, g["mocks"]) if g["mocks"] else 0,
                    "missing": [s.title for s in need if not app.stage_done(s)][:4],
                    "passed": len(passed) == len(need) and all(ticked) and mocks_ok,
                    "weeks_left": g["week"] - week})
    return out


def save_gate(app: "Portal", gate_id: str, ticked: list[bool]) -> dict:
    g = next((g for g in GATES if g["id"] == gate_id), None)
    if not g:
        raise KeyError(gate_id)
    app.prog.setdefault("gates", {})[gate_id] = [bool(t) for t in ticked][:len(g["items"])]
    app.store.save()
    return {"ok": True}


def today(app: "Portal", day: dt.date | None = None) -> dict:
    day = day or dt.date.today()
    week = week_of(day)
    kind, rows = timetable(day)
    b = barclays(app)
    maths_next, ai_next = _next(app, "yearmaths"), _next(app, "aibuild")
    # While the Barclays plan is running it takes the AI blocks: its stages pass AI modules (test-out), so the same
    # hour moves both plans.
    ai_slot = [x for x in (b["next"] if not b["done"] else None, ai_next) if x]
    slots = {"maths": [x for x in (maths_next,) if x], "ai": ai_slot, "interview": [], "career": []}
    if not b["done"] and kind != "December sprint day":
        note = ("Barclays week: its 3 hours replace the AI block and spill into the maths block; keep 30 minutes of "
                "maths a day (bad-day rule).")
    elif not b["done"]:
        note = "Sprint day: Barclays takes the 12:30–2:30 AI block and the 3:30–4:30 slot; maths keeps its 4 hours."
    else:
        note = ""
    interview = app.interview_stats()
    return {"date": day.isoformat(), "weekday": f"{day:%A %d %B %Y}", "week": week, "week_of": 52, "kind": kind,
            "rows": [{"time": t, "what": w, "slot": s, "units": slots.get(s, [])} for t, w, s in rows],
            "barclays": b, "note": note,
            "pace": [pace(app, "yearmaths", week), pace(app, "aibuild", week)],
            "gates": gates(app, week, interview["mocks"]), "interview": interview,
            "plan_found": bool(_path("yearmaths") and _path("aibuild"))}
