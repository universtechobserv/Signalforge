"""Exercise generators. Each returns SYNTHETIC telemetry, the questions, a hidden answer key, a derivation and
Python that verifies it. Numbers are chosen so a careful hand derivation lands on them exactly.
"""
from __future__ import annotations

import math
import random
import statistics
from dataclasses import asdict, dataclass, field
from typing import Callable

from . import calc


@dataclass
class Part:
    name: str
    ask: str
    answer: float
    units: tuple[str, ...]          # first one is the unit the answer is in; "" = dimensionless
    rel_tol: float = 0.01
    abs_tol: float = 0.0


@dataclass
class Exercise:
    family: str
    title: str
    difficulty: int
    seed: int
    scenario: str
    parts: list[Part]
    steps: list[str]
    code: str
    followup: str = ""
    assumptions: list[str] = field(default_factory=list)

    def public(self) -> dict:
        """What the learner (and the tutor model) may see before attempting: no answers, no units."""
        return {"family": self.family, "title": self.title, "difficulty": self.difficulty,
                "scenario": f"SYNTHETIC DATA (SignalForge generator, seed {self.seed})\n{self.scenario}",
                "questions": [{"part": p.name, "ask": p.ask} for p in self.parts],
                "followup": self.followup}

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_dict(d: dict) -> "Exercise":
        parts = [Part(**{**p, "units": tuple(p["units"])}) for p in d["parts"]]
        return Exercise(**{**d, "parts": parts})


def n(x: float) -> str:
    """Readable number: thousands separators, no trailing zeros."""
    if float(x).is_integer():
        return f"{int(x):,}"
    return f"{x:,.6g}" if abs(x) >= 1 else f"{x:.6g}"


# ---------------------------------------------------------------- phase 1: counters, rates, OS, networking, algebra

def rates_errors_queue(r: random.Random, d: int, variant: str) -> Exercise:
    if variant == "first":
        w, t0, t1 = 5, "12:00", "12:05"
        req, err, q = (120_000, 156_000), (600, 780), (1_200, 4_800)
    else:
        w = r.choice([5, 10, 15])
        rate, p = r.choice([80, 120, 250, 400, 750]), r.choice([0.2, 0.5, 1.5, 2.5, 4])
        r0 = r.randrange(100_000, 900_000, 1000)
        dreq = rate * w * 60
        e0 = r.randrange(500, 5000, 10)
        g = r.choice([-6, -2, 4, 12, 20]) if d > 1 else r.choice([4, 12, 20])
        q0 = r.randrange(6_000, 12_000, 100)
        req, err, q = (r0, r0 + dreq), (e0, e0 + round(dreq * p / 100)), (q0, q0 + g * w * 60)
        t0, t1 = "10:00", f"10:{w:02d}"
    secs = w * 60
    rate = calc.avg_rate(*req, secs)
    errp = calc.pct(err[1] - err[0], req[1] - req[0])
    growth = calc.avg_rate(*q, secs)
    return Exercise(
        "rates_errors_queue", "Rates, error percentage and net queue growth", d, 0,
        f"Readings from {t0} to {t1}:\n"
        f"  http_requests_total  {n(req[0])} -> {n(req[1])}   (counter)\n"
        f"  http_errors_total    {n(err[0])} -> {n(err[1])}   (counter)\n"
        f"  queue_size           {n(q[0])} -> {n(q[1])}   (gauge)",
        [Part("request_rate", "Average request rate over the window", rate, ("req/s",)),
         Part("error_pct", f"Error percentage over the {w}-minute window", errp, ("%",)),
         Part("queue_growth", "Net queue growth rate", growth, ("item/s", "msg/s", "req/s"))],
        [f"Window = {w} min = {secs} s.",
         f"Request rate = Δrequests / Δt = ({n(req[1])} − {n(req[0])}) / {secs} = {n(rate)} req/s.",
         f"Error % = Δerrors / Δrequests × 100 = {n(err[1] - err[0])} / {n(req[1] - req[0])} × 100 = {n(errp)} %. "
         "Divide by requests in the same window, not by the counter's absolute value.",
         f"Net queue growth = Δqueue / Δt = ({n(q[1])} − {n(q[0])}) / {secs} = {n(growth)} items/s. "
         "This is ingress − egress, not either one alone."],
        f"secs = {secs}\nprint(({req[1]} - {req[0]}) / secs)\nprint(100 * ({err[1]} - {err[0]}) / ({req[1]} - {req[0]}))\n"
        f"print(({q[1]} - {q[0]}) / secs)",
        "What can the two queue snapshots NOT prove about ingress, egress and the root cause?",
        ["Counters did not reset in the window.", "The queue gauge is sampled at exactly the window edges."])


def counter_reset(r: random.Random, d: int, variant: str) -> Exercise:
    count = 6 if d < 3 else 8
    incs = [r.randrange(800, 3000, 10) for _ in range(count - 1)]
    start = r.randrange(50_000, 200_000, 100)
    reset_at = r.randrange(2, count - 1)
    vals = [start]
    for i, inc in enumerate(incs, start=1):
        vals.append(inc if i == reset_at else vals[-1] + inc)
    total = calc.counter_increase(vals)
    secs = (count - 1) * 60
    rows = "\n".join(f"  t+{i}m  {n(v)}" for i, v in enumerate(vals))
    return Exercise(
        "counter_reset", "Counter resets", d, 0,
        f"http_requests_total for one pod, scraped every 60 s (counter):\n{rows}",
        [Part("total_increase", "Requests actually served over the whole series", total, ("req", "")),
         Part("avg_rate", "Average request rate over the series", total / secs, ("req/s",))],
        [f"The drop at t+{reset_at}m means the process restarted; the counter restarted from 0.",
         f"Add the positive deltas, and after the reset add the post-reset value itself ({n(vals[reset_at])}).",
         f"Total = {n(total)} requests over {secs} s → {n(total / secs)} req/s.",
         f"Naive last − first = {n(vals[-1] - vals[0])}, which is wrong (it may even be negative)."],
        f"v = {vals}\ninc = sum(c - p if c >= p else c for p, c in zip(v, v[1:]))\nprint(inc, inc / {secs})",
        "What does last − first give here, and what does PromQL's increase() add on top of your number?",
        ["The restart happened just after the previous scrape (no requests lost between scrape and restart)."])


def utilization_law(r: random.Random, d: int, variant: str) -> Exercise:
    cores, s_ms = r.choice([2, 4, 8]), r.choice([20, 25, 40, 50])
    x = round(cores * 1000 / s_ms * r.choice([0.45, 0.6, 0.85]))
    target = 0.7
    u = x * s_ms / 1000 / cores
    return Exercise(
        "utilization_law", "Utilisation law: U = X·S / c", d, 0,
        f"A service runs on {cores} CPU cores. It serves {n(x)} req/s and each request needs {s_ms} ms of CPU time.",
        [Part("utilization", "CPU utilisation across the cores", u * 100, ("%",)),
         Part("max_throughput", f"Highest request rate that keeps utilisation at or below {target:.0%}",
              target * cores * 1000 / s_ms, ("req/s",))],
        [f"Busy core-seconds per second = X·S = {n(x)} × {s_ms / 1000} = {n(x * s_ms / 1000)}.",
         f"U = X·S / c = {n(x * s_ms / 1000)} / {cores} = {n(u * 100)} %.",
         f"X_max = U_target · c / S = {target} × {cores} / {s_ms / 1000} = {n(target * cores * 1000 / s_ms)} req/s."],
        f"x, s, c = {x}, {s_ms / 1000}, {cores}\nprint(100 * x * s / c, {target} * c / s)",
        "Utilisation is under 70% but p99 latency is rising. Name two saturation signals you would check, and why.",
        ["CPU time per request is constant.", "Load spreads evenly over the cores."])


