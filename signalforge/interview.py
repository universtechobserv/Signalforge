"""The daily interview drill from INTERVIEW_PRACTICE.md: 5 questions a day, scored out of 10 with one fix.

The question bank and the answer anchors are read from the file, so new questions added there appear here.
Choosing the questions and the time limits is code; the local model only scores against the file's rubric, and
code clamps every part of its score to the rubric's range.
"""
from __future__ import annotations

import datetime as dt
import json
import random
import re

from .paths.year_plan import PLAN_DIR

RUBRIC = {"structure": 3, "evidence": 2, "clarity": 2, "brevity": 2, "ownership": 1}
FILLERS = ("basically", "actually", "you know", "kind of", "sort of", "like i said", "literally")
THEMES = {0: "B", 1: "C", 2: "D", 3: "E", 4: "F", 5: "G"}           # Monday..Saturday; Sunday is the mock
SLOTS = ["Story about me", "Today's theme", "Today's theme, deeper", "AI and agentic AI", "Quick fire (60 s)"]


def load_bank(text: str | None = None) -> tuple[dict, list[str]]:
    """{'A': {'title': ..., 'questions': [...]}, ...} and the answer anchors."""
    if text is None:
        try:
            text = (PLAN_DIR / "INTERVIEW_PRACTICE.md").read_text(encoding="utf-8")
        except OSError:
            return {}, []
    banks: dict[str, dict] = {}
    for m in re.finditer(r"^### ([A-Z])\. (.+?)\n(.*?)(?=^### |^## |\Z)", text, re.M | re.S):
        qs = [q.strip() for q in re.findall(r"^\d+\.\s+(.+)$", m.group(3), re.M)]
        if qs:
            banks[m.group(1)] = {"title": m.group(2).strip(), "questions": qs}
    anchors_sec = re.search(r"^## 6\..*?\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    anchors = re.findall(r"^- (.+)$", anchors_sec.group(1), re.M) if anchors_sec else []
    return banks, anchors


def _history(log: dict) -> dict[str, list[tuple[str, float | None]]]:
    """question id -> [(date, score or None)]"""
    out: dict[str, list] = {}
    for date, day in log.items():
        for i, q in enumerate(day.get("questions", [])):
            a = (day.get("answers") or {}).get(str(i)) or {}
            out.setdefault(q["id"], []).append((date, a.get("score", {}).get("total")))
    return out


def _bank_scores(log: dict) -> dict[str, float]:
    sums: dict[str, list[float]] = {}
    for day in log.values():
        for i, q in enumerate(day.get("questions", [])):
            t = ((day.get("answers") or {}).get(str(i)) or {}).get("score", {}).get("total")
            if t is not None:
                sums.setdefault(q["id"][0], []).append(t)
    return {b: sum(v) / len(v) for b, v in sums.items()}


def pick(day: dt.date, banks: dict, log: dict) -> list[dict]:
    """Today's 5 questions. Questions asked in the last 21 days are skipped; weak ones (under 6) return after 7."""
    rng = random.Random(day.isoformat())
    hist = _history({d: v for d, v in log.items() if d != day.isoformat()})
    chosen: set[str] = set()

    def age(qid: str) -> int | None:
        dates = [dt.date.fromisoformat(d) for d, _ in hist.get(qid, [])]
        return (day - max(dates)).days if dates else None

    def last_score(qid: str) -> float | None:
        return hist[qid][-1][1] if qid in hist else None

    def choose(bank: str) -> dict | None:
        if bank not in banks:
            return None
        ids = [f"{bank}{i + 1}" for i in range(len(banks[bank]["questions"]))]
        ids = [i for i in ids if i not in chosen]
        weak = [i for i in ids if (age(i) or 0) >= 7 and (s := last_score(i)) is not None and s < 6]
        fresh = [i for i in ids if age(i) is None or age(i) >= 21]
        pool = weak or fresh or ids
        if not pool:
            return None
        qid = rng.choice(pool)
        chosen.add(qid)
        return {"id": qid, "bank": banks[bank]["title"], "text": banks[bank]["questions"][int(qid[1:]) - 1]}

    if day.weekday() == 6:                                   # Sunday: the mock, from the weakest areas
        scores = _bank_scores(log)
        order = sorted((b for b in banks if b != "I"), key=lambda b: (scores.get(b, 99), rng.random()))
        picks = [choose(b) for b in (order[:5] if scores else ["A", "B", "D", "E", "H"])]
        labels = ["Mock interview"] * 5
    else:
        theme = THEMES[day.weekday()]
        picks = [choose("A"), choose(theme), choose(theme), choose("H" if theme != "H" else "D"), choose("I")]
        labels = SLOTS
    out = []
    for label, q in zip(labels, picks):
        if q:
            design = q["id"].startswith("E")
            q.update(slot=label, seconds=600 if design and day.weekday() == 6 else (60 if label.startswith("Quick") else 120))
            out.append(q)
    return out


def fillers(text: str) -> dict[str, int]:
    low = f" {text.lower()} "
    return {f: n for f in FILLERS if (n := len(re.findall(rf"\b{re.escape(f)}\b", low)))}


def scoring_messages(q: dict, answer: str, seconds: int, anchors: list[str]) -> list[dict]:
    over = seconds > q["seconds"] * 1.15
    system = (
        "You score one spoken interview answer for a senior observability and AIOps architect (18+ years, "
        "targeting principal/director AI roles). The learner typed what they said. Score strictly with this rubric:\n"
        "- structure 0-3: STAR for stories; for technical answers headline, then 2 or 3 points, then a trade-off\n"
        "- evidence 0-2: real numbers from their work\n- clarity 0-2: plain words, a non-specialist could follow\n"
        "- brevity 0-2: within time, answer first, stops cleanly\n"
        "- ownership 0-1: says 'I decided' where true, names a trade-off or a lesson\n"
        "Talking rules: answer first; three points, not ten; one number per story; 'we' for team work and 'I' for "
        "decisions; never speak badly of an employer; no filler words; end with impact.\n"
        "Facts from their CV they can use as evidence (don't invent others):\n" + "\n".join(f"- {a}" for a in anchors) +
        '\n\nReply with JSON only: {"structure": n, "evidence": n, "clarity": n, "brevity": n, "ownership": n, '
        '"fix": "the ONE most useful improvement, concrete, under 40 words", '
        '"better_opening": "a stronger first sentence for this answer"}')
    user = (f"Question: {q['text']}\nTime limit: {q['seconds']} s. Time taken: {seconds} s"
            f"{' (over the limit)' if over else ''}.\nFiller words counted: {fillers(answer) or 'none'}.\n\n"
            f"Answer:\n{answer}")
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def parse_score(raw: str, q: dict, seconds: int) -> dict:
    """The model's JSON, clamped to the rubric. Code caps brevity when the answer ran over time."""
    m = re.search(r"\{.*\}", raw, re.S)
    data = json.loads(m.group(0)) if m else {}
    out = {}
    for part, top in RUBRIC.items():
        try:
            out[part] = max(0, min(top, round(float(data.get(part, 0)))))
        except (TypeError, ValueError):
            out[part] = 0
    if seconds > q["seconds"] * 1.15:
        out["brevity"] = min(out["brevity"], 1)
    out["total"] = sum(out[p] for p in RUBRIC)
    out["fix"] = str(data.get("fix", "")).strip()[:400]
    out["better_opening"] = str(data.get("better_opening", "")).strip()[:400]
    return out


def target_for(week: int) -> int:
    """Weekly average targets: 7 by week 4, 8 by week 8, 9 by week 12."""
    return 7 if week <= 4 else 8 if week <= 8 else 9
