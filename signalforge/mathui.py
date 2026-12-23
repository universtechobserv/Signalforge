"""SignalForge Maths: a local web UI for the foundation lessons, with a local Ollama model as tutor.

    python -m signalforge maths        ->  http://localhost:8095

The grader (code) decides what's correct; the language model only explains, hints and reviews working. The answer
to the problem on screen is kept out of the model's context until it's solved or revealed, so it can't leak it.
"""
from __future__ import annotations

import json
import os
import random
import re
import threading
import urllib.error
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Iterator

from .drill import parse
from .exercises import n
from .foundations import BY_ID, LESSONS, STAGES, Problem
from .grading import check_part
from .progress import MASTERY_STREAK, Store

PORT = int(os.getenv("SIGNALFORGE_MATHS_PORT", "8095"))
OLLAMA = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
PREFERRED_MODELS = ("qwen3.5:9b", "qwen3.5:4b")
PAGE = Path(__file__).with_name("static") / "maths.html"
REVEAL_AFTER = 3

TUTOR_SYSTEM = """You are the SignalForge maths tutor. Your learner is an experienced infrastructure and SRE \
engineer who last studied maths in Class 10, over twenty years ago. They are intelligent and rusty, not slow: be \
rigorous, warm and never patronising.

Teach every idea through observability: metrics, counters, gauges, latency, queues, Kafka, Prometheus, SLOs.

Rules:
- Plain text only. No LaTeX, no $ signs. Write formulas like: rate = ΔR / Δt, or x² , or (a + b) / c.
- Keep answers under 150 words unless the learner asks for a full explanation.
- One step at a time. End a hint with a short question that makes the learner do the next step.
- Never state the final numeric answer to the learner's current problem unless the context says it is solved or \
revealed. Explaining the method, or using different example numbers, is fine.
- When the learner is wrong, name exactly what failed: arithmetic, units, the formula, a sign, or rounding.
- The grader is always right about correctness. If your own arithmetic disagrees with it, trust the grader.
- If you are not sure of something, say so instead of guessing."""


