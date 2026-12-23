# SignalForge: Telemetry Math & AI Reliability Lab

A 90-session course built from [SignalForge_ChatGPT_Project_Instructions_Under8000.md](SignalForge_ChatGPT_Project_Instructions_Under8000.md):
30 min maths, 20 min observability/SRE, 10 min architecture defense per session, with a Claude tutor that runs
the sessions as an agent. Edit that file to change how the tutor behaves; it is the tutor's system prompt, verbatim.

## Start

From the repo root, in Git Bash (on this machine `PYTHON` must point at the venv):

```bash
PY="$PWD/.venv/Scripts/python.exe"
make PYTHON="$PY" sf-setup                 # once
export ANTHROPIC_API_KEY=sk-ant-...        # the tutor needs a key; the drill doesn't
make PYTHON="$PY" sf-chat                  # then type: Start SignalForge
```

No key yet? `make PYTHON="$PY" sf-drill` runs the next session's exercise offline and checks your numbers and units.

## The portal: start here

```bash
make sf-portal-up          # from the repo root: builds and starts the container
```

Open **http://localhost:8088**. Three learning paths, each a sequence of stages that **unlock one after another**:

| Path | Stages | How a stage is assessed |
|---|---|---|
| **Barclays VP interview** (current focus) | 12: Python basics → production Python → async/pydantic → LangChain → LangGraph → agents → MCP → evals → RAG → platform → VP behaviours | Lessons read; coding exercises pass their tests **and** are rebuilt as a proper project (below); quizzes ≥ 80%; build tasks ticked |
| **Maths foundations** | 7 (the stages of [MATH_ROADMAP.md](MATH_ROADMAP.md)) | Every lesson mastered: 3 problems in a row without "Show solution" |
| **SignalForge 90-session course** | 4 phases | One auto-graded exercise per session, solved without the solution |

The tutor panel uses your **local Ollama** (from the container it reaches the host at `host.docker.internal:11434`).
It explains, hints, reviews code and STAR stories, and plays interviewer. It never sees quiz answers, and it only
sees reference code once you've passed or revealed it. **The checker, not the model, decides what passes.**

**The one-year plan, side by side with Barclays.** Two more paths come straight from
[Claude_project_Plan/](Claude_project_Plan/LEARNING_PLAN.md): **Maths for AI · year** (Phases 0–10 of `LEARNING_PLAN.md`)
and **AI builder · year** (M0–M14 of `AI_TRACK.md`). The portal reads those files when it starts, so after a monthly
update, `make sf-portal-up` picks up the new text. The **Today** tab, which opens first, puts both plans into one day:

- the week of the plan (week 1 = Monday 7 December 2026), and whether each path is ahead, on track or behind
- today's timetable from `LEARNING_PLAN.md` section 3 (weekday, Saturday, Sunday or December sprint day), with the
  next unit for each block
- **work that counts twice**: the maths practice lessons are shared with Maths foundations, and Barclays stages pass the
  AI modules they teach (B4/B5 → M2, B10 → M4, B5/B7 → M5, B6/B7 → M6, B8 → M7, B9 → M9: the plan's test-out rule).
  While the Barclays plan is running, it takes the AI block.
- the **interview drill** from `INTERVIEW_PRACTICE.md`: 5 questions a day in the file's pattern, with a timer. Type
  what you said, and the local model scores it with the file's rubric (code clamps the scores, caps brevity when you
  ran over time, and counts filler words). Sunday is a mock from your weakest banks.
- the **job gates** from `CAREER_PLAN.md`: stages are checked from your progress, the rest you tick.

