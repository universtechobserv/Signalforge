"""SignalForge portal: every learning path in one web app, with stages that unlock in order.

    python -m signalforge portal       ->  http://localhost:8088

Assessment is done by code: pytest for exercises (in the editor, then again on the learner's own project folder), an answer key for quizzes, the grader for maths and drills.
Build tasks are self-attested. The local Ollama model explains and gives feedback; it never decides a pass.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import random
import re
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path as FsPath
from typing import Any, Iterator

from . import curriculum, dashboard, interview, journey, news, ollama, project, route, ship, yearplan
from .ship_levels import LEVELS, level_of
from .drill import parse
from .exercises import generate, n
from .foundations import BY_ID as MATH_LESSONS, Problem
from .grading import check_part
from .paths import PATHS, UNITS, Stage, Unit
from .paths.year_plan import PLAN_DIR, PLAN_DOCS
from .progress import MASTERY_STREAK, Store
from .runner import run_tests

HOST = os.getenv("SIGNALFORGE_PORTAL_HOST", "127.0.0.1")
PORT = int(os.getenv("SIGNALFORGE_PORTAL_PORT", "8088"))
PAGE = FsPath(__file__).with_name("static") / "portal.html"
REVEAL_AFTER = 3
DOCS = {name: FsPath(__file__).resolve().parent.parent / name  # the only files /docs/ will serve
        for name in ("BARCLAYS_7_DAY_PLAN.md", "MATH_ROADMAP.md", "PLATFORM_TRACK.md", "SignalForge_ChatGPT_Project_Instructions_Under8000.md")}
DOCS.update({name: PLAN_DIR / name for name in PLAN_DOCS})
GUIDES = {"units": PAGE.with_name("guides") / "units.html"}  # the only pages /guides/ will serve (Pathfinder charts)
STAGES = {s.id: s for p in PATHS for s in p.stages}

TUTOR_SYSTEM = """You are the SignalForge tutor inside a learning portal. The learner is an experienced \
infrastructure and SRE engineer preparing for a Barclays VP Platform Engineering interview (agentic AI). They \
studied maths up to Class 10 and are re-learning Python. They are intelligent and rusty, not slow: be rigorous, \
warm and never patronising.