class MathsApp:
    def __init__(self, store: Store, ollama: str = OLLAMA, chat_fn=None):
        self.store, self.ollama = store, ollama
        self.problems: dict[str, dict[str, Any]] = {}
        self.lock = threading.Lock()
        self._chat = chat_fn or self._ollama_chat

    # ------------------------------------------------------------ curriculum and problems
    def curriculum(self) -> dict:
        prog = self.store.lesson_progress()
        stages = [{"stage": s, "title": t, "level": lvl,
                   "lessons": [{**le.public(), "progress": prog.get(le.id)} for le in LESSONS if le.stage == s]}
                  for s, t, lvl in STAGES]
        nxt = next((le.id for le in LESSONS if not (prog.get(le.id) or {}).get("mastered")), LESSONS[-1].id)
        return {"stages": stages, "next_lesson": nxt, "mastery_streak": MASTERY_STREAK,
                "mastered": sum(1 for p in prog.values() if p.get("mastered")), "total": len(LESSONS)}

    def new_problem(self, lesson_id: str) -> dict:
        lesson = BY_ID[lesson_id]
        seed = random.randrange(1, 10 ** 6)
        prob = lesson.gen(random.Random(seed))
        pid = uuid.uuid4().hex[:12]
        with self.lock:
            self.problems[pid] = {"lesson": lesson_id, "problem": prob, "attempts": {}, "results": [], "solved": False,
                                  "revealed": False, "finished": False}
        return {"pid": pid, "lesson": lesson_id, "seed": seed, "prompt": prob.prompt,
                "parts": [{"part": p.name, "ask": p.ask} for p in prob.parts]}

    def check(self, pid: str, answers: list[dict]) -> dict:
        st = self.problems[pid]
        prob: Problem = st["problem"]
        results = []
        for p in prob.parts:
            a = next((x for x in answers if x.get("part") == p.name), None)
            if a is None or not str(a.get("value", "")).strip():
                continue
            value, typed_unit = parse(str(a["value"]))
            unit = (a.get("unit") or "").strip() or typed_unit
            res = check_part(value, unit, p.answer, p.units, p.rel_tol, p.abs_tol, p.name)
            tries = st["attempts"][p.name] = st["attempts"].get(p.name, 0) + 1
            out = {"part": p.name, "given": f"{a['value']} {unit}".strip(), "correct": res.correct and res.unit_ok,
                   "value_correct": res.correct, "units_ok": res.unit_ok, "note": res.note, "attempt": tries}
            if out["correct"] or tries >= REVEAL_AFTER or st["revealed"]:
                out["expected"] = f"{n(round(p.answer, 6))} {p.units[0]}".strip()
            results.append(out)
        st["results"] = results
        done = {r["part"] for r in results if r["correct"]} | {p for p, r in st.get("done", {}).items() if r}
        st["done"] = {p.name: p.name in done for p in prob.parts}
        all_done = all(st["done"].values())
        progress = None
        if all_done and not st["finished"]:
            st["solved"], st["finished"] = not st["revealed"], True
            progress = self.store.record_practice(st["lesson"], solved=not st["revealed"])
        return {"results": results, "all_correct": all_done, "progress": progress}

    def solution(self, pid: str) -> dict:
        st = self.problems[pid]
        prob: Problem = st["problem"]
        progress = None
        if not st["finished"]:
            st["revealed"] = st["finished"] = True
            progress = self.store.record_practice(st["lesson"], solved=False)
        st["revealed"] = True
        return {"steps": prob.steps, "answers": [{"part": p.name, "value": f"{n(round(p.answer, 6))} {p.units[0]}".strip()}
                                                 for p in prob.parts], "progress": progress}

    # ------------------------------------------------------------ tutor
    def tutor_messages(self, lesson_id: str, pid: str | None, mode: str, message: str, history: list[dict],
                       working: str) -> list[dict]:
        lesson = BY_ID[lesson_id]
        ctx = [f"Current lesson: {lesson.title} (stage {lesson.stage}, {lesson.level}).",
               f"Lesson explanation shown to the learner:\n{lesson.explain}", f"Worked example shown:\n{lesson.example}"]
        st = self.problems.get(pid or "")
        if st and st["lesson"] == lesson_id:
            prob: Problem = st["problem"]
            ctx.append("Current practice problem (synthetic):\n" + prob.prompt + "\nQuestions:\n" +
                       "\n".join(f"- {p.name}: {p.ask}" for p in prob.parts))
            if st["results"]:
                ctx.append("Grader results for the learner's last answers:\n" + "\n".join(
                    f"- {r['part']}: learner gave {r['given']!r}: {'correct' if r['correct'] else 'not correct'}"
                    f"{'; ' + r['note'] if r['note'] else ''}" for r in st["results"]))
            if st["solved"] or st["revealed"]:
                ctx.append("This problem is SOLVED or REVEALED, so you may discuss the answers freely:\n" +
                           "\n".join(f"- {p.name} = {n(round(p.answer, 6))} {p.units[0]}" for p in prob.parts) +
                           "\nWorked steps:\n" + "\n".join(prob.steps))
            else:
                ctx.append("The answer key is withheld from you on purpose. Do not compute or state the final numbers "
                           "for these questions; guide the learner to them.")
        if working.strip():
            ctx.append(f"The learner's written working:\n{working.strip()[:4000]}")
        ask = {"hint": "Give me a hint for my next step on the current problem.",
               "review": "Review my working: what is right, and what exactly went wrong?",
               "explain": "Explain this lesson's idea again in a different way, with a new observability example.",
               }.get(mode, message.strip())
        msgs = [{"role": "system", "content": TUTOR_SYSTEM + "\n\n" + "\n\n".join(ctx)}]
        msgs += [{"role": m["role"], "content": str(m["content"])[:4000]} for m in history[-10:]
                 if m.get("role") in ("user", "assistant") and m.get("content")]
        msgs.append({"role": "user", "content": ask})
        return msgs

    def models(self) -> dict:
        try:
            with urllib.request.urlopen(f"{self.ollama}/api/tags", timeout=3) as r:
                tags = json.loads(r.read())["models"]
        except (urllib.error.URLError, OSError, ValueError, KeyError) as e:
            return {"ok": False, "error": f"Ollama not reachable at {self.ollama}: {e}", "models": []}
        chat_models = [m["name"] for m in tags if "completion" in (m.get("capabilities") or ["completion"])
                       and "embed" not in m["name"] and "bge" not in m["name"]]
        default = os.getenv("SIGNALFORGE_OLLAMA_MODEL") or next((m for m in PREFERRED_MODELS if m in chat_models),
                                                                chat_models[0] if chat_models else None)
        return {"ok": bool(chat_models), "models": chat_models, "default": default,
                "error": "" if chat_models else "Ollama has no chat models; run: ollama pull qwen3.5:4b"}

    def _ollama_chat(self, model: str, messages: list[dict]) -> Iterator[str]:
        body = {"model": model, "messages": messages, "stream": True, "think": False, "keep_alive": "30m",
                "options": {"temperature": 0.3}}
        req = urllib.request.Request(f"{self.ollama}/api/chat", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=600) as r:
            for line in r:
                if not line.strip():
                    continue
                chunk = json.loads(line)
                if chunk.get("error"):
                    raise RuntimeError(chunk["error"])
                text = (chunk.get("message") or {}).get("content", "")
                if text:
                    yield text
                if chunk.get("done"):
                    return

    def tutor(self, model: str, **kw) -> Iterator[str]:
        return self._chat(model, self.tutor_messages(**kw))


