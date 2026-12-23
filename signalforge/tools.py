"""The tutor's tools. They hold the parts the model must not do by itself:

* answer keys stay here, so the model can't give a solution away before the learner attempts (rule 1);
* every number comes from code (rule 7), and live readings only from the learner's real Prometheus (rule 6);
* the model has no shell: it can run the learner's own tests and query Prometheus read-only, nothing else.
"""
from __future__ import annotations

import ast
import json
import math
import operator
import os
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable

from . import curriculum
from .exercises import FAMILIES, generate
from .grading import check_part
from .progress import Store

REVEAL_AFTER_ATTEMPTS = 3

TOOLS: list[dict[str, Any]] = [
    {"name": "get_learner_state",
     "description": "The learner's log, next session number, weak topics and reviews due. Call at the start of every "
                    "conversation and before a weekly review.",
     "input_schema": {"type": "object", "properties": {}, "required": [], "additionalProperties": False}},
    {"name": "get_session_plan",
     "description": "Plan for one session of the 90-session roadmap: topics, exercise families, live-lab hint, whether "
                    "it is a closed-notes assessment, and which spaced reviews are due. Omit session for the next one.",
     "input_schema": {"type": "object", "properties": {"session": {"type": "integer", "minimum": 1, "maximum": 90}},
                      "required": [], "additionalProperties": False}},
    {"name": "new_exercise",
     "description": "Issue a synthetic exercise. Returns the scenario and questions only; the answer key stays hidden. "
                    "Use variant 'first' only for the first exercise of session 1.",
     "input_schema": {"type": "object", "properties": {
         "family": {"type": "string", "enum": sorted(FAMILIES)},
         "difficulty": {"type": "integer", "minimum": 1, "maximum": 3},
         "variant": {"type": "string", "enum": ["standard", "first"]},
         "session": {"type": "integer", "minimum": 1, "maximum": 90}},
         "required": ["family", "difficulty"], "additionalProperties": False}},
    {"name": "check_answer",
     "description": "Grade the learner's answers. Pass each number with the unit exactly as the learner wrote it "
                    "(empty string if they gave none). Returns per-part correctness, unit problems and likely error "
                    "patterns. Expected values are included only for parts that are correct, or after 3 attempts.",
     "input_schema": {"type": "object", "properties": {
         "exercise_id": {"type": "string"},
         "answers": {"type": "array", "items": {"type": "object", "properties": {
             "part": {"type": "string"}, "value": {"type": "number"}, "unit": {"type": "string"}},
             "required": ["part", "value", "unit"], "additionalProperties": False}}},
         "required": ["exercise_id", "answers"], "additionalProperties": False}},
    {"name": "reveal_solution",
     "description": "Full derivation, Python verification and a new unsolved transfer problem. Only when the learner "
                    "asked ('Show full solution') or has attempted the exercise.",
     "input_schema": {"type": "object", "properties": {
         "exercise_id": {"type": "string"}, "learner_requested": {"type": "boolean"}},
         "required": ["exercise_id", "learner_requested"], "additionalProperties": False}},
    {"name": "calculate",
     "description": "Evaluate an arithmetic expression exactly (+ - * / ** %, parentheses, sqrt, log, ln, log10, log2, "
                    "exp, ceil, floor, min, max, abs, round, pi, e). Use it for every number you state that did not come "
                    "from check_answer.",
     "input_schema": {"type": "object", "properties": {"expression": {"type": "string"}},
                      "required": ["expression"], "additionalProperties": False}},
    {"name": "promql_query",
     "description": "Read-only PromQL against the learner's live kind lab Prometheus. Results are LIVE data. Give "
                    "range_minutes for a range query (step defaults to 60 s).",
     "input_schema": {"type": "object", "properties": {
         "query": {"type": "string"}, "range_minutes": {"type": "integer", "minimum": 1, "maximum": 1440},
         "step_seconds": {"type": "integer", "minimum": 5, "maximum": 3600}},
         "required": ["query"], "additionalProperties": False}},
    {"name": "run_lab_tests",
     "description": "Run the learner's own calculator tests in Signalforge/lab and return the pytest summary.",
     "input_schema": {"type": "object", "properties": {}, "required": [], "additionalProperties": False}},
    {"name": "record_session_result",
     "description": "Log the session row and schedule spaced reviews for weak topics. Writes PROGRESS.md.",
     "input_schema": {"type": "object", "properties": {
         "session": {"type": "integer", "minimum": 1, "maximum": 90}, "topic": {"type": "string"},
         "score": {"type": "integer", "minimum": 0, "maximum": 5}, "gap": {"type": "string"},
         "review": {"type": "string"}, "next": {"type": "string"},
         "reviews_completed": {"type": "array", "items": {"type": "string"}}},
         "required": ["session", "topic", "score", "gap", "review", "next"], "additionalProperties": False}},
]
for _t in TOOLS:
    _t["eager_input_streaming"] = True   # inputs stream as generated; validate() below checks them before running


_TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "integer": int, "number": (int, float)}


def validate(schema: dict, value: Any, path: str = "input") -> str | None:
    """Minimal JSON-schema check. Streamed tool inputs aren't validated by the server, so we do it here."""
    t = schema.get("type")
    if t and (not isinstance(value, _TYPES[t]) or (t in ("integer", "number") and isinstance(value, bool))):
        return f"{path}: expected {t}"
    if "enum" in schema and value not in schema["enum"]:
        return f"{path}: must be one of {schema['enum']}"
    if t in ("integer", "number"):
        if "minimum" in schema and value < schema["minimum"]:
            return f"{path}: below {schema['minimum']}"
        if "maximum" in schema and value > schema["maximum"]:
            return f"{path}: above {schema['maximum']}"
    if t == "object":
        props = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in value:
                return f"{path}.{key}: required"
        for key, v in value.items():
            if key not in props:
                return f"{path}.{key}: unexpected field"
            err = validate(props[key], v, f"{path}.{key}")
            if err:
                return err
    if t == "array":
        for i, item in enumerate(value):
            err = validate(schema.get("items", {}), item, f"{path}[{i}]")
            if err:
                return err
    return None


# ---------------------------------------------------------------- safe calculator
_BIN = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.Pow: operator.pow, ast.Mod: operator.mod, ast.FloorDiv: operator.floordiv}
_FUN: dict[str, Callable[..., float]] = {"sqrt": math.sqrt, "log": math.log, "ln": math.log, "log10": math.log10,
                                          "log2": math.log2, "exp": math.exp, "ceil": math.ceil, "floor": math.floor,
                                          "min": min, "max": max, "abs": abs, "round": round}
_CONST = {"pi": math.pi, "e": math.e, "inf": math.inf}


