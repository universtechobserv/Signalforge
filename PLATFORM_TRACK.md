# Ship it: Containers, Kubernetes and Google Cloud

*Part of every coding exercise in the portal, and of every AI-builder module. Cloud is **Google Cloud (GCP)** first;
Azure and AWS come later (see the end).*

## What you'll be able to say, and prove

| Skill | The sentence you can say in an interview | The proof |
|---|---|---|
| **Containers** | "I package an application as an image, and when a container won't start I can tell you why from its exit code, logs and config." | Every exercise is an image you built; you diagnosed a broken container for each one. |
| **Kubernetes** | "I deploy it, expose it with a Service, read its logs, and troubleshoot a failing pod from its status, events and endpoints." | Every exercise ran on the kind lab cluster; you diagnosed a broken deployment for each one. |
| **Cloud deployment (GCP)** | "I can explain how it runs on Google Cloud: its networking, who can access it, how it's configured, and the deployment steps." | A `deploy/GCP.md` for every exercise, checked and reviewed, growing from Cloud Run basics to bank-grade governance. |

## How it fits each exercise

Each coding exercise in the portal has three steps. It's complete only when all three are done.

1. **Code**: solve it in the editor until the tests pass.
2. **Project**: build it by hand as a proper Python project in `Signalforge/learning/<exercise>/`.
3. **Ship it**: in the same project folder:

| | You write | You run (Git Bash, repo root) | Then |
|---|---|---|---|
| **Containers** | `Dockerfile`, `.dockerignore`, `src/<package>/app.py` | `make sf-ship UNIT=b1.rate STEP=container` | `make sf-break UNIT=b1.rate STEP=container`, diagnose it, answer in the portal |
| **Kubernetes** | `k8s/app.yaml` (one or more files) | `make sf-ship UNIT=b1.rate STEP=k8s` | `make sf-break UNIT=b1.rate STEP=k8s`, diagnose it, answer in the portal |
| **Google Cloud** | `deploy/GCP.md` | nothing to run yet | **Check Google Cloud**, then **Tutor: review my GCP.md** |

Click **Check** for each one in the portal. Clean up after each exercise with `make sf-ship-clean UNIT=b1.rate`.

**Why the commands run on your machine and not in the portal:** the portal runs code you type, so it has no access to
Docker. Giving a container the Docker socket gives it root on the host. That's the same reason you'd never mount
the socket into an agent's pod. The `make` commands build and deploy, and save evidence in `data/ship/`, which the
portal reads.

**It grows with you.** Level *n* goes with Barclays stage B*n*: each stage adds one new idea in each of the three
skills (the table below). The checks are cumulative, so a level-5 project still needs everything from levels 1 to 4.
Within a stage, start from your previous exercise's files: that's how real teams work, and the repetition makes it
stick. Each AI-builder module (M0–M14) has the same three items on its checkpoint, at the matching level.

## The 12 levels

| Level (stage) | Containers | Kubernetes | Google Cloud |
|---|---|---|---|
| 1 (B1) | Dockerfile basics: pinned base, WORKDIR, COPY, pip install, EXPOSE, exec-form CMD | Deployment + Service; labels and selectors; kind load, apply, logs, port-forward | Cloud Run: build, push to Artifact Registry, deploy to a region |
| 2 (B2) | `.dockerignore` and layer caching | ConfigMap for configuration | Env vars vs Secret Manager |
| 3 (B3) | Non-root `USER` | Readiness and liveness probes | Service accounts, IAM, `roles/run.invoker`, least privilege |
| 4 (B4) | `HEALTHCHECK`, PID 1 and SIGTERM | Requests and limits | Concurrency, min/max instances, timeouts |
| 5 (B5) | No secrets in images; `--no-cache-dir` | Secrets | Vertex AI from Cloud Run; `--set-secrets` |
| 6 (B6) | Multi-stage builds | Rolling updates and rollback | State: Cloud SQL over private networking |
| 7 (B7) | Small images (slim/distroless) | Jobs and CronJobs | Cloud Run jobs, Pub/Sub, Cloud Tasks |
| 8 (B8) | Read-only root filesystem | ServiceAccount and RBAC | Internal ingress, identity tokens between services |
| 9 (B9) | OCI labels: trace an image to a commit | `securityContext` locked down | Cloud Build, revisions, traffic splitting |
| 10 (B10) | Pinned dependencies | HorizontalPodAutoscaler | Vector Search / AlloyDB pgvector; private connectivity |
| 11 (B11) | Build for `linux/amd64` | NetworkPolicy and PodDisruptionBudget | GKE Autopilot, Workload Identity, Cloud Logging/Monitoring/Trace |
| 12 (B12) | Base image pinned by digest; signed images | Namespace + ResourceQuota | Org policies, VPC Service Controls, CMEK, audit logs |