def littles_law(r: random.Random, d: int, variant: str) -> Exercise:
    lam, w_ms = r.choice([200, 350, 800, 1200]), r.choice([40, 120, 250, 600])
    big_l = lam * w_ms / 1000
    if d == 1:
        parts = [Part("in_flight", "Average number of requests in flight", big_l, ("req", ""))]
        scen = f"A gateway receives {n(lam)} req/s at steady state. Mean latency is {w_ms} ms."
        steps = [f"L = λW = {n(lam)} × {w_ms / 1000} s = {n(big_l)} requests in flight."]
    else:
        parts = [Part("latency", "Mean time a request spends in the gateway", w_ms, ("ms",))]
        scen = (f"A gateway gauge shows on average {n(big_l)} requests in flight; the request counter grows at "
                f"{n(lam)} req/s. The system is in steady state.")
        steps = [f"W = L / λ = {n(big_l)} / {n(lam)} = {n(w_ms / 1000)} s = {w_ms} ms."]
    code = f"lam, w = {lam}, {w_ms / 1000}\nprint(lam * w)" if d == 1 else \
        f"L, lam = {big_l}, {lam}\nprint(1000 * L / lam)"
    return Exercise("littles_law", "Little's Law", d, 0, scen, parts, steps, code,
                    "State Little's Law's assumptions. Which one breaks during a traffic spike?",
                    ["Steady state: arrivals ≈ departures over the window.", "L, λ and W measured at the same boundary."])


def simultaneous_queue(r: random.Random, d: int, variant: str) -> Exercise:
    c = r.choice([40, 50, 80, 120])
    k = r.choice([5, 6, 8])
    ingress = c * k + int(c * r.choice([0.3, 0.5, 0.7]))
    n1, n2 = k - 2, k + 2          # the answer, k + 1, sits strictly between the two windows
    g1, g2 = ingress - n1 * c, ingress - n2 * c
    qa, qb = r.randrange(1000, 5000, 100), 80_000
    return Exercise(
        "simultaneous_queue", "Two windows, two unknowns", d, 0,
        "Kafka-backed work queue; ingress is the same in both windows and consumers are identical.\n"
        f"  Window A (5 min, {n1} consumers): queue_size {n(qa)} -> {n(qa + g1 * 300)}\n"
        f"  Window B (5 min, {n2} consumers): queue_size {n(qb)} -> {n(qb + g2 * 300)}",
        [Part("per_consumer_rate", "Processing rate of one consumer", c, ("msg/s", "item/s")),
         Part("ingress", "Ingress rate", ingress, ("msg/s", "item/s")),
         Part("min_consumers", "Fewest consumers that make the queue shrink", k + 1, ("consumer", ""))],
        [f"Window A: dQ/dt = I − {n1}c = {n(g1)} msg/s.  Window B: dQ/dt = I − {n2}c = {n(g2)} msg/s.",
         f"Subtract: ({n2} − {n1})c = {n(g1)} − ({n(g2)}) → c = {n(c)} msg/s.",
         f"Back-substitute: I = {n(g1)} + {n1} × {n(c)} = {n(ingress)} msg/s.",
         f"Shrinking needs n·c > I → n > {n(ingress / c)} → n = {k + 1}."],
        f"g1, g2, n1, n2 = {g1}, {g2}, {n1}, {n2}\nc = (g1 - g2) / (n2 - n1)\nI = g1 + n1 * c\nimport math\n"
        "print(c, I, math.floor(I / c) + 1)",
        "Which assumption would you check first in real telemetry, and what metric would confirm it?",
        ["Ingress constant across both windows.", "Consumers identical and not themselves bottlenecked downstream."])


def time_to_exhaustion(r: random.Random, d: int, variant: str) -> Exercise:
    limit = r.choice([512, 1024, 2048])
    leak = r.choice([1.5, 2.0, 4.0, 6.0])
    rss0 = round(limit * r.choice([0.35, 0.5, 0.6]))
    rss1 = rss0 + leak * 30
    minutes = (limit - rss1) / leak
    return Exercise(
        "time_to_exhaustion", "Memory growth and time to OOM", d, 0,
        f"container_memory_working_set_bytes for one pod (limit {limit} MiB), sampled 30 min apart:\n"
        f"  t0      {n(rss0)} MiB\n  t0+30m  {n(rss1)} MiB",
        [Part("growth", "Memory growth rate", leak, ("MiB/min",)),
         Part("minutes_to_oom", "Time from the second sample until the container hits its limit", minutes, ("min",))],
        [f"Slope = ({n(rss1)} − {n(rss0)}) MiB / 30 min = {n(leak)} MiB/min.",
         f"Headroom = {limit} − {n(rss1)} = {n(limit - rss1)} MiB → {n(limit - rss1)} / {n(leak)} = {n(minutes)} min."],
        f"r0, r1, lim = {rss0}, {rss1}, {limit}\ns = (r1 - r0) / 30\nprint(s, (lim - r1) / s)",
        "Is this a leak or a cache? What would you look at to tell them apart before restarting anything?",
        ["Growth is linear.", "Working set (not RSS incl. reclaimable page cache) is what the OOM killer acts on."])


def io_throughput(r: random.Random, d: int, variant: str) -> Exercise:
    iops, kib = r.choice([800, 3000, 12000]), r.choice([4, 16, 64, 256])
    mbps = iops * kib * 1024 / 1e6
    ceiling = r.choice([125, 250, 500])
    return Exercise(
        "io_throughput", "IOPS, block size and bandwidth", d, 0,
        f"iostat shows {n(iops)} reads/s with an average request size of {kib} KiB. The volume is provisioned for "
        f"{ceiling} MB/s of throughput.",
        [Part("throughput", "Read throughput in MB/s (10^6 bytes)", mbps, ("MB/s",)),
         Part("max_iops", f"IOPS at which this block size hits the {ceiling} MB/s ceiling",
              ceiling * 1e6 / (kib * 1024), ("iops", "", "io/s", "read/s"))],
        [f"Throughput = IOPS × size = {n(iops)} × {kib} × 1024 B = {n(iops * kib * 1024)} B/s = {n(mbps)} MB/s.",
         f"IOPS_max = {ceiling} × 10^6 / ({kib} × 1024) = {n(ceiling * 1e6 / (kib * 1024))}."],
        f"print({iops} * {kib} * 1024 / 1e6, {ceiling} * 1e6 / ({kib} * 1024))",
        "Throughput is far below the ceiling but await is high. What's your next hypothesis?",
        ["MB = 10^6 bytes, KiB = 1024 bytes."])