Rules:
- Use observability and platform-engineering examples.
- Plain text and short code snippets only. No LaTeX.
- Keep answers under 180 words unless asked for more. One step at a time; end hints with a question.
- Never give the full solution to the current exercise, quiz or problem unless the context says it is complete or \
revealed. Point to the specific line or idea that is wrong instead.
- The automated checker is always right about pass or fail. If you disagree with it, trust it.
- If you are not sure, say so instead of guessing."""


class Portal:
    def __init__(self, store: Store, chat_fn=None, models_fn=None, projects_root: FsPath | None = None,
                 require_project: bool | None = None, json_fn=None, bank_text: str | None = None,
                 require_ship: bool | None = None):
        self.store = store
        self._json = json_fn or ollama.chat_json
        self.bank, self.anchors = interview.load_bank(bank_text)
        self.projects_root = projects_root or project.ROOT
        self.require_project = project.REQUIRED if require_project is None else require_project
        self.require_ship = ship.REQUIRED if require_ship is None else require_ship
        self.lock = threading.RLock()
        self.problems: dict[str, dict[str, Any]] = {}
        self._chat = chat_fn or ollama.chat_stream
        self._models = models_fn or ollama.models

    # ------------------------------------------------------------ progress
    @property
    def prog(self) -> dict:
        prog = self.store.data.setdefault("portal", {})
        for key in ("done", "code", "tasks", "quiz", "runs", "revealed", "passed", "projects", "ship"):
            prog.setdefault(key, {})
        return prog

    def unit_done(self, u: Unit) -> bool:
        if u.kind == "maths":
            return bool((self.store.lesson_progress().get(u.ref) or {}).get("mastered"))
        return u.id in self.prog["done"]

    def stage_done(self, s: Stage) -> bool:
        if s.credit and all(c in STAGES and self.stage_done(STAGES[c]) for c in s.credit):
            return True                    # test-out: passed through the stages that teach the same thing
        return all(self.unit_done(u) for u in s.units)

    def stage_unlocked(self, path_id: str, stage_id: str) -> bool:
        path = next(p for p in PATHS if p.id == path_id)
        idx = next(i for i, s in enumerate(path.stages) if s.id == stage_id)
        return idx == 0 or self.stage_done(path.stages[idx - 1])

    def _mark_done(self, unit_id: str, **detail) -> None:
        with self.lock:
            if unit_id not in self.prog["done"]:
                self.prog["done"][unit_id] = {"date": dt.date.today().isoformat(), **detail}
            self.store.save()

    def _unit(self, unit_id: str) -> Unit:
        if unit_id not in UNITS:
            raise KeyError(unit_id)
        path, stage, unit = UNITS[unit_id]
        if not self.stage_unlocked(path.id, stage.id):
            raise PermissionError(f"'{stage.title}' is locked: finish the previous stage first")
        return unit

    # ------------------------------------------------------------ overview
    def overview(self) -> dict:
        out = []
        for p in PATHS:
            stages = []
            for s in p.stages:
                units = [{"id": u.id, "kind": u.kind, "title": u.title, "done": self.unit_done(u)} for u in s.units]
                credited = bool(s.credit) and self.stage_done(s) and not all(self.unit_done(u) for u in s.units)
                stages.append({"id": s.id, "title": s.title, "summary": s.summary, "level": s.level,
                               "unlocked": self.stage_unlocked(p.id, s.id), "done": self.stage_done(s), "units": units,
                               "weeks": s.weeks, "credit": s.credit, "credited": credited})
            current = next((s for s in stages if s["unlocked"] and not s["done"]), None)
            out.append({"id": p.id, "title": p.title, "summary": p.summary, "stages": stages,
                        "stages_done": sum(s["done"] for s in stages), "current": current["id"] if current else None})
        return {"paths": out, "mastery_streak": MASTERY_STREAK}

    def unit_view(self, unit_id: str) -> dict:
        u = self._unit(unit_id)
        base = {"id": u.id, "kind": u.kind, "title": u.title, "body": u.body.strip(), "done": self.unit_done(u)}
        if u.kind == "code":
            base.update(code=self.prog["code"].get(u.id, u.starter), starter=u.starter, tests=u.tests,
                        runs=self.prog["runs"].get(u.id, 0), revealed=u.id in self.prog["revealed"],
                        passed=u.id in self.prog["passed"], project={**project.layout(u, self.projects_root), "required": self._needs(u, "project")},
                        project_ok=u.id in self.prog["projects"], ship=self.ship_view(u))
        elif u.kind == "quiz":
            base.update(questions=[{"text": q.text, "options": q.options} for q in u.questions], pass_pct=u.pass_pct,
                        best=self.prog["quiz"].get(u.id))
        elif u.kind == "task":
            saved = self.prog["tasks"].get(u.id, {})
            base.update(items=u.items, ticked=saved.get("ticked", [False] * len(u.items)), notes=saved.get("notes", ""))
        elif u.kind == "maths":
            lesson = MATH_LESSONS[u.ref]
            base.update(lesson=lesson.public(), progress=self.store.lesson_progress().get(u.ref))
        elif u.kind == "drill":
            s = curriculum.session(int(u.ref))
            base.update(session=s.to_dict())
        return base

    # ------------------------------------------------------------ lessons, code, quizzes, tasks
    def lesson_done(self, unit_id: str) -> dict:
        u = self._unit(unit_id)
        if u.kind != "lesson":
            raise ValueError("not a lesson")
        self._mark_done(u.id)
        return {"done": True}

    def run_code(self, unit_id: str, code: str) -> dict:
        u = self._unit(unit_id)
        if u.kind != "code":
            raise ValueError("not a code exercise")
        if len(code) > 50_000:
            raise ValueError("code too long")
        with self.lock:
            self.prog["code"][u.id] = code
            self.prog["runs"][u.id] = self.prog["runs"].get(u.id, 0) + 1
            self.store.save()
        result = run_tests(code, u.tests)
        if result["passed"]:
            with self.lock:
                self.prog["passed"][u.id] = dt.date.today().isoformat()
                self.store.save()
            self._maybe_complete(u)
        return {**result, "done": self.unit_done(u), "project_needed": self._needs(u, "project") and not self.unit_done(u)}

    def _needs(self, u: Unit, step: str) -> bool:
        on = self.require_project if step == "project" else self.require_ship
        return on and step in u.steps

    def _maybe_complete(self, u: Unit) -> None:
        """A code exercise is done when the code passes (in the project folder, if that step is on) and, if the ship
        step is on, it has been packaged, deployed and explained."""
        built = u.id in self.prog["projects"] if self._needs(u, "project") else u.id in self.prog["passed"]
        shipped = not self._needs(u, "ship") or all(a in self.prog["ship"].get(u.id, {}) for a in ship.AREAS)
        if built and shipped:
            self._mark_done(u.id, assisted=u.id in self.prog["revealed"])

    def check_project(self, unit_id: str) -> dict:
        """Step 2 of every code exercise: the learner's own project folder, checked file by file."""
        u = self._unit(unit_id)
        if u.kind != "code":
            raise ValueError("not a code exercise")
        result = project.check(u, self.projects_root)
        with self.lock:
            self.prog["runs"][u.id] = self.prog["runs"].get(u.id, 0) + 1
            if result["ok"]:
                self.prog["projects"][u.id] = dt.date.today().isoformat()
            self.store.save()
        if result["ok"]:
            self._maybe_complete(u)
        return {**result, "done": self.unit_done(u), "ship_needed": self._needs(u, "ship") and not self.unit_done(u)}

    # ------------------------------------------------------------ ship it: containers, Kubernetes, GCP
    def ship_view(self, u: Unit) -> dict:
        lv = level_of(u.id)
        L, st = LEVELS[lv], self.prog["ship"].get(u.id, {})
        cmd = lambda step, extra="": f"make sf-{extra or 'ship'} UNIT={u.id} STEP={step}"  # noqa: E731
        return {"required": self._needs(u, "ship"), "level": lv, "image": ship.image_name(u), "areas": [
            {"id": "container", "title": "Containers", "focus": L["c"], "new": L["c_new"], "done": "container" in st,
             "run": cmd("container"), "break": cmd("container", "break"), "files": "Dockerfile, .dockerignore, src/…/app.py"},
            {"id": "k8s", "title": "Kubernetes", "focus": L["k"], "new": L["k_new"], "done": "k8s" in st,
             "run": cmd("k8s"), "break": cmd("k8s", "break"), "files": "k8s/*.yaml"},
            {"id": "gcp", "title": "Google Cloud", "focus": L["g"], "new": L["g_new"], "done": "gcp" in st,
             "run": cmd("gcp") + "   (optional: checks a real Cloud Run deploy)", "break": "", "files": "deploy/GCP.md"}],
            "clean": f"make sf-ship-clean UNIT={u.id}"}

    def ship_check(self, unit_id: str, area: str) -> dict:
        u = self._unit(unit_id)
        if u.kind != "code" or area not in ship.AREAS:
            raise ValueError("not a ship step")
        checks = ship.CHECKS[area](u, self.projects_root)
        ev = ship.read_evidence(u, self.store.root)
        run, brk = ev.get(area) or {}, ev.get(f"{area}_break")
        diag_ok = area in self.prog["ship"].get(u.id, {}) or self.prog["ship"].get(u.id, {}).get(f"{area}_diag")
        need = []
        if area != "gcp":
            if not run.get("ok"):
                need.append(f"run it on your machine: make sf-ship UNIT={u.id} STEP={area}")
            if not diag_ok:
                need.append(f"diagnose a broken copy: make sf-break UNIT={u.id} STEP={area}, then answer below")
        static_ok = all(c["ok"] for c in checks)
        ok = static_ok and not need
        if ok:
            with self.lock:
                self.prog["ship"].setdefault(u.id, {})[area] = dt.date.today().isoformat()
                self.store.save()
            self._maybe_complete(u)
        evidence = {k: v for k, v in run.items() if k not in ("logs", "pods")} if run else {}
        return {"ok": ok, "checks": checks, "need": need, "evidence": evidence, "done": self.unit_done(u),
                "diagnosis": None if area == "gcp" else {
                    "started": bool(brk), "passed": bool(diag_ok),
                    "options": [{"id": k, "label": v} for k, v in ship.faults_for(u, area, self.projects_root).items()]}}

    def ship_diagnose(self, unit_id: str, area: str, choice: str, how: str) -> dict:
        u = self._unit(unit_id)
        if area not in ("container", "k8s"):
            raise ValueError("only containers and Kubernetes have broken runs")
        if len(how.strip()) < 15:
            raise ValueError("say which command showed you the cause, and what it said")
        result = ship.grade(u, area, choice, self.store.root)
        if result is None:
            raise ValueError(f"start a broken copy first: make sf-break UNIT={u.id} STEP={area}")
        with self.lock:
            rec = self.prog["ship"].setdefault(u.id, {})
            rec[f"{area}_tries"] = rec.get(f"{area}_tries", 0) + 1
            if result:
                rec[f"{area}_diag"] = {"date": dt.date.today().isoformat(), "how": how[:2000]}
            self.store.save()
        hints = {"container": "Look at the exit code and the last log lines: docker ps -a, docker logs, docker inspect.",
                 "k8s": "Start from the pod's STATUS and READY columns, then kubectl describe (Events at the bottom) "
                        "and kubectl get endpoints."}
        return {"correct": result, "hint": "" if result else hints[area], **self.ship_check(unit_id, area)}

    def reference(self, unit_id: str) -> dict:
        u = self._unit(unit_id)
        if u.kind != "code":
            raise ValueError("not a code exercise")
        if not self.prog["runs"].get(u.id) and not self.unit_done(u):
            raise PermissionError("run your own attempt at least once first")
        self.prog["revealed"][u.id] = True
        self.store.save()
        return {"reference": u.reference}

    def submit_quiz(self, unit_id: str, answers: list[int | None]) -> dict:
        u = self._unit(unit_id)
        if u.kind != "quiz":
            raise ValueError("not a quiz")
        results = [{"correct": i < len(answers) and answers[i] == q.answer, "answer": q.answer, "why": q.why}
                   for i, q in enumerate(u.questions)]
        score = round(100 * sum(r["correct"] for r in results) / len(results))
        self.prog["quiz"][u.id] = max(score, self.prog["quiz"].get(u.id, 0))
        if score >= u.pass_pct:
            self._mark_done(u.id, score=score)
        self.store.save()
        return {"score": score, "passed": score >= u.pass_pct, "pass_pct": u.pass_pct, "results": results,
                "done": self.unit_done(u)}

    def save_task(self, unit_id: str, ticked: list[bool], notes: str) -> dict:
        u = self._unit(unit_id)
        if u.kind != "task":
            raise ValueError("not a task")
        ticked = [bool(t) for t in ticked][:len(u.items)] + [False] * max(0, len(u.items) - len(ticked))
        self.prog["tasks"][u.id] = {"ticked": ticked, "notes": notes[:20_000]}
        if all(ticked):
            self._mark_done(u.id)
        else:
            self.prog["done"].pop(u.id, None)      # un-ticking reopens the task
        self.store.save()
        return {"done": self.unit_done(u)}

    # ------------------------------------------------------------ practice problems (maths and drills)
    def new_problem(self, unit_id: str) -> dict:
        u = self._unit(unit_id)
        seed = random.randrange(1, 10 ** 6)
        if u.kind == "maths":
            prob = MATH_LESSONS[u.ref].gen(random.Random(seed))
        elif u.kind == "drill":
            ex = generate(curriculum.session(int(u.ref)).families[0], 1, seed=seed)
            prob = Problem(ex.scenario, ex.parts, ex.steps)
        else:
            raise ValueError("not a practice unit")
        pid = uuid.uuid4().hex[:12]
        with self.lock:
            self.problems[pid] = {"unit": u.id, "problem": prob, "attempts": {}, "results": [], "done_parts": set(),
                                  "revealed": False, "finished": False, "solved": False}
        return {"pid": pid, "seed": seed, "prompt": prob.prompt, "parts": [{"part": p.name, "ask": p.ask} for p in prob.parts]}

    def _finish(self, st: dict, solved: bool) -> None:
        st["finished"], st["solved"] = True, solved
        u = UNITS[st["unit"]][2]
        if u.kind == "maths":
            self.store.record_practice(u.ref, solved=solved)
        elif solved:
            self._mark_done(u.id)

    def check_problem(self, pid: str, answers: list[dict]) -> dict:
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
            ok = res.correct and res.unit_ok
            if ok:
                st["done_parts"].add(p.name)
            out = {"part": p.name, "given": f"{a['value']} {unit}".strip(), "correct": ok, "value_correct": res.correct,
                   "note": res.note, "attempt": tries}
            if ok or tries >= REVEAL_AFTER or st["revealed"]:
                out["expected"] = f"{n(round(p.answer, 6))} {p.units[0]}".strip()
            results.append(out)
        st["results"] = results
        all_done = len(st["done_parts"]) == len(prob.parts)
        if all_done and not st["finished"]:
            self._finish(st, solved=not st["revealed"])
        return {"results": results, "all_correct": all_done, "done": self.unit_done(UNITS[st["unit"]][2])}

    def problem_solution(self, pid: str) -> dict:
        st = self.problems[pid]
        prob: Problem = st["problem"]
        st["revealed"] = True
        if not st["finished"]:
            self._finish(st, solved=False)
        return {"steps": prob.steps,
                "answers": [{"part": p.name, "value": f"{n(round(p.answer, 6))} {p.units[0]}".strip()} for p in prob.parts]}

    # ------------------------------------------------------------ tutor
    def tutor_messages(self, unit_id: str, mode: str, message: str, history: list[dict], code: str = "",
                       output: str = "", notes: str = "", pid: str | None = None) -> list[dict]:
        u = self._unit(unit_id)
        done = self.unit_done(u)
        ctx = [f"Current unit: {u.title} ({u.kind}). Completed: {done}."]
        if u.body:
            ctx.append(f"Unit text shown to the learner:\n{u.body.strip()[:6000]}")
        if u.kind == "code":
            ctx.append(f"Tests the code must pass:\n{u.tests}")
            lay = project.layout(u, self.projects_root)
            lv = level_of(u.id)
            gcp_md = (self.projects_root / lay["folder"] / "deploy" / "GCP.md")
            ctx.append(f"Ship step, level {lv} (PLATFORM_TRACK.md): containers: {LEVELS[lv]['c']}; Kubernetes: "
                       f"{LEVELS[lv]['k']}; Google Cloud: {LEVELS[lv]['g']} ({LEVELS[lv]['g_new']}). Coach the learner "
                       "to explain each clearly; never write their Dockerfile, manifests or GCP.md for them.")
            if gcp_md.is_file():
                ctx.append("The learner's deploy/GCP.md (review it critically, section by section: Networking, "
                           f"Access, Configuration, Deployment steps; check GCP facts):\n{gcp_md.read_text(encoding='utf-8', errors='replace')[:6000]}")
            ctx.append("Project step: the unit completes only when the learner has also built this as a proper Python "
                       f"project by hand in {lay['path']} (venv, pyproject.toml, .gitignore, README, src package, "
                       f"tests). Help them build it themselves; explain why each piece exists.\n{lay['tree']}")
            if code:
                ctx.append(f"Learner's current code:\n{code[:8000]}")
            if output:
                ctx.append(f"Latest test output:\n{output[-4000:]}")
            if done or u.id in self.prog["passed"] or u.id in self.prog["revealed"]:
                ctx.append(f"Reference solution (the learner has finished or revealed it):\n{u.reference}")
        elif u.kind == "quiz":
            ctx.append("Quiz questions (answer key withheld; never answer them directly before the learner submits):\n" +
                       "\n".join(f"- {q.text}" for q in u.questions))
        elif u.kind == "task":
            ctx.append("Checklist:\n" + "\n".join(f"- {i}" for i in u.items))
            if notes:
                ctx.append(f"Learner's notes (give specific, critical feedback; for STAR stories check Situation, "
                           f"Task, Action, Result with a number, and VP-level impact):\n{notes[:8000]}")
        elif u.kind in ("maths", "drill"):
            if u.kind == "maths":
                le = MATH_LESSONS[u.ref]
                ctx.append(f"Lesson: {le.explain}\nWorked example: {le.example}")
            st = self.problems.get(pid or "")
            if st and st["unit"] == u.id:
                prob: Problem = st["problem"]
                ctx.append("Current problem (synthetic):\n" + prob.prompt + "\n" +
                           "\n".join(f"- {p.name}: {p.ask}" for p in prob.parts))
                if st["results"]:
                    ctx.append("Grader results:\n" + "\n".join(
                        f"- {r['part']}: gave {r['given']!r}: {'correct' if r['correct'] else 'not correct'}"
                        f"{'; ' + r['note'] if r['note'] else ''}" for r in st["results"]))
                if st["finished"]:
                    ctx.append("Problem finished, so you may discuss the answers:\n" + "\n".join(prob.steps))
                else:
                    ctx.append("Answer key withheld on purpose. Don't state the final numbers; guide.")
        ask = {"hint": "Give me a hint for my next step.",
               "explain": "Explain this unit's main idea again, differently, with a platform-engineering example.",
               "review": "Review my work: what's right, and what exactly is wrong or missing?",
               "interview": "Ask me one interview question about this unit, the way a Barclays VP panel would. "
                            "Wait for my answer before giving feedback."}.get(mode, message.strip())
        msgs = [{"role": "system", "content": TUTOR_SYSTEM + "\n\n" + "\n\n".join(ctx)}]
        msgs += [{"role": m["role"], "content": str(m["content"])[:4000]} for m in history[-10:]
                 if m.get("role") in ("user", "assistant") and m.get("content")]
        msgs.append({"role": "user", "content": ask})
        return msgs

    def tutor(self, model: str, **kw) -> Iterator[str]:
        return self._chat(model, self.tutor_messages(**kw))

    def models(self) -> dict:
        return self._models()

    # ------------------------------------------------------------ the one-year plan: Today, gates, interview drill
    def today(self) -> dict:
        return yearplan.today(self)

    def route(self) -> dict:
        return route.route(self)

    def dashboard(self) -> dict:
        return dashboard.dashboard(self)

    def journey(self) -> dict:
        return journey.journey(self)

    def explainer(self, eid: str) -> dict:
        return journey.explainer(eid)

    def news(self, force: bool = False) -> dict:
        return news.latest(self.store.root, force=force)

    def save_checkin(self, ratings: dict, note: str = "") -> dict:
        with self.lock:
            return dashboard.save_checkin(self, ratings, note)

    def save_gate(self, gate_id: str, ticked: list[bool]) -> dict:
        with self.lock:
            return yearplan.save_gate(self, gate_id, ticked)

    def interview_day(self, day: dt.date | None = None) -> dict:
        day = day or dt.date.today()
        log = self.prog.setdefault("interview", {})
        with self.lock:
            entry = log.get(day.isoformat())
            if not entry or not entry.get("questions"):
                entry = log[day.isoformat()] = {"questions": interview.pick(day, self.bank, log), "answers": {}}
                self.store.save()
        return {"date": day.isoformat(), "sunday": day.weekday() == 6, "questions": entry["questions"],
                "answers": entry["answers"], "found": bool(self.bank), "stats": self.interview_stats(day)}

    def interview_score(self, index: int, answer: str, seconds: int, model: str = "", day: dt.date | None = None) -> dict:
        day = day or dt.date.today()
        entry = self.prog.setdefault("interview", {}).get(day.isoformat())
        if not entry or not 0 <= index < len(entry["questions"]):
            raise KeyError(f"question {index}")
        if not answer.strip():
            raise ValueError("type what you said first")
        q = entry["questions"][index]
        rec = {"text": answer[:6000], "seconds": int(seconds), "fillers": interview.fillers(answer)}
        try:
            raw = self._json(model or self.models().get("default") or "",
                             interview.scoring_messages(q, answer, int(seconds), self.anchors))
            rec["score"] = interview.parse_score(raw, q, int(seconds))
        except (OSError, RuntimeError, ValueError) as e:
            rec["error"] = f"Not scored (is Ollama running?): {e}. Your answer is saved."
        with self.lock:
            entry["answers"][str(index)] = rec
            self.store.save()
        return {"answer": rec, "stats": self.interview_stats(day)}

    def interview_stats(self, day: dt.date | None = None) -> dict:
        day = day or dt.date.today()
        log = self.prog.get("interview", {})
        def scores(d):
            return [a["score"]["total"] for a in (log.get(d) or {}).get("answers", {}).values() if a.get("score")]
        week = yearplan.week_of(day)
        monday = day - dt.timedelta(days=day.weekday())
        week_scores = [t for k in range(7) for t in scores((monday + dt.timedelta(days=k)).isoformat())]
        streak, d = 0, day if scores(day.isoformat()) else day - dt.timedelta(days=1)
        while scores(d.isoformat()):     # consecutive days practised, ending today (or yesterday if not yet today)
            streak += 1
            d -= dt.timedelta(days=1)
        mocks = sum(1 for k, v in log.items() if dt.date.fromisoformat(k).weekday() == 6 and len(scores(k)) >= 5)
        avg = lambda xs: round(sum(xs) / len(xs), 1) if xs else None  # noqa: E731
        return {"today_avg": avg(scores(day.isoformat())), "today_done": len(scores(day.isoformat())),
                "week_avg": avg(week_scores), "target": interview.target_for(max(week, 1)), "streak": streak,
                "mocks": mocks, "days_practised": sum(1 for k in log if scores(k))}