## Setup, once

- **Docker Desktop**: already installed and starting at sign-in.
- **The kind lab cluster** `ai-sre-lab`: `make cluster` from the repo root, if `kind get clusters` doesn't list it.
  Your exercises deploy to the namespace `learn`; broken copies go to `learn-break`.
- **Google Cloud** (later, for real deploys): install the CLI with `winget install Google.CloudSDK`, run `gcloud init`,
  and set a **budget alert** before you deploy anything. Cloud Run has a free tier, but alerts are a habit worth having.
  Then `make sf-ship UNIT=b1.rate STEP=gcp` checks a real Cloud Run service called `sf-b1-rate`.

## The app contract: what every container runs

A function isn't a service, so each project gets a small `src/<package>/app.py` that wraps it in an HTTP server.
Write it once, then reuse it. The contract:

- It reads **`SERVICE_NAME`** from the environment. If it's missing, it **exits at once with a clear message**:
  fail fast on bad configuration. (`make sf-ship` checks this.)
- It reads **`PORT`** (default `8080`).
- **`GET /healthz`** answers `200 ok`, and `GET /` describes the service.
- It imports your `core.py` at start, so a broken import fails the container straight away.

```python
"""What the container runs: a tiny HTTP service around the exercise."""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

from b1_rate import core          # your package name


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/healthz":
            body, code = b"ok", 200
        elif self.path == "/":
            body, code = json.dumps({"service": SERVICE, "functions": [n for n in dir(core) if not n.startswith("_")]}).encode(), 200
        else:
            body, code = b"not found", 404
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    global SERVICE
    SERVICE = os.environ.get("SERVICE_NAME")
    if not SERVICE:
        sys.exit("SERVICE_NAME is not set")       # fail fast, and say why
    port = int(os.environ.get("PORT", "8080"))
    print(f"{SERVICE} listening on {port}", flush=True)
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
```

## Level 1 starting points

Each later level adds something to these files; the portal's checks tell you what.

**Dockerfile**
```dockerfile
# Pinned to a version: never :latest
FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .
EXPOSE 8080
# Exec form (JSON): Python is PID 1 and receives SIGTERM
CMD ["python", "-m", "b1_rate.app"]
```
In a Dockerfile, a comment must be on its own line; text after an instruction is part of the instruction.
Your `pyproject.toml` needs a `[build-system]` table (`requires = ["setuptools>=68"]`,
`build-backend = "setuptools.build_meta"`) so that `pip install .` can build it.

**k8s/app.yaml**
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: b1-rate
spec:
  replicas: 1
  selector:
    matchLabels: {app: b1-rate}
  template:
    metadata:
      labels: {app: b1-rate}          # the Service finds pods by these labels
    spec:
      containers:
        - name: app
          image: sf-b1-rate:dev       # what make sf-ship builds and loads into kind
          imagePullPolicy: IfNotPresent
          ports: [{containerPort: 8080}]
          env: [{name: SERVICE_NAME, value: b1-rate}]
---
apiVersion: v1
kind: Service
metadata:
  name: b1-rate
spec:
  selector: {app: b1-rate}
  ports: [{port: 80, targetPort: 8080}]
```
Leave out `metadata.namespace`: the runner applies your files to `learn`, and broken copies to `learn-break`.

**deploy/GCP.md**: four sections, in your own words (at least 30 words each), with real commands:
```markdown
# <exercise> on Google Cloud

## Networking
How a request reaches it: the URL, HTTPS, the region, public or internal ingress, and what it calls out to.

## Access
Who can call it (IAM: roles/run.invoker), which service account it runs as, and what that account may do.

## Configuration
Which settings come from env vars, which from Secret Manager, and why nothing sensitive is in the image.

