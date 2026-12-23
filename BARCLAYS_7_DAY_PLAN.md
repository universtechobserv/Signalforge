# Barclays VP Platform Engineering (Agentic AI): 7-day plan, 3 hours a day

Goal: in 7 days, reach a solid **intermediate** level you can demonstrate. That means you rebuild your Python, then
**build** each thing the job description lists at small scale, and can explain the design, trade-offs and risks out
loud, including LangChain and LangGraph code line by line.

**Work through it in the portal:** http://localhost:8088 (start it with `make sf-portal-up` from the repo root).
The *Barclays VP interview* path has 12 stages that unlock one after another. Each stage is assessed: coding
exercises are checked by tests, quizzes need 80%, and build tasks are a checklist. The days below say which stages to
finish.

## What they will test (decoded from barclayinterview.txt)

| JD line | What "intermediate" looks like in the interview | Portal stage | Day |
|---|---|---|---|
| Strong, production-grade Python | Read and write typed, tested Python; decorators, generators, async, pydantic | 1–4 | 1, 2 |
| LangChain/LangGraph/AutoGen/ADK/CrewAI | Build and explain a LangChain chain and a LangGraph graph line by line; know when you'd pick another framework | 5, 6 | 3 |
| Multi-agent frameworks, multi-step reasoning | The agent loop, ReAct, supervisor and router patterns, workflow vs agent | 7 | 4 |
| MCPs, data sources, tool/API integrations | Built an MCP server; tools vs resources vs prompts; transports, auth, least privilege | 8 | 4 |
| Code-assist tools like Claude | Used Claude Code with your own MCP server; can say what you check by hand | 8 | 4 |
| Evaluation, hallucinations, guardrails, compliance | A replay eval with precision/recall; layered guardrails | 9 | 5 |
| Vector databases, LLM orchestration | Incident-memory RAG with embeddings; chunking, hybrid search, metadata filters | 10 | 5 |
| Docker, Kubernetes for agentic systems | Agent and MCP server on kind with RBAC and probes; scaling, leader election, observability | 11 | 6 |
| VP expectations: risk and controls, change, business acumen, strategy, LEAD, values | 6–8 STAR stories, a 30-60-90 plan, a platform roadmap, an AI risk framing | 11, 12 | 6, 7 |

## Your strongest asset: this repo

The **AI SRE lab** already shows most of the JD: a multi-step agent (rules first, LLM second), a bounded action
space, policy guardrails, human approval, audit trail, verification and rollback, self-monitoring, Kubernetes RBAC,
and a known-gaps list. The build tasks *extend it*, so by Day 7 you have one coherent story:

> "I built an AI SRE agent on Kubernetes; I rebuilt its reasoning as a LangGraph graph, exposed its tools over MCP,
> added an evaluation harness and incident memory with a vector store, and here is how I'd take it to production in
> a regulated bank."

Know the existing lab cold before you claim it: re-read [the main README](../README.md) (the "seven ideas" and
"known gaps" sections).

## Daily rhythm (3 hours)

| Block | Time | What |
|---|---|---|
| Python | 60 min (Days 1–2: 120 min) | The portal's Python and framework stages: read the lesson, do the exercises, pass the quiz. |
| Build | 70 min | The day's build task in the repo. Stop at "works", not "perfect". |
| Break | 10 min | Away from the screen. |
| Explain | 30 min | Answer the day's questions **out loud**, timed at 2 minutes each. Use the tutor's *Interview me* button. Record yourself on Days 4 and 6. |

**Every coding exercise has three steps, and all three complete it** (the third is in
[PLATFORM_TRACK.md](PLATFORM_TRACK.md): package it as a container, run it on Kubernetes and explain it on Google
Cloud, at a level that rises with each stage):

1. **Solve it in the portal's editor** until its tests pass. That's quick feedback.
2. **Build it as a proper project, by hand**, in `Signalforge/learning/<exercise>/` (for `b1.rate`: `learning/b1-rate/`):
   ```bash
   cd Signalforge/learning && mkdir b1-rate && cd b1-rate
   py -3.12 -m venv .venv && source .venv/Scripts/activate
   # write: .gitignore, pyproject.toml, README.md, src/b1_rate/__init__.py, src/b1_rate/core.py, tests/test_core.py
   pip install -e ".[dev]" && pytest
   ```
   Then click **Check my project**. It checks the venv, `.gitignore`, `pyproject.toml` (including the libraries the
   exercise imports), the README, the package, and that your tests and the exercise's tests both pass on your
   `core.py`. Your first one, [learning/error-rate](learning/error-rate/README.md), explains why each piece exists.
   Write the files from memory. By Day 3 it should take you five minutes, and "how do you structure a Python
   project?" becomes an easy interview answer.
