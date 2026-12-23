"""A shipped project as a learner would write it at a given level: used by the tests and the end-to-end check."""
from __future__ import annotations

from pathlib import Path

from signalforge import project
from signalforge.paths import Unit

APP = '''"""What the container runs: a tiny HTTP service around the exercise."""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

from {pkg} import core


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/healthz":
            body, code = b"ok", 200
        elif self.path == "/":
            names = [n for n in dir(core) if not n.startswith("_")]
            body, code = json.dumps({{"service": SERVICE, "functions": names}}).encode(), 200
        else:
            body, code = b"not found", 404
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        print(fmt % args, flush=True)


def main():
    global SERVICE
    SERVICE = os.environ.get("SERVICE_NAME")
    if not SERVICE:
        sys.exit("SERVICE_NAME is not set")
    port = int(os.environ.get("PORT", "8080"))
    print(f"{{SERVICE}} listening on {{port}}", flush=True)
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
'''

DOCKERFILE = '''FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .
USER 10001
EXPOSE 8080
HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=2)"
CMD ["python", "-m", "{pkg}.app"]
'''

K8S = '''apiVersion: v1
kind: ConfigMap
metadata:
  name: {folder}-config
data:
  SERVICE_NAME: {folder}
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {folder}
  labels: {{app: {folder}}}
spec:
  replicas: 1
  selector:
    matchLabels: {{app: {folder}}}
  template:
    metadata:
      labels: {{app: {folder}}}
    spec:
      containers:
        - name: app
          image: sf-{folder}:dev
          imagePullPolicy: IfNotPresent
          ports: [{{containerPort: 8080}}]
          envFrom: [{{configMapRef: {{name: {folder}-config}}}}]
          readinessProbe: {{httpGet: {{path: /healthz, port: 8080}}, periodSeconds: 3}}
          livenessProbe: {{httpGet: {{path: /healthz, port: 8080}}, periodSeconds: 10}}
          resources:
            requests: {{cpu: 50m, memory: 32Mi}}
            limits: {{cpu: 200m, memory: 96Mi}}
---
apiVersion: v1
kind: Service
metadata:
  name: {folder}
spec:
  selector: {{app: {folder}}}
  ports: [{{port: 80, targetPort: 8080}}]
'''

WORDS = ("This section explains, in my own words, how the service behaves on Google Cloud and why each choice was "
         "made, including the trade-offs, the failure modes, and how I would check it after deploying it today.")
GCP = f'''# Deploying on Google Cloud

## Networking
Cloud Run gives the service an HTTPS URL in the chosen region. {WORDS}

## Access
It runs as its own service account; only callers with roles/run.invoker can call it (least privilege). {WORDS}

## Configuration
SERVICE_NAME is passed with --set-env-vars; anything sensitive goes in Secret Manager. {WORDS}

## Deployment steps
{WORDS}
1. gcloud artifacts repositories create learn --repository-format=docker --location=europe-west2
2. gcloud builds submit --tag europe-west2-docker.pkg.dev/PROJECT/learn/app:1 (pushes to Artifact Registry)
3. gcloud run deploy app --image europe-west2-docker.pkg.dev/PROJECT/learn/app:1 --region=europe-west2
'''


def build(root: Path, unit: Unit) -> Path:
    """A complete level-3 project for `unit` (the reference solution in core.py)."""
    folder, pkg = project.names(unit)
    p = root / folder
    (p / ".venv").mkdir(parents=True, exist_ok=True)
    (p / ".venv" / "pyvenv.cfg").write_text("home = /usr/bin\n")
    (p / ".gitignore").write_text(".venv/\n__pycache__/\n")
    (p / ".dockerignore").write_text(".venv/\n__pycache__/\n.pytest_cache/\n")
    deps = ", ".join(f'"{d}"' for d in project.dependencies(unit))
    (p / "pyproject.toml").write_text(
        f'[project]\nname = "{folder}"\nversion = "0.1.0"\nrequires-python = ">=3.12"\ndependencies = [{deps}]\n\n'
        f'[project.optional-dependencies]\ndev = ["pytest"]\n\n[build-system]\nrequires = ["setuptools>=68"]\n'
        f'build-backend = "setuptools.build_meta"\n')
    (p / "README.md").write_text("Practice project for one SignalForge exercise. Run: pytest\n")
    (p / "src" / pkg).mkdir(parents=True, exist_ok=True)
    (p / "src" / pkg / "__init__.py").write_text("")
    (p / "src" / pkg / "core.py").write_text(unit.reference, encoding="utf-8")
    (p / "src" / pkg / "app.py").write_text(APP.format(pkg=pkg), encoding="utf-8")
    (p / "tests").mkdir(exist_ok=True)
    (p / "tests" / "test_core.py").write_text(project.project_tests(unit), encoding="utf-8")
    (p / "Dockerfile").write_text(DOCKERFILE.format(pkg=pkg))
    (p / "k8s").mkdir(exist_ok=True)
    (p / "k8s" / "app.yaml").write_text(K8S.format(folder=folder))
    (p / "deploy").mkdir(exist_ok=True)
    (p / "deploy" / "GCP.md").write_text(GCP)
    return p
