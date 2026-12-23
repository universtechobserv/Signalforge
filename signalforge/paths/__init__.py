"""All learning paths in the portal. Python first comes first: everything else builds on it."""
from __future__ import annotations

from .. import curriculum
from ..foundations import LESSONS, STAGES as MATH_STAGES
from .barclays_ai import STAGES as AI_STAGES
from .barclays_python import B1, B2, B3, B4
from .model import Path, Q, Stage, Unit
from .python_first import python_path
from .year_plan import ai_path, maths_path

BARCLAYS = Path("barclays", "Barclays VP interview",
                "Python from scratch to LangChain, LangGraph, MCP, evals, RAG, platform and VP behaviours.",
                [B1, B2, B3, B4, *AI_STAGES])

MATHS = Path("maths", "Maths foundations",
             "Class 10 to SRE maths, every idea taught through observability. Master each lesson (3 in a row).",
             [Stage(f"m{s}", f"Stage {s}: {title}", f"NCERT {level}",
                    [Unit(f"m.{le.id}", "maths", le.title, ref=le.id) for le in LESSONS if le.stage == s], level=level)
              for s, title, level in MATH_STAGES])

COURSE = Path("course", "SignalForge 90-session course",
              "The full course: one auto-graded exercise per session. Use the Claude tutor (make sf-chat) for the "
              "derivations and architecture defense.",
              [Stage(f"c{i}", f"Phase {i}: {title}", deliverable,
                     [Unit(f"c.{n}", "drill", curriculum.session(n).title, ref=str(n)) for n in range(lo, hi + 1)])
               for i, (lo, hi, title, deliverable) in enumerate(curriculum.PHASES, start=1)])

# Python first, then Barclays and the one-year plan in parallel; route.py orders them into one route.
PATHS: list[Path] = [p for p in (python_path(), BARCLAYS, maths_path(), ai_path(), MATHS, COURSE) if p]
UNITS: dict[str, tuple[Path, Stage, Unit]] = {u.id: (p, s, u) for p in PATHS for s in p.stages for u in s.units}

__all__ = ["PATHS", "UNITS", "Path", "Stage", "Unit", "Q"]
