"""The ship step: static checks, evidence, diagnosis grading, and how it gates a code exercise."""
import pytest

from signalforge import project, ship
from signalforge.paths import UNITS
from signalforge.portal import Portal
from signalforge.progress import Store
from signalforge.ship_levels import CONTAINER_FAULTS, LEVELS, level_of, module_level

from ship_fixture import build

B1 = UNITS["b1.rate"][2]


def portal(tmp_path, **kw):
    return Portal(Store(tmp_path / "data"), projects_root=tmp_path / "learning", require_project=True,
                  require_ship=True, **kw)


def fail_names(checks):
    return [c["name"] for c in checks if not c["ok"]]


def test_levels_follow_the_stages():
    assert sorted(LEVELS) == list(range(1, 13))
    assert level_of("b1.rate") == 1 and level_of("b10.topk") == 10 and level_of("y.p1.percent") == 1
    assert module_level(0) == 1 and module_level(14) == 12
    assert all(L["g_terms"] for L in LEVELS.values())


def test_a_good_level_one_to_three_project_passes_every_static_check(tmp_path):
    build(tmp_path, B1)
    for area, check in ship.CHECKS.items():
        assert not fail_names(check(B1, tmp_path)), area


def test_container_checks_name_the_problem(tmp_path):
    p = build(tmp_path, B1)
    (p / "Dockerfile").write_text('FROM python:latest\nRUN pip install .\nCMD python -m b1_rate.app\n')
    bad = fail_names(ship.check_container(B1, tmp_path))
    assert {"Base image pinned to a version", "Exposes 8080", "Exec-form CMD"} <= set(bad)


def test_checks_grow_with_the_level(tmp_path):
    unit = UNITS["b3.dataclass"][2]                  # level 3
    p = build(tmp_path, unit)
    (p / "Dockerfile").write_text((p / "Dockerfile").read_text().replace("USER 10001\n", ""))
    assert fail_names(ship.check_container(unit, tmp_path)) == ["Runs as a non-root user"]
    p1 = build(tmp_path / "level1", B1)                # the same Dockerfile is fine at level 1
    (p1 / "Dockerfile").write_text((p1 / "Dockerfile").read_text().replace("USER 10001\n", ""))
    assert fail_names(ship.check_container(B1, tmp_path / "level1")) == []


def test_k8s_checks_catch_selector_and_image_mistakes(tmp_path):
    p = build(tmp_path, B1)
    text = (p / "k8s" / "app.yaml").read_text()
    (p / "k8s" / "app.yaml").write_text(text.replace("selector: {app: b1-rate}", "selector: {app: other}")
                                        .replace("image: sf-b1-rate:dev", "image: sf-b1-rate:latest"))
    bad = fail_names(ship.check_k8s(B1, tmp_path))
    assert "Service selector matches the pods" in bad and "Image is sf-b1-rate:dev" in bad
    (p / "k8s" / "app.yaml").write_text("kind: [broken")
    assert fail_names(ship.check_k8s(B1, tmp_path))[0] == "Manifests in k8s/ parse"


def test_gcp_needs_four_sections_commands_and_the_levels_ideas(tmp_path):
    p = build(tmp_path, B1)
    (p / "deploy" / "GCP.md").write_text("# x\n\n## Networking\nIt is on the internet.\n")
    bad = fail_names(ship.check_gcp(B1, tmp_path))
    assert "## Networking" in bad and "## Access" in bad and "Real commands in the deployment steps" in bad
    assert "Explains: Artifact Registry" in bad
    unit = UNITS["b3.dataclass"][2]
    build(tmp_path, unit)
    names = [c["name"] for c in ship.check_gcp(unit, tmp_path)]
    assert "Explains: service account" in names and "Explains: Secret Manager" in names   # levels 1-3 apply
    assert "Explains: concurrency" not in names                                             # level 4 not yet


