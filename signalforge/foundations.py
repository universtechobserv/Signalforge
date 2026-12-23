"""Foundation maths, taught through observability: the seven stages of MATH_ROADMAP.md as lessons with generated practice.

Every problem is SYNTHETIC and graded by code (grading.check_part), never by the language model.
"""
from __future__ import annotations

import math
import random
import statistics
from dataclasses import dataclass
from typing import Callable

from . import calc
from .exercises import Part, generate, n


@dataclass
class Problem:
    prompt: str
    parts: list[Part]
    steps: list[str]


@dataclass
class Lesson:
    id: str
    stage: int
    title: str
    level: str
    sessions: str
    explain: str
    example: str
    gen: Callable[[random.Random], Problem]

    def public(self) -> dict:
        return {"id": self.id, "stage": self.stage, "title": self.title, "level": self.level, "sessions": self.sessions,
                "explain": self.explain, "example": self.example}


STAGES = [
    (0, "Number sense refresh", "Class 6–9"),
    (1, "Algebra and straight lines", "Class 8–10"),
    (2, "Growth, logs and series", "Class 11"),
    (3, "Statistics and probability", "Class 10–12"),
    (4, "Calculus: the ideas", "Class 11–12"),
    (5, "Vectors and matrices", "Class 12"),
    (6, "Apply it: SignalForge problems", "BTech 2nd year"),
]


# ---------------------------------------------------------------- stage 0

def g_percent(r):
    reqs, p = r.choice([20_000, 40_000, 80_000, 120_000]), r.choice([0.5, 1.5, 2, 4])
    errs = round(reqs * p / 100)
    slo, window = r.choice([99.0, 99.5, 99.9]), r.choice([200_000, 1_000_000])
    budget = (100 - slo) / 100 * window
    return Problem(
        f"A checkout service handled {n(reqs)} requests in the last hour; {n(errs)} of them returned HTTP 5xx.\n"
        f"Its SLO says {slo}% of requests must succeed.",
        [Part("error_pct", "What percentage of requests failed?", 100 * errs / reqs, ("%",)),
         Part("budget", f"Under the SLO, how many of the next {n(window)} requests may fail?", budget, ("req", ""))],
        [f"Error % = errors ÷ requests × 100 = {n(errs)} ÷ {n(reqs)} × 100 = {n(100 * errs / reqs)} %.",
         f"Allowed to fail = (100 − {slo})% of {n(window)} = {n((100 - slo) / 100)} × {n(window)} = {n(budget)} requests."])


def g_units(r):
    lat, bps = r.choice([0.045, 0.12, 0.8, 1.75]), r.choice([1_500_000, 4_200_000, 12_000_000])
    return Problem(
        f"A Prometheus scrape takes {lat} s. A log shipper sends {n(bps)} bytes per second, all day.",
        [Part("ms", "The scrape time in milliseconds", lat * 1000, ("ms",)),
         Part("mbps", "The shipper's rate in MB per second (1 MB = 1,000,000 bytes)", bps / 1e6, ("MB/s",)),
         Part("gb_day", "How many GB it sends per day (1 GB = 1,000 MB)", bps * 86400 / 1e9, ("GB/day", "GB"))],
        [f"{lat} s × 1,000 ms/s = {n(lat * 1000)} ms.", f"{n(bps)} B/s ÷ 1,000,000 = {n(bps / 1e6)} MB/s.",
         f"Per day: {n(bps / 1e6)} MB/s × 86,400 s = {n(bps * 86400 / 1e6)} MB = {n(bps * 86400 / 1e9)} GB."])


def g_powers10(r):
    e = r.choice([12_000, 25_000, 40_000, 150_000])
    days = r.choice([7, 30])
    return Problem(
        f"An OpenShift cluster emits {n(e)} log events per second, around the clock.",
        [Part("per_day", "Events per day", e * 86400, ("event/day", "event", "")),
         Part("seconds", f"Seconds in {days} days", days * 86400, ("s",))],
        [f"One day = 24 × 60 × 60 = 86,400 s = 8.64 × 10⁴ s.",
         f"{n(e)} × 86,400 = {n(e * 86400)} ≈ {e * 86400:.3e} events/day.",
         f"{days} × 86,400 = {n(days * 86400)} s."])


def g_rearrange(r):
    backlog, net = r.choice([36_000, 54_000, 90_000, 150_000]), r.choice([150, 300, 600])
    peak, per = r.choice([7_000, 12_500, 30_000]), r.choice([450, 800, 1_200])
    return Problem(
        f"Kafka consumer lag is {n(backlog)} messages and is shrinking at a net {net} msg/s.\n"
        f"Separately: tomorrow's peak is {n(peak)} req/s and one pod handles {n(per)} req/s.",
        [Part("seconds", "How long until the lag reaches zero?", backlog / net, ("s",)),
         Part("pods", "How many pods do you need for the peak?", math.ceil(peak / per), ("pod", ""))],
        [f"rate = count ÷ time, so time = count ÷ rate = {n(backlog)} ÷ {net} = {n(backlog / net)} s.",
         f"capacity = pods × per_pod, so pods = {n(peak)} ÷ {n(per)} = {n(peak / per)}, rounded UP to "
         f"{math.ceil(peak / per)} (you can't run part of a pod)."])