def bdp(r: random.Random, d: int, variant: str) -> Exercise:
    bw, rtt, win = r.choice([100, 1000, 10000]), r.choice([20, 80, 150]), r.choice([64, 256])
    bdp_bytes = bw * 1e6 / 8 * rtt / 1000
    thr = win * 1024 * 8 / (rtt / 1000) / 1e6
    return Exercise(
        "bdp", "Bandwidth-delay product", d, 0,
        f"A cross-region link: {bw} Mbps, RTT {rtt} ms. The sender's TCP window is stuck at {win} KiB.",
        [Part("bdp", "Bytes that must be in flight to fill the link", bdp_bytes, ("byte",)),
         Part("throughput", "Maximum throughput with the stuck window, in Mbps", thr, ("Mbps",))],
        [f"BDP = bandwidth × RTT = {bw}×10^6/8 B/s × {rtt / 1000} s = {n(bdp_bytes)} bytes.",
         f"Window-limited throughput = window / RTT = {win}×1024×8 bit / {rtt / 1000} s = {n(thr)} Mbps."],
        f"print({bw} * 1e6 / 8 * {rtt / 1000}, {win} * 1024 * 8 / {rtt / 1000} / 1e6)",
        "Throughput graphs look flat at that value. What evidence separates window-limited from loss-limited?",
        ["No packet loss.", "Mbps = 10^6 bit/s."])


def retry_amplification(r: random.Random, d: int, variant: str) -> Exercise:
    p, retries, rps = r.choice([0.1, 0.3, 0.5]), r.choice([2, 3, 4]), r.choice([1000, 4000])
    e = calc.expected_attempts(p, retries)
    parts = [Part("attempts", "Expected attempts per request", e, ("", "attempt", "attempt/req")),
             Part("backend_rps", "Request rate the backend sees", rps * e, ("req/s",))]
    steps = [f"E = Σ p^k for k = 0..{retries} = {' + '.join(f'{p}^{k}' for k in range(retries + 1))} = {n(e)}.",
             f"Backend load = {n(rps)} × {n(e)} = {n(rps * e)} req/s."]
    scen = (f"Clients send {n(rps)} req/s. Each attempt fails independently with probability {p}; "
            f"the client retries up to {retries} times.")
    if d > 1:
        parts.append(Part("layered_rps", "Backend rate if the gateway in front ALSO retries the same way",
                          rps * e * e, ("req/s",)))
        steps.append(f"Two retrying layers multiply: {n(rps)} × {n(e)}² = {n(rps * e * e)} req/s.")
    return Exercise("retry_amplification", "Retry amplification", d, 0, scen, parts, steps,
                    f"p, r = {p}, {retries}\ne = sum(p**k for k in range(r + 1))\nprint(e, {rps} * e, {rps} * e * e)",
                    "Why do retries make an outage worse exactly when failure probability rises? Name two controls.",
                    ["Failures are independent per attempt (they rarely are during an outage)."])


def latency_budget(r: random.Random, d: int, variant: str) -> Exercise:
    rtt = r.choice([20, 40, 80])
    tls_rtts = r.choice([1, 2])
    app, db, dbcalls = r.choice([30, 60]), r.choice([4, 8]), r.choice([3, 5])
    cold = rtt + tls_rtts * rtt + rtt + app + db * dbcalls
    warm = rtt + app + db * dbcalls
    return Exercise(
        "latency_budget", "Request lifecycle latency", d, 0,
        f"Client to server RTT is {rtt} ms. TLS handshake takes {tls_rtts} RTT. The app spends {app} ms of CPU and "
        f"makes {dbcalls} sequential DB calls of {db} ms each. Ignore DNS (cached) and transfer time.",
        [Part("cold", "Latency for a new connection (TCP handshake + TLS + request/response)", cold, ("ms",)),
         Part("warm", "Latency on a reused keep-alive connection", warm, ("ms",))],
        [f"Cold = 1 RTT (TCP) + {tls_rtts} RTT (TLS) + 1 RTT (request) + {app} + {dbcalls}×{db} = {n(cold)} ms.",
         f"Warm = 1 RTT + {app} + {dbcalls}×{db} = {n(warm)} ms."],
        f"rtt = {rtt}\nprint(rtt + {tls_rtts} * rtt + rtt + {app} + {db} * {dbcalls}, rtt + {app} + {db} * {dbcalls})",
        "p99 is 4× p50 only for new connections. What would you check in the evidence first?",
        ["Serial steps add; no pipelining.", "DB calls are sequential."])


def error_ratio_aggregation(r: random.Random, d: int, variant: str) -> Exercise:
    reqs = [r.choice([90_000, 120_000]), r.choice([80_000, 110_000]), r.choice([600, 1200])]
    errs = [round(reqs[0] * 0.002), round(reqs[1] * 0.003), round(reqs[2] * r.choice([0.15, 0.25]))]
    overall = calc.pct(sum(errs), sum(reqs))
    naive = statistics.fmean(e / q for e, q in zip(errs, reqs)) * 100
    rows = "\n".join(f"  pod-{i}  requests {n(q)}  errors {n(e)}" for i, (q, e) in enumerate(zip(reqs, errs)))
    return Exercise(
        "error_ratio_aggregation", "Aggregating error ratios", d, 0, f"Increases over the last 10 minutes:\n{rows}",
        [Part("overall_pct", "Service-wide error percentage", overall, ("%",)),
         Part("naive_pct", "The average of the three per-pod error percentages", naive, ("%",))],
        [f"Correct: Σerrors / Σrequests = {n(sum(errs))} / {n(sum(reqs))} = {n(overall)} %.",
         f"Average of ratios = mean of {[n(100 * e / q) for e, q in zip(errs, reqs)]} = {n(naive)} %: the tiny pod "
         "gets the same weight as the busy ones."],
        f"q, e = {reqs}, {errs}\nprint(100 * sum(e) / sum(q), 100 * sum(a / b for a, b in zip(e, q)) / 3)",
        "Write the PromQL for the correct ratio. Where in the expression must sum() go, and why?",
        ["All pods serve the same endpoint, so their requests are comparable."])


def linear_trend(r: random.Random, d: int, variant: str) -> Exercise:
    slope, b = r.choice([1.5, 2.2, 3.0]), r.choice([120, 300])
    xs = list(range(6))
    ys = [round(b + slope * x + r.choice([-0.8, -0.4, 0, 0.3, 0.7]), 1) for x in xs]
    m, c0 = calc.least_squares(xs, ys)
    cap = round(b + slope * r.choice([20, 30, 40]))
    day = (cap - c0) / m
    rows = "  ".join(f"d{x}:{y}" for x, y in zip(xs, ys))
    return Exercise(
        "linear_trend", "Fitting a trend and forecasting", d, 0,
        f"Disk used (GB) at the same time each day:\n  {rows}\nThe volume holds {cap} GB.",
        [Part("slope", "Least-squares growth rate", m, ("GB/day",)),
         Part("intercept", "Least-squares intercept (fitted value at day 0)", c0, ("GB",)),
         Part("day_full", "Day number at which the fitted line reaches capacity", day, ("day", ""), rel_tol=0.02)],
        [f"x̄ = {n(statistics.fmean(xs))}, ȳ = {n(statistics.fmean(ys))}.",
         f"slope = Σ(x−x̄)(y−ȳ) / Σ(x−x̄)² = {n(m)} GB/day; intercept = ȳ − slope·x̄ = {n(c0)} GB.",
         f"Capacity: ({cap} − {n(c0)}) / {n(m)} = day {n(day)}."],
        f"import statistics as st\nxs, ys = {xs}, {ys}\nfit = st.linear_regression(xs, ys)\n"
        f"print(fit.slope, fit.intercept, ({cap} - fit.intercept) / fit.slope)",
        "Why is a linear fit risky for capacity forecasting, and what would you plot to check it?",
        ["Growth is linear over the horizon.", "No deletes or compaction events in the data."])