def test_diagnosis_is_graded_by_hash_without_storing_the_answer(tmp_path):
    data = tmp_path / "data"
    nonce = "abc"
    ship.write_evidence(B1, "container_break", {"digest": ship._digest(B1, "container", "port", nonce), "nonce": nonce}, data)
    raw = ship.evidence_path(B1, data).read_text()
    assert "port" not in raw.replace('"nonce"', "")
    assert ship.grade(B1, "container", "port", data) is True
    assert ship.grade(B1, "container", "oom", data) is False
    assert ship.grade(B1, "k8s", "port", data) is None
    assert set(ship.faults_for(B1, "container")) == set(CONTAINER_FAULTS)


def test_probe_fault_only_when_there_is_a_probe(tmp_path):
    p = build(tmp_path, B1)
    assert "probe" in ship.faults_for(B1, "k8s", tmp_path)
    (p / "k8s" / "app.yaml").write_text("\n".join(l for l in (p / "k8s" / "app.yaml").read_text().splitlines()
                                                  if "Probe" not in l))
    assert "probe" not in ship.faults_for(B1, "k8s", tmp_path)


def test_exercise_completes_only_after_code_project_and_all_three_ship_steps(tmp_path):
    app = portal(tmp_path)
    data = app.store.root
    assert app.run_code(B1.id, B1.reference)["passed"]
    build(app.projects_root, B1)
    r = app.check_project(B1.id)
    assert r["ok"] and r["ship_needed"] and not r["done"]

    # GCP needs only the explanation; containers and Kubernetes need a run and a diagnosis.
    assert app.ship_check(B1.id, "gcp")["ok"]
    c = app.ship_check(B1.id, "container")
    assert not c["ok"] and len(c["need"]) == 2 and not c["diagnosis"]["started"]
    ship.write_evidence(B1, "container", {"ok": True}, data)
    with pytest.raises(ValueError):
        app.ship_diagnose(B1.id, "container", "port", "docker logs said port 9000")   # no broken run yet
    ship.write_evidence(B1, "container_break", {"digest": ship._digest(B1, "container", "port", "n"), "nonce": "n"}, data)
    with pytest.raises(ValueError):
        app.ship_diagnose(B1.id, "container", "port", "logs")                         # say how you found it
    wrong = app.ship_diagnose(B1.id, "container", "oom", "docker inspect showed exit code 0")
    assert not wrong["correct"] and wrong["hint"] and not wrong["ok"]
    right = app.ship_diagnose(B1.id, "container", "port", "docker logs said listening on 9000")
    assert right["correct"] and right["ok"] and not right["done"]

    ship.write_evidence(B1, "k8s", {"ok": True}, data)
    ship.write_evidence(B1, "k8s_break", {"digest": ship._digest(B1, "k8s", "selector", "m"), "nonce": "m"}, data)
    done = app.ship_diagnose(B1.id, "k8s", "selector", "kubectl get endpoints showed <none>")
    assert done["ok"] and done["done"] and app.unit_done(B1)
    assert app.prog["ship"][B1.id]["container_tries"] == 2


def test_unit_view_and_tutor_carry_the_ship_step(tmp_path):
    app = portal(tmp_path)
    v = app.unit_view(B1.id)
    assert v["ship"]["level"] == 1 and [a["id"] for a in v["ship"]["areas"]] == ["container", "k8s", "gcp"]
    assert "make sf-break UNIT=b1.rate STEP=k8s" in v["ship"]["areas"][1]["break"]
    build(app.projects_root, B1)
    system = app.tutor_messages(B1.id, "review", "", [])[0]["content"]
    assert "PLATFORM_TRACK.md" in system and "## Deployment steps" in system


def test_ai_module_checkpoints_carry_the_three(tmp_path):
    items = UNITS["a.m7.checkpoint"][2].items
    assert [i.split(" ")[0] for i in items[-3:]] == ["Containers", "Kubernetes", "Google"]


def test_project_names_and_image(tmp_path):
    assert ship.image_name(B1) == "sf-b1-rate:dev" and project.names(B1) == ("b1-rate", "b1_rate")