def g_negative(r):
    q0, secs, rate = r.randrange(8_000, 20_000, 200), r.choice([60, 120, 300]), r.choice([10, 20, 25])
    q1 = q0 - rate * secs
    return Problem(
        f"queue_size (a gauge) read {n(q0)} at 14:00:00 and {n(q1)} {secs} seconds later.",
        [Part("rate", "Net rate of change of the queue (sign matters)", -rate, ("item/s", "msg/s")),
         Part("empty", "At this pace, how many more seconds until the queue is empty?", q1 / rate, ("s",))],
        [f"Later − earlier: ({n(q1)} − {n(q0)}) ÷ {secs} = {-rate} items/s. Negative means it is draining.",
         f"Time to empty = {n(q1)} ÷ {rate} = {n(q1 / rate)} s."])


# ---------------------------------------------------------------- stage 1

def g_delta(r):
    h, m, s = r.choice([9, 13, 22]), r.choice([55, 57, 58]), r.choice([0, 15, 30, 45])
    dt = r.choice([90, 150, 240, 330, 600])
    start = h * 3600 + m * 60 + s
    end = start + dt
    c0 = r.randrange(40_000, 90_000, 50)
    dc = r.randrange(2_000, 9_000, 25)
    fmt = lambda x: f"{x // 3600:02d}:{x % 3600 // 60:02d}:{x % 60:02d}"  # noqa: E731
    return Problem(
        f"http_requests_total read {n(c0)} at {fmt(start)} and {n(c0 + dc)} at {fmt(end)}.",
        [Part("dt", "Δt, in seconds", dt, ("s",)),
         Part("dr", "ΔR: how many requests happened in between", dc, ("req", ""))],
        [f"Δt = t₁ − t₀ = {fmt(end)} − {fmt(start)} = {dt // 60} min {dt % 60} s = {dt} s.",
         f"ΔR = R₁ − R₀ = {n(c0 + dc)} − {n(c0)} = {n(dc)} requests."])


def g_rate(r):
    rate, mins = r.choice([30, 45, 75, 120, 250]), r.choice([2, 5, 10])
    c0 = r.randrange(50_000, 400_000, 500)
    return Problem(
        f"http_requests_total went from {n(c0)} to {n(c0 + rate * mins * 60)} over {mins} minutes.",
        [Part("per_s", "Average request rate per second", rate, ("req/s",)),
         Part("per_min", "The same rate per minute", rate * 60, ("req/min",))],
        [f"ΔR = {n(rate * mins * 60)}; Δt = {mins} × 60 = {mins * 60} s.",
         f"rate = ΔR ÷ Δt = {n(rate * mins * 60)} ÷ {mins * 60} = {rate} req/s.", f"× 60 = {n(rate * 60)} req/min."])


def g_linear(r):
    pods, per, bg = r.choice([4, 6, 8]), r.choice([150, 200, 350]), r.choice([20, 40, 60])
    total = pods * per + bg
    return Problem(
        f"A load balancer sends traffic to {pods} identical pods, plus a fixed {bg} req/s of health checks that hit "
        f"the balancer itself. It reports {n(total)} req/s in total.",
        [Part("per_pod", "Requests per second handled by each pod", per, ("req/s",)),
         Part("with_two_more", "Total the balancer would report with 2 more pods at the same per-pod rate",
              (pods + 2) * per + bg, ("req/s",))],
        [f"Equation: {pods}c + {bg} = {n(total)}.", f"Subtract {bg}: {pods}c = {n(total - bg)}.",
         f"Divide by {pods}: c = {per} req/s.", f"({pods} + 2) × {per} + {bg} = {n((pods + 2) * per + bg)} req/s."])


def g_slope(r):
    x0, gap, y0, m = r.choice([1, 2, 3]), r.choice([4, 5, 8]), r.choice([180, 210, 400]), r.choice([6, 10, 12.5])
    return Problem(
        f"Disk used on a Prometheus server: day {x0}: {n(y0)} GB; day {x0 + gap}: {n(y0 + m * gap)} GB.",
        [Part("slope", "Growth rate (slope)", m, ("GB/day",))],
        [f"slope = Δy ÷ Δx = ({n(y0 + m * gap)} − {n(y0)}) ÷ ({x0 + gap} − {x0}) = {n(m * gap)} ÷ {gap} = {n(m)} GB/day."])


def g_line(r):
    now, m, cap, k = r.choice([300, 400, 620]), r.choice([8, 12, 15]), r.choice([1_000, 1_500]), r.choice([10, 20])
    return Problem(
        f"A Thanos store volume holds {n(now)} GB today and grows {m} GB per day. It is {n(cap)} GB in size.",
        [Part("after_k", f"Used space after {k} days", now + m * k, ("GB",)),
         Part("days_full", "Days until the volume is full", (cap - now) / m, ("day",))],
        [f"Line: y = {m}x + {now} (x = days from today).", f"x = {k}: y = {m} × {k} + {now} = {n(now + m * k)} GB.",
         f"Full when {m}x + {now} = {n(cap)} → {m}x = {n(cap - now)} → x = {n((cap - now) / m)} days."])