# ---------------------------------------------------------------- phase 2: distributed systems and queues

def drain_time(r: random.Random, d: int, variant: str) -> Exercise:
    q = r.randrange(200_000, 2_000_000, 10_000)
    i = r.choice([800, 1500, 3000])
    e = int(i * r.choice([1.2, 1.5, 2.0]))
    t = calc.drain_time(q, i, e) / 60
    parts = [Part("drain_minutes", "Time to drain the backlog", t, ("min",))]
    steps = [f"dQ/dt = I − E = {n(i)} − {n(e)} = {n(i - e)} msg/s.", f"t = Q / (E − I) = {n(q)} / {n(e - i)} s = {n(t)} min."]
    if d > 1:
        t2 = calc.drain_time(q, i, 0.9 * e) / 60
        parts += [Part("drain_minutes_slow", "Drain time if egress drops by 10%", t2, ("min",)),
                  Part("increase_pct", "Percentage increase in drain time from that 10% drop", (t2 / t - 1) * 100, ("%",))]
        steps.append(f"E' = {n(0.9 * e)}: t' = {n(q)} / {n(0.9 * e - i)} s = {n(t2)} min, +{n((t2 / t - 1) * 100)} %.")
    return Exercise("drain_time", "Backlog drain time", d, 0,
                    f"Consumer lag is {n(q)} messages. Producers write {n(i)} msg/s; consumers process {n(e)} msg/s.",
                    parts, steps, f"q, i, e = {q}, {i}, {e}\nt1, t2 = q / (e - i) / 60, q / (0.9 * e - i) / 60\n"
                    "print(t1, t2, 100 * (t2 / t1 - 1))",
                    "Why does a small egress drop hurt drain time so much when E is close to I?",
                    ["Ingress and egress constant while draining."])


def recovery_time(r: random.Random, d: int, variant: str) -> Exercise:
    t_out, i = r.choice([10, 20, 45]), r.choice([2000, 5000, 12000])
    e = int(i * r.choice([1.25, 1.5, 2]))
    backlog = i * t_out * 60
    drain = backlog / (e - i) / 60
    return Exercise(
        "recovery_time", "Outage backlog and recovery time", d, 0,
        f"The Splunk HEC endpoint was down for {t_out} min; the OTel gateway kept accepting {n(i)} events/s into its "
        f"Kafka buffer. After recovery the indexers can ingest {n(e)} events/s.",
        [Part("backlog", "Backlog when the endpoint comes back", backlog, ("event", "msg", "")),
         Part("drain_minutes", "Time to catch up after recovery", drain, ("min",)),
         Part("total_minutes", "Time from outage start until data is fresh again", t_out + drain, ("min",))],
        [f"Backlog = I × T = {n(i)} × {t_out * 60} s = {n(backlog)} events.",
         f"Catch-up = backlog / (E − I) = {n(backlog)} / {n(e - i)} s = {n(drain)} min.",
         f"Total = {t_out} + {n(drain)} = {n(t_out + drain)} min."],
        f"i, e, t = {i}, {e}, {t_out * 60}\nb = i * t\nprint(b, b / (e - i) / 60, (t + b / (e - i)) / 60)",
        "What fails first if the outage is three times longer? Name the limit and how you'd watch it.",
        ["Egress was zero during the outage.", "Kafka retention and disk are large enough to hold the backlog."])


def kafka_lag(r: random.Random, d: int, variant: str) -> Exercise:
    p, c = r.choice([6, 12, 24]), r.choice([500, 800, 1200])
    consumers = p // 2 if d == 1 else p + 4
    active = min(consumers, p)
    i = active * c + r.choice([300, 600, 900])
    growth = i - active * c
    lag0 = r.randrange(10_000, 100_000, 1000)
    mins = r.choice([10, 20, 30])
    alert = lag0 + growth * 60 * mins
    return Exercise(
        "kafka_lag", "Kafka consumer lag", d, 0,
        f"Topic with {p} partitions. Consumer group has {consumers} consumers, each able to process {n(c)} msg/s. "
        f"Producers write {n(i)} msg/s. Current lag {n(lag0)}; the alert fires at {n(alert)}.",
        [Part("lag_growth", "Lag growth rate", growth, ("msg/s",)),
         Part("minutes_to_alert", "Time until the alert fires", mins, ("min",)),
         Part("consumers_needed", "Consumers needed so lag stops growing", math.ceil(i / c), ("consumer", ""))],
        [f"Active consumers = min({consumers}, {p}) = {active} (one partition feeds at most one consumer in a group).",
         f"Lag growth = {n(i)} − {active} × {n(c)} = {n(growth)} msg/s.",
         f"Time = ({n(alert)} − {n(lag0)}) / {n(growth)} s = {mins} min.",
         f"Needed = ceil({n(i)} / {n(c)}) = {math.ceil(i / c)}" +
         (f", which exceeds {p} partitions: add partitions, not consumers." if math.ceil(i / c) > p else ".")],
        f"import math\np, n, c, i = {p}, {consumers}, {c}, {i}\na = min(n, p)\ng = i - a * c\n"
        f"print(g, ({alert} - {lag0}) / g / 60, math.ceil(i / c))",
        "Lag is rising but consumer CPU is low. Give two hypotheses and the evidence that separates them.",
        ["Partitions are evenly loaded.", "Per-consumer throughput is constant."])


def histogram_quantile(r: random.Random, d: int, variant: str) -> Exercise:
    les = [0.05, 0.1, 0.25, 0.5, 1.0, 2.5]
    per = [r.randint(3000, 6000), r.randint(2000, 4000), r.randint(800, 2000), r.randint(200, 600),
           r.randint(50, 200), r.randint(10, 60), r.randint(0, 5)]
    cum = [sum(per[:k + 1]) for k in range(len(per))]
    buckets = list(zip(les + [math.inf], cum))
    q = 0.95 if d < 3 else 0.99
    ans = calc.histogram_quantile(q, buckets)
    rows = "\n".join(f'  le="{"+Inf" if math.isinf(le) else le}"  {n(c)}' for le, c in buckets)
    rank = q * cum[-1]
    i = next(k for k, (_, c) in enumerate(buckets) if c >= rank)
    lo, lo_c = (buckets[i - 1] if i else (0.0, 0))
    return Exercise(
        "histogram_quantile", "Percentiles from histogram buckets", d, 0,
        f"increase(http_request_duration_seconds_bucket[5m]) summed over pods (cumulative):\n{rows}",
        [Part("quantile", f"p{round(q * 100)} latency, as histogram_quantile() would compute it", ans, ("s",))],
        [f"Total = {n(cum[-1])}; rank = {q} × {n(cum[-1])} = {n(rank)}.",
         f"First bucket with cumulative ≥ rank: le={buckets[i][0]} (count {n(buckets[i][1])}); previous le={lo} "
         f"(count {n(lo_c)}).",
         f"Interpolate: {lo} + ({buckets[i][0]} − {lo}) × ({n(rank)} − {n(lo_c)}) / ({n(buckets[i][1])} − {n(lo_c)}) "
         f"= {n(ans)} s."],
        f"les = {les}\ncum = {cum}\nrank = {q} * cum[-1]\ni = next(k for k, c in enumerate(cum) if c >= rank)\n"
        "lo, lc = (les[i - 1], cum[i - 1]) if i else (0, 0)\nprint(lo + (les[i] - lo) * (rank - lc) / (cum[i] - lc))",
        "What is the largest error this estimate could have, and how would you choose buckets around your SLO?",
        ["Observations are spread uniformly inside a bucket (that's what the interpolation assumes)."])


