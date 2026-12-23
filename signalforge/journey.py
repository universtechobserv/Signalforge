"""The AI journey page: how building with AI evolved (AI_TRACK.md section 2), where you stand on it, and which
stages of your existing paths complete each era.

Nothing here is new learning: each era points at stages that already exist (Python chapters, Barclays stages,
AI builder modules). An era is done when all its stages are done, test-out credits included. "You are here" is the
era that holds your next step on the route, so it moves when Continue moves.
"""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from .paths import PATHS

if TYPE_CHECKING:
    from .portal import Portal

# id, years, name, the big question, what it looks like for an SRE doing RCA, stage ids that complete it
ERAS = [
    ("base", "First", "Python and how an LLM answers",
     "Can I write the small programs every later era is built from?",
     "rate = requests / seconds; read a CSV of metrics; build a prompt from variables",
     ["p1", "p2", "p3", "p4", "p5", "p6", "p7", "p8", "p9", "p10", "b1", "b2", "b3", "a0"]),
    ("prompt", "2022–2023", "Prompt engineering",
     "How do I word one request so the model answers well?",
     "“checkout is at 120 req/s, is that normal?”, with the answer back as JSON your code can read",
     ["a1", "a2", "b4"]),
    ("rag", "2023–2024", "RAG (retrieval)",
     "How do I give the model my data it was never trained on?",
     "the model answers from your runbooks and past incidents, and cites them",
     ["a4", "b10"]),
    ("tools", "2023–2025", "Tool use / function calling",
     "How does the model do things, not just say things?",
     "the model calls get_metrics(\"checkout\", \"p99\") instead of you pasting numbers in",
     ["a5", "b5"]),
    ("agents", "2024–2025", "Agents",
     "How does the model plan, act, check and repeat by itself?",
     "the RCA loop: look, think, fetch more evidence, repeat until a root cause with reasons",
     ["a6", "b6", "b7"]),
    ("mcp", "2024–2026", "MCP and Agent Skills",
     "How do I plug tools, data and know-how into any agent in a standard way?",
     "Prometheus, Loki and kubectl exposed once as an MCP server that any agent can use",
     ["a7", "b8"]),
    ("context", "2025–2026", "Context engineering",
     "Of everything I could show the model, what goes into its limited window, and when?",
     "choosing which 20 of 2,000 metrics and log lines the model sees for this incident",
     ["a3"]),
    ("multi", "2025–2026", "Multi-agent systems and A2A",
     "How do several agents split work and talk to each other?",
     "a triage agent hands off to a logs agent and a Kubernetes agent, then merges their findings",
     ["a8", "b7"]),
    ("harness", "2026", "Harness engineering",
     "How do I build the whole system around the model so it works reliably for hours?",
     "the full incident assistant: loop, tools, permissions, memory and checks, running in production",
     ["a6", "a14", "b11"]),
    ("quality", "Always", "Evals, observability, guardrails, cost",
     "Does it work? How do I know? Is it safe? What does it cost?",
     "how often the RCA names the right cause, what each investigation costs, and is it safe to let it restart a pod",
     ["a9", "a10", "a11", "a12", "b9"]),
    ("finetune", "When needed", "Fine-tuning",
     "When should I change the model's weights instead of its context?",
     "rarely: a small model trained on your own incident language",
     ["a13"]),
]
# Deep dives: one-page explainers in signalforge/explainers/<id>.md, linked from the journey page
EXPLAINER_DIR = Path(__file__).with_name("explainers")
DEEP_DIVES = [
    ("ontology", "Ontology: the map of your systems that AI reasons over",
     "Not new, but newly important. What it is from the basics, why agents need it, and how observability "
     "(OpenTelemetry, Kubernetes, service maps) already is one.", ["rag", "agents", "mcp", "context"]),
]


def explainer(eid: str) -> dict:
    found = next((d for d in DEEP_DIVES if d[0] == eid), None)
    if not found:
        raise KeyError(eid)
    return {"id": eid, "title": found[1], "text": (EXPLAINER_DIR / f"{eid}.md").read_text(encoding="utf-8")}


RULE = "Prompt first, then context and retrieval, then tools, then agents, and fine-tune last."


def journey(app: Portal) -> dict:
    from . import route as _route
    stages = {s.id: (p, s) for p in PATHS for s in p.stages}
    unit_stage = {u.id: s.id for p in PATHS for s in p.stages for u in s.units}
    steps = [x for sec in _route.route(app)["sections"] for x in sec["steps"]]
    todo = [x for x in steps if not x["done"]]
    eras = []
    for eid, years, name, question, sre, sids in ERAS:
        rows = []
        for sid in sids:
            p, s = stages[sid]
            done = app.stage_done(s)
            nxt = next((x for x in todo if unit_stage.get(x["unit"]) == sid), None)
            rows.append({"id": sid, "title": s.title, "path": p.id, "path_title": p.title, "done": done,
                         "units": len(s.units), "units_done": sum(app.unit_done(u) for u in s.units),
                         "credited": bool(s.credit) and done and not all(app.unit_done(u) for u in s.units),
                         "next": nxt and {"unit": nxt["unit"], "title": nxt["title"], "locked": nxt["locked"]}})
        n_done = sum(r["done"] for r in rows)
        started = n_done or any(r["units_done"] for r in rows)
        eras.append({"id": eid, "years": years, "name": name, "question": question, "sre": sre, "stages": rows,
                     "done": n_done, "total": len(rows), "pct": round(100 * n_done / len(rows)),
                     "status": "done" if n_done == len(rows) else "started" if started else "todo"})
    # You are here: the era that holds your next route step (first match in the list above)
    here = None
    for x in todo:
        sid = unit_stage.get(x["unit"])
        here = next((e["id"] for e in eras if any(r["id"] == sid for r in e["stages"])), None)
        if here:
            break
    if here is None:
        here = next((e["id"] for e in eras if e["status"] != "done"), eras[-1]["id"])
    era = next(e for e in eras if e["id"] == here)
    nxt = next((r["next"] for r in era["stages"] if r["next"]), None)
    dives = [{"id": d, "title": t, "blurb": b, "eras": e} for d, t, b, e in DEEP_DIVES]
    return {"eras": eras, "here": here, "next": nxt, "rule": RULE, "deep_dives": dives,
            "eras_done": sum(e["status"] == "done" for e in eras), "doc": "AI_TRACK.md"}
