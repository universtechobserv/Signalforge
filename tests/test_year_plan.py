import datetime as dt
import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from signalforge import interview, yearplan
from signalforge.paths import PATHS, UNITS
from signalforge.portal import Portal, make_handler
from signalforge.progress import MASTERY_STREAK, Store

BY_ID = {p.id: p for p in PATHS}
MONDAY = dt.date(2026, 12, 14)          # week 2, not a sprint day

BANK = """## 5. Question bank
### A. Stories about me
1. Walk me through your career.
2. Biggest programme you led?
3. A failure?
### B. Observability
1. Explain OpenTelemetry.
2. Kafka in front of Splunk?
3. Cardinality at scale?
### H. AI
1. What is a token?
2. RAG vs fine-tuning?
### I. Talker drills
1. Elevator pitch.
2. Three questions for them.
### C. SRE
1. Error budgets?
2. SLO vs SLA?
### D. AIOps
1. Classic vs agentic AIOps?
2. When should an agent act alone?
### E. Design
1. Design a telemetry pipeline.
2. Design an alerting system.

## 6. Ready-made answer anchors
- **18+ years** in observability.
- **MTTR down 80%**.
"""


def app(tmp_path, **kw):
    kw.setdefault("json_fn", lambda model, msgs: '{"structure": 3, "evidence": 2, "clarity": 2, "brevity": 2, '
                                                 '"ownership": 1, "fix": "Lead with the number."}')
    return Portal(Store(tmp_path), models_fn=lambda: {"ok": True, "models": ["m"], "default": "m"},
                  projects_root=tmp_path / "learning", require_project=False, require_ship=False, bank_text=BANK, **kw)


def master(a, lesson_id):
    for _ in range(MASTERY_STREAK):
        a.store.record_practice(lesson_id, solved=True)


def finish(a, stage):
    for u in stage.units:
        if u.kind == "lesson":
            a.lesson_done(u.id)
        elif u.kind == "code":
            assert a.run_code(u.id, u.reference)["passed"]
        elif u.kind == "quiz":
            a.submit_quiz(u.id, [q.answer for q in u.questions])
        elif u.kind == "task":
            a.save_task(u.id, [True] * len(u.items), "")
        elif u.kind == "maths":
            master(a, u.ref)


def test_plan_files_become_two_paths():
    ym, ai = BY_ID["yearmaths"], BY_ID["aibuild"]
    assert [s.id for s in ym.stages] == [f"y{n}" for n in range(11)]
    assert [s.id for s in ai.stages] == [f"a{n}" for n in range(15)]
    assert ym.stages[0].weeks == (1, 1) and ym.stages[-1].weeks[1] == 52 and ai.stages[-1].weeks == (45, 52)
    assert all(s.units[0].body and s.units[-1].items for s in ym.stages + ai.stages)
    assert any("sf-autostart-install" in i for i in ym.stages[0].units[-1].items)


def test_shared_maths_practice_counts_in_both_paths(tmp_path):
    a = app(tmp_path)
    master(a, "percent")
    assert a.unit_done(UNITS["y.p1.percent"][2]) and a.unit_done(UNITS["m.percent"][2])


def test_barclays_stage_passes_the_ai_module_it_teaches(tmp_path):
    a = app(tmp_path)
    m4 = next(s for s in BY_ID["aibuild"].stages if s.id == "a4")
    assert m4.credit == ["b10"] and not a.stage_done(m4)
    for s in BY_ID["barclays"].stages[:10]:
        finish(a, s)
    assert a.stage_done(m4)
    a4 = next(s for p in a.overview()["paths"] if p["id"] == "aibuild" for s in p["stages"] if s["id"] == "a4")
    assert a4["credited"] and a4["done"]


def test_weeks_timetable_and_sprint():
    assert yearplan.week_of(dt.date(2026, 12, 6)) == 0
    assert yearplan.week_of(dt.date(2026, 12, 7)) == 1 and yearplan.week_of(dt.date(2026, 12, 14)) == 2
    assert yearplan.timetable(dt.date(2026, 12, 9))[0] == "December sprint day"
    assert yearplan.timetable(MONDAY)[0] == "Weekday"
    assert yearplan.timetable(dt.date(2027, 1, 9))[0] == "Saturday"
    assert yearplan.timetable(dt.date(2027, 1, 10))[0] == "Sunday"


def test_pace_ahead_on_track_behind(tmp_path):
    a = app(tmp_path)
    assert yearplan.pace(a, "aibuild", 1)["status"] == "ontrack"
    assert yearplan.pace(a, "aibuild", 5)["status"] == "behind"           # M0 ended in week 2
    finish(a, BY_ID["aibuild"].stages[0])
    finish(a, BY_ID["aibuild"].stages[1])
    p = yearplan.pace(a, "aibuild", 1)
    assert p["status"] == "ahead" and p["weeks"] == 5                     # on M2 (week 6) in week 1