def availability(r: random.Random, d: int, variant: str) -> Exercise:
    lb, app, db = r.choice([0.999, 0.9995, 0.9999]), r.choice([0.995, 0.999]), r.choice([0.9995, 0.9999])
    app_eff = calc.parallel_availability([app, app]) if d > 1 else app
    a = calc.serial_availability([lb, app_eff, db])
    down = (1 - a) * 30 * 24 * 60
    shape = "two independent app replicas behind it (either one is enough)" if d > 1 else "one app instance"
    return Exercise(
        "availability", "Serial and redundant availability", d, 0,
        f"Request path: load balancer ({lb:.4%}) → {shape} ({app:.4%} each) → database ({db:.4%}).",
        [Part("availability", "End-to-end availability", a * 100, ("%",), abs_tol=0.0005),
         Part("downtime", "Expected downtime per 30 days", down, ("min",))],
        [*([f"Redundant pair: 1 − (1 − {app})² = {app_eff:.8f}."] if d > 1 else []),
         f"Serial: multiply = {lb} × {app_eff:.8f} × {db} = {a:.8f} = {a * 100:.4f} %.",
         f"Downtime = (1 − A) × 43,200 min = {n(down)} min."],
        f"a = {lb} * (1 - (1 - {app}) ** 2 if {d} > 1 else {app}) * {db}\nprint(100 * a, (1 - a) * 43200)",
        "Which assumption makes redundancy look better on paper than in production?",
        ["Failures are independent.", "A 30-day month (43,200 minutes)."])


def mm1(r: random.Random, d: int, variant: str) -> Exercise:
    mu, rho = r.choice([200, 500, 1000]), r.choice([0.5, 0.8, 0.9])
    lam = mu * rho
    _, w, big_l = calc.mm1(lam, mu)
    parts = [Part("utilization", "Utilisation", rho * 100, ("%",)),
             Part("latency", "Mean time in system", w * 1000, ("ms",)),
             Part("in_system", "Mean number in system", big_l, ("req", ""))]
    steps = [f"ρ = λ/μ = {n(lam)}/{mu} = {rho}.", f"W = 1/(μ − λ) = 1/{n(mu - lam)} s = {n(w * 1000)} ms.",
             f"L = ρ/(1 − ρ) = {n(big_l)} (check with Little: λW = {n(lam * w)})."]
    if d > 1:
        w2 = calc.mm1(lam * 1.1, mu)[1]
        parts.append(Part("latency_plus10", "Mean time in system if traffic grows 10%", w2 * 1000, ("ms",)))
        steps.append(f"λ' = {n(lam * 1.1)}: W' = 1/{n(mu - lam * 1.1)} s = {n(w2 * 1000)} ms.")
    return Exercise("mm1", "Single-server queue (M/M/1)", d, 0,
                    f"A single worker serves {mu} req/s on average; requests arrive at {n(lam)} req/s (Poisson arrivals, "
                    "exponential service times).", parts, steps,
                    f"lam, mu = {lam}, {mu}\nprint(100 * lam / mu, 1000 / (mu - lam), lam / (mu - lam), "
                    "1000 / (mu - 1.1 * lam))",
                    "Why does latency explode near 100% utilisation, and what does that mean for your headroom target?",
                    ["Poisson arrivals and exponential service (real traffic is burstier)."])


def batching(r: random.Random, d: int, variant: str) -> Exercise:
    o, c, b, lam = r.choice([5, 10, 20]), r.choice([0.05, 0.1, 0.15]), r.choice([50, 100, 500]), r.choice([2000, 5000])
    thr = b / ((o + b * c) / 1000)
    parts = [Part("throughput", "Maximum items per second at this batch size", thr, ("item/s", "msg/s")),
             Part("fill_time", "Time to collect one full batch at the arrival rate", b / lam * 1000, ("ms",))]
    steps = [f"One batch takes {o} + {b} × {c} = {n(o + b * c)} ms → {b} / {n((o + b * c) / 1000)} s = {n(thr)} items/s.",
             f"Fill time = b/λ = {b}/{lam} s = {n(b / lam * 1000)} ms."]
    if d > 1:
        need = math.ceil(lam * o / (1000 - lam * c))
        parts.append(Part("min_batch", "Smallest batch size that keeps up with the arrival rate", need, ("item", "")))
        steps.append(f"Need b/((o + b·c)/1000) ≥ λ → b ≥ λ·o / (1000 − λ·c) = {n(lam * o / (1000 - lam * c))} → {need}.")
    return Exercise("batching", "Batching: throughput vs latency", d, 0,
                    f"An exporter sends batches. Each batch costs {o} ms fixed overhead plus {c} ms per item. "
                    f"Batch size is {b}; items arrive at {n(lam)} items/s.", parts, steps,
                    f"import math\no, c, b, lam = {o}, {c}, {b}, {lam}\n"
                    "print(b / ((o + b * c) / 1000), 1000 * b / lam, math.ceil(lam * o / (1000 - lam * c)))",
                    "Your batch size keeps up but p99 export latency doubled. What trade-off did you make?",
                    ["Batches are sent back to back on one worker."])


def pipeline_bottleneck(r: random.Random, d: int, variant: str) -> Exercise:
    stages = [("OTel gateway", r.choice([3, 4, 6]), r.choice([20_000, 30_000])),
              ("Kafka brokers", r.choice([3, 5]), r.choice([40_000, 60_000])),
              ("Splunk HEC indexers", r.choice([4, 6]), r.choice([12_000, 18_000]))]
    caps = {name: k * per for name, k, per in stages}
    bottleneck = min(caps, key=caps.get)
    cap = caps[bottleneck]
    i = round(cap * r.choice([0.8, 0.95, 1.15]))
    rows = "\n".join(f"  {name}: {k} × {n(per)} events/s" for name, k, per in stages)
    return Exercise(
        "pipeline_bottleneck", "Pipeline capacity and the bottleneck", d, 0,
        f"OpenShift → OTel gateway → Kafka → Splunk. Ingest is {n(i)} events/s. Stage capacity:\n{rows}",
        [Part("throughput", "End-to-end sustainable throughput", min(i, cap), ("event/s", "msg/s")),
         Part("headroom_pct", "Headroom at the bottleneck stage (negative if overloaded)", (cap - i) / cap * 100, ("%",),
              abs_tol=0.05),
         Part("backlog_growth", "Backlog growth rate in front of the bottleneck", max(0, i - cap), ("event/s", "msg/s"),
              abs_tol=0.5)],
        [f"Capacities: {', '.join(f'{k} {n(v)}' for k, v in caps.items())}. Bottleneck = {bottleneck} ({n(cap)}).",
         f"Throughput = min({n(i)}, {n(cap)}) = {n(min(i, cap))} events/s.",
         f"Headroom = ({n(cap)} − {n(i)}) / {n(cap)} = {n((cap - i) / cap * 100)} %; backlog growth = {n(max(0, i - cap))}."],
        f"caps = {caps}\ncap = min(caps.values())\nprint(min({i}, cap), 100 * (cap - {i}) / cap, max(0, {i} - cap))",
        "Name the bottleneck stage and defend one fix against one alternative, with its trade-off.",
        ["Stages scale linearly with instance count.", "Event size is uniform."])


