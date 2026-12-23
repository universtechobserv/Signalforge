import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from signalforge.paths import PATHS, UNITS
from signalforge.paths.python_first import CHAPTERS, EXERCISES
from signalforge.portal import Portal, make_handler
from signalforge.progress import Store
from signalforge.runner import run_tests

BY_ID = {p.id: p for p in PATHS}


def app(tmp_path, **kw):
    kw.setdefault("require_project", False)
    kw.setdefault("require_ship", False)
    return Portal(Store(tmp_path), models_fn=lambda: {"ok": True, "models": ["m"], "default": "m"},
                  projects_root=tmp_path / "learning", **kw)


def finish(a, unit_ids):
    for uid in unit_ids:
        u = UNITS[uid][2]
        if u.kind == "lesson":
            a.lesson_done(uid)
        elif u.kind == "code":
            assert a.run_code(uid, u.reference)["passed"], uid
        elif u.kind == "quiz":
            a.submit_quiz(uid, [q.answer for q in u.questions])
        elif u.kind == "task":
            a.save_task(uid, [True] * len(u.items), "")


def python_units():
    return [u.id for s in BY_ID["python"].stages for u in s.units]


@pytest.mark.parametrize("u", EXERCISES, ids=lambda u: u.id)
def test_reference_passes_and_starter_fails(u):
    good = run_tests(u.reference, u.tests)
    assert good["passed"], good["output"]
    assert not run_tests(u.starter, u.tests)["passed"]


def test_ten_chapters_follow_the_course():
    py = BY_ID["python"]
    assert PATHS[0] is py and [s.id for s in py.stages] == [f"p{n}" for n in range(1, 11)]
    assert all(s.units[0].kind == "lesson" and any(u.kind == "code" for u in s.units) for s in py.stages)
    modules = [int(lesson.split("Module ")[1][0]) for _, _, lesson, _ in CHAPTERS]
    assert modules == [1, 1, 1, 1, 2, 2, 2, 3, 3, 4]            # AI Python for Beginners, in order
    assert [u.id for u in EXERCISES if u.steps] == ["p9.calculator"]   # the first real project


def test_route_starts_with_python_and_orders_the_sections(tmp_path):
    r = app(tmp_path).route()
    assert r["next"]["unit"] == "p1.lesson" and r["next"]["position"] == 1 and r["done"] == 0
    assert [s["id"] for s in r["sections"]][:4] == ["python", "gate", "b12", "barclays"]
    steps = [x["unit"] for s in r["sections"] for x in s["steps"]]
    assert len(steps) == len(set(steps)) == r["total"]                 # every step once
    assert steps[:len(python_units())] == python_units()
    assert steps.index("p10.ai") < steps.index("y.p0.checkpoint") < steps.index("b1.lesson")
    assert sum(x["kind"] == "maths" for x in r["sections"][3]["steps"]) == 10   # one maths practice per B3-B12


def test_chapters_unlock_in_order_and_skip_project_and_ship(tmp_path):
    a = app(tmp_path, require_project=True, require_ship=True)
    assert not a.stage_unlocked("python", "p2")
    first = [u.id for s in BY_ID["python"].stages[:8] for u in s.units]
    finish(a, first)
    assert a.stage_unlocked("python", "p9") and a.route()["next"]["unit"] == "p9.lesson"
    assert not a.unit_view("p7.calculator")["project"]["required"]
    assert not a.unit_view("p7.calculator")["ship"]["required"]


def test_chapter_9_needs_a_project_but_not_a_container(tmp_path):
    a = app(tmp_path, require_project=True, require_ship=True)
    finish(a, [u.id for s in BY_ID["python"].stages[:8] for u in s.units] + ["p9.lesson"])
    v = a.unit_view("p9.calculator")
    assert v["project"]["required"] and not v["ship"]["required"]
    r = a.run_code("p9.calculator", UNITS["p9.calculator"][2].reference)
    assert r["passed"] and not r["done"] and r["project_needed"]


def test_route_skips_stages_passed_by_test_out(tmp_path):
    a = app(tmp_path)
    for sid in ("b1", "b2", "b3", "b4", "b5"):
        finish(a, [u.id for u in next(s for s in BY_ID["barclays"].stages if s.id == sid).units])
    a2 = next(s for s in a.route()["sections"] if s["id"] == "aibuild.a2")
    assert a2["done"] == a2["total"] == 2                               # M2 passed through B4 + B5


def test_http_route(tmp_path):
    a = app(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(a))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        r = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{srv.server_port}/api/route", timeout=10).read())
        assert r["next"]["unit"] == "p1.lesson"
    finally:
        srv.shutdown()
