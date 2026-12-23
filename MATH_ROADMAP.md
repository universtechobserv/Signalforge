# Maths roadmap: from Class 10 (2002) to SignalForge

You finished Class 10 maths in 2002. SignalForge's 90 sessions end at roughly the level of **Class 11–12 maths
plus the probability, statistics and queueing taught in the 2nd year of an Indian BTech/BSc**. This document maps
the gap and gives you a route across it: what to learn, in what order, where it is taught in India, where to
learn it for free, and which SignalForge sessions need it.

The good news first: **most day-to-day SRE maths is Class 9–11 level**. Rates, percentages, units, straight lines
and simultaneous equations cover the first 21 sessions. The harder material (probability, calculus, matrices)
arrives gradually, months later.

---

## 1. Where each topic is taught in India

| What SignalForge needs | Indian level (NCERT / university) | First SignalForge use |
|---|---|---|
| Fractions, percentages, ratios, units | Class 6–8 | Session 1 |
| Negative numbers, order of operations, powers of 10 | Class 7–9 | Session 1 |
| Rearranging formulas, linear equations | Class 8–9 | Session 1 |
| Straight-line graphs, slope (Δy/Δx) | Class 9–10 (coordinate geometry), Class 11 (Straight Lines) | Session 1 |
| Simultaneous equations (two unknowns) | Class 10 (pair of linear equations) | Session 16 |
| Mean, median of grouped data | Class 10 (Statistics) | Session 23 |
| Linear inequalities | Class 11 | Session 17 |
| Exponents and logarithms | Class 9–11 (logs are often taught with Class 11 functions or in ICSE Class 9) | Session 37 |
| Geometric series (1 + p + p² + …) | Class 11 (Sequences and Series) | Session 29 |
| Variance, standard deviation | Class 11 (Statistics) | Session 51 |
| Probability basics | Class 10–11 | Session 11 |
| Conditional probability, Bayes' theorem | Class 12 (Probability) | Session 53 |
| Derivatives (rate of change, slope of a curve) | Class 11 (Limits and Derivatives), Class 12 (Applications of Derivatives) | Session 59 |
| Maxima and minima | Class 12 | Session 78 |
| Integrals (area under a curve) | Class 12 | Session 68 |
| Vectors, dot product | Class 12 | Session 74 |
| Matrices | Class 12 | Session 76 |
| Least-squares regression | Class 11 Statistics for Economics touches it; properly in BSc/BTech statistics | Session 14 (simple version), 69 |
| Queueing theory (Little's Law, M/M/1) | BTech CSE/IT 2nd year, often a subject called "Probability and Queueing Theory"; also Operations Research | Session 24 |
| Gradients (several variables) | BTech 1st year engineering mathematics | Session 78 |
| Precision, recall, drift | Machine-learning courses (final-year BTech, MTech, online) | Session 81 |

**In one line:** sessions 1–21 need Class 8–10 maths, refreshed. Sessions 22–63 need Class 11–12. Sessions 64–90
add a few BTech 2nd-year topics, and SignalForge teaches those in context.

---

## 2. The route

Seven stages. Each lists what to learn and a **self-check**. When you can do the self-check without notes, move on.
At 30 minutes a day the estimates below are realistic for an adult who has been away from maths; go slower if you
need to. Mastery over speed is SignalForge's own rule.

The stages overlap with the course: you don't have to finish all seven before Session 1. The table at the end
shows what to have done before each phase.

### Stage 0: Number sense refresh (Class 6–9) — about 2–3 weeks

This is what you need before Session 1.

- Fractions, decimals and percentages, and converting between them (3/8 = 0.375 = 37.5 %).
- Ratios and "per" (requests **per** second, rupees **per** litre).
- Negative numbers, and why order matters in subtraction (later − earlier).
- Order of operations: brackets first, then × and ÷, then + and −.
- Powers of 10 and scientific notation (1.5 × 10⁶ = 1,500,000).
- **Units:** seconds/minutes/hours, KB/MB/GB, and that units multiply and divide like numbers (km ÷ h = km/h).
- **Rearranging a formula:** if speed = distance ÷ time, then time = distance ÷ speed.

**Self-check**
1. Write 3/8 as a percentage.
2. How many MB in 2.5 GB (1 GB = 1,000 MB)?
3. Rearrange d = s × t to give t.
4. Calculate (4.8 × 10³) ÷ (1.2 × 10¹).

### Stage 1: Algebra and straight lines (Class 8–10) — about 3–4 weeks

Needed during sessions 1–21.

- Variables: a letter standing for a number you don't know yet.
- Solving linear equations (2x + 3 = 11).
- The Δ notation: Δt = t₁ − t₀, "change in".
- **Slope = Δy / Δx.** A rate is a slope: requests per second is the slope of the counter against time.
- Straight-line graphs: y = mx + c, where m is the slope and c is where it crosses the y-axis.
- **Simultaneous equations** with two unknowns: substitution and elimination (Class 10 "pair of linear equations").
- Linear inequalities (3x − 5 < 16), used for capacity limits.

**Self-check**
1. Solve 2x + 3 = 11.
2. What is the slope between the points (2, 10) and (6, 30)?
3. Solve x + y = 10 and x − y = 4.
4. Solve 3x − 5 < 16.

### Stage 2: Growth, logs and series (Class 11) — about 3 weeks

Needed for sessions 22–42.

- Powers and roots: 2¹⁰, √, and the rules for multiplying powers.
- **Exponential growth:** something that grows by the same *percentage* each step (compound interest is the
  familiar example).
- **Logarithms:** the reverse of powers. log₁₀(1000) = 3 because 10³ = 1000. Logs answer "how many steps until …?"
  (doubling time, days until the disk is full).
- **Geometric series:** 1 + p + p² + … , used for retries.
- Rational functions such as y = b / (o + b·c), used for batching. You only need to read and evaluate these.

**Self-check**
1. What is 2¹⁰?
2. What is log₁₀(1000)?
3. A value of 100 grows 10 % per day. What is it after 2 days?
4. Add 1 + 0.5 + 0.25 + 0.125.

### Stage 3: Statistics and probability (Class 10–12) — about 4–5 weeks

Needed for sessions 43–63.

- Mean, median and mode, and why the mean misleads when there are outliers (one 900 ms request among 100 ms ones).
- **The Class 10 "median of grouped data" formula:** median = l + ((n/2 − cf) / f) × h. **This is exactly how
  Prometheus's `histogram_quantile()` estimates p95 and p99.** Replace n/2 with 0.95·n and it is the same
  interpolation. You learnt the core of percentile maths in 2002.
- Variance and standard deviation (Class 11): how spread out the values are.
- Probability: P(A), "and" vs "or", independent events.
- **Conditional probability and Bayes' theorem** (Class 12): why an alert that is "99 % accurate" can still be
  mostly false alarms when real incidents are rare.
- z-scores: how many standard deviations a value is from the mean.

**Self-check**
1. What is the mean of 2, 4 and 9?
2. What is the median of 3, 1, 8 and 6?
3. What is the probability of two fair coin tosses both landing heads?
4. Why would you report a median or p95 latency instead of the mean?

### Stage 4: Calculus, the ideas only (Class 11–12) — about 4 weeks

Needed for sessions 59–79. You need the meaning, not exam-level technique.

- **Derivative = slope at a point**, or the instantaneous rate of change. PromQL's `rate()` and `deriv()` are
  approximations of this.
- dQ/dt = ingress − egress: how fast the queue changes. You use this idea from Session 18; the notation comes here.
- Maxima and minima: where the slope is zero, used to find the cheapest batch size.
- **Integral = area under a curve = total accumulated.** A rate of 5 req/s for 60 s gives 300 requests: that
  is an integral of a flat line. Error-budget burn is the same idea.

**Self-check**
1. What is the slope of y = 3x + 2?
2. A queue receives 5 items/s and nothing leaves. How many items arrive in 60 s, and why is that "area under a line"?

### Stage 5: Vectors and matrices (Class 12) — about 2–3 weeks

Needed for sessions 74–79.

- A vector is a list of numbers, for example (error z-score, latency z-score, CPU z-score).
- **Dot product:** multiply matching entries and add them. A weighted score is a dot product.
- A matrix is a table of numbers; multiplying it by a vector applies many weighted sums at once.

**Self-check**
1. Calculate (1, 2) · (3, 4).

### Stage 6: Applied topics (BTech 2nd year and beyond)

SignalForge teaches these *in context*, so you don't need a separate course. You will meet them as:
- **Queueing:** Little's Law L = λW (session 24) and M/M/1 queues (session 27).
- **Regression:** fitting a straight line through noisy points (sessions 14, 69, 79).
- **Optimisation and gradients:** finding the best value of a trade-off (session 78).
- **Evaluation metrics:** precision, recall, F1 and drift for the AI SRE agent (sessions 81–87).

---

## 3. What to have done before each phase

| SignalForge phase | Sessions | Stages done before you start |
|---|---|---|
| OS, networking and algebra | 1–21 | Stage 0, and Stage 1 in progress |
| Distributed systems and systems maths | 22–42 | Stages 1–2 |
| Observability from first principles | 43–63 | Stage 3 (Stage 4 started by session 59) |
| Reliability architecture and AI systems | 64–90 | Stages 4–5 |

A sustainable rhythm: on days you aren't doing a SignalForge session, spend 20–30 minutes on the current stage.
Two foundation days per course session works well.

---

## 4. Free places to learn each stage

- **NCERT textbooks (Classes 6–12)**, free PDFs on the NCERT website. Exactly the Indian syllabus above, with
  worked examples and exercises. Class 9–12 maths books cover Stages 0–5.
- **Khan Academy**: short videos and practice for arithmetic, algebra, statistics, probability and calculus. Free,
  with some content in Hindi. Good for Stages 0–3.
- **3Blue1Brown on YouTube**: the "Essence of calculus" and "Essence of linear algebra" series explain *meaning*
  visually. Good for Stages 4–5, after the basics.
- **NPTEL** (free IIT/IISc courses): probability and statistics courses for Stage 3 and beyond, and queueing
  theory if you want depth past what SignalForge covers.
- **The SignalForge tutor.** Type `Teach me <topic> from basics`, for example `Teach me logarithms from basics`. It
  explains, then gives you one question to try first.

---

## 5. How to study after a long gap

- **Write every step by hand.** Write the formula, then the numbers, then the units. Most errors are in a skipped
  step, not in understanding.
- **Say what the symbols mean in words** before you calculate: "Δt is how much time passed".
- **Check units every time.** If the units come out wrong, the formula is wrong, whatever the number says.
- **Use a calculator for arithmetic, never for setting up the equation.** SignalForge marks your reasoning, not your
  long division.
- **Expect to forget, and plan for it.** SignalForge brings weak topics back after 1, 3, 7 and 14 sessions for
  exactly this reason. Forgetting is how memory works, not a sign of a problem.

---

## Self-check answers

<details>
<summary>Open only after trying</summary>

**Stage 0:** (1) 37.5 % (2) 2,500 MB (3) t = d ÷ s (4) 400, which is 4 × 10²

**Stage 1:** (1) x = 4 (2) slope = (30 − 10) ÷ (6 − 2) = 5 (3) x = 7, y = 3 (4) x < 7

**Stage 2:** (1) 1,024 (2) 3 (3) 121, not 120: the second day's 10 % is on 110 (4) 1.875

**Stage 3:** (1) 5 (2) 4.5, the average of the middle two values 3 and 6 (3) 1/4 (4) A few very slow requests drag
the mean up, so it describes nobody's actual experience; the median and p95 describe what most users see.

**Stage 4:** (1) 3 (2) 300 items. Plot the rate (5) against time: it's a flat line, and the rectangle under it is
5 high and 60 wide. Its area, 5 × 60 = 300, is the total that arrived.

**Stage 5:** (1) 1×3 + 2×4 = 11

</details>