def exponential_growth(r: random.Random, d: int, variant: str) -> Exercise:
    g, u, cap = r.choice([1, 2, 3.5]), r.choice([2.1, 3.4]), r.choice([8, 10])
    dbl = math.log(2) / math.log(1 + g / 100)
    days = calc.growth_days(g / 100, u, cap)
    return Exercise(
        "exponential_growth", "Compound growth and time to capacity", d, 0,
        f"Ingest volume grows {g}% per day (compounding). Today it is {u} TB/day; the platform is sized for {cap} TB/day.",
        [Part("doubling_days", "Doubling time", dbl, ("day",)),
         Part("days_to_capacity", "Days until the platform's capacity is reached", days, ("day",))],
        [f"Doubling: (1 + {g / 100})^t = 2 → t = ln 2 / ln {1 + g / 100} = {n(dbl)} days.",
         f"Capacity: t = ln({cap}/{u}) / ln {1 + g / 100} = {n(days)} days."],
        f"import math\ng = {g / 100}\nprint(math.log(2) / math.log(1 + g), math.log({cap} / {u}) / math.log(1 + g))",
        "How sensitive is your date to the growth rate? Recompute mentally for ±1 %/day and say what you'd commit to.",
        ["Growth stays compound at a constant rate."])


# ---------------------------------------------------------------- phase 3: observability and statistics

def cardinality(r: random.Random, d: int, variant: str) -> Exercise:
    labels = {"method": r.choice([4, 5, 7]), "status_code": r.choice([5, 8, 12]), "route": r.choice([20, 40, 120]),
              "pod": r.choice([6, 12, 30])}
    series = math.prod(labels.values())
    buckets = r.choice([8, 12]) if d > 1 else 0
    total = series * (buckets + 2) if buckets else series
    per = r.choice([3000, 4000])
    kind = f"histogram with {buckets} buckets (including +Inf)" if buckets else "counter"
    return Exercise(
        "cardinality", "Labels drive cardinality", d, 0,
        f"http_server_requests is a {kind} with labels: " + ", ".join(f"{k} ({v} values)" for k, v in labels.items()) +
        f". Assume every combination occurs. Each active series costs about {per} bytes of Prometheus memory.",
        [Part("series", "Number of time series this one metric name creates", total, ("series", "")),
         Part("memory_mb", "Memory for those series in MB (10^6 bytes)", total * per / 1e6, ("MB",))],
        [f"Label combinations = {' × '.join(map(str, labels.values()))} = {n(series)}.",
         *([f"A histogram adds {buckets} bucket series + _sum + _count: × {buckets + 2} = {n(total)}."] if buckets else []),
         f"Memory = {n(total)} × {per} B = {n(total * per / 1e6)} MB."],
        f"import math\ns = math.prod({list(labels.values())})\nt = s * ({buckets} + 2) if {buckets} else s\nprint(t, t * {per} / 1e6)",
        "Which label would you drop or bound, and which query or dashboard breaks if you do?",
        ["Worst case: every label combination is active."])


def storage_retention(r: random.Random, d: int, variant: str) -> Exercise:
    s, i, b, days = r.choice([200_000, 1_500_000, 4_000_000]), r.choice([15, 30, 60]), r.choice([1.3, 1.5, 2.0]), \
        r.choice([15, 30, 90])
    sps = s / i
    gbd = sps * 86400 * b / 1e9
    return Exercise(
        "storage_retention", "Samples, bytes and retention", d, 0,
        f"{n(s)} active series, scrape interval {i} s, about {b} bytes per sample after compression, retention {days} days.",
        [Part("samples_per_sec", "Ingestion rate", sps, ("sample/s",)),
         Part("gb_per_day", "Storage written per day (GB = 10^9 bytes)", gbd, ("GB/day",)),
         Part("total_gb", "Disk needed for the retention period", gbd * days, ("GB",))],
        [f"Samples/s = series / interval = {n(s)} / {i} = {n(sps)} samples/s.",
         f"Per day = {n(sps)} × 86,400 × {b} B = {n(gbd)} GB/day.", f"Retention = {n(gbd)} × {days} = {n(gbd * days)} GB."],
        f"sps = {s} / {i}\ngbd = sps * 86400 * {b} / 1e9\nprint(sps, gbd, gbd * {days})",
        "Compare keeping 90 days raw against downsampling in Thanos. What do you lose, and who would notice?",
        ["No churn: the same series stay active all period.", "Index and WAL overhead ignored."])


def telemetry_volume(r: random.Random, d: int, variant: str) -> Exercise:
    e, b, comp, price = r.choice([20_000, 50_000, 150_000]), r.choice([400, 600, 1200]), r.choice([5, 8, 10]), \
        r.choice([0.15, 0.5, 1.2])
    gbd = e * b * 86400 / 1e9
    return Exercise(
        "telemetry_volume", "Log volume and licence cost", d, 0,
        f"OpenShift clusters emit {n(e)} log events/s, average {b} bytes each. Splunk licenses by uncompressed GB "
        f"ingested at ${price}/GB; on disk the data compresses {comp}:1.",
        [Part("gb_per_day", "Uncompressed ingest per day (GB = 10^9 bytes)", gbd, ("GB/day",)),
         Part("stored_gb_per_day", "Disk written per day after compression", gbd / comp, ("GB/day",)),
         Part("cost_per_day", "Licence cost per day", gbd * price, ("$/day",))],
        [f"Bytes/day = {n(e)} × {b} × 86,400 = {n(e * b * 86400)} B = {n(gbd)} GB/day.",
         f"Stored = {n(gbd)} / {comp} = {n(gbd / comp)} GB/day.", f"Cost = {n(gbd)} × ${price} = ${n(gbd * price)}/day."],
        f"g = {e} * {b} * 86400 / 1e9\nprint(g, g / {comp}, g * {price})",
        "Propose one way to cut this cost by half and name what you'd lose in an incident.",
        ["Event size and rate are constant through the day."])


