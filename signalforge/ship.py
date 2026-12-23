"""Ship each exercise: containers, Kubernetes and Google Cloud (PLATFORM_TRACK.md).

Two halves:
- Static checks (`check_*`) read the learner's files: Dockerfile, k8s/*.yaml, deploy/GCP.md. The portal runs these.
- The host runner (`run_ship`, `run_break`, `run_clean`) builds and runs the image with Docker, deploys it to the
  lab's kind cluster, and starts deliberately broken copies to diagnose. It runs on the host (make sf-ship), because
  the portal's container has no Docker socket, on purpose: giving it one would give it root on the machine.

The runner writes evidence to data/ship/<unit>.json; the portal reads it. Which fault was injected is stored only as a
salted hash, so the portal can grade a diagnosis without the answer being on screen.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import random
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from .paths.model import Unit
from .project import ROOT as PROJECTS, names
from .ship_levels import CONTAINER_FAULTS, GCP_SECTIONS, K8S_FAULTS, LEVELS, level_of

REQUIRED = os.getenv("SIGNALFORGE_SHIP_STEP", "1") != "0"
CLUSTER = os.getenv("SIGNALFORGE_KIND_CLUSTER", "ai-sre-lab")
NS, BREAK_NS = "learn", "learn-break"
DATA = Path(os.getenv("SIGNALFORGE_HOME") or Path(__file__).resolve().parents[1] / "data")
AREAS = ("container", "k8s", "gcp")

try:
    import yaml
except ImportError:          # pragma: no cover - the portal image and the venv both have PyYAML
    yaml = None


def image_name(u: Unit) -> str:
    return f"sf-{names(u)[0]}:dev"


def _read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _check(checks: list, name: str, ok: bool, fix: str, level: int = 1) -> None:
    checks.append({"name": name, "ok": bool(ok), "detail": "" if ok else fix, "level": level})


# ------------------------------------------------------------------ static checks: containers
def check_container(u: Unit, root: Path = PROJECTS) -> list[dict]:
    folder, pkg = names(u)
    p, lv, c = root / folder, level_of(u.id), []
    df = _read(p / "Dockerfile")
    lines = [ln.strip() for ln in df.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    froms = [ln for ln in lines if ln.upper().startswith("FROM ")]
    app = _read(p / "src" / pkg / "app.py")
    _check(c, "Dockerfile", bool(df), f"create {folder}/Dockerfile")
    _check(c, "App entry point src/%s/app.py" % pkg, all(k in app for k in ("SERVICE_NAME", "/healthz", "PORT")),
           "app.py must read SERVICE_NAME and PORT from the environment and answer GET /healthz (see PLATFORM_TRACK.md)")
    if not df:
        return c
    base = froms[-1].split()[-1] if froms else ""
    _check(c, "Base image pinned to a version", bool(base) and (":" in base or "@" in base) and not base.endswith(":latest"),
           "use a versioned base such as python:3.12-slim, never :latest")
    _check(c, "Installs the project", "pip install" in df, "RUN pip install --no-cache-dir .")
    _check(c, "Exposes 8080", re.search(r"^EXPOSE\s+8080\b", df, re.M) is not None, "EXPOSE 8080")
    _check(c, "Exec-form CMD", re.search(r"^(CMD|ENTRYPOINT)\s+\[", df, re.M) is not None,
           f'CMD ["python", "-m", "{pkg}.app"]: the JSON form, so Python is PID 1 and gets signals')
    if lv >= 2:
        _check(c, ".dockerignore keeps .venv out", ".venv" in _read(p / ".dockerignore"),
               "add a .dockerignore with .venv/ (and __pycache__/, .pytest_cache/)", 2)
        i_py = next((i for i, ln in enumerate(lines) if ln.upper().startswith("COPY") and "pyproject.toml" in ln), None)
        i_src = next((i for i, ln in enumerate(lines) if ln.upper().startswith("COPY") and re.search(r"\bsrc\b", ln)), None)
        _check(c, "pyproject.toml copied before src (layer cache)", i_py is not None and i_src is not None and i_py < i_src,
               "COPY pyproject.toml first, then COPY src: a code change then doesn't redo the dependency layers", 2)
    if lv >= 3:
        users = re.findall(r"^USER\s+(\S+)", df, re.M)
        _check(c, "Runs as a non-root user", bool(users) and users[-1].split(":")[0] not in ("root", "0"),
               "add USER 10001 (or a named user) after installing", 3)
    if lv >= 4:
        _check(c, "HEALTHCHECK", re.search(r"^HEALTHCHECK\b", df, re.M) is not None,
               "add a HEALTHCHECK that calls /healthz (python -c with urllib works without curl)", 4)
    if lv >= 5:
        leaked = re.findall(r"^(?:ENV|ARG)\s+\S*(?:KEY|TOKEN|SECRET|PASSWORD)\S*[ =]\S+", df, re.M | re.I)
        _check(c, "No secrets in the image", not leaked, f"remove {leaked[:1]}: pass secrets at run time", 5)
        _check(c, "pip --no-cache-dir", "--no-cache-dir" in df, "pip install --no-cache-dir keeps the cache out", 5)
    if lv >= 6:
        _check(c, "Multi-stage build", len(froms) >= 2 and "COPY --from" in df,
               "build in a first stage, COPY --from=build only what runs into the final stage", 6)
    if lv >= 7:
        _check(c, "Slim base", bool(re.search(r"slim|distroless|alpine", base)), "use a -slim (or distroless) base", 7)
    if lv >= 9:
        _check(c, "OCI labels", "org.opencontainers.image.source" in df and "org.opencontainers.image.version" in df,
               "LABEL org.opencontainers.image.source=... org.opencontainers.image.version=...", 9)
    if lv >= 10:
        deps = re.search(r"dependencies\s*=\s*\[(.*?)\]", _read(p / "pyproject.toml"), re.S)
        items = re.findall(r'"([^"]+)"', deps.group(1)) if deps else []
        _check(c, "Dependencies pinned (==)", all("==" in d for d in items),
               "pin every dependency, e.g. \"langgraph==1.2.25\"", 10)
    if lv >= 12:
        _check(c, "Base pinned by digest", "@sha256:" in base, "FROM python:3.12-slim@sha256:<digest>", 12)
    return c


# ------------------------------------------------------------------ static checks: Kubernetes
def load_manifests(p: Path) -> tuple[list[dict], str]:
    docs, errors = [], ""
    for f in sorted((p / "k8s").glob("*.y*ml")) if (p / "k8s").is_dir() else []:
        try:
            docs += [d for d in yaml.safe_load_all(_read(f)) if isinstance(d, dict)]
        except yaml.YAMLError as e:
            errors = f"{f.name}: {str(e).splitlines()[0]}"
    return docs, errors


def _containers(dep: dict) -> list[dict]:
    return (((dep.get("spec") or {}).get("template") or {}).get("spec") or {}).get("containers") or []


def check_k8s(u: Unit, root: Path = PROJECTS) -> list[dict]:
    folder, _ = names(u)
    p, lv, c = root / folder, level_of(u.id), []
    docs, err = load_manifests(p)
    _check(c, "Manifests in k8s/ parse", bool(docs) and not err, err or f"create {folder}/k8s/app.yaml")
    kinds = {}
    for d in docs:
        kinds.setdefault(d.get("kind"), []).append(d)
    dep = (kinds.get("Deployment") or [None])[0]
    svc = (kinds.get("Service") or [None])[0]
    _check(c, "A Deployment", dep is not None, "add a Deployment")
    _check(c, "A Service", svc is not None, "add a Service of type ClusterIP")
    if not dep:
        return c
    spec = dep.get("spec") or {}
    pod_labels = ((spec.get("template") or {}).get("metadata") or {}).get("labels") or {}
    cont = (_containers(dep) or [{}])[0]
    _check(c, "No namespace in the manifests", not any((d.get("metadata") or {}).get("namespace") for d in docs),
           "leave metadata.namespace out: the runner applies to its own namespace")
    _check(c, "Deployment selector matches the pod labels",
           bool(pod_labels) and ((spec.get("selector") or {}).get("matchLabels") or {}).items() <= pod_labels.items(),
           "spec.selector.matchLabels must equal labels in spec.template.metadata.labels")
    _check(c, f"Image is {image_name(u)}", cont.get("image") == image_name(u),
           f"image: {image_name(u)} (the tag the runner builds and loads into kind)")
    _check(c, "imagePullPolicy IfNotPresent or Never", cont.get("imagePullPolicy") in ("IfNotPresent", "Never"),
           "imagePullPolicy: IfNotPresent, or kind tries to pull your local image from Docker Hub")
    if svc:
        sel = (svc.get("spec") or {}).get("selector") or {}
        _check(c, "Service selector matches the pods", bool(sel) and sel.items() <= pod_labels.items(),
               "spec.selector in the Service must match the pod labels, or the Service has no endpoints")
        ports = (svc.get("spec") or {}).get("ports") or [{}]
        _check(c, "Service targets port 8080", str(ports[0].get("targetPort", ports[0].get("port"))) == "8080",
               "ports: [{port: 80, targetPort: 8080}]")
    env_text = json.dumps(cont.get("env") or []) + json.dumps(cont.get("envFrom") or [])
    _check(c, "SERVICE_NAME is set", "SERVICE_NAME" in env_text or "configMapRef" in env_text,
           "set SERVICE_NAME (from level 2, through a ConfigMap)")
    if lv >= 2:
        _check(c, "Config from a ConfigMap", "ConfigMap" in kinds and ("configMapRef" in env_text or "configMapKeyRef" in env_text),
               "add a ConfigMap and read it with envFrom: [{configMapRef: ...}]", 2)
    if lv >= 3:
        for probe in ("readinessProbe", "livenessProbe"):
            path = ((cont.get(probe) or {}).get("httpGet") or {}).get("path")
            _check(c, probe, path == "/healthz", f"{probe}: httpGet path /healthz port 8080", 3)
    if lv >= 4:
        res = cont.get("resources") or {}
        _check(c, "Requests and limits", all(k in (res.get(s) or {}) for s in ("requests", "limits") for k in ("cpu", "memory")),
               "resources: requests and limits for cpu and memory", 4)
    if lv >= 5:
        _check(c, "Reads a Secret", "secretKeyRef" in env_text or "secretRef" in env_text,
               "read a Secret with secretKeyRef or envFrom secretRef (create it with kubectl create secret)", 5)
    if lv >= 6:
        ru = (spec.get("strategy") or {}).get("rollingUpdate") or {}
        _check(c, "Zero-downtime rollout", str(ru.get("maxUnavailable")) == "0" and "revisionHistoryLimit" in spec,
               "strategy.rollingUpdate.maxUnavailable: 0 and revisionHistoryLimit", 6)
    if lv >= 7:
        _check(c, "A Job or CronJob", "Job" in kinds or "CronJob" in kinds, "add a Job (or CronJob) for batch work", 7)
    if lv >= 8:
        pod = (spec.get("template") or {}).get("spec") or {}
        _check(c, "Own ServiceAccount", "ServiceAccount" in kinds and pod.get("serviceAccountName"),
               "a ServiceAccount, used with serviceAccountName (and automountServiceAccountToken: false)", 8)
    if lv >= 9:
        sc = cont.get("securityContext") or {}
        _check(c, "securityContext locked down", sc.get("runAsNonRoot") is True and sc.get("allowPrivilegeEscalation") is False
               and sc.get("readOnlyRootFilesystem") is True,
               "runAsNonRoot: true, allowPrivilegeEscalation: false, readOnlyRootFilesystem: true", 9)
    if lv >= 10:
        _check(c, "HorizontalPodAutoscaler", "HorizontalPodAutoscaler" in kinds, "add an HPA (autoscaling/v2)", 10)
    if lv >= 11:
        _check(c, "NetworkPolicy and PodDisruptionBudget", "NetworkPolicy" in kinds and "PodDisruptionBudget" in kinds,
               "add a NetworkPolicy and a PodDisruptionBudget", 11)
    if lv >= 12:
        _check(c, "ResourceQuota or LimitRange", "ResourceQuota" in kinds or "LimitRange" in kinds,
               "add a ResourceQuota (and a LimitRange)", 12)
    return c


# ------------------------------------------------------------------ static checks: Google Cloud
def gcp_terms(level: int) -> list[str]:
    return LEVELS[level]["g_terms"]


def check_gcp(u: Unit, root: Path = PROJECTS) -> list[dict]:
    folder, _ = names(u)
    lv, c = level_of(u.id), []
    text = _read(root / folder / "deploy" / "GCP.md")
    _check(c, "deploy/GCP.md", bool(text), f"create {folder}/deploy/GCP.md with the four sections")
    if not text:
        return c
    parts = re.split(r"^##\s+", text, flags=re.M)
    sections = {s.split("\n", 1)[0].strip().lower(): s.split("\n", 1)[1] if "\n" in s else "" for s in parts[1:]}
    for name in GCP_SECTIONS:
        body = sections.get(name.lower(), "")
        _check(c, f"## {name}", len(body.split()) >= 30,
               f"a '## {name}' section of at least 30 words, in your own words" if not body else
               f"'## {name}' has {len(body.split())} words; explain it properly (30 or more)")
    steps = sections.get("deployment steps", "")
    _check(c, "Real commands in the deployment steps", len(re.findall(r"\bgcloud\s", steps)) >= 3,
           "list the actual gcloud commands, in order (at least 3)")
    low = text.lower()
    for lvl in range(1, lv + 1):
        for term in gcp_terms(lvl):
            _check(c, f"Explains: {term.replace('|', ' or ')}", any(t.lower() in low for t in term.split("|")),
                   f"explain where {term.split('|')[0]} fits (level {lvl}: {LEVELS[lvl]['g']})", lvl)
    return c


CHECKS = {"container": check_container, "k8s": check_k8s, "gcp": check_gcp}


# ------------------------------------------------------------------ evidence and diagnosis
def evidence_path(u: Unit, data: Path = DATA) -> Path:
    return data / "ship" / f"{u.id}.json"


def read_evidence(u: Unit, data: Path = DATA) -> dict:
    try:
        return json.loads(evidence_path(u, data).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def write_evidence(u: Unit, key: str, value: dict, data: Path = DATA) -> None:
    ev = read_evidence(u, data)
    ev[key] = {**value, "at": dt.datetime.now().isoformat(timespec="seconds")}
    path = evidence_path(u, data)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(ev, indent=1), encoding="utf-8")


def _digest(u: Unit, area: str, fault: str, nonce: str) -> str:
    return hashlib.sha256(f"{u.id}|{area}|{fault}|{nonce}".encode()).hexdigest()


def faults_for(u: Unit, area: str, root: Path = PROJECTS) -> dict[str, str]:
    if area == "container":
        return dict(CONTAINER_FAULTS)
    faults = dict(K8S_FAULTS)
    docs, _ = load_manifests(root / names(u)[0])
    dep = next((d for d in docs if d.get("kind") == "Deployment"), None)
    if not (dep and (_containers(dep) or [{}])[0].get("readinessProbe")):
        faults.pop("probe")                         # needs a probe to break (level 3+)
    return faults


def grade(u: Unit, area: str, choice: str, data: Path = DATA) -> bool | None:
    """True/False for a diagnosis of the last broken run; None if no broken run has been started."""
    brk = read_evidence(u, data).get(f"{area}_break")
    if not brk:
        return None
    return _digest(u, area, choice, brk["nonce"]) == brk["digest"]


# ------------------------------------------------------------------ host runner
def tool(name: str) -> str:
    found = shutil.which(name)
    if found:
        return found
    links = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet"
    for cand in list((links / "Links").glob(f"{name}*.exe")) + list((links / "Packages").glob(f"*/{name}.exe")):
        return str(cand)
    raise SystemExit(f"{name} not found on PATH. Install it, or start Docker Desktop.")


def sh(*cmd: str, check: bool = True, timeout: int = 300, quiet: bool = False) -> subprocess.CompletedProcess:
    exe = tool(cmd[0]) if cmd[0] in ("docker", "kubectl", "kind", "gcloud") else cmd[0]
    if not quiet:
        print("$", " ".join(cmd), flush=True)
    r = subprocess.run([exe, *cmd[1:]], capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        raise SystemExit(f"failed ({r.returncode}): {' '.join(cmd)}\n{(r.stdout + r.stderr).strip()[-2000:]}")
    return r


def _get(url: str, timeout: float = 2) -> tuple[int, str]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status, r.read().decode(errors="replace")[:200]
    except Exception as e:  # noqa: BLE001 - any failure means "not healthy yet"
        return 0, str(e)


def _wait_healthy(url: str, seconds: int) -> tuple[int, str]:
    end, last = time.time() + seconds, (0, "")
    while time.time() < end:
        last = _get(url)
        if last[0] == 200:
            break
        time.sleep(1)
    return last


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _static_or_exit(u: Unit, area: str, root: Path) -> None:
    bad = [c for c in CHECKS[area](u, root) if not c["ok"]]
    if bad:
        print(f"Fix these first (the portal's Check button shows the same list):")
        for c in bad:
            print(f"  ✗ {c['name']}: {c['detail']}")
        raise SystemExit(1)


def ship_container(u: Unit, root: Path = PROJECTS, data: Path = DATA) -> dict:
    folder, _ = names(u)
    lv, img, name = level_of(u.id), image_name(u), f"sf-{names(u)[0]}"
    _static_or_exit(u, "container", root)
    build = ["docker", "build", "-t", img]
    if lv >= 11:
        build += ["--platform", "linux/amd64"]
    sh(*build, str(root / folder), timeout=900)
    sh("docker", "rm", "-f", name, check=False, quiet=True)
    # Contract: with no SERVICE_NAME the app must exit at once with a clear message (fail fast on bad config).
    r = sh("docker", "run", "--rm", img, check=False, timeout=30)
    fail_fast = r.returncode != 0
    run = ["docker", "run", "-d", "--name", name, "-e", f"SERVICE_NAME={folder}", "-p", "127.0.0.1::8080"]
    if lv >= 8:
        run += ["--read-only", "--tmpfs", "/tmp"]
    sh(*run, img)
    port = sh("docker", "port", name, "8080", quiet=True).stdout.strip().splitlines()[0].rsplit(":", 1)[-1]
    status, body = _wait_healthy(f"http://127.0.0.1:{port}/healthz", 25)
    info = json.loads(sh("docker", "image", "inspect", img, quiet=True).stdout)[0]
    logs = sh("docker", "logs", "--tail", "20", name, check=False, quiet=True)
    sh("docker", "rm", "-f", name, check=False, quiet=True)
    ev = {"ok": status == 200 and fail_fast, "health": status, "fail_fast": fail_fast, "image": img,
          "user": info["Config"].get("User") or "root", "size_mb": round(info["Size"] / 1e6),
          "arch": info.get("Architecture"), "read_only": lv >= 8,
          "logs": (logs.stdout + logs.stderr)[-1500:]}
    write_evidence(u, "container", ev, data)
    print(f"\nhealth: {status} {body!r}\nfails fast without SERVICE_NAME: {fail_fast}\nuser: {ev['user']}  "
          f"size: {ev['size_mb']} MB  arch: {ev['arch']}")
    if not fail_fast:
        print("✗ With no SERVICE_NAME the container kept running. app.py must exit with a clear message instead.")
    print("✓ Container step passed. Click Check in the portal." if ev["ok"] else "✗ Not yet: see the output above.")
    return ev


def ship_k8s(u: Unit, root: Path = PROJECTS, data: Path = DATA) -> dict:
    folder, _ = names(u)
    _static_or_exit(u, "k8s", root)
    if not read_evidence(u, data).get("container", {}).get("ok"):
        raise SystemExit("Do the container step first: make sf-ship UNIT=%s STEP=container" % u.id)
    if CLUSTER not in sh("kind", "get", "clusters", quiet=True).stdout.split():
        raise SystemExit(f"kind cluster '{CLUSTER}' isn't running. From the repo root: make cluster")
    sh("kind", "load", "docker-image", image_name(u), "--name", CLUSTER, timeout=600)
    sh("kubectl", "create", "namespace", NS, check=False, quiet=True)
    sh("kubectl", "apply", "-n", NS, "-f", str(root / folder / "k8s"))
    docs, _ = load_manifests(root / folder)
    dep = next(d for d in docs if d.get("kind") == "Deployment")["metadata"]["name"]
    svc = next(d for d in docs if d.get("kind") == "Service")["metadata"]["name"]
    sh("kubectl", "rollout", "restart", f"deployment/{dep}", "-n", NS, check=False, quiet=True)
    rollout = sh("kubectl", "rollout", "status", f"deployment/{dep}", "-n", NS, "--timeout=120s", check=False)
    port = _free_port()
    pf = subprocess.Popen([tool("kubectl"), "port-forward", "-n", NS, f"svc/{svc}", f"{port}:{_svc_port(docs, svc)}"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        status, body = _wait_healthy(f"http://127.0.0.1:{port}/healthz", 20)
    finally:
        pf.terminate()
    pods = sh("kubectl", "get", "pods", "-n", NS, "-l", ",".join(f"{k}={v}" for k, v in _pod_labels(docs).items()),
              "-o", "wide", check=False, quiet=True).stdout
    ev = {"ok": rollout.returncode == 0 and status == 200, "rollout": rollout.returncode == 0, "health": status,
          "deployment": dep, "service": svc, "namespace": NS, "pods": pods[-1500:]}
    write_evidence(u, "k8s", ev, data)
    print(pods)
    print(f"health through svc/{svc}: {status} {body!r}")
    print("✓ Kubernetes step passed. Click Check in the portal." if ev["ok"] else
          f"✗ Not yet. Look with: kubectl get pods -n {NS}; kubectl describe pod -n {NS} <pod>; kubectl logs -n {NS} <pod>")
    return ev


def _pod_labels(docs: list[dict]) -> dict:
    dep = next(d for d in docs if d.get("kind") == "Deployment")
    return dep["spec"]["template"]["metadata"]["labels"]


def _svc_port(docs: list[dict], svc: str) -> int:
    s = next(d for d in docs if d.get("kind") == "Service" and d["metadata"]["name"] == svc)
    return int((s["spec"].get("ports") or [{"port": 80}])[0]["port"])


def run_break(u: Unit, area: str, root: Path = PROJECTS, data: Path = DATA) -> None:
    folder, _ = names(u)
    faults = list(faults_for(u, area, root))
    prev = read_evidence(u, data).get(f"{area}_break", {})
    fault = random.Random(f"{u.id}|{area}|{prev.get('count', 0)}|{time.time_ns()}").choice(faults)
    nonce = os.urandom(8).hex()
    img = image_name(u)
    if area == "container":
        if not read_evidence(u, data).get("container", {}).get("ok"):
            raise SystemExit("Pass the container step first: make sf-ship UNIT=%s STEP=container" % u.id)
        name = f"sf-break-{folder}"
        sh("docker", "rm", "-f", name, check=False, quiet=True)
        args = ["docker", "run", "-d", "--name", name, "-p", "127.0.0.1::8080"]
        if fault != "env_missing":
            args += ["-e", f"SERVICE_NAME={folder}"]
        if fault == "port":
            args += ["-e", "PORT=9000"]
        if fault == "oom":
            args += ["--memory", "8m", "--memory-swap", "8m"]   # 6m fails to create; 8m starts, then OOMKilled
        args.append(img)
        if fault == "bad_cmd":
            args += ["python", "-m", f"{names(u)[1]}_server"]
        sh(*args, quiet=True, check=False)
        where = (f"A broken copy is running (or has already stopped) as container {name}.\n"
                 f"Find out why with:  docker ps -a --filter name={name}   docker logs {name}   "
                 f"docker inspect {name} --format '{{{{.State}}}}'   docker port {name}")
    else:
        if not read_evidence(u, data).get("k8s", {}).get("ok"):
            raise SystemExit("Pass the Kubernetes step first: make sf-ship UNIT=%s STEP=k8s" % u.id)
        docs, _ = load_manifests(root / folder)
        dep = next(d for d in docs if d.get("kind") == "Deployment")["metadata"]["name"]
        svc = next(d for d in docs if d.get("kind") == "Service")["metadata"]["name"]
        sh("kubectl", "delete", "namespace", BREAK_NS, "--wait=true", "--timeout=120s", check=False, quiet=True)
        sh("kubectl", "create", "namespace", BREAK_NS, quiet=True)
        for f in sorted((root / folder / "k8s").glob("*.y*ml")):
            sh("kubectl", "apply", "-n", BREAK_NS, "-f", str(f), quiet=True, check=False)
        d = f"deployment/{dep}"
        replicas = str((next(x for x in docs if x.get("kind") == "Deployment").get("spec") or {}).get("replicas", 1))
        if fault != "selector":      # only broken pods, so the symptom is the only thing on screen
            sh("kubectl", "scale", d, "--replicas=0", "-n", BREAK_NS, quiet=True)
        if fault == "selector":
            sh("kubectl", "patch", "service", svc, "-n", BREAK_NS, "-p", '{"spec":{"selector":{"app":"sf-nothing"}}}', quiet=True)
        elif fault == "image":
            sh("kubectl", "set", "image", d, f"*={img.rsplit(':', 1)[0]}:v2", "-n", BREAK_NS, quiet=True)
        elif fault == "config":
            cms = [x["metadata"]["name"] for x in docs if x.get("kind") == "ConfigMap"]
            if cms:
                sh("kubectl", "delete", "configmap", *cms, "-n", BREAK_NS, quiet=True, check=False)
                sh("kubectl", "rollout", "restart", d, "-n", BREAK_NS, quiet=True, check=False)
            else:
                sh("kubectl", "set", "env", d, "SERVICE_NAME-", "-n", BREAK_NS, quiet=True)
        elif fault == "oom":
            sh("kubectl", "set", "resources", d, "-n", BREAK_NS, "--limits=memory=8Mi", "--requests=memory=8Mi", quiet=True)
        elif fault == "pending":
            sh("kubectl", "set", "resources", d, "-n", BREAK_NS, "--requests=cpu=64", "--limits=cpu=64", quiet=True)
        elif fault == "probe":
            sh("kubectl", "patch", "deployment", dep, "-n", BREAK_NS, "--type=json", "-p",
               '[{"op":"replace","path":"/spec/template/spec/containers/0/readinessProbe/httpGet/port","value":9999}]', quiet=True)
        if fault != "selector":
            sh("kubectl", "scale", d, f"--replicas={replicas}", "-n", BREAK_NS, quiet=True)
        where = (f"A broken copy is deployed in namespace {BREAK_NS}.\nFind out why with:  kubectl get pods,svc,endpoints "
                 f"-n {BREAK_NS}   kubectl describe pod -n {BREAK_NS} <pod>   kubectl logs -n {BREAK_NS} <pod>   "
                 f"kubectl get events -n {BREAK_NS} --sort-by=.lastTimestamp")
    write_evidence(u, f"{area}_break", {"digest": _digest(u, area, fault, nonce), "nonce": nonce,
                                        "count": prev.get("count", 0) + 1}, data)
    print(where + "\nThen choose the cause in the portal and say which command showed it. "
          f"Clean up after: make sf-ship-clean UNIT={u.id}")


def run_clean(u: Unit, root: Path = PROJECTS) -> None:
    folder, _ = names(u)
    sh("docker", "rm", "-f", f"sf-{folder}", f"sf-break-{folder}", check=False)
    sh("kubectl", "delete", "namespace", BREAK_NS, "--wait=false", check=False)
    if (root / folder / "k8s").is_dir():
        sh("kubectl", "delete", "-n", NS, "-f", str(root / folder / "k8s"), "--ignore-not-found", check=False)


def run_gcp_live(u: Unit, region: str, data: Path = DATA) -> dict:
    """Optional: check a real Cloud Run deployment of this exercise (needs gcloud and a GCP project)."""
    try:
        tool("gcloud")
    except SystemExit:
        raise SystemExit("gcloud isn't installed. Install the Google Cloud CLI (winget install Google.CloudSDK), "
                         "run gcloud init, then try again. The GCP step itself only needs deploy/GCP.md.")
    service = f"sf-{names(u)[0]}"
    url = sh("gcloud", "run", "services", "describe", service, f"--region={region}", "--format=value(status.url)").stdout.strip()
    token = sh("gcloud", "auth", "print-identity-token", check=False, quiet=True).stdout.strip()
    req = urllib.request.Request(url + "/healthz", headers={"Authorization": f"Bearer {token}"} if token else {})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            status = r.status
    except Exception as e:  # noqa: BLE001
        status, url = 0, f"{url} ({e})"
    ev = {"ok": status == 200, "url": url, "region": region, "health": status}
    write_evidence(u, "gcp_live", ev, data)
    print(f"Cloud Run {service} in {region}: health {status} at {url}")
    return ev


def main(unit_id: str, step: str, broken: bool = False, clean: bool = False, region: str = "europe-west2") -> int:
    from .paths import UNITS
    if unit_id not in UNITS or UNITS[unit_id][2].kind != "code":
        raise SystemExit(f"{unit_id!r} isn't a coding exercise. Example: make sf-ship UNIT=b1.rate STEP=container")
    u = UNITS[unit_id][2]
    if clean:
        run_clean(u)
    elif broken:
        if step not in ("container", "k8s"):
            raise SystemExit("broken runs exist for STEP=container and STEP=k8s")
        run_break(u, step)
    elif step == "container":
        ship_container(u)
    elif step == "k8s":
        ship_k8s(u)
    elif step == "gcp":
        run_gcp_live(u, region)
    else:
        raise SystemExit("STEP must be container, k8s or gcp")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main(*sys.argv[1:3]))