def g_simul(r):
    c, k = r.choice([20, 40, 60, 80]), r.choice([3, 4, 5])
    ingress = c * k + c // 2
    n1, n2 = k - 1, k + r.choice([1, 2])
    g1, g2 = ingress - n1 * c, ingress - n2 * c
    return Problem(
        f"A Kafka consumer group reads one queue. Ingress was the same in both windows.\n"
        f"Window A: {n1} consumers, queue grew at {n(g1)} msg/s.\n"
        f"Window B: {n2} consumers, queue changed at {n(g2)} msg/s.",
        [Part("per_consumer", "Messages per second one consumer processes (c)", c, ("msg/s", "item/s")),
         Part("ingress", "Ingress rate (I)", ingress, ("msg/s", "item/s"))],
        [f"A: I − {n1}c = {n(g1)}.   B: I − {n2}c = {n(g2)}.",
         f"A − B: ({n2} − {n1})c = {n(g1)} − ({n(g2)}) = {n(g1 - g2)} → c = {n(c)} msg/s.",
         f"Put c into A: I = {n(g1)} + {n1} × {n(c)} = {n(ingress)} msg/s."])


def g_inequality(r):
    per, u, peak = r.choice([200, 250, 400]), r.choice([0.6, 0.7, 0.8]), r.choice([3_000, 4_500, 9_000])
    need = math.ceil(peak / (per * u))
    return Problem(
        f"One pod can serve {per} req/s, but you keep every pod at or below {u:.0%} of that. Peak traffic is "
        f"{n(peak)} req/s.",
        [Part("pods", "Fewest pods that keep utilisation within the limit", need, ("pod", ""))],
        [f"Usable per pod = {per} × {u} = {n(per * u)} req/s.", f"Need n × {n(per * u)} ≥ {n(peak)} → n ≥ {n(peak / (per * u))}.",
         f"Round up: n = {need}."])


# ---------------------------------------------------------------- stage 2

def g_powers(r):
    start, k = r.choice([1, 2, 5, 10]), r.choice([6, 8, 10])
    return Problem(
        f"A latency histogram uses exponential buckets: the first upper bound is {start} ms and each next bound is "
        "double the previous one.",
        [Part("bound", f"Upper bound of bucket number {k}", start * 2 ** (k - 1), ("ms",)),
         Part("factor", f"How many times bigger is bucket {k} than bucket 1?", 2 ** (k - 1), ("",))],
        [f"Bucket k = {start} × 2^(k − 1). Bucket {k}: {start} × 2^{k - 1} = {start} × {2 ** (k - 1)} = "
         f"{n(start * 2 ** (k - 1))} ms.", f"Ratio = 2^{k - 1} = {2 ** (k - 1)}."])


def g_growth(r):
    start, g, days = r.choice([1.5, 2, 3.2]), r.choice([2, 3, 5]), r.choice([7, 10, 14, 30])
    end = start * (1 + g / 100) ** days
    return Problem(
        f"Splunk ingest is {start} TB/day today and grows {g}% per day, compounding.",
        [Part("after", f"Ingest per day after {days} days", end, ("TB/day", "TB"))],
        [f"Each day multiplies by 1 + {g}/100 = {1 + g / 100}.",
         f"After {days} days: {start} × {1 + g / 100}^{days} = {start} × {n((1 + g / 100) ** days)} = {n(end)} TB/day."])


def g_logs(r):
    g, start, target = r.choice([2, 3, 4, 7]), r.choice([2, 3]), r.choice([10, 12])
    dbl = math.log(2) / math.log(1 + g / 100)
    return Problem(
        f"Active time series grow {g}% per day. Today: {start} million. Prometheus is sized for {target} million.",
        [Part("double", "Days for the series count to double", dbl, ("day",)),
         Part("reach", "Days until it reaches the sized limit", calc.growth_days(g / 100, start, target), ("day",))],
        [f"Solve (1 + {g / 100})^t = 2 → t = log 2 ÷ log {1 + g / 100} = {n(dbl)} days.",
         f"Solve {start} × {1 + g / 100}^t = {target} → t = log({target}/{start}) ÷ log {1 + g / 100} = "
         f"{n(calc.growth_days(g / 100, start, target))} days."])


def g_series(r):
    p, retries, rps = r.choice([0.2, 0.3, 0.4, 0.6]), r.choice([2, 3, 4]), r.choice([1_000, 2_500])
    e = calc.expected_attempts(p, retries)
    return Problem(
        f"Each call to a payment API fails with probability {p}, independently. Clients retry up to {retries} "
        f"times. Clients send {n(rps)} req/s.",
        [Part("attempts", "Expected attempts per request", e, ("", "attempt")),
         Part("backend", "Request rate the payment API actually sees", rps * e, ("req/s",))],
        [f"Attempt k+1 happens only if the first k failed: probability p^k.",
         f"E = 1 + {' + '.join(f'{p}^{k}' for k in range(1, retries + 1))} = {n(e)}.",
         f"Backend = {n(rps)} × {n(e)} = {n(rps * e)} req/s."])


# ---------------------------------------------------------------- stage 3

def g_mean_median(r):
    xs = [r.randrange(90, 160) for _ in range(6)] + [r.choice([600, 950, 1400])]
    r.shuffle(xs)
    return Problem(
        f"Seven request latencies from one trace sample, in ms: {xs}",
        [Part("mean", "Mean latency", statistics.fmean(xs), ("ms",)),
         Part("median", "Median latency", statistics.median(xs), ("ms",))],
        [f"Mean = sum ÷ count = {sum(xs)} ÷ 7 = {n(statistics.fmean(xs))} ms.",
         f"Sorted: {sorted(xs)}. Median = the 4th value = {n(statistics.median(xs))} ms. One slow request moved the mean, "
         "not the median."])


