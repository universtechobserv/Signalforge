import contextlib
import io
import json
import math
import re
from types import SimpleNamespace

import pytest

from signalforge import calc, curriculum, drill
from signalforge.exercises import FAMILIES, Exercise, generate
from signalforge.grading import canon, check_part
from signalforge.progress import Store
from signalforge.tools import TOOLS, Toolbox, calculate, validate
from signalforge.tutor import Tutor, system_prompt

FLOAT = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


# ---------------------------------------------------------------- reference maths
def test_first_exercise_numbers_match_the_instruction_file():
    ex = generate("rates_errors_queue", 1, seed=1, variant="first")
    got = {p.name: p.answer for p in ex.parts}
    assert got == pytest.approx({"request_rate": 120, "error_pct": 0.5, "queue_growth": 12})
    assert "120,000 -> 156,000" in ex.public()["scenario"]


def test_counter_increase_and_histogram_quantile():
    assert calc.counter_increase([100, 160, 40, 90]) == 150
    assert calc.histogram_quantile(0.95, [(0.1, 50), (0.25, 90), (0.5, 100), (math.inf, 100)]) == pytest.approx(0.375)
    assert calc.histogram_quantile(0.99, [(0.1, 50), (math.inf, 100)]) == 0.1   # lands in +Inf: last finite bound


def test_queueing_and_probability():
    assert calc.mm1(80, 100) == pytest.approx((0.8, 0.05, 4.0))
    assert calc.bayes_posterior(0.01, 0.9, 0.05) == pytest.approx(0.009 / (0.009 + 0.0495))
    assert calc.expected_attempts(0.5, 2) == pytest.approx(1.75)
    assert calc.drain_time(100, 5, 5) == math.inf


# ---------------------------------------------------------------- every family, many seeds
@pytest.mark.parametrize("family", sorted(FAMILIES))
def test_every_family_is_self_consistent(family):
    for seed in range(1, 41):
        for d in (1, 2, 3):
            ex = generate(family, d, seed=seed)
            assert ex.parts and ex.steps and ex.code
            for p in ex.parts:
                assert math.isfinite(p.answer), (family, seed, d, p.name)
                res = check_part(p.answer, p.units[0], p.answer, p.units, p.rel_tol, p.abs_tol)
                assert res.correct and res.unit_ok, (family, p.name, res)
            # the solution's own Python must print every answer: an independent check on the key
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                exec(ex.code, {})   # noqa: S102 - our own generated code
            printed = [float(x) for x in FLOAT.findall(buf.getvalue())]
            for p in ex.parts:
                assert any(math.isclose(v, p.answer, rel_tol=1e-6, abs_tol=1e-9) for v in printed), \
                    (family, seed, d, p.name, p.answer, buf.getvalue())
            assert Exercise.from_dict(json.loads(json.dumps(ex.to_dict()))).parts == ex.parts


def test_public_view_hides_the_key():
    ex = generate("kafka_lag", 2, seed=7)
    pub = ex.public()
    assert "SYNTHETIC" in pub["scenario"]
    assert all(set(q) == {"part", "ask"} for q in pub["questions"])


# ---------------------------------------------------------------- grading
@pytest.mark.parametrize("raw,want", [("requests per second", "req/s"), ("rps", "req/s"), ("Messages/sec", "msg/s"),
                                      ("minutes", "min"), ("percent", "%"), ("x", ""), ("GB / day", "GB/day"),
                                      ("samples/s", "sample/s"), ("Mbps", "Mbps")])
def test_unit_canonicalisation(raw, want):
    assert canon(raw) == want


def test_grading_catches_classic_slips():
    assert check_part(2, "min", 120, ("s",)).correct                       # converted
    assert check_part(7200, "req/min", 120, ("req/s",)).correct           # rate denominator converted
    slip = check_part(7200, "req/s", 120, ("req/s",))
    assert not slip.correct and "×60" in slip.note
    pct = check_part(0.005, "", 0.5, ("%",))
    assert not pct.correct and not pct.unit_ok and "÷100" in pct.note
    assert not check_part(120, "msg/s", 120, ("req/s",)).unit_ok           # different things per second
    assert not check_part(120, "", 120, ("req/s",)).unit_ok                # units missing
    assert check_part(6, "", 6, ("consumer", "")).unit_ok                  # bare count is fine