def make_handler(app: Portal):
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
            if size > 300_000:
                raise ValueError("request too large")
            return json.loads(self.rfile.read(size) or b"{}")

        def _route(self, fn, *args):
            try:
                return self._json(200, fn(*args))
            except PermissionError as e:
                return self._json(403, {"error": str(e)})
            except KeyError as e:
                return self._json(404, {"error": f"not found: {e}"})
            except (ValueError, TypeError) as e:
                return self._json(400, {"error": str(e)})

        def do_GET(self):
            path, _, query = self.path.partition("?")
            q = dict(re.findall(r"(\w+)=([\w.-]+)", query))
            if path == "/":
                body = PAGE.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                return self.wfile.write(body)
            guide = GUIDES.get(path.rsplit("/", 1)[-1]) if path.startswith("/guides/") else None
            if guide and guide.exists():
                body = guide.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                return self.wfile.write(body)
            doc = DOCS.get(path.rsplit("/", 1)[-1]) if path.startswith("/docs/") else None
            if doc and doc.exists():
                body = doc.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                return self.wfile.write(body)
            routes = {"/api/overview": lambda: app.overview(), "/api/models": lambda: app.models(),
                      "/api/today": lambda: app.today(), "/api/dashboard": lambda: app.dashboard(), "/api/route": lambda: app.route(), "/api/journey": lambda: app.journey(), "/api/explainer": lambda: app.explainer(q["id"]), "/api/news": lambda: app.news(q.get("refresh") == "1"), "/api/interview": lambda: app.interview_day(),
                      "/api/unit": lambda: app.unit_view(q["id"]), "/api/problem": lambda: app.new_problem(q["unit"])}
            if path in routes:
                return self._route(routes[path])
            return self._json(404, {"error": "not found"})

        def do_POST(self):
            try:
                d = self._body()
            except ValueError as e:
                return self._json(400, {"error": str(e)})
            routes = {
                "/api/lesson/done": lambda: app.lesson_done(d["unit"]),
                "/api/code/run": lambda: app.run_code(d["unit"], d["code"]),
                "/api/code/reference": lambda: app.reference(d["unit"]),
                "/api/project/check": lambda: app.check_project(d["unit"]),
                "/api/mind/checkin": lambda: app.save_checkin(d.get("ratings") or {}, str(d.get("note", ""))),
                "/api/gates/save": lambda: app.save_gate(d["gate"], d.get("ticked", [])),
                "/api/ship/check": lambda: app.ship_check(d["unit"], d["area"]),
                "/api/ship/diagnose": lambda: app.ship_diagnose(d["unit"], d["area"], str(d.get("choice", "")),
                                                                str(d.get("how", ""))),
                "/api/interview/score": lambda: app.interview_score(int(d["index"]), str(d.get("answer", "")),
                                                                    int(d.get("seconds", 0)), d.get("model", "")),
                "/api/quiz/submit": lambda: app.submit_quiz(d["unit"], d.get("answers", [])),
                "/api/task/save": lambda: app.save_task(d["unit"], d.get("ticked", []), d.get("notes", "")),
                "/api/problem/check": lambda: app.check_problem(d["pid"], d.get("answers", [])),
                "/api/problem/solution": lambda: app.problem_solution(d["pid"]),
            }
            if self.path in routes:
                return self._route(routes[self.path])
            if self.path == "/api/tutor":
                return self._tutor(d)
            return self._json(404, {"error": "not found"})

        def _tutor(self, d: dict) -> None:
            try:
                msgs_kw = dict(unit_id=d["unit"], mode=d.get("mode", "chat"), message=d.get("message", ""),
                               history=d.get("history", []), code=d.get("code", ""), output=d.get("output", ""),
                               notes=d.get("notes", ""), pid=d.get("pid"))
                app.tutor_messages(**msgs_kw)        # validates the unit and its lock before streaming starts
            except PermissionError as e:
                return self._json(403, {"error": str(e)})
            except KeyError as e:
                return self._json(404, {"error": f"not found: {e}"})
            model = d.get("model") or app.models().get("default") or ""
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            try:
                for text in app.tutor(model, **msgs_kw):
                    self.wfile.write(text.encode())
                    self.wfile.flush()
            except (OSError, RuntimeError) as e:
                self.wfile.write(f"\n\n[Tutor unavailable: {e}. Is Ollama running? Checking still works.]".encode())

    return Handler


def serve(store: Store | None = None, host: str = HOST, port: int = PORT) -> None:
    app = Portal(store or Store())
    print(f"SignalForge portal: http://localhost:{port}  (listening on {host}; Ctrl+C to stop)", flush=True)
    ThreadingHTTPServer((host, port), make_handler(app)).serve_forever()