def test_today_combines_both_plans(tmp_path):
    t = app(tmp_path).today()
    assert {"maths", "ai", "interview"} <= {r["slot"] for r in t["rows"]}
    ai = next(r for r in t["rows"] if r["slot"] == "ai")
    assert [u["path"] for u in ai["units"]] == ["barclays", "aibuild"]      # Barclays first while it runs
    assert t["barclays"]["day"] == 1 and t["barclays"]["credits"]["b10"] == ["M4"]
    assert [g["id"] for g in t["gates"]] == ["step0", "j1", "j2", "j3"]


def test_gates_need_stages_ticks_and_mocks(tmp_path):
    a = app(tmp_path)
    j1 = yearplan.gates(a, 1, 0)[1]
    assert j1["stages_total"] == 12 and not j1["passed"]
    a.save_gate("j1", [True, True, True])
    assert yearplan.gates(a, 1, 0)[1]["ticked"] == [True, True, True]
    assert yearplan.gates(a, 1, 0)[2]["mocks"] == 10
    with pytest.raises(KeyError):
        a.save_gate("nope", [])


def test_bank_and_anchors_parse():
    banks, anchors = interview.load_bank(BANK)
    assert list(banks) == ["A", "B", "H", "I", "C", "D", "E"] and len(banks["A"]["questions"]) == 3
    assert anchors == ["**18+ years** in observability.", "**MTTR down 80%**."]
    real, real_anchors = interview.load_bank()                   # the real INTERVIEW_PRACTICE.md
    assert len(real) == 9 and sum(len(b["questions"]) for b in real.values()) >= 80 and len(real_anchors) >= 8


def test_daily_pick_follows_the_pattern_and_avoids_repeats(tmp_path):
    a = app(tmp_path)
    day = a.interview_day(MONDAY)
    qs = day["questions"]
    assert [q["id"][0] for q in qs] == ["A", "B", "B", "H", "I"] and qs[-1]["seconds"] == 60
    assert a.interview_day(MONDAY)["questions"] == qs                # stable for the day
    nxt = a.interview_day(MONDAY + dt.timedelta(days=1))["questions"]
    assert nxt[0]["id"] != qs[0]["id"]                                # A-bank story not repeated next day


def test_sunday_mock_uses_weakest_banks(tmp_path):
    a = app(tmp_path, json_fn=lambda m, msgs: '{"structure": 0, "evidence": 0, "clarity": 1, "brevity": 1, "ownership": 0}')
    day = a.interview_day(MONDAY)
    a.interview_score(1, "OTel is a standard.", 30, day=MONDAY)        # a weak B answer
    sun = a.interview_day(dt.date(2026, 12, 20))
    assert sun["sunday"] and len(sun["questions"]) == 5 and sun["questions"][0]["id"][0] == "B"
    assert all(q["slot"] == "Mock interview" for q in sun["questions"]) and day["questions"]


def test_score_is_clamped_and_brevity_capped(tmp_path):
    a = app(tmp_path, json_fn=lambda m, msgs: 'Sure! {"structure": 9, "evidence": 2, "clarity": "2", "brevity": 2, '
                                              '"ownership": 1, "fix": "Answer first."}')
    a.interview_day(MONDAY)
    r = a.interview_score(0, "Basically we, you know, cut MTTR by 80%.", 200, day=MONDAY)
    sc = r["answer"]["score"]
    assert sc["structure"] == 3 and sc["brevity"] == 1 and sc["total"] == 9 and sc["fix"] == "Answer first."
    assert r["answer"]["fillers"] == {"basically": 1, "you know": 1}
    assert r["stats"]["today_done"] == 1 and r["stats"]["today_avg"] == 9 and r["stats"]["target"] == 7


def test_score_without_ollama_still_saves_the_answer(tmp_path):
    def down(model, msgs):
        raise OSError("connection refused")
    a = app(tmp_path, json_fn=down)
    a.interview_day(MONDAY)
    r = a.interview_score(0, "My answer.", 60, day=MONDAY)
    assert "error" in r["answer"] and a.prog["interview"][MONDAY.isoformat()]["answers"]["0"]["text"] == "My answer."
    with pytest.raises(ValueError):
        a.interview_score(0, "  ", 10, day=MONDAY)


def test_http_today_interview_and_plan_docs(tmp_path):
    a = app(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(a))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    get = lambda p: json.loads(urllib.request.urlopen(base + p, timeout=10).read())  # noqa: E731
    try:
        assert get("/api/today")["kind"] and len(get("/api/interview")["questions"]) == 5
        req = urllib.request.Request(base + "/api/interview/score", json.dumps({"index": 0, "answer": "x", "seconds": 5}).encode(),
                                     {"Content-Type": "application/json"})
        assert json.loads(urllib.request.urlopen(req, timeout=10).read())["answer"]["score"]["total"] == 10
        assert "52 weeks" in urllib.request.urlopen(base + "/docs/LEARNING_PLAN.md", timeout=5).read().decode()
        ov = get("/api/overview")
        assert [p["id"] for p in ov["paths"]] == ["python", "barclays", "yearmaths", "aibuild", "maths", "course"]
    finally:
        srv.shutdown()