# ---------------------------------------------------------------- curriculum and progress
def test_curriculum_covers_90_sessions_with_valid_families():
    sessions = curriculum.all_sessions()
    assert [s.number for s in sessions] == list(range(1, 91))
    assert [s.number for s in sessions if s.assessment] == list(range(5, 91, 5))
    assert all(f in FAMILIES for s in sessions for f in s.families)
    assert [s.phase for s in (sessions[20], sessions[21], sessions[62], sessions[63])] == [1, 2, 3, 4]


def test_weak_scores_schedule_spaced_reviews(tmp_path):
    store = Store(tmp_path)
    out = store.record(3, "CPU utilisation vs saturation", 2, "confused U with saturation", "derive U", "session 4")
    assert out["reviews_scheduled_for_sessions"] == [4, 6, 10, 17]
    assert [r["id"] for r in store.due_reviews(4)] == ["R3-1"]
    store.record(4, "Threads", 4, "", "", "", reviews_completed=["R3-1"])
    assert store.due_reviews(4) == [] and store.next_session() == 5
    md = (tmp_path / "PROGRESS.md").read_text(encoding="utf-8")
    assert "| 3 | CPU utilisation vs saturation | 2 |" in md and "Session 6:" in md


# ---------------------------------------------------------------- tools
def test_check_answer_withholds_the_key_until_earned(tmp_path):
    tb = Toolbox(Store(tmp_path))
    eid = json.loads(tb.run("new_exercise", {"family": "rates_errors_queue", "difficulty": 1, "variant": "first"})[0])[
        "exercise_id"]
    wrong = {"exercise_id": eid, "answers": [{"part": "request_rate", "value": 7200, "unit": "req/s"}]}
    res = json.loads(tb.run("check_answer", wrong)[0])["results"][0]
    assert not res["correct"] and "expected" not in res and "×60" in res["note"]
    right = {"exercise_id": eid, "answers": [{"part": "request_rate", "value": 120, "unit": "req/s"},
                                             {"part": "error_pct", "value": 0.5, "unit": "%"},
                                             {"part": "queue_growth", "value": 12, "unit": "items/s"}]}
    out = json.loads(tb.run("check_answer", right)[0])
    assert out["all_correct"] and out["results"][0]["expected"]["value"] == 120


def test_reveal_needs_an_attempt_or_a_request(tmp_path):
    tb = Toolbox(Store(tmp_path))
    eid = json.loads(tb.run("new_exercise", {"family": "mm1", "difficulty": 1})[0])["exercise_id"]
    msg, err = tb.run("reveal_solution", {"exercise_id": eid, "learner_requested": False})
    assert err and "attempted" in msg
    sol = json.loads(tb.run("reveal_solution", {"exercise_id": eid, "learner_requested": True})[0])
    assert sol["derivation"] and sol["python_verification"] and sol["transfer_problem"]["exercise_id"] != eid


def test_tool_inputs_are_validated(tmp_path):
    tb = Toolbox(Store(tmp_path))
    msg, err = tb.run("new_exercise", {"family": "nope", "difficulty": 1})
    assert err and "INVALID_INPUT" in msg
    assert validate(TOOLS[3]["input_schema"], {"exercise_id": "x", "answers": [{"part": "a", "value": "1", "unit": ""}]})
    assert all(t["eager_input_streaming"] for t in TOOLS)


def test_calculator_is_safe_and_exact():
    assert calculate("(156000 - 120000) / 300") == 120
    assert calculate("ceil(log(2) / log(1.02))") == 36
    assert calculate("min(3, 2) + 2^3") == 10
    for bad in ("__import__('os')", "open('x')", "2 ** 10000", "[1, 2]"):
        with pytest.raises(Exception):
            calculate(bad)


