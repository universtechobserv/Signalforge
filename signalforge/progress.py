"""Learner state: session log, spaced reviews, issued exercises. progress.json is the source; PROGRESS.md is its view."""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from typing import Any

from . import curriculum
from .exercises import Exercise

REVIEW_OFFSETS = (1, 3, 7, 14)   # rule 10: revisit weak topics after ~1, 3, 7, 14 sessions
WEAK_BELOW = 4                   # a score under 4 means "not yet independent with units"
MASTERY_STREAK = 3               # foundation lessons: three problems in a row solved without the solution


def home() -> Path:
    return Path(os.getenv("SIGNALFORGE_HOME") or Path(__file__).resolve().parent.parent)


class Store:
    def __init__(self, root: Path | None = None):
        self.root = Path(root or home())
        self.path = self.root / "progress.json"
        self.md_path = self.root / "PROGRESS.md"
        self.data: dict[str, Any] = {"version": 1, "log": [], "reviews": [], "exercises": {}}
        if self.path.exists():
            self.data.update(json.loads(self.path.read_text(encoding="utf-8")))

    def save(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=1), encoding="utf-8")
        tmp.replace(self.path)

    # ------------------------------------------------------------ sessions
    def next_session(self) -> int:
        return min(90, max((row["session"] for row in self.data["log"]), default=0) + 1)

    def due_reviews(self, session: int) -> list[dict]:
        return [r for r in self.data["reviews"] if not r["done"] and r["due_session"] <= session]

    def weak_topics(self) -> list[dict]:
        latest: dict[str, dict] = {}
        for row in self.data["log"]:
            latest[row["topic"]] = row
        return sorted((r for r in latest.values() if r["score"] < WEAK_BELOW), key=lambda r: r["score"])

    def record(self, session: int, topic: str, score: int, gap: str, review: str, next_step: str,
               reviews_completed: list[str] | None = None, date: str | None = None) -> dict:
        row = {"date": date or dt.date.today().isoformat(), "session": session, "topic": topic, "score": score,
               "gap": gap, "review": review, "next": next_step}
        self.data["log"].append(row)
        done = set(reviews_completed or [])
        for r in self.data["reviews"]:
            if r["id"] in done:
                r["done"] = True
        scheduled = []
        if score < WEAK_BELOW:
            fams = curriculum.session(session).families
            for k in REVIEW_OFFSETS:
                if session + k <= 90:
                    rid = f"R{session}-{k}"
                    self.data["reviews"] = [r for r in self.data["reviews"] if r["id"] != rid]
                    self.data["reviews"].append({"id": rid, "topic": topic, "family": fams[0], "gap": gap,
                                                 "source_session": session, "due_session": session + k, "done": False})
                    scheduled.append(session + k)
        self.save()
        self.write_markdown()
        return {"logged": row, "reviews_scheduled_for_sessions": scheduled, "next_session": self.next_session()}

    # ------------------------------------------------------------ exercises
    def issue(self, ex: Exercise, session: int | None) -> str:
        eid = f"EX{len(self.data['exercises']) + 1:04d}"
        self.data["exercises"][eid] = {"exercise": ex.to_dict(), "session": session, "attempts": {},
                                       "issued": dt.datetime.now().isoformat(timespec="seconds"), "revealed": False}
        self.save()
        return eid

    def exercise(self, eid: str) -> tuple[Exercise, dict]:
        rec = self.data["exercises"].get(eid)
        if rec is None:
            raise KeyError(f"no exercise {eid}")
        return Exercise.from_dict(rec["exercise"]), rec

    # ------------------------------------------------------------ foundation maths (the maths UI)
    def lesson_progress(self) -> dict[str, dict]:
        return self.data.setdefault("foundations", {})

    def record_practice(self, lesson_id: str, solved: bool) -> dict:
        """One finished problem. Solved without revealing the solution extends the streak; MASTERY_STREAK in a row masters it."""
        p = self.lesson_progress().setdefault(lesson_id, {"attempted": 0, "solved": 0, "streak": 0, "mastered": False})
        p["attempted"] += 1
        p["solved"] += solved
        p["streak"] = p["streak"] + 1 if solved else 0
        p["mastered"] = p["mastered"] or p["streak"] >= MASTERY_STREAK
        p["last"] = dt.date.today().isoformat()
        self.save()
        return p

    # ------------------------------------------------------------ PROGRESS.md
    def write_markdown(self) -> None:
        nxt = curriculum.session(self.next_session())
        cell = lambda v: str(v).replace("|", "\\|").replace("\n", " ")  # noqa: E731
        lines = ["# SignalForge progress", "",
                 "_Written by SignalForge from progress.json. Edit that file, not this one._", "",
                 f"**Next:** session {nxt.number}: {nxt.title} (phase {nxt.phase}: {nxt.phase_title})", "",
                 "## Log", "", "| Date | Session | Topic | Score 0–5 | Gap | Review | Next |", "|---|---|---|---|---|---|---|"]
        lines += [f"| {r['date']} | {r['session']} | {cell(r['topic'])} | {r['score']} | {cell(r['gap'])} | "
                  f"{cell(r['review'])} | {cell(r['next'])} |" for r in self.data["log"]]
        pending = sorted((r for r in self.data["reviews"] if not r["done"]), key=lambda r: r["due_session"])
        lines += ["", "## Reviews scheduled", ""]
        lines += [f"- Session {r['due_session']}: {r['topic']} ({r['gap'] or 'from session ' + str(r['source_session'])})"
                  for r in pending] or ["- None"]
        weak = self.weak_topics()
        lines += ["", "## Weak topics", ""]
        lines += [f"- {r['topic']}: score {r['score']}, gap: {r['gap']}" for r in weak] or ["- None"]
        self.md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
