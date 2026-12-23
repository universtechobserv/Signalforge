"""The front-page dashboard: what is complete, and how it feels.

Completion comes only from recorded progress. The mind side is a short daily check-in: for each area, how well
you understand it (1-5) and how nervous you'd be if asked about it in an interview (1-5). The dashboard sets that
self-rating against the evidence, because fear shrinks with proof and grows with avoidance:

- "proof beats fear": you rate an area as scary, but your record already shows you doing it
- "avoiding": you rate it as scary and haven't touched it for days, which is how fear grows
- "ahead of proof": you rate your understanding high, but nothing yet shows it
"""
from __future__ import annotations

import datetime as dt
from typing import TYPE_CHECKING

from .paths import PATHS

if TYPE_CHECKING:
    from .portal import Portal

AREAS = [  # id, title, what "understanding" means here
    ("python", "Python & projects", "write, test and package code without looking things up"),
    ("maths", "Maths", "work a rate, percentile or probability problem and explain each step"),
    ("containers", "Containers", "package an app and say why a container won't start"),
    ("k8s", "Kubernetes", "deploy, expose, read logs and fix a failing pod"),
    ("gcp", "Google Cloud", "explain networking, access, configuration and deployment on GCP"),
    ("ai", "AI agents & LLMs", "explain and build RAG, agents, tools and evals"),
    ("interview", "Speaking in interviews", "answer a hard question clearly, on time, with a number"),
]
AREA_IDS = [a[0] for a in AREAS]
AI_STAGES = {"b4", "b5", "b6", "b7", "b8", "b9"}
AVOID_DAYS = 5          # fear >= 4 and untouched this long counts as avoidance
PROOF = 3               # this many pieces of evidence count as "you can already do this"


def _d(s) -> dt.date | None:
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def _pct(a: int, b: int) -> int:
    return round(100 * a / b) if b else 0


def _avg(xs):
    return round(sum(xs) / len(xs), 1) if xs else None


# ------------------------------------------------------------------ completion
def _events(app: Portal) -> list[tuple[dt.date, str]]:
    """Every dated thing you did, tagged with its area."""
    prog, ev = app.prog, []
    unit_stage = {u.id: (p.id, s.id, u.kind) for p in PATHS for s in p.stages for u in s.units}

    def area_of(uid: str) -> str:
        path, stage, kind = unit_stage.get(uid, ("", "", ""))
        if path == "aibuild" or stage in AI_STAGES:
            return "ai"
        if path in ("yearmaths", "maths", "course") or kind == "maths":
            return "maths"
        return "python"

    for uid, rec in prog["done"].items():
        ev.append((_d(rec.get("date")), area_of(uid)))
    for uid, day in prog["passed"].items():
        ev.append((_d(day), "python"))
    for uid, day in prog["projects"].items():
        ev.append((_d(day), "python"))
    for uid, rec in prog["ship"].items():
        for area in ("container", "k8s", "gcp"):
            if area in rec:
                ev.append((_d(rec[area]), "containers" if area == "container" else area))
            if isinstance(rec.get(f"{area}_diag"), dict):
                ev.append((_d(rec[f"{area}_diag"]["date"]), "containers" if area == "container" else area))
    for lid, rec in app.store.lesson_progress().items():
        if rec.get("last"):
            ev.append((_d(rec["last"]), "maths"))
    for day, entry in prog.get("interview", {}).items():
        if any(a.get("score") for a in entry.get("answers", {}).values()):
            ev.append((_d(day), "interview"))
    return [(d, a) for d, a in ev if d]


