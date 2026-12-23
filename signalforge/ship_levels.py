"""The 12 levels of the ship track (PLATFORM_TRACK.md): what each Barclays stage adds to containers, Kubernetes and
Google Cloud. Level n goes with stage Bn. Checks are cumulative: a level-5 project still needs everything from 1-4.

No imports on purpose: both the paths and the checker use this table.
"""

LEVELS = {
    1: {"c": "Package it: a Dockerfile, an image, a container",
        "c_new": "FROM a pinned base, WORKDIR, COPY, pip install, EXPOSE, exec-form CMD. Image vs container. "
                 "docker build, run, ps, logs.",
        "k": "Deploy and expose it: Deployment and Service",
        "k_new": "A Deployment runs pods from your image; a Service finds them by labels. kind load, kubectl apply, "
                 "get, logs, port-forward.",
        "g": "Cloud Run: build, push, deploy",
        "g_new": "Your image goes to Artifact Registry and runs on Cloud Run in a region, with an HTTPS URL.",
        "g_terms": ["Cloud Run", "Artifact Registry", "gcloud run deploy", "region"]},
    2: {"c": "Fast, small builds: .dockerignore and layer caching",
        "c_new": "Keep .venv and caches out of the build context; copy pyproject.toml before src so dependency layers "
                 "are cached.",
        "k": "Configuration: ConfigMap",
        "k_new": "Move SERVICE_NAME into a ConfigMap and read it with envFrom or configMapKeyRef.",
        "g": "Configuration: environment variables and Secret Manager",
        "g_new": "Plain settings as env vars on the service; anything sensitive in Secret Manager, never in the image.",
        "g_terms": ["--set-env-vars", "Secret Manager"]},
    3: {"c": "Least privilege: run as a non-root user",
        "c_new": "A USER that isn't root. Why: a break-out from a root container is root on the node.",
        "k": "Health: readiness and liveness probes",
        "k_new": "Readiness decides if the pod gets traffic; liveness decides if it gets restarted. Both on /healthz.",
        "g": "Access: service accounts and IAM",
        "g_new": "Each service runs as its own service account with only the roles it needs; callers need "
                 "roles/run.invoker.",
        "g_terms": ["service account", "roles/run.invoker", "least privilege"]},
    4: {"c": "Health and signals: HEALTHCHECK, PID 1 and SIGTERM",
        "c_new": "A HEALTHCHECK in the image; exec-form CMD so your process gets SIGTERM and stops cleanly.",
        "k": "Resources: requests and limits",
        "k_new": "Requests drive scheduling; limits cap CPU (throttling) and memory (OOMKilled).",
        "g": "Scaling: concurrency, instances, timeouts",
        "g_new": "Cloud Run concurrency per instance, min and max instances (cold starts vs cost), request timeout.",
        "g_terms": ["concurrency", "min-instances", "max-instances", "timeout"]},
    5: {"c": "No secrets in images; clean installs",
        "c_new": "No API keys in ENV or ARG (anyone with the image can read them); pip install --no-cache-dir.",
        "k": "Secrets",
        "k_new": "Reference a Secret (secretKeyRef or envFrom secretRef); create it with kubectl, never commit it.",
        "g": "Calling models from Cloud Run: Vertex AI and secrets",
        "g_new": "Vertex AI through the service account (roles/aiplatform.user), API keys mounted from Secret "
                 "Manager with --set-secrets.",
        "g_terms": ["Vertex AI", "roles/aiplatform.user", "--set-secrets"]},
    6: {"c": "Multi-stage builds",
        "c_new": "Build in one stage, copy only what runs into the final stage (COPY --from).",
        "k": "Safe rollouts and rollback",
        "k_new": "RollingUpdate with maxUnavailable: 0, revisionHistoryLimit, kubectl rollout undo.",
        "g": "State: databases and private networking",
        "g_new": "A LangGraph checkpointer needs durable state: Cloud SQL (or Firestore), reached privately over "
                 "Direct VPC egress or Serverless VPC Access.",
        "g_terms": ["Cloud SQL", "Direct VPC egress|Serverless VPC Access"]},
    7: {"c": "Small images",
        "c_new": "A slim (or distroless) base; know your image size and what makes it big.",
        "k": "Batch work: Jobs and CronJobs",
        "k_new": "Run-to-completion work (an eval, a re-index) as a Job or CronJob, not a Deployment.",
        "g": "Async work: Cloud Run jobs, Pub/Sub, Cloud Tasks",
        "g_new": "Long agent tasks as Cloud Run jobs or queued with Pub/Sub or Cloud Tasks instead of a request.",
        "g_terms": ["Cloud Run jobs", "Pub/Sub|Cloud Tasks"]},
    8: {"c": "A read-only root filesystem",
        "c_new": "The app runs with --read-only (writable /tmp only): nothing can be dropped into the image at runtime.",
        "k": "Identity in the cluster: ServiceAccount and RBAC",
        "k_new": "A dedicated ServiceAccount; no API token unless needed (automountServiceAccountToken: false), or a "
                 "Role with only the verbs it needs.",
        "g": "Service-to-service: internal ingress and identity tokens",
        "g_new": "An MCP server only other services can reach: --ingress=internal, --no-allow-unauthenticated, "
                 "callers send an ID token.",
        "g_terms": ["ingress", "internal", "ID token|identity token", "--no-allow-unauthenticated"]},
    9: {"c": "Know what's in the image: labels",
        "c_new": "OCI labels (org.opencontainers.image.*) for source and version, so any running image traces back to "
                 "a commit.",
        "k": "Pod security: securityContext",
        "k_new": "runAsNonRoot, allowPrivilegeEscalation: false, readOnlyRootFilesystem: true.",
        "g": "Delivery: Cloud Build, revisions, traffic splitting",
        "g_new": "CI in Cloud Build with an eval gate; each deploy is a revision; canary with traffic splitting.",
        "g_terms": ["Cloud Build", "revision", "traffic"]},
    10: {"c": "Pinned dependencies",
         "c_new": "Every dependency pinned (==), so a rebuild next month gives the same image.",
         "k": "Autoscaling: HorizontalPodAutoscaler",
         "k_new": "Scale replicas on CPU (or custom metrics) between a min and a max.",
         "g": "Vector data on GCP",
         "g_new": "Vertex AI Vector Search, or AlloyDB/Cloud SQL with pgvector, reached over private IP or Private "
                  "Service Connect.",
         "g_terms": ["Vector Search|AlloyDB|pgvector", "Private Service Connect|private IP"]},
    11: {"c": "Build for the cloud's CPU: linux/amd64",
         "c_new": "Build with --platform linux/amd64 so the image runs on GCP, even from an ARM laptop.",
         "k": "Resilience and isolation: NetworkPolicy and PodDisruptionBudget",
         "k_new": "Only allowed traffic reaches the pods; node maintenance never takes all replicas at once.",
         "g": "GKE and observability",
         "g_new": "GKE Autopilot with Workload Identity (pods act as a Google service account); Cloud Logging, "
                  "Monitoring and Trace (OpenTelemetry).",
         "g_terms": ["GKE Autopilot", "Workload Identity", "Cloud Logging", "Cloud Monitoring|Cloud Trace"]},
    12: {"c": "Supply chain: pin the base image by digest",
         "c_new": "FROM image@sha256:… so the base can't change under you; signed images and Binary Authorization "
                  "on GCP.",
         "k": "Multi-tenancy: Namespace and ResourceQuota",
         "k_new": "Each team gets a namespace with a quota (and LimitRange) so one tenant can't starve the others.",
         "g": "Governance for a regulated bank",
         "g_new": "Organization policies, VPC Service Controls around data, CMEK encryption, and audit logs.",
         "g_terms": ["VPC Service Controls", "CMEK", "Organization Policy|org policy", "audit log"]},
}

