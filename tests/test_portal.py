import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from signalforge import project
from signalforge.paths import PATHS, UNITS
from signalforge.portal import Portal, make_handler
from signalforge.progress import MASTERY_STREAK, Store
from signalforge.runner import run_tests

BARCLAYS = next(p for p in PATHS if p.id == "barclays")

CODE_UNITS = [u for _, _, u in UNITS.values() if u.kind == "code"]
PROJECT_UNITS = [u for u in CODE_UNITS if "project" in u.steps]   # warm-ups in Python first have no project step
QUIZ_UNITS = [u for _, _, u in UNITS.values() if u.kind == "quiz"]


@pytest.mark.parametrize("unit", CODE_UNITS, ids=lambda u: u.id)
def test_reference_passes_and_starter_fails(unit):
    ok = run_tests(unit.reference, unit.tests)
    assert ok["passed"], ok["output"]
    assert not run_tests(unit.starter, unit.tests)["passed"]


@pytest.mark.parametrize("unit", QUIZ_UNITS, ids=lambda u: u.id)
def test_quizzes_are_well_formed(unit):
    assert len(unit.questions) >= 5
    for q in unit.questions:
        assert 0 <= q.answer < len(q.options) and len(set(q.options)) == len(q.options) and q.why


def test_ids_unique_python_first_then_barclays():
    ids = [u.id for p in PATHS for s in p.stages for u in s.units]
    assert len(ids) == len(set(ids))
    assert PATHS[0].id == "python" and len(PATHS[0].stages) == 10
    assert PATHS[1].id == "barclays" and len(PATHS[1].stages) == 12
    assert all(s.units for p in PATHS for s in p.stages)


def build_project(root, unit, code=None):
    """What the learner builds by hand for each code exercise."""
    folder, pkg = project.names(unit)
    p = root / folder
    (p / ".venv").mkdir(parents=True)
    (p / ".venv" / "pyvenv.cfg").write_text("home = /usr/bin\n")
    (p / ".gitignore").write_text(".venv/\n__pycache__/\n")
    deps = ", ".join(f'"{d}"' for d in project.dependencies(unit))
    (p / "pyproject.toml").write_text(f'[project]\nname = "{folder}"\nversion = "0.1.0"\nrequires-python = ">=3.12"\n'
                                      f'dependencies = [{deps}]\n\n[project.optional-dependencies]\ndev = ["pytest"]\n')
    (p / "README.md").write_text("Practice project for one SignalForge exercise. Run: pytest\n")
    (p / "src" / pkg).mkdir(parents=True)
    (p / "src" / pkg / "__init__.py").write_text("")
    (p / "src" / pkg / "core.py").write_text(unit.reference if code is None else code, encoding="utf-8")
    (p / "tests").mkdir()
    (p / "tests" / "test_core.py").write_text(project.project_tests(unit), encoding="utf-8")
    return p


def portal(tmp_path, **kw):
    return Portal(Store(tmp_path), projects_root=tmp_path / "learning", require_project=True, require_ship=False, **kw)


def finish_stage(app, stage):
    for u in stage.units:
        if u.kind == "lesson":
            app.lesson_done(u.id)
        elif u.kind == "code":
            assert app.run_code(u.id, u.reference)["passed"]
            build_project(app.projects_root, u)
            r = app.check_project(u.id)
            assert r["ok"], r
        elif u.kind == "quiz":
            app.submit_quiz(u.id, [q.answer for q in u.questions])
        elif u.kind == "task":
            app.save_task(u.id, [True] * len(u.items), "done")


def test_stages_unlock_in_order(tmp_path):
    app = portal(tmp_path)
    b1, b2 = BARCLAYS.stages[:2]
    assert app.stage_unlocked("barclays", "b1") and not app.stage_unlocked("barclays", "b2")
    with pytest.raises(PermissionError):
        app.unit_view(b2.units[0].id)
    finish_stage(app, b1)
    assert app.stage_done(b1) and app.stage_unlocked("barclays", "b2")
    assert next(p for p in app.overview()["paths"] if p["id"] == "barclays")["current"] == "b2"
    assert Store(tmp_path).data["portal"]["done"]      # persisted


def test_quiz_needs_the_pass_mark(tmp_path):
    app = portal(tmp_path)
    quiz = next(u for u in BARCLAYS.stages[0].units if u.kind == "quiz")
    wrong = [(q.answer + 1) % len(q.options) for q in quiz.questions]
    r = app.submit_quiz(quiz.id, wrong)
    assert r["score"] == 0 and not r["passed"] and not r["done"]
    assert app.submit_quiz(quiz.id, [q.answer for q in quiz.questions])["passed"]


def test_reference_needs_an_attempt_and_task_unticks(tmp_path):
    app = portal(tmp_path)
    code = next(u for u in BARCLAYS.stages[0].units if u.kind == "code")
    with pytest.raises(PermissionError):
        app.reference(code.id)
    app.run_code(code.id, code.starter)
    assert app.reference(code.id)["reference"] == code.reference
    for s in BARCLAYS.stages[:6]:
        finish_stage(app, s)
    task = next(u for u in BARCLAYS.stages[6].units if u.kind == "task")
    assert app.save_task(task.id, [True] * len(task.items), "")["done"]
    assert not app.save_task(task.id, [False] * len(task.items), "")["done"]