## Deployment steps
The real commands, in order: create the Artifact Registry repository, build and push the image, gcloud run deploy
with its flags, then how you check it works and how you roll back.
```
The checker looks for the four sections, real `gcloud` commands, and each level's ideas (level 1: Cloud Run,
Artifact Registry, `gcloud run deploy`, region). The tutor then reviews what you wrote for accuracy.

## Diagnosing: what the broken copies teach

`make sf-break` starts a copy of *your* app with one hidden fault. Find it, then choose the cause in the portal and
say which command showed you. Each time you run it, it may pick a different fault.

**Containers.** Start with `docker ps -a`, which shows the status and exit code:

| What you see | Look with | Likely cause |
|---|---|---|
| `Exited (1)` straight away | `docker logs <name>` | the app's own error: missing config, or a bad start command (`No module named …`) |
| `Exited (137)` | `docker inspect <name> --format '{{.State.OOMKilled}}'` | killed for memory (137 = 128 + signal 9) |
| `Up`, but no answer on the port | `docker logs` (which port does it say?), `docker port <name>` | it listens on a different port from the one published |

**Kubernetes.** Start with `kubectl get pods,svc,endpoints -n learn-break`:

| STATUS / READY | Look with | Likely cause |
|---|---|---|
| `Running 1/1`, but the Service has no endpoints | `kubectl get endpoints`, then compare the Service selector with the pod labels | selector mismatch |
| `ImagePullBackOff` / `ErrImagePull` | `kubectl describe pod` → Events | the image or tag doesn't exist where the node looks |
| `CreateContainerConfigError` or `CrashLoopBackOff` with a config error in the logs | `kubectl describe pod`, `kubectl logs <pod> --previous` | missing ConfigMap, key or env var |
| `CrashLoopBackOff`, and Last State `OOMKilled` | `kubectl describe pod` | memory limit too low |
| `Pending` | `kubectl describe pod` → `FailedScheduling` | requests more than any node has |
| `Running 0/1`, never Ready | `kubectl describe pod` → `Readiness probe failed` | the probe checks the wrong path or port |

Those six cover most real "my pod won't work" incidents. The same habit applies on GKE and Cloud Run: **status →
events → logs → config**.

## Google Cloud, the mental model

| Question | On Cloud Run (levels 1–10) | On GKE (level 11 on) |
|---|---|---|
| **Networking**: how does traffic get in and out? | Google gives an HTTPS URL per service. Ingress: all, internal, or internal plus a load balancer. Outbound to private resources through Direct VPC egress. | A Service, with an Ingress or Gateway and a load balancer; VPC-native pods; NetworkPolicy. |
| **Access**: who may call it, and what may it do? | Callers need `roles/run.invoker`. The service runs as a service account with only the roles it needs. | Workload Identity maps a Kubernetes ServiceAccount to a Google service account; RBAC inside the cluster. |
| **Configuration**: where do settings live? | Env vars on the revision; secrets from Secret Manager (`--set-secrets`). | ConfigMaps and Secrets, or Secret Manager through the CSI driver. |
| **Deployment**: how does a change go live? | Build → Artifact Registry → `gcloud run deploy` → a new **revision** → traffic splitting to roll forward or back. | Build → Artifact Registry → `kubectl apply` or Cloud Deploy → rollout → `kubectl rollout undo`. |

Cloud Run is a managed container platform: you give it an image and it runs, scales and secures it. GKE gives you the
whole Kubernetes API when you need it (custom controllers, sidecars, GPUs, fine-grained networking). Choosing between
them, and saying why, is a strong architect answer.

## Later: Azure and AWS

You'll add them by mapping, not starting over. Every `deploy/*.md` keeps the same four sections.

| Idea | GCP | Azure | AWS |
|---|---|---|---|
| Image registry | Artifact Registry | Azure Container Registry | ECR |
| Managed containers | Cloud Run | Azure Container Apps | App Runner / ECS on Fargate |
| Managed Kubernetes | GKE (Autopilot) | AKS | EKS |
| Workload identity | Service account + Workload Identity | Managed identity + Workload Identity | IAM role + IRSA / Pod Identity |
| Secrets | Secret Manager | Key Vault | Secrets Manager |
| Logs and metrics | Cloud Logging / Monitoring | Azure Monitor / Log Analytics | CloudWatch |
| Private network | VPC, Private Service Connect | VNet, Private Link | VPC, PrivateLink |
| Guardrails | Organization Policy, VPC Service Controls | Azure Policy | SCPs, Config rules |

## Commands in one place

```bash
make sf-ship  UNIT=b1.rate STEP=container   # build, run, check /healthz and fail-fast
make sf-break UNIT=b1.rate STEP=container   # a broken container to diagnose
make sf-ship  UNIT=b1.rate STEP=k8s         # load into kind, apply to namespace learn, roll out, check via the Service
make sf-break UNIT=b1.rate STEP=k8s         # a broken deployment in learn-break
make sf-ship  UNIT=b1.rate STEP=gcp         # optional: check a real Cloud Run service sf-b1-rate (needs gcloud)
make sf-ship-clean UNIT=b1.rate             # remove the containers, learn-break, and the exercise's resources in learn
```