3. **Ship it**: a `Dockerfile`, `k8s/app.yaml` and `deploy/GCP.md` in the same folder. Then
   `make sf-ship UNIT=b1.rate STEP=container`, `make sf-break UNIT=b1.rate STEP=container` (diagnose the broken copy),
   and the same with `STEP=k8s`. Click **Check** for each in the portal. The first time takes about an hour. After
   that, copy your previous exercise's files and add only the level's new idea: about 15 minutes. The JD's line
   "Docker, Kubernetes for agentic systems" is then backed by 29 images you built and 58 failures you diagnosed.

**How to learn the Python, not just pass it:** write each exercise yourself first. Use **Hint** before
**Show a reference solution**. If you do look at a reference, close it and rewrite the code from memory: that's
what makes it stick. Then use **Explain differently** or **Interview me** until you can explain each line.

Everything runs locally and free: the tutor uses your Ollama `qwen3.5:9b`, and you have the embedding models
`bge-m3` and `nomic-embed-text` for Day 5.

---

## Day 1: Python basics, rebuilt (portal stages 1–2)

**Python (120 min):** stage 1 (values, strings, lists, dicts, loops) and stage 2 (functions, comprehensions,
exceptions, JSON). Ten exercises, all using monitoring data: rates, error percentages, status counts, log parsing,
retries.

**Build (40 min):** re-read the main README and `agent/ai_sre/llm.py`. Draw the AI SRE agent's flow: sweep/webhook →
evidence → rules triage → LLM → guardrails → propose → approve → execute → verify. Mark which steps are deterministic.

**Explain**
- Walk me through an agentic system you've built.
- Why is "the LLM picks from a candidate list" safer than "the LLM writes a command"?
- In Python, what's the difference between a list and a dict, and when do you use each? (Easy, but say it fluently.)

**Done when:** stages 1 and 2 are complete, and you can draw your agent from memory.

---

## Day 2: Production Python (portal stages 3–4)

**Python (120 min):** stage 3 (dataclasses, type hints, decorators, generators, context managers, pytest) and stage 4
(async/await, `asyncio.gather`, timeouts, pydantic validation). These are the exact features LangChain and LangGraph
are built from: `@tool` is a decorator, graph state is a `TypedDict`, streaming is a generator, and structured output
is pydantic.

**Build (40 min):** write a one-page design note for the AI SRE agent: components, data flow, trust boundaries (where
untrusted text enters: logs and alerts), failure modes, and the control for each.

**Explain**
- What makes Python code "production-grade"? (Types, tests, error handling, timeouts, logging, small functions.)
- Why use async for an agent that calls many tools?
- How do you stop an LLM's malformed output from causing an action? (Schema validation with pydantic, allow-lists.)

**Done when:** stages 3 and 4 are complete, and the design note exists.

---

## Day 3: LangChain and LangGraph (portal stages 5–6)

`pip install langgraph langchain-ollama` in the repo's `.venv` (the portal already has what its exercises need).

**Python (60 min):** stage 5 (prompts, models, parsers, tools, LCEL `|`) and stage 6 (state, nodes, reducers,
conditional edges, checkpointer, `interrupt`). The exercises use a fake model, so they're fast and repeatable.

**Build (70 min)** — `labs/day3_graph.py`, the real thing on Ollama:
1. Rebuild the triage flow as a graph: `collect_evidence → rules_triage → llm_diagnose → guardrail_check → (approve | escalate)`.
2. `llm_diagnose` uses `ChatOllama(model="qwen3.5:9b")` on a saved evidence JSON from the agent.
3. If rules and LLM disagree, route to `escalate`.
4. A checkpointer and an `interrupt` before any action; resume it with `Command(resume=True)`.

**Explain:** go through your graph **line by line** out loud: what each import is, what the state is, what each node
returns, why the reducer, what `compile()` does, and why the checkpointer. This is the "explain LangChain and
LangGraph" skill.
- Chain vs graph: when do you need LangGraph?
- How do you implement human approval in a graph, and what makes it survive a restart?
- How do you test a graph whose nodes call an LLM?

**Done when:** stages 5 and 6 are complete, and your graph runs on Ollama and pauses for approval.

---

## Day 4: Agents, multi-agent and MCP (portal stages 7–8)

`pip install mcp`

**Python (60 min):** stage 7 (write the agent loop yourself, then the patterns: ReAct, router, supervisor,
planner–executor, reflection) and stage 8 (MCP tools, resources, prompts, transports, security; describe a function
as a tool schema).