def sampling(r: random.Random, d: int, variant: str) -> Exercise:
    t, rate, f = r.choice([5000, 12000, 40000]), r.choice([1, 5, 10]), r.choice([0.2, 1, 2])
    kept = t * rate / 100
    err_head = t * f / 100 * rate / 100
    tail = t * f / 100 + t * (1 - f / 100) * rate / 100
    return Exercise(
        "sampling", "Head vs tail sampling", d, 0,
        f"Services produce {n(t)} traces/s; {f}% of traces contain an error. Head sampling keeps {rate}% at random.",
        [Part("kept", "Traces kept per second with head sampling", kept, ("trace/s",)),
         Part("errors_kept", "Error traces kept per second with head sampling", err_head, ("trace/s",)),
         Part("tail_kept", f"Traces kept per second with tail sampling: all errors + {rate}% of the rest", tail,
              ("trace/s",))],
        [f"Head: {n(t)} × {rate}% = {n(kept)} traces/s.", f"Errors among them: {n(t)} × {f}% × {rate}% = {n(err_head)}/s.",
         f"Tail: {n(t)} × {f}% + {n(t)} × {100 - f}% × {rate}% = {n(tail)}/s."],
        f"t, r, f = {t}, {rate / 100}, {f / 100}\nprint(t * r, t * f * r, t * f + t * (1 - f) * r)",
        "Tail sampling needs the whole trace before deciding. What does that cost the collector tier?",
        ["Errors are independent of the sampling decision."])


def stats_summary(r: random.Random, d: int, variant: str) -> Exercise:
    xs = [r.randrange(80, 140) for _ in range(7)] + [r.choice([450, 900])]
    mean, sd, med = statistics.fmean(xs), statistics.stdev(xs), statistics.median(xs)
    return Exercise(
        "stats_summary", "Mean, standard deviation, median", d, 0, f"Eight request latencies (ms): {xs}",
        [Part("mean", "Mean", mean, ("ms",)), Part("stdev", "Sample standard deviation (n − 1)", sd, ("ms",)),
         Part("median", "Median", med, ("ms",))],
        [f"Mean = Σx / 8 = {sum(xs)} / 8 = {n(mean)} ms.",
         f"Sample variance = Σ(x − x̄)² / 7 = {n(sd ** 2)}; s = {n(sd)} ms.",
         f"Median = mean of the 4th and 5th sorted values {sorted(xs)[3:5]} = {n(med)} ms."],
        f"import statistics as st\nxs = {xs}\nprint(st.fmean(xs), st.stdev(xs), st.median(xs))",
        "Which of the three would you put on a dashboard for this service, and why not the others?",
        ["The eight samples are representative."])


def bayes_alert(r: random.Random, d: int, variant: str) -> Exercise:
    p, sens, fpr = r.choice([0.001, 0.002, 0.005]), r.choice([0.95, 0.99]), r.choice([0.01, 0.02, 0.05])
    post = calc.bayes_posterior(p, sens, fpr)
    parts = [Part("precision", "Probability an alert is a real incident", post * 100, ("%",))]
    steps = [f"P(alert) = {sens}×{p} + {fpr}×{1 - p} = {n(sens * p + fpr * (1 - p))}.",
             f"P(real | alert) = {sens}×{p} / P(alert) = {n(post * 100)} %."]
    if d > 1:
        parts.append(Part("false_per_day", "False alerts per day (the rule evaluates once a minute)",
                          1440 * (1 - p) * fpr, ("", "alert/day")))
        steps.append(f"False alerts/day = 1,440 × {1 - p} × {fpr} = {n(1440 * (1 - p) * fpr)}.")
    return Exercise("bayes_alert", "Base rates and alert precision", d, 0,
                    f"In any one-minute evaluation there is a {p:.1%} chance of a real incident. The alert fires on "
                    f"{sens:.0%} of real incidents and on {fpr:.0%} of healthy minutes.", parts, steps,
                    f"p, s, f = {p}, {sens}, {fpr}\nprint(100 * s * p / (s * p + f * (1 - p)), 1440 * (1 - p) * f)",
                    "Your alert has 99% sensitivity and pages mostly noise. What do you change, and what do you give up?",
                    ["Minutes are independent."])


def zscore(r: random.Random, d: int, variant: str) -> Exercise:
    mu, sigma = r.choice([200, 350]), r.choice([20, 35])
    x = round(mu + sigma * r.choice([1.8, 2.6, 3.4, 4.1]))
    return Exercise(
        "zscore", "z-scores for anomaly detection", d, 0,
        f"p50 latency baseline over the last week: mean {mu} ms, standard deviation {sigma} ms. Now: {x} ms.",
        [Part("z", "z-score of the current value", (x - mu) / sigma, ("",))],
        [f"z = (x − μ)/σ = ({x} − {mu}) / {sigma} = {n((x - mu) / sigma)}."],
        f"print(({x} - {mu}) / {sigma})",
        "Is it anomalous at |z| > 3? Why can z-scores mislead for latency, and what would you use instead?",
        ["The baseline is roughly normal (latency usually isn't)."])


def error_budget(r: random.Random, d: int, variant: str) -> Exercise:
    slo, total, days = r.choice([0.999, 0.9995, 0.995]), r.choice([50e6, 120e6, 300e6]), r.choice([10, 12, 20])
    budget = (1 - slo) * total
    failed = round(budget * r.choice([0.4, 0.7, 1.1]))
    parts = [Part("budget", "Error budget for the 30-day window, in failed requests", budget, ("req", "")),
             Part("consumed_pct", "Share of the budget consumed so far", failed / budget * 100, ("%",))]
    steps = [f"Budget = (1 − {slo}) × {n(total)} = {n(budget)} failed requests.",
             f"Consumed = {n(failed)} / {n(budget)} = {n(failed / budget * 100)} %."]
    if d > 1:
        parts.append(Part("exhausted_day", "Day the budget runs out if failures continue at the same pace",
                          days * budget / failed, ("day", "")))
        steps.append(f"Pace = {n(failed)} / {days} per day → {n(budget)} / that = day {n(days * budget / failed)}.")
    return Exercise("error_budget", "Error budgets", d, 0,
                    f"SLO {slo:.2%} of requests succeed over 30 days. Expected traffic {n(total)} requests per 30 days. "
                    f"After {days} days, {n(failed)} requests have failed.", parts, steps,
                    f"b = (1 - {slo}) * {total}\nprint(b, 100 * {failed} / b, {days} * b / {failed})",
                    "Budget is nearly spent with 10 days left. What does your error-budget policy say you do next?",
                    ["Traffic arrives evenly across the 30 days."])


def burn_rate(r: random.Random, d: int, variant: str) -> Exercise:
    slo, req = r.choice([0.999, 0.995, 0.9995]), r.choice([360_000, 900_000, 1_800_000])
    errs = round(req * r.choice([2, 6, 14.4, 36]) * (1 - slo))
    burn = calc.burn_rate(errs / req, slo)
    parts = [Part("burn_rate", "Burn rate over the last hour", burn, ("",)),
             Part("hours_to_exhaust", "Hours until a full 30-day budget is gone at this burn rate", 720 / burn, ("h",))]
    steps = [f"Error ratio = {n(errs)} / {n(req)} = {n(errs / req)}.",
             f"Burn = ratio / (1 − SLO) = {n(errs / req)} / {n(1 - slo)} = {n(burn)}.",
             f"Time to exhaust = 720 h / {n(burn)} = {n(720 / burn)} h."]
    if d > 1:
        parts.append(Part("budget_per_hour", "Share of the 30-day budget spent in that one hour", burn / 720 * 100, ("%",)))
        steps.append(f"Per hour = {n(burn)} / 720 = {n(burn / 720 * 100)} %.")
    return Exercise("burn_rate", "Burn rates", d, 0,
                    f"SLO {slo:.2%}. In the last hour: {n(req)} requests, {n(errs)} errors.", parts, steps,
                    f"b = ({errs} / {req}) / (1 - {slo})\nprint(b, 720 / b, 100 * b / 720)",
                    "Why do multiwindow burn-rate alerts use both a long and a short window?",
                    ["30-day window = 720 h."])


