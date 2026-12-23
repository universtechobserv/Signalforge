import datetime as dt
import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from signalforge import dashboard
from signalforge.paths import PATHS
from signalforge.portal import Portal, make_handler
from signalforge.progress import MASTERY_STREAK, Store

TODAY = dt.date.today()


def app(tmp_path):
    return Portal(Store(tmp_path), models_fn=lambda: {"ok": True, "models": ["m"], "default": "m"},
                  projects_root=tmp_path / "learning", require_project=False, require_ship=False,
                  json_fn=lambda m, msgs: '{"structure": 2, "evidence": 1, "clarity": 1, "brevity": 1, "ownership": 1}')


def first_code(a):
    return next(u for s in PATHS[0].stages for u in s.units if u.kind == "code")


def test_empty_dashboard_has_every_area_and_no_mind_data(tmp_path):
    db = app(tmp_path).dashboard()
    assert [x["id"] for x in db["areas"]] == dashboard.AREA_IDS
    c = db["completion"]
    assert c["pct"] == 0 and c["streak"] == 0 and len(c["activity"]) == 28 and c["units"] > 100
    assert db["mind"]["trend"] == [] and db["mind"]["fear_now"] is None and not db["mind"]["checked_in_today"]


def test_completion_counts_real_work(tmp_path):
    a = app(tmp_path)
    u = first_code(a)
    assert a.run_code(u.id, u.reference)["passed"]
    for _ in range(MASTERY_STREAK):
        a.store.record_practice("percent", solved=True)
    a.prog["ship"][u.id] = {"container": TODAY.isoformat(), "container_diag": {"date": TODAY.isoformat(), "how": "x"},
                            "container_tries": 2}
    c = a.dashboard()["completion"]
    assert c["areas"]["python"]["value"] == 1 and "1 without the reference" in c["areas"]["python"]["detail"]
    assert c["areas"]["maths"]["value"] == 1
    assert c["areas"]["containers"]["value"] == 1 and c["diagnosis"]["container"] == {"right": 1, "tries": 2}
    assert c["streak"] == 1 and c["activity"][-1]["count"] >= 3
    assert c["pct"] > 0 and c["units_done"] >= 2


def test_checkin_tracks_fear_down_and_understanding_up(tmp_path):
    a = app(tmp_path)
    d1, d2 = TODAY - dt.timedelta(days=3), TODAY
    dashboard.save_checkin(a, {"k8s": {"u": 2, "f": 5}, "python": {"u": 2, "f": 4}}, day=d1)
    db = dashboard.save_checkin(a, {"k8s": {"u": 4, "f": 2}, "python": {"u": 3, "f": 3}}, note="whiteboard", day=d2)
    m = db["mind"]
    k8s = next(x for x in m["areas"] if x["id"] == "k8s")
    assert k8s["change_u"] == 2 and k8s["change_f"] == -3 and len(k8s["history"]) == 2
    assert m["fear_first"] == 88 and m["fear_now"] == 38 and m["fear_now"] < m["fear_first"]
    assert m["understanding_now"] > m["understanding_first"] and m["checkins"] == 2
    assert m["checked_in_today"] and m["today"]["note"] == "whiteboard"


def test_flags_proof_avoidance_and_overconfidence(tmp_path):
    a = app(tmp_path)
    for lid in ("percent", "rate", "units"):
        for _ in range(MASTERY_STREAK):
            a.store.record_practice(lid, solved=True)
    db = dashboard.save_checkin(a, {"maths": {"u": 2, "f": 5}, "k8s": {"u": 2, "f": 4}, "gcp": {"u": 5, "f": 1}})
    flags = {x["id"]: x["flag"] for x in db["mind"]["areas"]}
    mastered = db["completion"]["areas"]["maths"]["value"]
    assert mastered >= dashboard.PROOF and flags["maths"]["kind"] == "proof"
    assert flags["k8s"]["kind"] == "avoid" and "yet" in flags["k8s"]["text"]
    assert flags["gcp"]["kind"] == "ahead" and flags["python"] is None


def test_checkin_validation(tmp_path):
    a = app(tmp_path)
    with pytest.raises(ValueError):
        dashboard.save_checkin(a, {})
    with pytest.raises(ValueError):
        dashboard.save_checkin(a, {"k8s": {"u": 6, "f": 1}})
    dashboard.save_checkin(a, {"k8s": {"u": 3, "f": 3}, "nope": {"u": 1, "f": 1}})
    assert list(a.prog["mind"][TODAY.isoformat()]["ratings"]) == ["k8s"]


def test_interview_nerves_compare_early_and_recent(tmp_path):
    a = app(tmp_path)
    log = a.prog.setdefault("interview", {})
    for k in range(6):
        day = (TODAY - dt.timedelta(days=10 - k)).isoformat()
        fill = {"um": 4} if k < 3 else {}
        log[day] = {"questions": [], "answers": {"0": {"text": "x", "seconds": 60, "fillers": fill,
                                                       "score": {"total": 4 + k}}}}
    nv = a.dashboard()["mind"]["nerves"]
    assert nv["early"]["fillers"] == 4 and nv["recent"]["fillers"] == 0 and nv["recent"]["score"] > nv["early"]["score"]


def test_http_dashboard_and_checkin(tmp_path):
    a = app(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(a))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    try:
        assert "completion" in json.loads(urllib.request.urlopen(base + "/api/dashboard", timeout=10).read())
        req = urllib.request.Request(base + "/api/mind/checkin", json.dumps({"ratings": {"ai": {"u": 3, "f": 4}}}).encode(),
                                     {"Content-Type": "application/json"})
        out = json.loads(urllib.request.urlopen(req, timeout=10).read())
        assert out["mind"]["fear_now"] == 75
        bad = urllib.request.Request(base + "/api/mind/checkin", json.dumps({"ratings": {}}).encode(),
                                     {"Content-Type": "application/json"})
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(bad, timeout=10)
        assert e.value.code == 400
    finally:
        srv.shutdown()


def test_learning_map_flows_left_to_right_from_python_to_every_outcome(tmp_path):
    m = app(tmp_path).dashboard()["map"]
    nodes = {n["id"]: n for n in m["nodes"]}
    assert len(m["columns"]) == 6 and nodes["root"]["col"] == 0 and not nodes["root"]["parents"]
    for n in nodes.values():
        assert all(p in nodes and nodes[p]["col"] < n["col"] for p in n["parents"]), n["id"]
        assert n["id"] == "root" or n["parents"], f"{n['id']} isn't connected"
    kids = {}
    for n in nodes.values():
        for p in n["parents"]:
            kids.setdefault(p, []).append(n["id"])
    reach, todo = set(), ["root"]
    while todo:
        x = todo.pop()
        reach.add(x)
        todo += [k for k in kids.get(x, []) if k not in reach]
    assert reach == set(nodes)                                         # every node grows from Python first
    assert {n["id"] for n in nodes.values() if n["col"] == 5} == {"barclays", "j1", "j2", "j3"}
    assert nodes["root"]["next"]["unit"] == "p1.lesson" and nodes["root"]["status"] == "todo"


def test_learning_map_progress_moves(tmp_path):
    a = app(tmp_path)
    first = next(p for p in PATHS if p.id == "python").stages[0]
    for u in first.units:
        a.lesson_done(u.id) if u.kind == "lesson" else a.run_code(u.id, u.reference)
    root = next(n for n in a.dashboard()["map"]["nodes"] if n["id"] == "root")
    assert root["done"] == 1 and root["status"] == "started" and root["next"]["unit"] == "p2.lesson"