def test_tutor_never_sees_quiz_answers_or_unearned_reference(tmp_path):
    app = portal(tmp_path)
    quiz = next(u for u in BARCLAYS.stages[0].units if u.kind == "quiz")
    system = app.tutor_messages(quiz.id, "hint", "", [])[0]["content"]
    assert quiz.questions[0].text in system and not any(q.why in system for q in quiz.questions)
    code = next(u for u in BARCLAYS.stages[0].units if u.kind == "code")
    assert code.reference not in app.tutor_messages(code.id, "hint", "", [], code="x")[0]["content"]
    app.run_code(code.id, code.reference)
    assert code.reference in app.tutor_messages(code.id, "review", "", [])[0]["content"]


def test_maths_unit_completes_on_mastery_and_drill_on_a_solve(tmp_path):
    app = portal(tmp_path)
    maths = next(p for p in PATHS if p.id == "maths").stages[0].units[0]
    for _ in range(MASTERY_STREAK):
        pid = app.new_problem(maths.id)["pid"]
        prob = app.problems[pid]["problem"]
        app.check_problem(pid, [{"part": p.name, "value": str(p.answer), "unit": p.units[0]} for p in prob.parts])
    assert app.unit_done(maths)
    drill = next(p for p in PATHS if p.id == "course").stages[0].units[0]
    pid = app.new_problem(drill.id)["pid"]
    app.problem_solution(pid)                        # revealing doesn't count
    assert not app.unit_done(drill)
    pid = app.new_problem(drill.id)["pid"]
    prob = app.problems[pid]["problem"]
    r = app.check_problem(pid, [{"part": p.name, "value": str(p.answer), "unit": p.units[0]} for p in prob.parts])
    assert r["all_correct"] and r["done"]


def test_http_api(tmp_path):
    app = portal(tmp_path, chat_fn=lambda model, msgs: iter(["Use ", "a dict."]),
                 models_fn=lambda: {"ok": True, "models": ["m"], "default": "m"})
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(app))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    get = lambda p: json.loads(urllib.request.urlopen(base + p, timeout=10).read())  # noqa: E731

    def post(p, body):
        req = urllib.request.Request(base + p, json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.read().decode()

    try:
        assert "SignalForge" in urllib.request.urlopen(base + "/", timeout=5).read().decode()
        assert "7-day plan" in urllib.request.urlopen(base + "/docs/BARCLAYS_7_DAY_PLAN.md", timeout=5).read().decode()
        assert "/guides/units" in urllib.request.urlopen(base + "/", timeout=5).read().decode()
        assert "<html" in urllib.request.urlopen(base + "/guides/units", timeout=5).read().decode().lower()
        with pytest.raises(urllib.error.HTTPError):
            urllib.request.urlopen(base + "/guides/portal.py", timeout=5)
        assert [p["id"] for p in get("/api/overview")["paths"]][:2] == ["python", "barclays"]
        assert get("/api/unit?id=b1.rate")["starter"]
        with pytest.raises(urllib.error.HTTPError) as locked:
            get("/api/unit?id=b2.lesson")
        assert locked.value.code == 403
        assert json.loads(post("/api/code/run", {"unit": "b1.rate", "code": "def request_rate(a, b, s):\n    return (b - a) / s\n"}))["passed"]
        assert post("/api/tutor", {"unit": "b1.rate", "mode": "hint", "history": []}) == "Use a dict."
    finally:
        srv.shutdown()


@pytest.mark.parametrize("unit", PROJECT_UNITS, ids=lambda u: u.id)
def test_reference_project_passes_every_check(tmp_path, unit):
    build_project(tmp_path, unit)
    r = project.check(unit, tmp_path)
    assert r["ok"], (r["checks"], r["output"])


def test_project_check_names_what_is_missing(tmp_path):
    unit = UNITS["b1.rate"][2]
    assert [c["name"] for c in project.check(unit, tmp_path)["checks"]] == ["Project folder"]
    p = build_project(tmp_path, unit, code=unit.starter)
    (p / ".venv" / "pyvenv.cfg").unlink()
    (p / ".gitignore").write_text("__pycache__/\n")
    (p / "pyproject.toml").write_text('[project]\nname = "b1-rate"\n')
    failed = {c["name"]: c["detail"] for c in project.check(unit, tmp_path)["checks"] if not c["ok"]}
    assert set(failed) == {"Virtual environment", ".gitignore ignores the venv", "pyproject.toml", "Your tests pass",
                           "The exercise's tests pass on your core.py"}
    assert "requires-python" in failed["pyproject.toml"] and "pytest" in failed["pyproject.toml"]


def test_project_needs_declared_dependencies(tmp_path):
    unit = UNITS["b6.loop"][2]
    assert "langgraph" in project.dependencies(unit) and "solution" not in project.project_tests(unit)
    p = build_project(tmp_path, unit)
    (p / "pyproject.toml").write_text('[project]\nname = "x"\nrequires-python = ">=3.12"\n'
                                      '[project.optional-dependencies]\ndev = ["pytest"]\n')
    bad = [c for c in project.check(unit, tmp_path)["checks"] if not c["ok"]]
    assert [c["name"] for c in bad] == ["pyproject.toml"] and "langgraph" in bad[0]["detail"]


def test_editor_pass_alone_does_not_complete_the_unit(tmp_path):
    app = portal(tmp_path)
    unit = UNITS["b1.rate"][2]
    r = app.run_code(unit.id, unit.reference)
    assert r["passed"] and r["project_needed"] and not r["done"]
    build_project(app.projects_root, unit)
    assert app.check_project(unit.id)["done"]
    relaxed = Portal(Store(tmp_path / "other"), projects_root=tmp_path / "none", require_project=False,
                     require_ship=False)
    assert relaxed.run_code(unit.id, unit.reference)["done"]