GCP_SECTIONS = ["Networking", "Access", "Configuration", "Deployment steps"]

# Faults the broken-run command injects. Labels are what the learner chooses from; the id stays hidden.
CONTAINER_FAULTS = {
    "env_missing": "Required configuration (SERVICE_NAME) is missing, so the app exits at start",
    "bad_cmd": "The start command runs a module that doesn't exist",
    "port": "The app listens on a different port from the one published",
    "oom": "The memory limit is too low, so the process is killed (exit code 137)",
}
K8S_FAULTS = {
    "selector": "The Service selector doesn't match the pods, so the Service has no endpoints",
    "image": "The image tag doesn't exist in the cluster (ErrImagePull / ImagePullBackOff)",
    "config": "Required configuration is missing (CrashLoopBackOff or CreateContainerConfigError)",
    "oom": "The memory limit is too low (OOMKilled, restarting)",
    "pending": "The pod asks for more CPU than any node has (Pending, FailedScheduling)",
    "probe": "The readiness probe checks the wrong port, so the pod never becomes Ready",
}


def level_of(unit_id: str) -> int:
    """b7.loop -> 7. Units outside the Barclays path start at level 1."""
    head = unit_id.split(".")[0]
    return max(1, min(12, int(head[1:]))) if head[:1] == "b" and head[1:].isdigit() else 1


def module_level(n: int) -> int:
    """AI-builder module M0..M14 -> level 1..12."""
    return max(1, min(12, round(1 + n * 11 / 14)))
