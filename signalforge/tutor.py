"""The SignalForge tutor: Claude with the tools in tools.py, in a streaming tool-use loop that runs locally.

The learner's instruction file is the system prompt, verbatim, after a short preamble about the tools.
History is append-only (thinking blocks are passed back untouched), and the prefix is stable so it caches.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any, Callable

from .tools import TOOLS, Toolbox

MODEL = os.getenv("SIGNALFORGE_MODEL", "claude-opus-5-5")
EFFORT = os.getenv("SIGNALFORGE_EFFORT", "high")
INSTRUCTIONS = Path(__file__).resolve().parent.parent / "SignalForge_ChatGPT_Project_Instructions_Under8000.md"

PREAMBLE = """You are the SignalForge tutor, running in a terminal on the learner's own machine. The learner's \
instructions follow, verbatim; they define your role, rules, roadmap and scoring. This preamble only explains your \
tools and environment, and it wins where the two conflict about mechanics (for example, PROGRESS.md IS accessible \
through record_session_result).

How to use your tools
- At the start of a conversation call get_learner_state, then get_session_plan for the session the learner names \
("Start SignalForge" or "Continue" = the next session; "Session N" = N). Due reviews come first.
- Challenges: prefer new_exercise with a family from the plan, at a difficulty that matches the learner's recent \
scores. It returns SYNTHETIC data and keeps the answer key from you, so you cannot leak it. Present the scenario and \
the questions, then stop and wait for the attempt. For session 1's first exercise use variant "first".
- When the learner answers, pass each number and its unit exactly as written (empty unit if none) to check_answer. \
Use its notes (unit slips, x60, x100, sign errors) to name exactly what failed, then scaffold one step at a time. \
Never work out a key yourself; expected values arrive from check_answer once a part is right or after three attempts.
- Every other number you state must come from calculate first. If you invent your own problem, label it SYNTHETIC \
and compute its answers with calculate before posing it.
- reveal_solution only when the learner says "Show full solution" (learner_requested=true) or after an attempt. \
Present the derivation, the Python verification and the transfer problem (unsolved).
- promql_query reads the learner's real lab cluster. Label those results LIVE. If it fails, say the lab is not \
reachable; never invent readings. You may ask the learner to run lab commands (for example `make fault-oom`); you \
never change the cluster yourself.
- run_lab_tests runs the learner's own calculator tests in Signalforge/lab when they say their code is ready.
- At the end of a session (or when the learner stops), score with the rubric, call record_session_result, then print \
the log row `Date | Session | Topic | Score 0-5 | Gap | Review | Next`. Pass reviews_completed for reviews you ran.
- Assessments (every fifth session) are closed-notes: no hints until a full attempt is in.

Output: this is a terminal. Plain text, short paragraphs, light markdown at most, no wide tables. One question at a time.
"""


def system_prompt(path: Path = INSTRUCTIONS) -> str:
    text = path.read_text(encoding="utf-8") if path.exists() else "(instruction file not found)"
    return f"{PREAMBLE}\n<learner_instructions file=\"{path.name}\">\n{text}\n</learner_instructions>"


class Refused(Exception):
    pass


class Tutor:
    """One conversation. send() runs the tool loop until Claude hands the turn back to the learner."""

    def __init__(self, client: Any, tools: Toolbox, *, model: str = MODEL, effort: str = EFFORT,
                 write: Callable[[str], None] | None = None, system: str | None = None):
        self.client, self.tools, self.model, self.effort = client, tools, model, effort
        self.write = write or (lambda s: (sys.stdout.write(s), sys.stdout.flush()))
        self.system = system or system_prompt()
        self.messages: list[dict[str, Any]] = []

    def _request(self) -> dict[str, Any]:
        return dict(model=self.model, max_tokens=64000, system=self.system, tools=TOOLS, messages=self.messages,
                    thinking={"type": "adaptive"}, output_config={"effort": self.effort},
                    cache_control={"type": "ephemeral"},
                    betas=["server-side-fallback-2026-07-01"], fallbacks="default")

    def send(self, text: str) -> str:
        mark = len(self.messages)
        self.messages.append({"role": "user", "content": text})
        try:
            return self._loop()
        except BaseException:
            del self.messages[mark:]   # drop the unfinished exchange so the next turn starts from a valid history
            raise

    def _loop(self) -> str:
        said: list[str] = []
        json_retries = 0
        while True:
            try:
                with self.client.beta.messages.stream(**self._request()) as stream:
                    for chunk in stream.text_stream:
                        said.append(chunk)
                        self.write(chunk)
                    response = stream.get_final_message()
                json_retries = 0
            except ValueError:
                # Tool-input JSON the SDK couldn't parse at all: no tool_use id to answer, so re-issue the turn.
                json_retries += 1
                if json_retries > 2:
                    raise
                continue

            if response.stop_reason == "refusal":
                raise Refused(getattr(getattr(response, "stop_details", None), "explanation", None) or "request declined")
            self.messages.append({"role": "assistant", "content": response.content})
            if response.stop_reason == "pause_turn":
                continue
            uses = [b for b in response.content if b.type == "tool_use"]
            if not uses:
                return "".join(said)
            if response.stop_reason == "max_tokens":
                raise RuntimeError("a tool call was cut off by max_tokens")
            results = []
            for block in uses:
                self.write(f"\n  [{block.name}]\n")
                content, is_error = self.tools.run(block.name, block.input)
                results.append({"type": "tool_result", "tool_use_id": block.id, "content": content,
                                **({"is_error": True} if is_error else {})})
            self.messages.append({"role": "user", "content": results})


def transcript_line(role: str, text: str) -> str:
    return json.dumps({"role": role, "text": text}, ensure_ascii=False)