def completion(app: Portal) -> dict:
    prog = app.prog
    paths = []
    for p in PATHS:
        units = [u for s in p.stages for u in s.units]
        done = sum(app.unit_done(u) for u in units)
        stages_done = sum(app.stage_done(s) for s in p.stages)
        paths.append({"id": p.id, "title": p.title, "units_done": done, "units": len(units),
                      "stages_done": stages_done, "stages": len(p.stages), "pct": _pct(done, len(units))})

    all_units = {u.id: u for p in PATHS for s in p.stages for u in s.units}
    code = [u for u in all_units.values() if u.kind == "code"]
    quizzes = [prog["quiz"][k] for k in prog["quiz"]]
    passed = [k for k in prog["passed"] if k in all_units]
    ship = prog["ship"]
    diag = {a: {"right": sum(1 for r in ship.values() if isinstance(r.get(f"{a}_diag"), dict)),
                "tries": sum(r.get(f"{a}_tries", 0) for r in ship.values())} for a in ("container", "k8s")}
    log = prog.get("interview", {})
    answers = [(day, a) for day, e in sorted(log.items()) for a in e.get("answers", {}).values() if a.get("score")]
    mastered = sum(1 for r in app.store.lesson_progress().values() if r.get("mastered"))
    solved = sum(r.get("solved", 0) for r in app.store.lesson_progress().values())

    areas = {
        "python": {"value": len(passed), "of": len(code), "detail":
                   f"{len(passed)} exercises pass · {len(prog['projects'])} built as projects · "
                   f"{sum(1 for k in passed if k not in prog['revealed'])} without the reference"},
        "maths": {"value": mastered, "of": None, "detail": f"{mastered} lessons mastered · {solved} problems solved"},
        "containers": {"value": sum("container" in r for r in ship.values()), "of": len(code), "detail":
                       f"{sum('container' in r for r in ship.values())} images shipped · "
                       f"{diag['container']['right']} failures diagnosed ({diag['container']['tries']} tries)"},
        "k8s": {"value": sum("k8s" in r for r in ship.values()), "of": len(code), "detail":
                f"{sum('k8s' in r for r in ship.values())} deployments · "
                f"{diag['k8s']['right']} failures diagnosed ({diag['k8s']['tries']} tries)"},
        "gcp": {"value": sum("gcp" in r for r in ship.values()), "of": len(code),
                "detail": f"{sum('gcp' in r for r in ship.values())} GCP explanations passed"},
        "ai": {"value": sum(1 for uid in prog["done"] if uid in all_units and (
                   uid.startswith("a.") or uid.split(".")[0] in AI_STAGES)), "of": None,
               "detail": "AI units done (Barclays B4–B9 and AI builder)"},
        "interview": {"value": len(answers), "of": None, "detail":
                      f"{len(answers)} answers scored · avg {_avg([a['score']['total'] for _, a in answers]) or '–'}/10"},
    }
    areas["ai"]["detail"] = f"{areas['ai']['value']} " + areas["ai"]["detail"]

    events = _events(app)
    today = dt.date.today()
    days = [today - dt.timedelta(days=k) for k in range(27, -1, -1)]
    per_day = {d: 0 for d in days}
    for d, _ in events:
        if d in per_day:
            per_day[d] += 1
    active = {d for d, _ in events}
    streak, d = 0, today if today in active else today - dt.timedelta(days=1)
    while d in active:
        streak += 1
        d -= dt.timedelta(days=1)
    total_units = sum(p["units"] for p in paths)
    done_units = sum(p["units_done"] for p in paths)
    return {"paths": paths, "areas": areas, "units_done": done_units, "units": total_units,
            "pct": _pct(done_units, total_units), "quiz_avg": _avg(quizzes), "streak": streak,
            "active_days": len(active), "activity": [{"date": d.isoformat(), "count": per_day[d]} for d in days],
            "diagnosis": diag}


# ------------------------------------------------------------------ mind: understanding and fear
def save_checkin(app: Portal, ratings: dict, note: str = "", day: dt.date | None = None) -> dict:
    day = day or dt.date.today()
    clean = {}
    for area in AREA_IDS:
        r = ratings.get(area) or {}
        u, f = r.get("u"), r.get("f")
        if u is None and f is None:
            continue
        u, f = int(u), int(f)
        if not (1 <= u <= 5 and 1 <= f <= 5):
            raise ValueError("ratings are 1 to 5")
        clean[area] = {"u": u, "f": f}
    if not clean:
        raise ValueError("rate at least one area")
    app.prog.setdefault("mind", {})[day.isoformat()] = {"ratings": clean, "note": str(note)[:1000]}
    app.store.save()
    return dashboard(app, day)


def _index(ratings: dict, key: str) -> int | None:
    xs = [r[key] for r in ratings.values()]
    return round(100 * (sum(xs) / len(xs) - 1) / 4) if xs else None


