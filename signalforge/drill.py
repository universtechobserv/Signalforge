"""Offline practice: no API key, no LLM. Issues an exercise from the session plan and checks your numbers and units.

It can't judge a derivation or an architecture defense, so it scores at most 3 (rubric: "mostly solves"). The tutor
(chat mode) is what can award 4 and 5.
"""
from __future__ import annotations

import re
from typing import Callable

from . import curriculum
from .exercises import generate
from .grading import check_part
from .progress import Store

NUMBER = re.compile(r"^\s*([-+]?(?:\d[\d,]*)?\.?\d+(?:[eE][-+]?\d+)?)\s*(.*)$")
AUTO_SCORE_CAP = 3


def parse(answer: str) -> tuple[float | None, str]:
    m = NUMBER.match(answer)
    if not m:
        return None, ""
    return float(m.group(1).replace(",", "")), m.group(2).strip()


def run(store: Store, session: int | None = None, family: str | None = None, difficulty: int = 1,
        ask: Callable[[str], str] = input, out: Callable[[str], None] = print) -> dict:
    n = session or store.next_session()
    plan = curriculum.session(n)
    due = store.due_reviews(n)
    out(f"Session {n}: {plan.title}  (phase {plan.phase}: {plan.phase_title})")
    out(f"  maths: {plan.maths}\n  engineering: {plan.engineering}\n  architecture: {plan.architecture}")
    if due:
        out("  reviews due: " + ", ".join(f"{r['topic']} (from session {r['source_session']})" for r in due))
    fam = family or (due[0]["family"] if due else plan.families[0])
    first = n == 1 and fam == "rates_errors_queue" and not store.data["exercises"]
    ex = generate(fam, difficulty, variant="first" if first else "standard")
    store.issue(ex, n)
    pub = ex.public()
    out(f"\n{pub['title']}\n{pub['scenario']}\n")
    out('Answer each part as "<number> <unit>", e.g. "42 req/s". Enter "?" to skip a part.')

    first_try, solved, gaps = 0, 0, []
    for p in ex.parts:
        for attempt in range(1, 4):
            raw = ask(f"\n{p.ask}\n> ").strip()
            if raw == "?":
                gaps.append(f"{p.name}: skipped")
                break
            value, unit = parse(raw)
            res = check_part(value, unit, p.answer, p.units, p.rel_tol, p.abs_tol, p.name)
            if res.correct and res.unit_ok:
                out("  correct" + (f" ({res.note})" if res.note else ""))
                solved += 1
                first_try += attempt == 1
                break
            out(f"  not yet: {'value right, ' if res.correct else ''}{res.note or 'check units'}")
            gaps.append(f"{p.name}: {res.note or 'units'}")
            if attempt == 3:
                out(f"  expected {p.answer:.6g} {p.units[0]}")
    if ex.followup:
        out(f"\nArchitecture question (the tutor grades this; here it's for your notes):\n{ex.followup}")
        ask("> ")
    if ask("\nShow full solution? [y/N] ").strip().lower().startswith("y"):
        out("\n" + "\n".join(f"  {i}. {s}" for i, s in enumerate(ex.steps, 1)))
        out("\nVerify in Python:\n" + ex.code)
        if ex.assumptions:
            out("\nAssumptions:\n" + "\n".join(f"  - {a}" for a in ex.assumptions))

    total = len(ex.parts)
    score = AUTO_SCORE_CAP if first_try == total else 2 if solved == total else 1 if solved else 0
    out(f"\nAuto-score {score}/5 ({solved}/{total} parts, {first_try} first try). Numbers only: max {AUTO_SCORE_CAP}.")
    if ask(f"Log this as session {n}? [Y/n] ").strip().lower().startswith("n"):
        return {"session": n, "score": score, "logged": False}
    store.record(n, plan.title, score, "; ".join(gaps) or "none on the numbers", f"offline drill: {fam}",
                 "chat with the tutor to defend the architecture question")
    out(f"Logged. See {store.md_path}")
    return {"session": n, "score": score, "logged": True}