def test_promql_results_are_labelled_live(tmp_path):
    seen = {}

    def fetch(url):
        seen["url"] = url
        return {"data": {"resultType": "vector", "result": [{"metric": {"job": "x"}, "value": [1, "1"]}]}}

    out = Toolbox(Store(tmp_path), prom_url="http://p:9090", fetch=fetch).promql_query("up")
    assert out["source"].startswith("LIVE") and seen["url"].startswith("http://p:9090/api/v1/query?")


def test_lab_tests_run_against_the_learners_code(tmp_path):
    lab = tmp_path / "lab"
    lab.mkdir()
    (lab / "test_x.py").write_text("def test_ok():\n    assert 1 + 1 == 2\n")
    out = Toolbox(Store(tmp_path)).run_lab_tests()
    assert out["exit_code"] == 0 and "1 passed" in out["summary"]


# ---------------------------------------------------------------- the agent loop
def _block(**kw):
    return SimpleNamespace(**kw)


class FakeClient:
    """Scripted responses through the same SDK surface the tutor uses: client.beta.messages.stream()."""

    def __init__(self, responses):
        self.responses, self.requests = list(responses), []
        self.beta = SimpleNamespace(messages=SimpleNamespace(stream=self._stream))

    def _stream(self, **kw):
        self.requests.append({**kw, "messages": list(kw["messages"])})
        resp = self.responses.pop(0)
        texts = [b.text for b in resp.content if b.type == "text"]

        class _S:
            text_stream = iter(texts)

            def __enter__(s):
                return s

            def __exit__(s, *a):
                return False

            def get_final_message(s):
                return resp

        return _S()


def test_tutor_runs_tools_then_hands_back_the_turn(tmp_path):
    first = SimpleNamespace(stop_reason="tool_use", content=[
        _block(type="text", text="Let me load your state."),
        _block(type="tool_use", id="t1", name="get_learner_state", input={}),
        _block(type="tool_use", id="t2", name="calculate", input={"expression": "36000/300"})])
    final = SimpleNamespace(stop_reason="end_turn", content=[_block(type="text", text=" Session 1. Derive the rate.")])
    client = FakeClient([first, final])
    out = []
    tutor = Tutor(client, Toolbox(Store(tmp_path)), write=out.append, system="sys")
    reply = tutor.send("Start SignalForge")
    assert reply == "Let me load your state. Session 1. Derive the rate."
    req = client.requests[1]
    results = req["messages"][-1]["content"]
    assert [r["tool_use_id"] for r in results] == ["t1", "t2"]                 # both results in one user turn
    assert json.loads(results[1]["content"])["result"] == 120
    assert req["model"] == "claude-opus-5-5" and req["thinking"] == {"type": "adaptive"}
    assert req["fallbacks"] == "default" and req["cache_control"] == {"type": "ephemeral"}
    assert "  [calculate]\n" in "".join(out)


def test_tutor_rolls_back_a_refused_turn(tmp_path):
    from signalforge.tutor import Refused
    refused = SimpleNamespace(stop_reason="refusal", content=[], stop_details=SimpleNamespace(explanation="no"))
    tutor = Tutor(FakeClient([refused]), Toolbox(Store(tmp_path)), write=lambda s: None, system="sys")
    with pytest.raises(Refused):
        tutor.send("hi")
    assert tutor.messages == []


def test_system_prompt_includes_the_learners_file_verbatim():
    sp = system_prompt()
    assert "Make me think first" in sp and "record_session_result" in sp


# ---------------------------------------------------------------- offline drill
def test_drill_scores_numbers_and_caps_at_three(tmp_path):
    answers = iter(["120 req/s", "0.5 %", "12 items/s", "queue snapshots can't separate ingress from egress", "n", "y"])
    lines = []
    res = drill.run(Store(tmp_path), session=1, ask=lambda _: next(answers), out=lines.append)
    assert res == {"session": 1, "score": 3, "logged": True}
    assert "PROGRESS.md" in lines[-1]
