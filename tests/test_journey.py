import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer

from signalforge import journey
from signalforge.paths import PATHS
from signalforge.portal import Portal, make_handler
from signalforge.progress import Store

STAGES = {s.id: s for p in PATHS for s in p.stages}


def app(tmp_path):
    return Portal(Store(tmp_path), models_fn=lambda: {"ok": True, "models": ["m"], "default": "m"},
                  projects_root=tmp_path / "learning", require_project=False, require_ship=False)


def finish(a, sid):
    for u in STAGES[sid].units:
        a.lesson_done(u.id) if u.kind == "lesson" else a.run_code(u.id, u.reference)


def test_every_era_points_at_real_stages_and_every_ai_module_is_covered():
    used = {sid for *_, sids in journey.ERAS for sid in sids}
    assert used <= set(STAGES)
    ai = {s.id for p in PATHS if p.id == "aibuild" for s in p.stages}
    assert ai <= used                                         # M0-M14 each complete some era
    assert {f"p{i}" for i in range(1, 11)} <= used            # the Python chapters are the base
    assert journey.ERAS[0][0] == "base" and journey.ERAS[-1][0] == "finetune"


def test_fresh_start_is_at_the_base_with_the_first_python_step(tmp_path):
    j = app(tmp_path).journey()
    assert j["here"] == "base" and j["next"]["unit"] == "p1.lesson" and j["eras_done"] == 0
    assert all(e["status"] == "todo" for e in j["eras"])


def test_progress_shows_up_and_moves_you_here(tmp_path):
    a = app(tmp_path)
    finish(a, "p1")
    base = a.journey()["eras"][0]
    assert base["done"] == 1 and base["status"] == "started"
    assert a.journey()["next"]["unit"] == "p2.lesson"


def test_http_journey(tmp_path):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(app(tmp_path)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        j = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{srv.server_port}/api/journey", timeout=10).read())
        assert len(j["eras"]) == len(journey.ERAS) and j["here"] == "base"
    finally:
        srv.shutdown()


def test_deep_dive_ontology_is_listed_served_and_linked_to_real_eras(tmp_path):
    import pytest
    a = app(tmp_path)
    j = a.journey()
    era_ids = {e["id"] for e in j["eras"]}
    assert j["deep_dives"] and all(set(d["eras"]) <= era_ids for d in j["deep_dives"])
    x = a.explainer("ontology")
    assert x["title"].startswith("Ontology") and "## 1." in x["text"] and "OpenTelemetry" in x["text"]
    with pytest.raises(KeyError):
        a.explainer("../portal")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(a))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        base = f"http://127.0.0.1:{srv.server_port}/api/explainer?id="
        assert json.loads(urllib.request.urlopen(base + "ontology", timeout=10).read())["id"] == "ontology"
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(base + "nope", timeout=10)
        assert e.value.code == 404
    finally:
        srv.shutdown()