**Build (70 min)** — `labs/day4_mcp_server.py`:
```python
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("ai-sre-lab")

@mcp.tool()
def promql(query: str) -> str:
    """Run a read-only PromQL instant query against the lab's Prometheus."""
    ...

if __name__ == "__main__":
    mcp.run()
```
1. Tools: `promql(query)`, `list_open_incidents()`, `incident_report(id)`. All read-only.
2. One resource: the agent's config.
3. Connect it to **Claude Code**: `claude mcp add ai-sre-lab -- <venv-python> labs/day4_mcp_server.py`. Inject a
   fault (`make fault-oom`) and investigate it through your server.
4. Stretch: use the same server from your Day 3 graph.

Then tick the stage 7 and 8 build tasks in the portal.

**Explain** (record yourself)
- When would you NOT use an agent? When would you split one agent into several?
- What problem does MCP solve? How would you secure an MCP server inside a bank?
- How did you use Claude Code, and what did you check by hand?

**Done when:** stages 7 and 8 are complete, and Claude Code answers a question using your MCP server.

---

## Day 5: Evals, guardrails and RAG (portal stages 9–10)

`pip install chromadb`

**Python (60 min):** stage 9 (precision/recall, groundedness check, policy guard) and stage 10 (cosine similarity,
chunking with overlap, top-k with metadata filters).

**Build (70 min)**
1. A golden set of 20 evidence/expected-category pairs (JSONL), replayed through your graph: accuracy, plus precision
   and recall for `rollout_undo`.
2. A groundedness check (use your stage 9 code) and a prompt-injection test case.
3. Incident memory: embed past reports with `bge-m3` into Chroma with metadata; add a `similar_incidents` tool.
4. Re-run the eval with and without memory. The comparison is your best interview number.

**Explain**
- How do you know an agent is good enough to auto-approve an action?
- How do you measure and reduce hallucinations?
- How would you choose a vector database for a bank?

**Done when:** stages 9 and 10 are complete, and you can quote your numbers.

---

## Day 6: Platform, Kubernetes, system design and risk (portal stage 11)

**Learn (40 min):** stage 11: stateless workers with durable state, leader election, probes, RBAC, model gateway,
MCP registry, eval-gated CI/CD, OpenTelemetry, and bank governance (the PRA's SS1/23 model risk principles,
operational resilience, segregation of duties).

**Build (90 min)**
1. Containerise the MCP server and deploy it into kind with a read-only ServiceAccount and probes (the agent's
   manifests are your template).
2. A timed 45-minute system design on paper: *"A platform for 50 teams to build and run AI agents safely at
   Barclays."* Cover tenancy, model gateway, tool registry, eval gates, observability, cost, human-in-the-loop and a
   kill switch.
3. A one-page risk register: prompt injection, hallucinated action, data leakage, runaway cost, drift and
   over-privileged tools, each with a control and a metric.

**Explain** (record yourself): the design question in 10 minutes; how you scale a stateful agent; what you'd put in
front of a risk committee before an agent acts on production.

**Done when:** stage 11 is complete.

---

## Day 7: VP behaviours, stories and a full mock (portal stage 12)

**Learn (30 min):** stage 12: Barclays values (Respect, Integrity, Service, Excellence, Stewardship), Mindset
(Empower, Challenge, Drive), LEAD (Listen and be authentic, Energise and inspire, Align across the enterprise,
Develop others), and STAR done well.

**Prepare (60 min):** 6–8 STAR stories: risk and controls; change and transformation; business acumen in money
terms; strategic thinking; developing others; aligning conflicting stakeholders; a failure; this week's AI agent with
its numbers. Paste each into the stage 12 task notes and click **Tutor feedback on my notes**. Then a 30-60-90 day
plan.

**Mock (60 min):** a full mock interview: 20 minutes technical deep-dive on your agent, 20 minutes system design,
20 minutes behavioural. Use the tutor's *Interview me* button stage by stage, or the Claude tutor (`make sf-chat`,
then "Mock interview"). Fix the two weakest answers and re-record them.

**Questions for the panel:** how they govern model risk for agents today; which framework they've standardised on;
how eval results gate releases; what "good" looks like in six months.

**Done when:** stage 12 is complete: the whole Barclays path is done.

---

## Interview-day checklist

- A **2-minute pitch** and a **10-minute deep-dive** of your agent, using the same diagram for both.
- Be ready to explain **a LangGraph file line by line**: state, nodes, reducer, edges, compile, checkpointer, interrupt.
- Lead with numbers from Day 5: eval accuracy, precision for auto-approve, the change memory made.
- For every design answer, name a **risk and its control**. In a bank, that's what separates VP from senior engineer.
- If you don't know something, say how you'd find out and who you'd involve.

## If you fall behind

Protect the order: Python (1–4) → LangChain/LangGraph (5–6) → evals (9) → stories (12). Skip build stretch goals
first, then the RAG build (keep its quiz), then the MCP build (keep its lesson and quiz). Never skip the out-loud practice.