def mind(app: Portal, comp: dict, day: dt.date | None = None) -> dict:
    day = day or dt.date.today()
    log = sorted(app.prog.get("mind", {}).items())
    events = _events(app)
    last_touch = {}
    for d, a in events:
        last_touch[a] = max(d, last_touch.get(a, d))
    areas = []
    for aid, title, means in AREAS:
        series = [(k, v["ratings"][aid]) for k, v in log if aid in v["ratings"]]
        first, latest = (series[0][1], series[-1][1]) if series else (None, None)
        proof = comp["areas"][aid]["value"]
        since = (day - last_touch[aid]).days if aid in last_touch else None
        flag = None
        if latest:
            if latest["f"] >= 4 and proof >= PROOF:
                flag = {"kind": "proof", "text": f"Your record says you can: {comp['areas'][aid]['detail']}."}
            elif latest["f"] >= 4 and (since is None or since >= AVOID_DAYS):
                flag = {"kind": "avoid", "text": "Scary and not touched " + (
                    "yet" if since is None else f"for {since} days") + ". One small unit today shrinks it."}
            elif latest["u"] >= 4 and proof == 0:
                flag = {"kind": "ahead", "text": "You rate this high, but nothing proves it yet. Do one exercise."}
        areas.append({"id": aid, "title": title, "means": means, "first": first, "latest": latest,
                      "change_u": latest["u"] - first["u"] if series else None,
                      "change_f": latest["f"] - first["f"] if series else None,
                      "since": since, "proof": comp["areas"][aid]["detail"], "flag": flag,
                      "history": [{"date": k, **r} for k, r in series[-12:]]})
    trend = [{"date": k, "understanding": _index(v["ratings"], "u"), "fear": _index(v["ratings"], "f")}
             for k, v in log]
    today_entry = dict(log).get(day.isoformat())
    # interview nerves, measured rather than felt: filler words and running over time, early vs recent answers
    answers = [a for _, e in sorted(app.prog.get("interview", {}).items())
               for a in e.get("answers", {}).values() if a.get("score")]
    def nerves(xs):
        if not xs:
            return None
        return {"fillers": _avg([sum(a.get("fillers", {}).values()) for a in xs]),
                "score": _avg([a["score"]["total"] for a in xs]), "n": len(xs)}
    k = min(10, len(answers) // 2) if len(answers) >= 4 else 0
    return {"areas": areas, "trend": trend, "checked_in_today": bool(today_entry),
            "today": today_entry, "checkins": len(log),
            "fear_first": trend[0]["fear"] if trend else None, "fear_now": trend[-1]["fear"] if trend else None,
            "understanding_first": trend[0]["understanding"] if trend else None,
            "understanding_now": trend[-1]["understanding"] if trend else None,
            "nerves": {"early": nerves(answers[:k]), "recent": nerves(answers[-k:])} if k else None}


def dashboard(app: Portal, day: dt.date | None = None) -> dict:
    comp = completion(app)
    return {"completion": comp, "mind": mind(app, comp, day), "map": learning_map(app),
            "areas": [{"id": a, "title": t, "means": m} for a, t, m in AREAS]}


# ------------------------------------------------------------------ the learning map (a left-to-right dendrogram)
MAP_COLUMNS = ["Start", "Foundations", "Build", "Advanced", "You can say", "Outcomes"]
# id, column, title, subtitle, stages it covers, parents (the nodes it builds on)
MAP = [
    ("root", 0, "Python first", "10 chapters, from zero", [f"p{n}" for n in range(1, 11)], []),
    ("bpy", 1, "Production Python", "Barclays B1–B4", ["b1", "b2", "b3", "b4"], ["root"]),
    ("aibase", 1, "How LLMs work", "prompts · M0–M1", ["a0", "a1"], ["root"]),
    ("mbase", 1, "Maths basics", "algebra, functions · P0–2", ["y0", "y1", "y2"], ["root"]),
    ("agentic", 2, "Agentic AI", "LangGraph, tools, MCP · B5–8, M2–8",
     ["b5", "b6", "b7", "b8", "a2", "a3", "a5", "a6", "a7", "a8"], ["bpy", "aibase"]),
    ("quality", 2, "RAG, evals, guardrails", "B9–10 · M4, M9–11", ["b9", "b10", "a4", "a9", "a10", "a11"],
     ["bpy", "aibase"]),
    ("ship", 2, "Containers, K8s, GCP", "every exercise · B11", ["b11"], ["bpy"]),
    ("voice", 2, "Interview voice", "drill, 10 mocks · B12", ["b12"], ["bpy"]),
    ("mcore", 2, "Maths core", "calculus, linear algebra, probability · P3–6", ["y3", "y4", "y5", "y6"], ["mbase"]),
    ("prodai", 3, "Production AI", "cost, fine-tuning, capstone · M12–14", ["a12", "a13", "a14"],
     ["agentic", "quality", "ship"]),
    ("mapplied", 3, "Maths for ML", "time series, ML maths, GPU · P7–10", ["y7", "y8", "y9", "y10"], ["mcore"]),
    ("can_ai", 4, "I build agentic AI systems", "", [], ["agentic", "quality", "prodai"]),
    ("can_ship", 4, "I deploy and fix apps on containers, K8s, GCP", "", [], ["ship"]),
    ("can_talk", 4, "I explain it clearly under pressure", "", [], ["voice"]),
    ("can_maths", 4, "I understand the maths behind AI", "", [], ["mcore", "mapplied"]),
    ("barclays", 5, "Barclays VP interview", "all 12 stages", [f"b{n}" for n in range(1, 13)],
     ["can_ai", "can_ship", "can_talk"]),
    ("j1", 5, "Job gate J1", "month 6", [], ["can_ai", "can_maths"]),
    ("j2", 5, "Job gate J2", "month 9 · 10 mocks", [], ["can_ai", "can_maths", "can_talk"]),
    ("j3", 5, "Job gate J3", "month 12 · AI architect", [], ["can_ai", "can_ship", "can_maths", "can_talk"]),
]


def learning_map(app: Portal, comp: dict | None = None) -> dict:
    from . import route as _route, yearplan
    stages = {s.id: s for p in PATHS for s in p.stages}
    unit_stage = {u.id: s.id for p in PATHS for s in p.stages for u in s.units}
    order = [x for sec in _route.route(app)["sections"] for x in sec["steps"] if not x["done"]]
    stats = app.interview_stats()
    week = max(yearplan.week_of(dt.date.today()), 0)
    gates = {g["id"]: g for g in yearplan.gates(app, week, stats["mocks"])}
    code = [u for s in stages.values() if s.id.startswith("b") for u in s.units if u.kind == "code"]
    shipped = sum(1 for u in code if all(a in app.prog["ship"].get(u.id, {}) for a in ("container", "k8s", "gcp")))
    nodes: dict[str, dict] = {}
    for nid, col, title, sub, sids, parents in MAP:
        have = [stages[s] for s in sids if s in stages]
        done, total = sum(app.stage_done(s) for s in have), len(have)
        if nid == "ship":
            done, total = done + shipped, total + len(code)
        if nid == "voice":
            done, total = done + min(stats["mocks"], 10), total + 10
        if nid in gates:
            g = gates[nid]
            done = g["stages_done"] + sum(g["ticked"]) + g["mocks_done"]
            total = g["stages_total"] + len(g["items"]) + g["mocks"]
        nxt = next((x for x in order if unit_stage.get(x["unit"]) in sids), None)
        if nid == "ship":                     # the next Barclays exercise to package, deploy and explain
            nxt = next((x for x in order if x["kind"] == "code" and x["path"] == "barclays"), nxt)
        nodes[nid] = {"id": nid, "col": col, "title": title, "sub": sub, "parents": parents, "done": done,
                      "total": total, "next": nxt and {"unit": nxt["unit"], "title": nxt["title"], "locked": nxt["locked"]}}
    for nid, col, *_ in MAP:                  # "what you can say" = everything that feeds it
        if col == 4:
            kids = [nodes[p] for p in nodes[nid]["parents"]]
            nodes[nid]["done"], nodes[nid]["total"] = sum(k["done"] for k in kids), sum(k["total"] for k in kids)
    for n in nodes.values():
        n["pct"] = round(100 * n["done"] / n["total"]) if n["total"] else 0
        n["status"] = "done" if n["total"] and n["done"] >= n["total"] else "started" if n["done"] else "todo"
    return {"columns": MAP_COLUMNS, "nodes": list(nodes.values())}