# ---------------------------------------------------------------- phase 4: reliability, linear algebra, AI evaluation

def dot_product(r: random.Random, d: int, variant: str) -> Exercise:
    w = r.choice([(0.5, 0.3, 0.2), (0.4, 0.4, 0.2), (0.6, 0.2, 0.2)])
    z = (r.choice([1.2, 2.5, 3.1]), r.choice([0.4, 1.8, 2.9]), r.choice([-0.5, 0.8, 2.2]))
    score = sum(a * b for a, b in zip(w, z))
    return Exercise(
        "dot_product", "Weighted anomaly score (dot product)", d, 0,
        f"Signal z-scores now: error ratio {z[0]}, p99 latency {z[1]}, CPU saturation {z[2]}. Weights {list(w)}.",
        [Part("score", "Anomaly score w·z", score, ("",))],
        [f"w·z = {' + '.join(f'{a}×{b}' for a, b in zip(w, z))} = {n(score)}."],
        f"print(sum(a * b for a, b in zip({list(w)}, {list(z)})))",
        "The weights sum to 1. What does that buy you, and how would you learn the weights instead of guessing?",
        ["Signals are already z-normalised."])


def precision_recall(r: random.Random, d: int, variant: str) -> Exercise:
    tp, fp, fn = r.randint(40, 80), r.randint(5, 25), r.randint(3, 20)
    p, rc, f1 = calc.precision_recall_f1(tp, fp, fn)
    return Exercise(
        "precision_recall", "Evaluating an AI incident agent", d, 0,
        f"You replayed saved incidents through the AI SRE agent. Its `rollout_undo` proposals: {tp} correct, {fp} "
        f"proposed when rollback was wrong, {fn} bad rollouts it missed.",
        [Part("precision", "Precision", p * 100, ("%",)), Part("recall", "Recall", rc * 100, ("%",)),
         Part("f1", "F1 score", f1 * 100, ("%",))],
        [f"Precision = TP/(TP+FP) = {tp}/{tp + fp} = {n(p * 100)} %.", f"Recall = TP/(TP+FN) = {tp}/{tp + fn} = {n(rc * 100)} %.",
         f"F1 = 2PR/(P+R) = {n(f1 * 100)} %."],
        f"tp, fp, fn = {tp}, {fp}, {fn}\np, r = tp / (tp + fp), tp / (tp + fn)\nprint(100 * p, 100 * r, 200 * p * r / (p + r))",
        "Should this action be auto-approved? Defend a threshold using the cost of a false positive vs a false negative.",
        ["The replay set represents production incidents."])


def drift(r: random.Random, d: int, variant: str) -> Exercise:
    base_mu, sd, k = r.choice([0.82, 0.9]), r.choice([0.04, 0.06]), r.choice([16, 25, 36])
    now = round(base_mu - sd * r.choice([0.3, 0.6, 1.0]), 3)
    se = sd / math.sqrt(k)
    z = (now - base_mu) / se
    return Exercise(
        "drift", "Detecting model drift", d, 0,
        f"The agent's weekly diagnosis accuracy has been {base_mu} (per-incident std dev {sd}). This week, over {k} "
        f"incidents, mean accuracy is {now}.",
        [Part("std_error", "Standard error of this week's mean", se, ("",)),
         Part("z", "z-score of this week's mean against the baseline", z, ("",))],
        [f"SE = σ/√n = {sd}/√{k} = {n(se)}.", f"z = ({now} − {base_mu}) / {n(se)} = {n(z)}."],
        f"import math\nse = {sd} / math.sqrt({k})\nprint(se, ({now} - {base_mu}) / se)",
        "Is this drift or noise? What would you do before retraining or rolling back the prompt?",
        ["Incidents are independent and the baseline σ still holds."])


Generator = Callable[[random.Random, int, str], Exercise]
FAMILIES: dict[str, tuple[Generator, str]] = {
    "rates_errors_queue": (rates_errors_queue, "counter rates, error %, net queue growth"),
    "counter_reset": (counter_reset, "counter resets and increase()"),
    "utilization_law": (utilization_law, "U = X·S/c, capacity at a target"),
    "littles_law": (littles_law, "L = λW"),
    "simultaneous_queue": (simultaneous_queue, "two equations: per-consumer rate and ingress"),
    "time_to_exhaustion": (time_to_exhaustion, "memory slope, time to OOM"),
    "io_throughput": (io_throughput, "IOPS × block size"),
    "bdp": (bdp, "bandwidth-delay product, window-limited throughput"),
    "retry_amplification": (retry_amplification, "expected attempts, retry storms"),
    "latency_budget": (latency_budget, "request lifecycle: TCP, TLS, app, DB"),
    "error_ratio_aggregation": (error_ratio_aggregation, "sum before divide"),
    "linear_trend": (linear_trend, "least squares, forecast to capacity"),
    "drain_time": (drain_time, "dQ/dt, drain time, sensitivity"),
    "recovery_time": (recovery_time, "outage backlog and catch-up"),
    "kafka_lag": (kafka_lag, "partitions, consumers, lag growth"),
    "histogram_quantile": (histogram_quantile, "percentiles from buckets"),
    "availability": (availability, "serial and redundant availability"),
    "mm1": (mm1, "M/M/1 queueing"),
    "batching": (batching, "batch size vs throughput and latency"),
    "pipeline_bottleneck": (pipeline_bottleneck, "OTel → Kafka → Splunk capacity"),
    "exponential_growth": (exponential_growth, "doubling time, time to capacity"),
    "cardinality": (cardinality, "label combinations, series, memory"),
    "storage_retention": (storage_retention, "samples/s, GB/day, retention"),
    "telemetry_volume": (telemetry_volume, "log volume and licence cost"),
    "sampling": (sampling, "head vs tail trace sampling"),
    "stats_summary": (stats_summary, "mean, stdev, median"),
    "bayes_alert": (bayes_alert, "base rates and alert precision"),
    "zscore": (zscore, "z-scores"),
    "error_budget": (error_budget, "error budgets"),
    "burn_rate": (burn_rate, "burn rates"),
    "dot_product": (dot_product, "weighted scores"),
    "precision_recall": (precision_recall, "precision, recall, F1"),
    "drift": (drift, "standard error and drift"),
}


def generate(family: str, difficulty: int = 1, seed: int | None = None, variant: str = "standard") -> Exercise:
    if family not in FAMILIES:
        raise ValueError(f"unknown family {family!r}")
    seed = random.randrange(1, 10 ** 6) if seed is None else seed
    ex = FAMILIES[family][0](random.Random(seed), max(1, min(3, difficulty)), variant)
    ex.seed = seed
    return ex