def calculate(expression: str) -> float:
    def ev(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return node.value
        if isinstance(node, ast.Name) and node.id in _CONST:
            return _CONST[node.id]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            v = ev(node.operand)
            return -v if isinstance(node.op, ast.USub) else v
        if isinstance(node, ast.BinOp) and type(node.op) in _BIN:
            left, right = ev(node.left), ev(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 1000:
                raise ValueError("exponent too large")
            return _BIN[type(node.op)](left, right)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUN and not node.keywords:
            return _FUN[node.func.id](*(ev(a) for a in node.args))
        raise ValueError(f"unsupported syntax: {ast.dump(node)[:60]}")

    if len(expression) > 500:
        raise ValueError("expression too long")
    return ev(ast.parse(expression.replace("^", "**"), mode="eval"))


# ---------------------------------------------------------------- toolbox
class Toolbox:
    def __init__(self, store: Store, prom_url: str | None = None, lab_dir: Path | None = None,
                 fetch: Callable[[str], dict] | None = None):
        self.store = store
        self.prom_url = (prom_url or os.getenv("PROM_URL", "http://localhost:9090")).rstrip("/")
        self.lab_dir = lab_dir or store.root / "lab"
        self._fetch = fetch or self._http_json

    def run(self, name: str, args: Any) -> tuple[str, bool]:
        """(content, is_error). Never raises: a failing tool is reported to the model, which tells the learner."""
        spec = next((t for t in TOOLS if t["name"] == name), None)
        if spec is None:
            return f"unknown tool {name}", True
        err = validate(spec["input_schema"], args)
        if err:
            return json.dumps({"INVALID_INPUT": err}), True
        try:
            return json.dumps(getattr(self, name)(**args), default=str), False
        except Exception as e:  # noqa: BLE001 - every failure goes back to the model as a tool error
            return f"{type(e).__name__}: {e}", True

    def get_learner_state(self) -> dict:
        nxt = self.store.next_session()
        return {"next_session": nxt, "next_title": curriculum.session(nxt).title, "log": self.store.data["log"][-20:],
                "sessions_logged": len(self.store.data["log"]), "weak_topics": self.store.weak_topics(),
                "reviews_due_now": self.store.due_reviews(nxt), "progress_file": str(self.store.md_path)}

    def get_session_plan(self, session: int | None = None) -> dict:
        n = session or self.store.next_session()
        plan = curriculum.session(n).to_dict()
        plan["reviews_due"] = self.store.due_reviews(n)
        plan["first_exercise_of_course"] = n == 1
        plan["closed_notes_rules"] = ("No scaffolding until the learner has submitted a full attempt; no hints about "
                                      "formulas; score strictly.") if plan["assessment"] else ""
        return plan

    def new_exercise(self, family: str, difficulty: int, variant: str = "standard", session: int | None = None) -> dict:
        ex = generate(family, difficulty, variant=variant)
        eid = self.store.issue(ex, session)
        return {"exercise_id": eid, **ex.public()}

    def check_answer(self, exercise_id: str, answers: list[dict]) -> dict:
        ex, rec = self.store.exercise(exercise_id)
        given = {a["part"]: a for a in answers}
        unknown = sorted(set(given) - {p.name for p in ex.parts})
        results = []
        for p in ex.parts:
            if p.name not in given:
                continue
            a = given[p.name]
            res = check_part(a["value"], a["unit"], p.answer, p.units, p.rel_tol, p.abs_tol, p.name)
            tries = rec["attempts"][p.name] = rec["attempts"].get(p.name, 0) + 1
            out = {"part": p.name, "correct": res.correct, "units_ok": res.unit_ok, "note": res.note, "attempt": tries}
            if res.correct or tries >= REVEAL_AFTER_ATTEMPTS or rec["revealed"]:
                out["expected"] = {"value": round(p.answer, 6), "unit": p.units[0]}
            results.append(out)
        self.store.save()
        missing = [p.name for p in ex.parts if p.name not in given]
        return {"results": results, "parts_not_answered": missing, "unknown_parts": unknown,
                "all_correct": bool(results) and not missing and all(r["correct"] and r["units_ok"] for r in results),
                "followup_to_ask": ex.followup}

    def reveal_solution(self, exercise_id: str, learner_requested: bool) -> dict:
        ex, rec = self.store.exercise(exercise_id)
        if not learner_requested and not rec["attempts"]:
            raise PermissionError("the learner hasn't attempted this yet; ask for an attempt first (rule 1)")
        rec["revealed"] = True
        transfer = generate(ex.family, min(3, ex.difficulty + 1))
        tid = self.store.issue(transfer, rec.get("session"))
        return {"answers": [{"part": p.name, "value": round(p.answer, 6), "unit": p.units[0]} for p in ex.parts],
                "derivation": ex.steps, "assumptions": ex.assumptions, "python_verification": ex.code,
                "transfer_problem": {"exercise_id": tid, **transfer.public()}}

    def calculate(self, expression: str) -> dict:
        return {"expression": expression, "result": calculate(expression)}

    def promql_query(self, query: str, range_minutes: int | None = None, step_seconds: int = 60) -> dict:
        if range_minutes:
            import time
            end = int(time.time())
            params = {"query": query, "start": end - range_minutes * 60, "end": end, "step": step_seconds}
            url = f"{self.prom_url}/api/v1/query_range?{urllib.parse.urlencode(params)}"
        else:
            url = f"{self.prom_url}/api/v1/query?{urllib.parse.urlencode({'query': query})}"
        body = self._fetch(url)
        result = body.get("data", {}).get("result", [])
        for r in result:
            if "values" in r and len(r["values"]) > 30:   # keep tool results small; ends matter most
                r["values"] = r["values"][:5] + [["...", f"{len(r['values']) - 10} points omitted"]] + r["values"][-5:]
        return {"source": "LIVE lab Prometheus", "url": self.prom_url, "result_type": body.get("data", {}).get("resultType"),
                "series": len(result), "result": result[:20], "truncated": len(result) > 20}

    def run_lab_tests(self) -> dict:
        proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "--no-header", "-p", "no:cacheprovider", "."],
                              cwd=self.lab_dir, capture_output=True, text=True, timeout=120)
        lines = (proc.stdout + proc.stderr).strip().splitlines()
        return {"exit_code": proc.returncode, "summary": lines[-1] if lines else "", "output_tail": "\n".join(lines[-40:])}

    def record_session_result(self, session: int, topic: str, score: int, gap: str, review: str, next: str,  # noqa: A002
                              reviews_completed: list[str] | None = None) -> dict:
        return self.store.record(session, topic, score, gap, review, next, reviews_completed)

    @staticmethod
    def _http_json(url: str) -> dict:
        with urllib.request.urlopen(url, timeout=10) as r:
            return json.loads(r.read())
