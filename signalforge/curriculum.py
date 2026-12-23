"""The 90-session roadmap from SignalForge_ChatGPT_Project_Instructions_Under8000.md, one row per session.

Every fifth session is a closed-notes assessment over the four before it; session 90 is the final test.
`lab` hints point at the live kind cluster in this repo, so some evidence is real rather than synthetic.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

PHASES = [
    (1, 21, "OS, networking and algebra",
     "Diagnose slow-server symptoms and build/test a rate/error/queue calculator."),
    (22, 42, "Distributed systems and systems math",
     "Size a pipeline quantitatively, explain why lag grows, calculate recovery time and bottleneck bounds."),
    (43, 63, "Observability from first principles",
     "Investigate a missing-data/slow-ingestion incident and quantify data-volume/retention costs."),
    (64, 90, "Reliability architecture and AI systems",
     "Build and orally defend one end-to-end reliability architecture, including AI-agent evaluation."),
]

# session: (title, maths, engineering/observability, architecture defense, exercise families, live-lab hint)
_ROWS: dict[int, tuple[str, str, str, str, list[str], str]] = {
    1: ("Counters, gauges and rates", "ratios, units, average rate", "counter vs gauge; error rate from two counters",
        "What do two queue snapshots fail to prove about ingress, egress and root cause?", ["rates_errors_queue"],
        'rate(container_cpu_usage_seconds_total{namespace="demo"}[5m]) is a counter rate: say what unit it returns.'),
    2: ("Counter resets and missing scrapes", "piecewise sums", "rate()/increase() and process restarts",
        "Why must you never alert on max_over_time() of a raw counter?", ["counter_reset"],
        "make fault-crashloop, then compare increase(kube_pod_container_status_restarts_total[10m]) with your count."),
    3: ("CPU utilisation vs saturation", "percent of cores, U = X·S/c", "run queue, load average, CFS throttling",
        "Is 70% CPU a problem? Argue both sides with evidence.", ["utilization_law"],
        "make fault-cpu; rate(container_cpu_cfs_throttled_periods_total[5m]) / rate(container_cpu_cfs_periods_total[5m])."),
    4: ("Processes, threads and scheduling", "linear functions and slope", "context switches, thread pools",
        "More threads or more pods? Defend one.", ["utilization_law", "latency_budget"], ""),
    6: ("Memory, page faults and OOM", "slopes, time to a threshold", "RSS vs working set vs page cache; OOM kills",
        "Restart, raise the limit, or fix the leak?", ["time_to_exhaustion"],
        'make fault-oom; watch container_memory_working_set_bytes{namespace="demo"} and the agent\'s proposal.'),
    7: ("Disk I/O", "unit conversion (KiB, MB, IOPS)", "IOPS, await, queue depth, iowait",
        "Bigger disk or fewer writes?", ["io_throughput"], ""),
    8: ("Linux troubleshooting with USE", "inequalities as thresholds", "USE method: utilisation, saturation, errors",
        "Separate symptom from cause in one incident you remember.", ["utilization_law", "io_throughput"], ""),
    9: ("TCP", "bandwidth-delay product", "handshake, windows, retransmits", "Tune the kernel or fix the path?", ["bdp"], ""),
    11: ("DNS", "expected value of retries", "TTLs, ndots in Kubernetes, resolver timeouts",
         "Cache harder or fix the resolver?", ["retry_amplification"],
         "make fault-crashloop is a DNS failure: read the agent's report and judge its reasoning."),
    12: ("HTTP, TLS and the request lifecycle", "sums of serial components", "TLS round trips, keep-alive, pools",
         "Where should TLS terminate?", ["latency_budget"], ""),
    13: ("Error rates done right", "weighted averages", "sum before divide in PromQL",
         "Per-pod or service-wide error alerts?", ["error_ratio_aggregation"], ""),
    14: ("Trends from telemetry", "slope, intercept, least squares", "forecasting disk and memory",
         "Alert on the trend or on a threshold?", ["linear_trend", "time_to_exhaustion"], ""),
    16: ("Simultaneous equations", "2×2 linear systems", "inferring ingress and per-consumer rate",
         "Scale consumers or fix the consumer?", ["simultaneous_queue"], ""),
    17: ("Capacity constraints", "linear inequalities, binding constraints", "which resource limits throughput",
         "Which resource do you buy first?", ["utilization_law", "pipeline_bottleneck"], ""),
    18: ("Queue balance", "dQ/dt = ingress − egress", "queue gauge vs in/out counters",
         "What does a queue gauge hide?", ["rates_errors_queue", "drain_time"], ""),
    19: ("Slow-server diagnosis drill", "combine phase 1", "live evidence: symptom → evidence → hypothesis",
         "Defend your diagnosis against one alternative.", ["rates_errors_queue", "utilization_law"],
         "make fault-cpu and make fault-oom; investigate with PromQL before reading the agent's reports."),
    21: ("Deliverable: rate/error/queue calculator", "tested code", "implement lab/calculator.py (phase 1 functions)",
         "Defend your test cases: which edge cases matter?", ["rates_errors_queue", "counter_reset"],
         "make sf-lab-test (or ask the tutor to run your tests)."),
    22: ("Throughput, bandwidth and latency", "msg/s vs bytes/s vs seconds", "three different quantities",
         "Which one belongs in the SLO?", ["bdp", "batching"], ""),
    23: ("Percentiles", "linear interpolation", "p95/p99, histograms vs summaries",
         "Why can't you average percentiles?", ["histogram_quantile"], ""),
    24: ("Little's Law", "L = λW and its assumptions", "concurrency from throughput and latency",
         "Right-size a connection pool.", ["littles_law"], ""),
    26: ("Concurrency and utilisation", "U = λS/c", "thread and connection pools", "Defend a pool size.",
         ["utilization_law", "littles_law"], ""),
    27: ("Queueing intuition", "M/M/1, non-linearity", "why latency explodes near saturation",
         "Pick a headroom target and defend it.", ["mm1"], ""),
    28: ("Batching", "rational functions", "exporter batch size and linger", "Throughput vs latency: choose.",
         ["batching"], ""),
    29: ("Retries and backoff", "geometric series", "retry storms, jitter, retry budgets", "Design a retry budget.",
         ["retry_amplification"], ""),
    31: ("Backpressure and drain time", "dQ/dt with constants", "backpressure and load shedding", "Shed or buffer?",
         ["drain_time"], ""),
    32: ("Idempotency and partial failure", "probability of duplicates", "at-least-once delivery, dedup keys",
         "Challenge an 'exactly-once' claim.", ["retry_amplification", "availability"], ""),
    33: ("Kafka lag", "partitions bound parallelism", "consumer groups, lag", "Partitions or consumers?",
         ["kafka_lag"], ""),
    34: ("Availability", "products and complements", "serial vs redundant paths", "Is the second zone worth it?",
         ["availability"], ""),
    36: ("Capacity and headroom", "percentages, inequalities", "headroom policy, N+1", "Size for N+1.",
         ["pipeline_bottleneck", "utilization_law"], ""),
    37: ("Exponential growth and logarithms", "exponentials, logs", "growth forecasting", "Commit to a capacity date.",
         ["exponential_growth"], ""),
    38: ("Sensitivity analysis", "how outputs respond to inputs", "fragile vs robust systems", "Where do you add margin?",
         ["drain_time"], ""),
    39: ("Bottleneck bounds", "min/max bounds", "pipeline bottlenecks", "Which stage do you scale first?",
         ["pipeline_bottleneck"], ""),
    41: ("Recovery after an outage", "piecewise linear accumulation", "backlog build-up and catch-up",
         "Size the buffer.", ["recovery_time"], ""),
    42: ("Deliverable: size a telemetry pipeline", "combine phase 2", "OpenShift → OTel → Kafka → Splunk",
         "Defend the sizing and one alternative design.", ["pipeline_bottleneck", "recovery_time", "kafka_lag"], ""),
    43: ("Metrics, logs and traces", "volume arithmetic", "what each signal answers",
         "Which signal for which question?", ["telemetry_volume"], ""),
    44: ("PromQL rate, irate and increase", "extrapolation at window edges", "range vectors and lookback",
         "Review an alert expression.", ["counter_reset"],
         "Compare rate() and irate() on container_cpu_usage_seconds_total over 1m and 10m windows."),
    46: ("Labels and cardinality", "products, combinatorics", "cardinality explosions", "Which label do you drop?",
         ["cardinality"], 'topk(10, count by (__name__)({__name__=~".+"})) shows the lab\'s biggest metrics.'),
    47: ("Storage and retention", "rate × time × size", "TSDB blocks and compression", "Retention vs cost.",
         ["storage_retention"], "prometheus_tsdb_head_series and rate(prometheus_tsdb_head_samples_appended_total[5m])."),
    48: ("OTel Collector pipelines", "queue fill time", "receivers, processors, exporters, sending queue",
         "Where do you buffer?", ["drain_time", "batching"], ""),
    49: ("Sampling", "probability", "head vs tail sampling", "What do you lose by sampling?", ["sampling"], ""),
    51: ("Distributions and spread", "mean, variance, standard deviation", "why averages lie",
         "Which statistic goes on the dashboard?", ["stats_summary"], ""),
    52: ("Histogram design", "quantile estimation error", "bucket boundaries vs the SLO", "Fixed vs native histograms.",
         ["histogram_quantile"], ""),
    53: ("Conditional probability", "Bayes' rule", "alert precision", "Page or ticket?", ["bayes_alert"], ""),
    54: ("Expected value", "expected cost", "the cost of noisy alerts", "Tune an alert by expected cost.",
         ["bayes_alert", "error_budget"], ""),
    56: ("Missing telemetry", "gaps and fractions", "up, absent(), staleness", "How do you detect missing data?",
         ["counter_reset", "rates_errors_queue"],
         'make kill-agent, then query up{job="ai-sre-agent"} and absent(ai_sre_last_sweep_timestamp_seconds).'),
    57: ("Thanos and downsampling", "resolution arithmetic", "compaction and downsampling", "Raw vs downsampled retention.",
         ["storage_retention"], ""),
    58: ("Splunk ingestion and licence cost", "unit economics", "indexers and licences", "Cut cost without going blind.",
         ["telemetry_volume"], ""),
    59: ("Derivatives: rates of change", "slope, deriv()", "deriv() vs rate()", "Which one for gauges, and why?",
         ["linear_trend", "time_to_exhaustion"], ""),
    61: ("Uncertainty", "standard error", "confidence in measurements", "How sure is sure enough?",
         ["drift", "stats_summary"], ""),
    62: ("Alert design", "precision vs recall", "symptom-based alerts", "Alert on cause or symptom?",
         ["bayes_alert", "burn_rate"], ""),
    63: ("Deliverable: missing-data incident", "combine phase 3", "investigate slow ingestion; quantify cost",
         "Defend your findings and the fix.", ["recovery_time", "telemetry_volume", "kafka_lag"], ""),
    64: ("SLIs and SLOs", "ratios", "good/total SLIs", "Choose and defend an SLO.", ["error_budget"], ""),
    66: ("Error budgets", "proportions", "error-budget policy", "Freeze or ship?", ["error_budget"], ""),
    67: ("Burn rates", "rates of budget spend", "multiwindow burn-rate alerts", "Choose the windows.", ["burn_rate"], ""),
    68: ("Integrals: budget as area", "Riemann sums", "budget consumed over time", "Read a budget graph.",
         ["error_budget", "burn_rate"], ""),
    69: ("Forecasting with regression", "least squares", "capacity forecasting", "Commit to a forecast.",
         ["linear_trend"], ""),
    71: ("Capacity planning", "compound growth", "purchase planning", "Buy or optimise?",
         ["exponential_growth", "pipeline_bottleneck"], ""),
    72: ("Failure testing", "probability", "chaos experiments and blast radius", "Design a safe experiment.",
         ["availability"], "Run one lab fault and predict the agent's diagnosis before it posts."),
    73: ("Incident response", "MTTD/MTTR arithmetic", "incident command", "When do you escalate?",
         ["availability", "recovery_time"], ""),
    74: ("Vectors and dot products", "dot product", "combining signals into one score",
         "Handcrafted weights or learned ones?", ["dot_product"], ""),
    76: ("Matrices", "matrix-vector products", "routing traffic across services", "Read a dependency matrix.",
         ["dot_product"], ""),
    77: ("Anomaly detection", "z-scores", "baselines and seasonality", "z-scores or percentiles?", ["zscore"], ""),
    78: ("Optimisation and gradients", "derivative = 0, gradients", "cost vs latency optima", "Where is the optimum?",
         ["batching", "mm1"], ""),
    79: ("Loss functions", "squared vs absolute error", "fit quality", "MAE or MSE for capacity?", ["linear_trend"], ""),
    81: ("Precision and recall", "fractions", "evaluating the AI SRE agent", "Set an auto-approve threshold.",
         ["precision_recall"], "make audit: compare the agent's categories with the faults you injected."),
    82: ("False positives at scale", "base rates", "alert fatigue", "Who pays for a false positive?",
         ["bayes_alert"], ""),
    83: ("Drift", "standard error", "model and prompt drift", "Roll back or retrain?", ["drift"], ""),
    84: ("Safe remediation", "expected cost of actions", "approvals, audit, verification, rollback",
         "Propose vs auto mode for one action.", ["precision_recall"],
         "make mode-propose; make fault-bad-deploy; approve in dry run; read make audit."),
    86: ("Security and change controls", "probability", "change failure rate, least privilege",
         "Defend the agent's RBAC.", ["availability", "bayes_alert"], "Read agent/deploy/rbac.yaml and defend each verb."),
    87: ("Agent evaluation harness", "precision, recall, drift", "replay-based evals", "Design the eval.",
         ["precision_recall", "drift"], ""),
    88: ("End-to-end architecture I: sizing", "combine everything", "full pipeline sizing", "Defend the numbers.",
         ["pipeline_bottleneck", "storage_retention", "telemetry_volume"], ""),
    89: ("End-to-end architecture II: defense", "combine everything", "mock senior architecture review",
         "Defend SLOs, failure modes, rollback and AI-agent evaluation.",
         ["burn_rate", "availability", "precision_recall"], ""),
}


@dataclass
class Session:
    number: int
    phase: int
    phase_title: str
    title: str
    maths: str
    engineering: str
    architecture: str
    families: list[str]
    lab: str = ""
    assessment: bool = False
    deliverable: str = ""
    split_minutes: dict = field(default_factory=lambda: {"maths": 30, "engineering": 20, "architecture": 10})

    def to_dict(self) -> dict:
        return asdict(self)


def phase_of(number: int) -> tuple[int, str, str]:
    for i, (lo, hi, title, deliverable) in enumerate(PHASES, start=1):
        if lo <= number <= hi:
            return i, title, deliverable
    raise ValueError(f"session must be 1-90, got {number}")


def session(number: int) -> Session:
    phase, phase_title, deliverable = phase_of(number)
    if number % 5 == 0:
        if number == 90:
            fams = ["rates_errors_queue", "kafka_lag", "histogram_quantile", "burn_rate", "precision_recall"]
            title = "Final test: diagnose, size and defend"
        else:
            fams = list(dict.fromkeys(f for k in range(number - 4, number) for f in _ROWS[k][4]))
            title = f"Closed-notes assessment {number // 5}: sessions {number - 4}-{number - 1}"
        return Session(number, phase, phase_title, title, "no scaffolding, no notes",
                       "explain evidence from memory", "defend one decision under questioning", fams, assessment=True,
                       deliverable=deliverable if number == 90 else "")
    t, m, e, a, fams, lab = _ROWS[number]
    return Session(number, phase, phase_title, t, m, e, a, fams, lab,
                   deliverable=deliverable if t.startswith("Deliverable") else "")


def all_sessions() -> list[Session]:
    return [session(k) for k in range(1, 91)]