def g_grouped(r):
    les = [0.1, 0.25, 0.5, 1.0]
    per = [r.randint(300, 600), r.randint(150, 300), r.randint(40, 120), r.randint(5, 30), 0]
    cum = [sum(per[:i + 1]) for i in range(len(per))]
    buckets = list(zip(les + [math.inf], cum))
    rows = "\n".join(f'  le="{"+Inf" if math.isinf(le) else le}"  {n(c)}' for le, c in buckets)
    p50, p90 = calc.histogram_quantile(0.5, buckets), calc.histogram_quantile(0.9, buckets)
    return Problem(
        f"Request-duration histogram (cumulative counts, seconds):\n{rows}",
        [Part("p50", "Median (p50) using the grouped-median formula", p50, ("s",)),
         Part("p90", "p90, the same way with 0.9 × n instead of n/2", p90, ("s",))],
        [f"n = {n(cum[-1])}. Median rank = n/2 = {n(cum[-1] / 2)}; p90 rank = 0.9n = {n(0.9 * cum[-1])}.",
         "For each: find the first bucket whose cumulative count reaches the rank. l = its lower bound, cf = cumulative "
         "count before it, f = its own count, h = its width.",
         f"value = l + ((rank − cf) ÷ f) × h → p50 = {n(p50)} s, p90 = {n(p90)} s."])


def g_stdev(r):
    xs = [r.randrange(20, 60, 2) for _ in range(5)]
    mu, sd = statistics.fmean(xs), statistics.pstdev(xs)
    return Problem(
        f"Five scrape durations in ms: {xs}. Use the NCERT Class 11 definition (divide by n).",
        [Part("mean", "Mean", mu, ("ms",)), Part("sd", "Standard deviation", sd, ("ms",))],
        [f"Mean = {sum(xs)} ÷ 5 = {n(mu)} ms.",
         f"Squared deviations: {[n((x - mu) ** 2) for x in xs]}; their mean = {n(sd ** 2)}.",
         f"σ = √{n(sd ** 2)} = {n(sd)} ms."])


def g_probability(r):
    p = r.choice([0.5, 1, 2, 5])
    q = p / 100
    return Problem(
        f"Two replicas of a service each go down {p}% of the time, independently of each other.",
        [Part("both", "Percentage of time both are down", q * q * 100, ("%",)),
         Part("any", "Percentage of time at least one is down", (1 - (1 - q) ** 2) * 100, ("%",))],
        [f"'And' with independent events multiplies: {q} × {q} = {q * q:.6g} = {n(q * q * 100)} %.",
         f"'At least one' = 1 − P(neither) = 1 − (1 − {q})² = {n((1 - (1 - q) ** 2) * 100)} %."])


def g_bayes(r):
    p, sens, fpr = r.choice([0.001, 0.002, 0.005]), r.choice([0.95, 0.99]), r.choice([0.01, 0.02, 0.05])
    post = calc.bayes_posterior(p, sens, fpr)
    return Problem(
        f"In any minute, the chance of a real incident is {p:.1%}. The alert fires on {sens:.0%} of incident minutes "
        f"and on {fpr:.0%} of healthy minutes.",
        [Part("precision", "When the alert fires, the probability it's a real incident", post * 100, ("%",))],
        [f"Imagine 100,000 minutes: {n(100_000 * p)} have incidents → {n(100_000 * p * sens)} true alerts.",
         f"{n(100_000 * (1 - p))} healthy minutes → {n(100_000 * (1 - p) * fpr)} false alerts.",
         f"Real ÷ all alerts = {n(100_000 * p * sens)} ÷ {n(100_000 * (p * sens + (1 - p) * fpr))} = {n(post * 100)} %."])


def g_zscore(r):
    mu, sd = r.choice([180, 200, 350]), r.choice([20, 25, 40])
    x = mu + sd * r.choice([1.5, 2.4, 3.6])
    return Problem(
        f"Over the last week, p50 latency averaged {mu} ms with a standard deviation of {sd} ms. Right now it's {n(x)} ms.",
        [Part("z", "z-score of the current value", (x - mu) / sd, ("",))],
        [f"z = (x − mean) ÷ sd = ({n(x)} − {mu}) ÷ {sd} = {n((x - mu) / sd)}."])


# ---------------------------------------------------------------- stage 4

def g_derivative(r):
    a, b, t = r.choice([1, 2, 3]), r.choice([5, 10, 20]), r.choice([4, 8, 10])
    return Problem(
        f"During a load test, queue size follows Q(t) = {a}t² + {b}t items (t in seconds).",
        [Part("instant", f"Rate of change at exactly t = {t} s", 2 * a * t + b, ("item/s", "msg/s")),
         Part("average", f"Average rate between t = {t} and t = {t + 1}", a * (2 * t + 1) + b, ("item/s", "msg/s"))],
        [f"Derivative: Q'(t) = {2 * a}t + {b}. At t = {t}: {2 * a} × {t} + {b} = {2 * a * t + b} items/s.",
         f"Average: Q({t + 1}) − Q({t}) = {a * (t + 1) ** 2 + b * (t + 1)} − {a * t * t + b * t} = {a * (2 * t + 1) + b} "
         "items over 1 s. Close to the derivative; a shorter window gets closer, which is why short-window rate() "
         "approximates it."])


