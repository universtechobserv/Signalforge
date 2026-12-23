import json
import math
import random
import threading
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from signalforge.foundations import LESSONS, STAGES
from signalforge.grading import check_part
from signalforge.mathui import MathsApp, make_handler
from signalforge.progress import MASTERY_STREAK, Store


@pytest.mark.parametrize("lesson", LESSONS, ids=lambda le: le.id)
def test_every_lesson_generates_gradeable_problems(lesson):
    for seed in range(1, 31):
        prob = lesson.gen(random.Random(seed))
        assert prob.prompt and prob.parts and prob.steps
        for p in prob.parts:
            assert math.isfinite(p.answer), (lesson.id, seed, p.name)
            res = check_part(p.answer, p.units[0], p.answer, p.units, p.rel_tol, p.abs_tol)
            assert res.correct and res.unit_ok, (lesson.id, p.name, res)


def test_lessons_cover_every_roadmap_stage():
    assert {le.stage for le in LESSONS} == {s for s, *_ in STAGES}
    assert len({le.id for le in LESSONS}) == len(LESSONS)


def answers_for(app, pid, wrong=False):
    prob = app.problems[pid]["problem"]
    return [{"part": p.name, "value": str(p.answer * (60 if wrong else 1) or 1), "unit": p.units[0]} for p in prob.parts]


def test_check_records_progress_and_masters_after_a_streak(tmp_path):
    app = MathsApp(Store(tmp_path))
    for i in range(MASTERY_STREAK):
        pid = app.new_problem("rate")["pid"]
        res = app.check(pid, answers_for(app, pid))
        assert res["all_correct"] and res["progress"]["streak"] == i + 1
    assert app.curriculum()["mastered"] == 1
    assert app.curriculum()["next_lesson"] == "percent"   # first unmastered lesson in roadmap order


def test_revealing_resets_the_streak_and_isnt_counted_twice(tmp_path):
    app = MathsApp(Store(tmp_path))
    pid = app.new_problem("percent")["pid"]
    app.check(pid, answers_for(app, pid))
    pid = app.new_problem("percent")["pid"]
    assert app.solution(pid)["progress"]["streak"] == 0
    assert app.check(pid, answers_for(app, pid))["progress"] is None
    assert app.store.lesson_progress()["percent"]["attempted"] == 2


def test_wrong_answer_gets_a_diagnosis_but_no_key(tmp_path):
    app = MathsApp(Store(tmp_path))
    pid = app.new_problem("rate")["pid"]
    first = app.check(pid, [{"part": "per_s", "value": str(app.problems[pid]["problem"].parts[0].answer * 60),
                             "unit": "req/s"}])["results"][0]
    assert not first["correct"] and "×60" in first["note"] and "expected" not in first


def test_tutor_context_withholds_the_key_until_solved(tmp_path):
    app = MathsApp(Store(tmp_path))
    pid = app.new_problem("negative")["pid"]
    prob = app.problems[pid]["problem"]
    msgs = app.tutor_messages("negative", pid, "hint", "", [], "q1 - q0 / 120")
    system = msgs[0]["content"]
    assert "withheld" in system and "SOLVED" not in system and prob.steps[0] not in system
    assert "q1 - q0 / 120" in system and msgs[-1]["content"].startswith("Give me a hint")
    app.check(pid, answers_for(app, pid))
    system = app.tutor_messages("negative", pid, "review", "", [], "")[0]["content"]
    assert "SOLVED" in system and prob.steps[0] in system


def test_http_api_and_streaming_tutor(tmp_path):
    app = MathsApp(Store(tmp_path), chat_fn=lambda model, msgs: iter(["Divide ", "by ", "Δt."]))
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(app))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"

    def post(path, body):
        req = urllib.request.Request(base + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.read().decode()

    try:
        with urllib.request.urlopen(base + "/", timeout=5) as r:
            assert "SignalForge Maths" in r.read().decode()
        cur = json.loads(urllib.request.urlopen(base + "/api/curriculum", timeout=5).read())
        assert cur["total"] == len(LESSONS) and len(cur["stages"]) == 7
        prob = json.loads(urllib.request.urlopen(base + "/api/problem?lesson=delta", timeout=5).read())
        assert prob["prompt"] and prob["seed"] and "answer" not in json.dumps(prob)
        res = json.loads(post("/api/check", {"pid": prob["pid"], "answers": answers_for(app, prob["pid"])}))
        assert res["all_correct"]
        assert post("/api/tutor", {"lesson": "delta", "pid": prob["pid"], "mode": "chat", "message": "why?",
                                   "history": [], "working": "", "model": "m"}) == "Divide by Δt."
    finally:
        srv.shutdown()