**Python first: 10 chapters.** The first path is Python from zero, following the four modules of DeepLearning.AI's
free [AI Python for Beginners](https://www.deeplearning.ai/courses/ai-python-for-beginners) with monitoring examples
and your local Ollama model: 1 first program and data types · 2 text and calculations · 3 variables and LLM prompts ·
4 built-in functions and input · 5 lists and for loops · 6 dictionaries · 7 decisions and while loops, then **your
calculator** (the Phase 0 checkpoint) · 8 files and CSV · 9 your own functions and errors, **your first project
folder** · 10 packages, APIs and **calling your own AI model**. Each chapter is a lesson plus exercises checked by tests,
and names the course videos that match. Code: `signalforge/paths/python_first.py`.

**Your route: one order through every path.** The first card on the Today page shows the single next step, and
**Continue** always opens it. The order (`signalforge/route.py`): the **10 Python chapters** → **the Phase 0 gate** of
Maths for AI (the chapters already cover it) → **Barclays B1–B2** → **Barclays B3–B12, with one maths practice after
each stage** → **the year**: Maths for AI and AI builder stages in plan-week order. Done units and stages passed by
test-out are skipped. The path tabs show the same units grouped by path; the route decides what's next.

**The dashboard** sits below the route. It shows completion by area (Python, maths, containers,
Kubernetes, Google Cloud, AI, interview speaking) and by path, a 28-day activity strip and your streak, all from
recorded progress. Below that is **understanding and fear**: a one-minute daily check-in where you rate each area for
understanding (1–5) and for how nervous you'd be if asked about it (1–5). The dashboard tracks both as 0–100 indexes
over time, and sets your ratings against the evidence. It flags fear your record already disproves ("proof"), fear
plus days without touching the area ("avoiding"), and high confidence with no proof yet. After 4 scored interview
answers it also shows measured nerves: filler words and score, early vs recent. Code: `signalforge/dashboard.py`.

**AI journey** (the tab after Today) turns section 2 of `AI_TRACK.md` into a page: the eras of building with AI,
from prompt engineering through RAG, tools, agents, MCP, context engineering, multi-agent and harness engineering,
plus evals/guardrails/cost and fine-tuning, with a "First" era for Python before them. Each era says what it means for
RCA work and lists the existing stages that complete it (Python chapters, Barclays stages, AI builder modules; test-out
credits count). **You are here** is the era holding your next route step, so it moves with Continue. **Deep dives**
are one-page explainers linked from the page and from the eras they touch (first: *Ontology*, in
`signalforge/explainers/ontology.md`; add a file there and a row to `DEEP_DIVES` for more). Code:
`signalforge/journey.py`.

**Latest releases** on the same page come from public RSS/Atom feeds (OpenAI, Google DeepMind, Google Research,
Microsoft Research, Hugging Face, AWS ML, GitHub AI, the MCP blog, OpenTelemetry, CNCF, Simon Willison), fetched when
you open the page and cached for 6 hours in `data/news_cache.json`. Each post is tagged with the eras it talks about
(posts matching none are dropped), the newest 3 also appear on their era's card, and posts since your last visit are
marked **New**. One bad feed never empties the list: earlier posts are kept. Sources and keywords: `signalforge/news.py`.

**Start with Windows.** Run `make sf-autostart-install` once, from the repo root. It turns on Docker Desktop's "start
when you sign in" setting and adds a Startup shortcut to `scripts/portal-autostart.ps1`. At each sign-in, that script
waits for Docker, brings the portal up if it isn't already, and opens http://localhost:8088. Each run is logged in
`data/autostart.log`. Undo it with `make sf-autostart-remove`.

**The ship step: containers, Kubernetes and Google Cloud.** After the project step, every coding exercise is
packaged as an image (`Dockerfile`), deployed to the lab's kind cluster (`k8s/*.yaml`) and explained on GCP
(`deploy/GCP.md`: networking, access, configuration, deployment steps). `make sf-ship UNIT=<id> STEP=container|k8s`
builds and deploys on your machine and saves evidence in `data/ship/`. `make sf-break` starts a copy with one hidden
fault to diagnose, and the portal grades your diagnosis against a salted hash, so the answer isn't on disk in plain
text. The level rises with each Barclays stage (12 levels). The guide is [PLATFORM_TRACK.md](PLATFORM_TRACK.md); the
code is `signalforge/ship.py` and `ship_levels.py`. Set `SIGNALFORGE_SHIP_STEP=0` to turn the step off.

**The project step.** A coding exercise is complete only when you've also built it by hand as a proper Python
project in `Signalforge/learning/<exercise>/`. That means a venv, `.gitignore`, `pyproject.toml`, a README, a
`src/<package>/` package with your solution in `core.py`, and your own tests. **Check my project** inspects the
folder (mounted read-only into the container) and runs both your tests and the exercise's tests on your `core.py`.
[learning/error-rate](learning/error-rate/README.md) is the worked example. The check is in
`signalforge/project.py`; set `SIGNALFORGE_PROJECT_STEP=0` to turn it off.

- Progress is saved in `Signalforge/data/progress.json` on your disk, so it survives rebuilds.
- The portal runs the code you type, so it's published on **127.0.0.1 only**, as a non-root user, with a 30-second
  limit per run, in a container capped at 1 GB and 2 CPUs.
- Without Docker: `make PYTHON=... sf-portal` (same data folder). Stop the container with `make sf-portal-down`.
- The plan for the week: [BARCLAYS_7_DAY_PLAN.md](BARCLAYS_7_DAY_PLAN.md).

## Other ways to learn

| Mode | What it does | Needs |
|---|---|---|
| **Maths UI** `sf-maths` → http://localhost:8095 | The 7 stages of [MATH_ROADMAP.md](MATH_ROADMAP.md) as 31 lessons, every idea taught through monitoring examples, with endless generated practice. The grader checks numbers and units; a local Ollama model explains, hints and reviews your working. Three solved in a row (without "Show solution") masters a lesson. | Ollama (optional: the grader works without it) |
| **Tutor** `sf-chat` | Runs the session protocol: recall quiz, one challenge, waits for your derivation, critiques maths, units and assumptions, asks the architecture question, scores you, logs the row. Commands from the instructions work: `Start SignalForge`, `Continue`, `Session N`, `Weekly review`, `Mock interview`, `Show full solution`. | API key |
| **Drill** `sf-drill` | Offline: one exercise from the plan, checks numbers and units, names the likely slip (×60, ÷100, bits vs bytes…). Scores at most 3, because it can't judge a derivation or a defense. | nothing |
| **Lab** `lab/calculator.py` | The hands-on project: implement the calculator yourself, test with `sf-lab-test`, or tell the tutor "my calculator is ready" and it runs your tests. | nothing |

## Why the tutor is an agent, and what it can't do

The tutor is Claude Opus 5.5 in a tool-use loop that runs locally. It works through nine tools rather than from memory:

| Tool | Why it exists |
|---|---|
| `get_learner_state`, `get_session_plan` | Picks up where you left off; puts due reviews first. |
| `new_exercise` | Synthetic data from 33 generators. **The answer key stays in the tool**, so the tutor can't give it away before you attempt (rule 1). |
| `check_answer` | Grades your numbers and units and names the likely slip. It returns the expected value only when you're right or after 3 attempts. |
| `reveal_solution` | Only after an attempt or "Show full solution": derivation, Python check, and a new unsolved transfer problem. |
| `calculate` | Any other number the tutor states is computed, not recalled (rule 7). |
| `promql_query` | Read-only queries against the lab's real Prometheus, labelled LIVE (rule 6). If the lab is down it says so. |
| `run_lab_tests` | Runs your calculator tests. |
| `record_session_result` | Writes the session row to `PROGRESS.md` and schedules reviews 1, 3, 7 and 14 sessions later when you score under 4 (rule 10). |

It has no shell and never changes the cluster. In lab sessions it asks *you* to run `make fault-oom` and similar.

Settings: `SIGNALFORGE_MODEL` (default `claude-opus-5-5`), `SIGNALFORGE_EFFORT` (default `high`), `PROM_URL`
(default `http://localhost:9090`). Each tutor turn costs API tokens; the tutor's instructions are cached between turns.

## Files

| Path | |
|---|---|
| `PROGRESS.md` | Your log, reviews due and weak topics. Generated from `progress.json`; don't edit by hand. |
| `sessions/*.jsonl` | Transcripts of tutor conversations, one file per day. |
| `lab/` | Your calculator and its tests. |
| `signalforge/curriculum.py` | The 90 sessions, phases, deliverables and live-lab hints. |
| `signalforge/exercises.py` | The exercise generators and their answer keys. |
| `tests/` | Checks every generator over 40 seeds × 3 difficulties against its own Python solution, plus the grader and the tutor loop. |

## Live-lab sessions

Some sessions use the kind cluster in this repo as real evidence (session 3: CPU throttling with `make fault-cpu`,
session 6: `make fault-oom`, session 56: `make kill-agent`, session 81: grading the AI SRE agent). Start Docker
Desktop and `make up` (or just start the existing cluster) before those.