def g_area(r):
    segs = [(r.choice([80, 120, 200]), r.choice([3, 5])), (r.choice([300, 450, 600]), r.choice([1, 2])),
            (r.choice([100, 150]), r.choice([4, 6]))]
    total = sum(rate * mins * 60 for rate, mins in segs)
    secs = sum(mins * 60 for _, mins in segs)
    desc = ", then ".join(f"{rate} req/s for {mins} min" for rate, mins in segs)
    return Problem(
        f"Traffic during a deploy: {desc}.",
        [Part("total", "Total requests over the whole period", total, ("req", "")),
         Part("avg", "Average request rate over the whole period", total / secs, ("req/s",))],
        ["Each segment is a rectangle: rate × time." +
         "".join(f" {rate} × {mins * 60} = {n(rate * mins * 60)}." for rate, mins in segs),
         f"Total = {n(total)} requests (the area under the rate graph).",
         f"Average = {n(total)} ÷ {secs} s = {n(total / secs)} req/s."])


def g_minimum(r):
    best, c = r.choice([10, 20, 25, 40]), r.choice([1, 2, 4])
    a = c * best * best
    return Problem(
        f"For an exporter, cost per item (ms) at batch size b is C(b) = {n(a)}/b + {c}b: the first term is fixed "
        "overhead shared across the batch, the second is waiting for the batch to fill.",
        [Part("b", "Batch size b that minimises C(b)", best, ("", "item")),
         Part("cost", "The minimum cost per item", 2 * c * best, ("ms",))],
        [f"At a minimum the slope is zero: C'(b) = −{n(a)}/b² + {c} = 0.",
         f"b² = {n(a)} ÷ {c} = {n(a / c)} → b = {best}.", f"C({best}) = {n(a / best)} + {c * best} = {2 * c * best} ms."])


# ---------------------------------------------------------------- stage 5

def g_dot(r):
    w = r.choice([(0.5, 0.3, 0.2), (0.4, 0.4, 0.2), (0.6, 0.2, 0.2)])
    z = (r.choice([1.2, 2.5, 3.0]), r.choice([0.5, 1.8, 2.9]), r.choice([-0.5, 1.0, 2.2]))
    s = sum(a * b for a, b in zip(w, z))
    return Problem(
        f"An anomaly score weights three z-scores. Weights w = {w}; current z = (error ratio {z[0]}, p99 latency "
        f"{z[1]}, CPU saturation {z[2]}).",
        [Part("score", "Score w · z", s, ("",))],
        [f"Multiply matching entries and add: {' + '.join(f'{a} × {b}' for a, b in zip(w, z))} = {n(s)}."])


def g_matrix(r):
    a, b = r.choice([0.6, 0.7, 0.8, 0.9]), r.choice([0.1, 0.2, 0.3, 0.4])
    x, y = r.choice([1_000, 2_000, 4_000]), r.choice([500, 1_500, 3_000])
    la, lb = a * x + b * y, (1 - a) * x + (1 - b) * y
    return Problem(
        "A global load balancer routes users from two edge locations to two regions. Routing matrix "
        f"(rows = regions A, B; columns = edges 1, 2):\n  [ {a}  {b} ]\n  [ {n(1 - a)}  {n(1 - b)} ]\n"
        f"Edge 1 receives {n(x)} req/s; edge 2 receives {n(y)} req/s.",
        [Part("region_a", "Load on region A", la, ("req/s",)), Part("region_b", "Load on region B", lb, ("req/s",))],
        [f"Region A = row 1 · input = {a} × {n(x)} + {b} × {n(y)} = {n(la)} req/s.",
         f"Region B = {n(1 - a)} × {n(x)} + {n(1 - b)} × {n(y)} = {n(lb)} req/s.",
         f"Check: {n(la)} + {n(lb)} = {n(x + y)}; every column sums to 1, so no traffic is lost."])


# ---------------------------------------------------------------- stage 6: the SignalForge course's own problems

def from_family(family: str) -> Callable[[random.Random], Problem]:
    def gen(r: random.Random) -> Problem:
        ex = generate(family, 1, seed=r.randrange(1, 10 ** 6))
        return Problem(ex.scenario, ex.parts, ex.steps)
    return gen