def make_handler(app: MathsApp):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def _json(self, code: int, data: Any) -> None:
            body = json.dumps(data).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _body(self) -> dict:
            size = int(self.headers.get("Content-Length") or 0)
            if size > 200_000:
                raise ValueError("request too large")
            return json.loads(self.rfile.read(size) or b"{}")

        def do_GET(self):
            path, _, query = self.path.partition("?")
            if path == "/":
                body = PAGE.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                return self.wfile.write(body)
            if path == "/api/curriculum":
                return self._json(200, app.curriculum())
            if path == "/api/models":
                return self._json(200, app.models())
            m = re.fullmatch(r"lesson=([\w-]+)", query)
            if path == "/api/problem" and m and m.group(1) in BY_ID:
                return self._json(200, app.new_problem(m.group(1)))
            return self._json(404, {"error": "not found"})

        def do_POST(self):
            try:
                data = self._body()
                if self.path == "/api/check":
                    return self._json(200, app.check(data["pid"], data.get("answers", [])))
                if self.path == "/api/solution":
                    return self._json(200, app.solution(data["pid"]))
                if self.path == "/api/tutor":
                    return self._stream_tutor(data)
            except KeyError as e:
                return self._json(400, {"error": f"unknown or missing {e}"})
            except ValueError as e:
                return self._json(400, {"error": str(e)})
            return self._json(404, {"error": "not found"})

        def _stream_tutor(self, data: dict) -> None:
            if data.get("lesson") not in BY_ID:
                raise KeyError("lesson")
            chunks = app.tutor(data.get("model") or app.models().get("default") or "", lesson_id=data["lesson"],
                               pid=data.get("pid"), mode=data.get("mode", "chat"), message=data.get("message", ""),
                               history=data.get("history", []), working=data.get("working", ""))
            # HTTP/1.0 with no Content-Length: the browser reads the text as it arrives, until we close.
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            try:
                for text in chunks:
                    self.wfile.write(text.encode())
                    self.wfile.flush()
            except (urllib.error.URLError, OSError, RuntimeError) as e:
                self.wfile.write(f"\n\n[Tutor unavailable: {e}. Is Ollama running? The grader still works.]".encode())

    return Handler


def serve(store: Store | None = None, port: int = PORT) -> None:
    app = MathsApp(store or Store())
    print(f"SignalForge Maths: http://localhost:{port}  (Ctrl+C to stop)", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), make_handler(app)).serve_forever()
