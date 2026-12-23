"""Learning-path data model: paths contain stages, stages contain units, and a stage unlocks the next one."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Q:
    """One multiple-choice question. `answer` is the index of the right option."""
    text: str
    options: list[str]
    answer: int
    why: str


@dataclass
class Unit:
    id: str
    kind: str            # lesson | code | quiz | task | maths | drill
    title: str
    body: str = ""       # markdown: lesson text, exercise brief, task description
    starter: str = ""    # code: what the editor starts with
    tests: str = ""      # code: pytest file that imports from `solution`
    reference: str = ""  # code: a solution that passes the tests (shown on request, after an attempt)
    questions: list[Q] = field(default_factory=list)   # quiz
    items: list[str] = field(default_factory=list)     # task checklist
    ref: str = ""        # maths: foundations lesson id; drill: course session number
    pass_pct: int = 80   # quiz pass mark
    steps: tuple[str, ...] = ("project", "ship")   # code: extra steps after the editor passes (warm-ups have none)


@dataclass
class Stage:
    id: str
    title: str
    summary: str
    units: list[Unit]
    level: str = ""
    weeks: tuple[int, int] | None = None   # year plan: the weeks this stage is scheduled for
    credit: list[str] = field(default_factory=list)   # stage ids elsewhere that also complete this one (test-out)


@dataclass
class Path:
    id: str
    title: str
    summary: str
    stages: list[Stage]