L = Lesson
LESSONS: list[Lesson] = [
    L("percent", 0, "Percentages: error rates and SLOs", "Class 6–8", "1, 13, 64",
      "A percentage is a fraction out of 100. In monitoring the classic one is the error rate: errors ÷ requests × 100.\n\n"
      "The word 'of' means multiply: 0.5% of 36,000 requests is 0.005 × 36,000 = 180 errors.\n\n"
      "An SLO is a percentage too. 99.9% must succeed, so 0.1% may fail: that slice is the error budget.",
      "1,250 errors out of 50,000 requests: 1,250 ÷ 50,000 = 0.025, × 100 = 2.5%. A 99.5% SLO on the same 50,000 "
      "allows 0.5% × 50,000 = 0.005 × 50,000 = 250 failures, so this window used its budget five times over.", g_percent),
    L("units", 0, "Units and conversions", "Class 6–8", "1, 7, 22, 47",
      "Every number in monitoring carries a unit, and the unit is half the meaning: 120 is useless, 120 req/s is a "
      "fact.\n\nTime: 1 s = 1,000 ms; 1 min = 60 s; 1 h = 3,600 s; 1 day = 86,400 s. Data (disks and billing use "
      "decimal): 1 KB = 1,000 bytes, 1 MB = 1,000 KB, 1 GB = 1,000 MB.\n\nGoing to a smaller unit, multiply; going to "
      "a bigger unit, divide. Units multiply and divide like numbers: MB/s × s = MB.",
      "A scrape takes 0.35 s = 0.35 × 1,000 = 350 ms. A shipper sends 2,500,000 bytes/s ÷ 1,000,000 = 2.5 MB/s. In an "
      "hour: 2.5 MB/s × 3,600 s = 9,000 MB = 9 GB (the 's' cancels, leaving MB).", g_units),
    L("powers10", 0, "Powers of ten and big numbers", "Class 7–9", "43, 47, 58",
      "Telemetry numbers get big fast. 10³ = thousand, 10⁶ = million, 10⁹ = billion. In Indian units, 1 lakh = 10⁵ "
      "and 1 crore = 10⁷.\n\nScientific notation writes 2,160,000,000 as 2.16 × 10⁹. Multiplying adds the powers "
      "(10⁴ × 10⁴ = 10⁸); dividing subtracts them.",
      "25,000 events/s × 86,400 s/day = 2.5 × 10⁴ × 8.64 × 10⁴ = 21.6 × 10⁸ = 2.16 × 10⁹ events per day: 2.16 billion, "
      "or 216 crore.", g_powers10),
    L("rearrange", 0, "Rearranging formulas", "Class 8–9", "18, 24, 31",
      "A formula is a balance. Whatever you do to one side, do to the other, and you can solve for any letter.\n\n"
      "rate = count ÷ time becomes count = rate × time, and time = count ÷ rate.\n\ncapacity = pods × per_pod becomes "
      "pods = capacity ÷ per_pod. Always round pods UP: 15.6 pods means you need 16.",
      "Lag of 54,000 messages draining at a net 300 msg/s: time = 54,000 ÷ 300 = 180 s. Peak 7,000 req/s with 450 "
      "req/s per pod: 7,000 ÷ 450 = 15.6, so 16 pods.", g_rearrange),
    L("negative", 0, "Later minus earlier: signs", "Class 7", "1, 18",
      "Change is always later minus earlier. A positive answer means growing, a negative one means shrinking.\n\nA "
      "gauge (queue size, memory) can go up or down, so its change can be negative. A counter only goes up; if it "
      "drops, the process restarted.",
      "Queue 9,000 at 10:00:00 and 6,600 at 10:02:00: (6,600 − 9,000) ÷ 120 = −20 items/s. Draining at 20 items/s, "
      "the remaining 6,600 take 330 s.", g_negative),
    L("delta", 1, "Δ: change between two readings", "Class 9–10", "1, 2",
      "Δ (delta) means 'change in'. Δt = t₁ − t₀ is how much time passed; t₀ and t₁ are just labels for the first "
      "and second reading.\n\nThe same symbol works for any metric: ΔR = R₁ − R₀ is how many requests happened.\n\n"
      "Across an hour boundary, count up in pieces: 09:58:30 → 10:00:00 is 90 s, then on to 10:01:00 is 60 s more.",
      "09:58:30 to 10:01:00 = 90 s + 60 s = 150 s. A counter going 48,200 → 51,950 gives ΔR = 3,750 requests.", g_delta),
    L("rate", 1, "Rates: ΔR ÷ Δt", "Class 9–10", "1, 2, 44",
      "A rate is change in a quantity divided by change in time: rate = ΔR ÷ Δt. It's the speed of a counter, like "
      "km/h on a car's odometer.\n\nPrometheus' rate() does exactly this (and also handles restarts). Always convert "
      "the window to seconds first: req/s is the standard unit.",
      "72,000 → 81,000 over 5 minutes: ΔR = 9,000, Δt = 300 s, rate = 9,000 ÷ 300 = 30 req/s, which is 30 × 60 = "
      "1,800 req/min.", g_rate),
    L("linear", 1, "Solving for an unknown", "Class 8–9", "3, 16",
      "When one number is unknown, call it x (or c for 'capacity') and write the relationship as an equation. Then "
      "undo the operations in reverse order: first undo + and −, then × and ÷.",
      "6 pods plus 40 req/s of health checks show 1,240 req/s total: 6c + 40 = 1,240 → 6c = 1,200 → c = 200 req/s per "
      "pod.", g_linear),
    L("slope", 1, "Slope from two points", "Class 9–10", "14, 59",
      "On a graph of a metric against time, slope = rise ÷ run = Δy ÷ Δx. Its unit is the y-unit per x-unit: GB per "
      "day, requests per second.\n\nA rate IS a slope. A steeper line means faster growth.",
      "Disk at day 3 = 210 GB, at day 7 = 250 GB: slope = (250 − 210) ÷ (7 − 3) = 40 ÷ 4 = 10 GB/day.", g_slope),
    L("line", 1, "y = mx + c: forecasting", "Class 10–11", "14, 69",
      "A straight line is y = mx + c. m is the slope (growth per day) and c is the starting value (today).\n\nTo "
      "forecast, plug in x. To find WHEN you hit a limit, set y to the limit and solve for x.",
      "Disk 400 GB today, growing 12 GB/day: y = 12x + 400. Full at 1,000 GB: 12x + 400 = 1,000 → 12x = 600 → x = 50 "
      "days.", g_line),
    L("simultaneous", 1, "Two equations, two unknowns", "Class 10", "16",
      "Two unknowns need two equations. Write both, then subtract one from the other so one unknown cancels "
      "(elimination). Solve for the remaining one and put it back into either equation.\n\nIn queues: net growth = "
      "ingress − consumers × per-consumer rate.",
      "Window A, 2 consumers: I − 2c = 60. Window B, 5 consumers: I − 5c = −30. Subtract: 3c = 90 → c = 30 msg/s. Then "
      "I = 60 + 2 × 30 = 120 msg/s.", g_simul),
    L("inequality", 1, "Inequalities: capacity limits", "Class 11", "17, 36",
      "Capacity questions are 'at least' or 'at most' questions: ≥ and ≤. Solve them like equations, with one rule: "
      "multiplying or dividing by a negative number flips the sign.\n\nFor pods, solve the inequality and round up.",
      "Pods serve 250 req/s but stay at or below 70%: 175 req/s usable. Need n × 175 ≥ 4,000 → n ≥ 22.9 → 23 pods.",
      g_inequality),
    L("powers", 2, "Powers and doubling", "Class 8–11", "23, 52",
      "A power is repeated multiplication: 2⁵ = 2 × 2 × 2 × 2 × 2 = 32. Doubling k times multiplies by 2ᵏ.\n\n"
      "Prometheus exponential histogram buckets work this way: each bound is the previous one times a factor.",
      "Buckets start at 5 ms and double: 5, 10, 20, 40, 80, 160. The 6th is 5 × 2⁵ = 160 ms.", g_powers),
    L("growth", 2, "Compound growth", "Class 8–11", "37, 71",
      "Simple growth adds the same amount each day. Compound growth multiplies by the same factor (1 + g) each day, "
      "so the increase itself grows.\n\nAfter n days: start × (1 + g)ⁿ.",
      "2 TB/day growing 5% per day: day 1 is 2 × 1.05 = 2.1, day 2 is 2.205, and after 14 days 2 × 1.05¹⁴ ≈ 3.96 "
      "TB/day.", g_growth),
    L("logs", 2, "Logarithms: how many steps?", "Class 11", "37, 71",
      "A logarithm answers 'what power?'. log₁₀(1,000) = 3 because 10³ = 1,000.\n\nFor growth, it answers 'how many "
      "days?': if (1 + g)ᵗ = ratio, then t = log(ratio) ÷ log(1 + g). Any log base works, as long as you use the same "
      "one top and bottom.",
      "Doubling at 5% per day: t = log 2 ÷ log 1.05 = 0.30103 ÷ 0.02119 = 14.2 days.", g_logs),
    L("series", 2, "Geometric series: retries", "Class 11", "29, 32",
      "A geometric series adds terms that each multiply by the same ratio: 1 + p + p² + p³ …\n\nRetries create one. "
      "The first attempt always happens; a retry only happens if every earlier attempt failed, with probability "
      "p, p², and so on.",
      "Failure probability 0.5 and up to 2 retries: 1 + 0.5 + 0.25 = 1.75 attempts per request, so 1,000 req/s "
      "becomes 1,750 req/s on the backend.", g_series),
    L("mean_median", 3, "Mean vs median", "Class 10", "23, 51",
      "Mean = sum ÷ count. Median = the middle value once sorted (for an even count, the average of the two middle "
      "ones).\n\nOne slow request drags the mean up but barely moves the median. That's why dashboards show p50 and "
      "p95, not averages.",
      "100, 110, 120, 130, 900 ms: mean = 1,260 ÷ 5 = 252 ms, median = 120 ms. The median describes what users "
      "actually experienced.", g_mean_median),
    L("grouped", 3, "Grouped median = histogram_quantile", "Class 10", "23, 52",
      "Class 10 taught the median of grouped data: median = l + ((n/2 − cf) ÷ f) × h, where l is the lower edge of "
      "the class holding the middle value, cf the cumulative count before it, f its own count and h its width.\n\n"
      "Prometheus histograms are grouped data. Replace n/2 with q × n and you have histogram_quantile() for any "
      "percentile.",
      "Buckets ≤0.1 s: 50, ≤0.25 s: 90, ≤0.5 s: 100 (cumulative). p95 rank = 95 falls in 0.25–0.5 (cf = 90, f = 10, "
      "h = 0.25): 0.25 + ((95 − 90) ÷ 10) × 0.25 = 0.375 s.", g_grouped),
    L("stdev", 3, "Spread: standard deviation", "Class 11", "51, 61, 77",
      "Standard deviation measures how spread out values are. Steps: find the mean, subtract it from each value, "
      "square those differences, average them (that's the variance), then take the square root.\n\nNCERT Class 11 "
      "divides by n. Later statistics often divides by n − 1 for a sample; SignalForge says which it wants.",
      "4, 6, 8: mean 6; differences −2, 0, 2; squares 4, 0, 4; average 8 ÷ 3 = 2.667; σ = √2.667 = 1.633.", g_stdev),
    L("probability", 3, "Probability: and, or, at least one", "Class 10–11", "11, 34",
      "A probability is between 0 (never) and 1 (always). For independent events, 'A and B' multiplies: P(A) × P(B).\n\n"
      "'At least one' is easiest backwards: 1 − P(none of them).",
      "Each replica is down 1% of the time, independently. Both down: 0.01 × 0.01 = 0.0001 = 0.01%. At least one down: "
      "1 − 0.99² = 1 − 0.9801 = 1.99%.", g_probability),
    L("bayes", 3, "Bayes: is this alert real?", "Class 12", "53, 62, 82",
      "P(A | B) means 'probability of A given that B happened'. An alert's accuracy is P(alert | incident), but what "
      "on-call needs is P(incident | alert), and they're very different when incidents are rare.\n\nThe easy way: "
      "imagine a large number of minutes and count.",
      "Incidents in 1 of every 1,000 minutes; the alert catches 99%; it false-fires on 2% of healthy minutes. In "
      "10,000 minutes: 10 incidents → 9.9 true alerts; 9,990 healthy → 199.8 false alerts. Real share = 9.9 ÷ 209.7 = "
      "4.7%.", g_bayes),
    L("zscore", 3, "z-scores", "Class 11–12", "77, 83",
      "A z-score says how many standard deviations a value is from the mean: z = (x − mean) ÷ sd.\n\n|z| above 3 is "
      "rare for normally distributed data. Latency is usually not normal (it has a long tail), so treat z-scores on "
      "latency with care.",
      "Mean 200 ms, sd 25 ms, now 290 ms: z = (290 − 200) ÷ 25 = 3.6.", g_zscore),
    L("derivative", 4, "Derivative: rate at an instant", "Class 11–12", "59",
      "An average rate is change over an interval. Shrink the interval towards zero and you get the rate at one "
      "instant: the derivative, the slope of the curve at that point.\n\nFor powers, the rule is d/dt (tⁿ) = n·tⁿ⁻¹, "
      "so d/dt (at² + bt) = 2at + b.",
      "Q(t) = 2t² + 10t. Q'(t) = 4t + 10, so at t = 5 the queue grows at 30 items/s. Over 5 → 6 the average is "
      "Q(6) − Q(5) = 132 − 100 = 32 items/s: close, and closer for shorter windows.", g_derivative),
    L("area", 4, "Area under a rate = total", "Class 12", "41, 68",
      "If the rate is constant, total = rate × time: the area of a rectangle on the rate graph. If the rate changes, "
      "add up the rectangles. That sum, taken to the limit, is an integral.\n\nError-budget burn is the area under the "
      "error-rate curve.",
      "120 req/s for 5 min, then 300 req/s for 2 min: 120 × 300 + 300 × 120 = 36,000 + 36,000 = 72,000 requests.",
      g_area),
    L("minimum", 4, "Finding a minimum", "Class 12", "78",
      "At the lowest point of a smooth curve, the slope is zero. So to minimise C(b), set its derivative to zero and "
      "solve.\n\nTrade-offs often look like C(b) = A/b + C·b: one term falls as b grows, the other rises, and the best "
      "b balances them.",
      "C(b) = 800/b + 2b: C'(b) = −800/b² + 2 = 0 → b² = 400 → b = 20, and C(20) = 40 + 40 = 80.", g_minimum),
    L("dot", 5, "Vectors and the dot product", "Class 12", "74",
      "A vector is an ordered list of numbers, like (error z, latency z, CPU z). The dot product multiplies matching "
      "entries and adds them up.\n\nA weighted score IS a dot product of weights with signals.",
      "Weights (0.5, 0.3, 0.2) and z-scores (2, 1, 4): 0.5 × 2 + 0.3 × 1 + 0.2 × 4 = 1 + 0.3 + 0.8 = 2.1.", g_dot),
    L("matrix", 5, "Matrices: routing traffic", "Class 12", "76",
      "A matrix is a grid of numbers. Multiplying a matrix by a vector gives one dot product per row: row i · input = "
      "output i.\n\nIn routing, each column says how one source splits its traffic, and each row collects what one "
      "destination receives.",
      "M = [[0.7, 0.2], [0.3, 0.8]], input (1,000, 500): A = 0.7 × 1,000 + 0.2 × 500 = 800; B = 0.3 × 1,000 + 0.8 × "
      "500 = 700. Total 1,500 is preserved.", g_matrix),
    L("app_littles", 6, "Little's Law: L = λW", "BTech queueing", "24, 26",
      "In a steady system, average number inside = arrival rate × average time inside: L = λW. It links a gauge (in "
      "flight) to a counter rate and a latency.",
      "800 req/s with 250 ms mean latency: L = 800 × 0.25 = 200 requests in flight.", from_family("littles_law")),
    L("app_drain", 6, "Queue drain time", "Class 10 algebra, applied", "31, 38",
      "Net change = ingress − egress. A backlog drains only when egress > ingress, and time = backlog ÷ (egress − "
      "ingress). Close to balance, small changes in egress swing drain time a lot.",
      "Backlog 90,000, ingress 1,500 msg/s, egress 2,000 msg/s: 90,000 ÷ 500 = 180 s.", from_family("drain_time")),
    L("app_kafka", 6, "Kafka lag", "Applied algebra", "33",
      "One partition feeds at most one consumer in a group, so active consumers = min(consumers, partitions). Lag "
      "grows at producers − active × per-consumer rate.",
      "12 partitions, 16 consumers at 1,200 msg/s, producers 15,000 msg/s: active 12, growth 15,000 − 14,400 = 600 "
      "msg/s.", from_family("kafka_lag")),
    L("app_burn", 6, "Error budgets and burn rate", "Applied percentages", "66, 67",
      "Burn rate = observed error ratio ÷ allowed error ratio (1 − SLO). A burn rate of 1 spends the budget exactly "
      "over the window; 14.4 spends a 30-day budget in about 2 days.",
      "SLO 99.9% (allowed 0.1%), observed 1.44% errors: burn = 1.44 ÷ 0.1 = 14.4; 720 h ÷ 14.4 = 50 h to exhaust.",
      from_family("burn_rate")),
]
BY_ID = {lesson.id: lesson for lesson in LESSONS}
