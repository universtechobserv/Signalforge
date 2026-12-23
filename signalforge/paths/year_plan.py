"""The one-year plan (Claude_project_Plan/) as two portal paths: Maths for AI (Phases 0-10) and AI builder (M0-M14).

The plan files are the single source of truth: each phase and module section is read from LEARNING_PLAN.md and
AI_TRACK.md and becomes a stage, so the monthly updates to those files show up after a portal restart.
"""
from __future__ import annotations

import os
import re
from pathlib import Path as FsPath

from ..ship_levels import LEVELS, module_level
from .model import Path, Stage, Unit

PLAN_DIR = FsPath(os.getenv("SIGNALFORGE_PLAN_DIR") or FsPath(__file__).resolve().parents[2] / "Claude_project_Plan")
PLAN_DOCS = ("LEARNING_PLAN.md", "AI_TRACK.md", "CAREER_PLAN.md", "INTERVIEW_PRACTICE.md")

# Maths-foundations lessons that teach a phase's topics. They are shared, not copied: mastering one completes it in
# both paths, so one practice session counts twice.
FOUNDATIONS = {
    1: ["percent", "units", "powers10", "rearrange", "negative", "delta", "rate", "linear", "slope", "line",
        "simultaneous", "inequality"],
    2: ["powers", "growth", "logs", "series"],
    3: ["derivative", "area", "minimum"],
    4: ["dot", "matrix"],
    5: ["mean_median", "grouped", "stdev", "probability", "bayes", "zscore"],
}

# Barclays stages that pass an AI module under the plan's test-out rule (AI_TRACK.md section 3, rule 8): each one
# is the module's skill, built in your own code and checked by tests and a quiz.
CREDITS = {2: ["b4", "b5"], 4: ["b10"], 5: ["b5", "b7"], 6: ["b6", "b7"], 7: ["b8"], 9: ["b9"]}

HEADING = re.compile(r"^### (Phase|M) ?(\d+): (.+?) \((?:weeks? (\d+)(?: to (\d+))?|[^)]*)\)\s*$", re.M)


def _sections(text: str, kind: str) -> list[tuple[int, str, tuple[int, int] | None, str]]:
    found = [m for m in HEADING.finditer(text) if m.group(1) == kind]
    out = []
    for k, m in enumerate(found):
        end = found[k + 1].start() if k + 1 < len(found) else len(text)
        body = text[m.end():end].split("\n---", 1)[0].split("\n### ", 1)[0].strip()
        weeks = (int(m.group(4)), int(m.group(5) or m.group(4))) if m.group(4) else None
        out.append((int(m.group(2)), m.group(3).strip(), weeks, body))
    return out


def _field(body: str, label: str) -> str:
    m = re.search(rf"^- \*\*{re.escape(label)}:\*\*\s*(.+)$", body, re.M)
    return m.group(1).strip() if m else ""


def _read(name: str) -> str:
    try:
        return (PLAN_DIR / name).read_text(encoding="utf-8")
    except OSError:
        return ""


def maths_path() -> Path | None:
    stages = []
    for n, title, weeks, body in _sections(_read("LEARNING_PLAN.md"), "Phase"):
        if weeks is None:                          # Phase 11 is year 2
            continue
        items = [f"Checkpoint (80% or better): {_field(body, 'Checkpoint')}" if _field(body, "Checkpoint") else "",
                 f"Mini project, on GitHub with a README: {_field(body, 'Mini project')}" if _field(body, "Mini project") else "",
                 "The AI exercise runs, and it's committed",
                 "Explained this phase back to the tutor in plain words (\"teach it to a 14 year old\")"]
        if n == 0:
            items += ["The portal starts by itself at sign-in: make sf-autostart-install (Docker Desktop starts, the portal opens)",
                      "A maths-for-ai Git repository, with today's code committed"]
        units = [Unit(f"y.p{n}.lesson", "lesson", f"Phase {n}: what and why", body=body)]
        units += [Unit(f"y.p{n}.{f}", "maths", f"Practice: {f.replace('_', ' ')}", ref=f) for f in FOUNDATIONS.get(n, [])]
        units.append(Unit(f"y.p{n}.checkpoint", "task", f"Phase {n} checkpoint and mini project",
                          body=f"The gate for Phase {n}. Tick an item only when it's true, and paste your written "
                               "work or notes below for the tutor to check step by step.", items=[i for i in items if i]))
        stages.append(Stage(f"y{n}", f"Phase {n}: {title}", f"Weeks {weeks[0]}–{weeks[1]}", units,
                            level=f"weeks {weeks[0]}–{weeks[1]}", weeks=weeks))
    if not stages:
        return None
    return Path("yearmaths", "Maths for AI · year", "LEARNING_PLAN.md, Phases 0–10 in 52 weeks from 7 Dec 2026. "
                "Shared practice lessons count in Maths foundations too.", stages)


def ai_path() -> Path | None:
    stages = []
    for n, title, weeks, body in _sections(_read("AI_TRACK.md"), "M"):
        if weeks is None:
            continue
        items = [f"Exercise runs end to end: {_field(body, 'Exercise')}" if _field(body, "Exercise") else
                 "Built, deployed and published as described above",
                 f"Checkpoint: {_field(body, 'Checkpoint')}" if _field(body, "Checkpoint") else "",
                 f"Mini project: {_field(body, 'Mini project')}" if _field(body, "Mini project") else "",
                 f"Code in ai-track/m{n:02d}-…/ in your repo, with a README",
                 "One line per session in ai-log.md (what worked, what broke, cost)"]
        lv = module_level(n)
        items += [f"Containers (level {lv}, PLATFORM_TRACK.md): the build packaged as an image; {LEVELS[lv]['c']}",
                  f"Kubernetes (level {lv}): deployed to the kind lab, exposed, logs read; {LEVELS[lv]['k']}",
                  f"Google Cloud (level {lv}): deploy/GCP.md explains networking, access, configuration and deployment "
                  f"steps; {LEVELS[lv]['g']}"]
        credit = CREDITS.get(n, [])
        note = (f"\n\n**Test-out:** completing Barclays stage{'s' if len(credit) > 1 else ''} "
                f"{' and '.join(c.upper() for c in credit)} also passes this module, so you can do both on the same "
                "day.") if credit else ""
        units = [Unit(f"a.m{n}.lesson", "lesson", f"M{n}: what and why", body=body + note),
                 Unit(f"a.m{n}.checkpoint", "task", f"M{n} build and checkpoint",
                      body="Write the code yourself (AI_TRACK.md rule 4). Tick an item only when it's true; paste what "
                           "happened and your numbers below for the tutor to check.", items=[i for i in items if i])]
        stages.append(Stage(f"a{n}", f"M{n}: {title}", f"Weeks {weeks[0]}–{weeks[1]}", units,
                            level=f"weeks {weeks[0]}–{weeks[1]}", weeks=weeks, credit=credit))
    if not stages:
        return None
    return Path("aibuild", "AI builder · year", "AI_TRACK.md, modules M0–M14 in 52 weeks. Barclays stages pass the "
                "modules they cover (test-out).", stages)
