"""Barclays path, stages 5-12: LangChain, LangGraph, agents, MCP, evals, RAG, platform, VP behaviours."""
from .model import Q, Stage, Unit

PLAN = "BARCLAYS_7_DAY_PLAN.md"

B5 = Stage("b5", "LangChain essentials", "Enough LangChain to build with it and explain it.", [
    Unit("b5.lesson", "lesson", "Models, prompts, parsers, tools and LCEL", body="""
## What LangChain is

A library of **interchangeable components** for LLM apps, all sharing one interface, the **Runnable**:

| Component | What it does | Example |
|---|---|---|
| Chat model | Calls an LLM | `ChatOllama(model="qwen3.5:9b")`, `ChatAnthropic(...)` |
| Messages | The conversation | `SystemMessage`, `HumanMessage`, `AIMessage`, `ToolMessage` |
| Prompt template | Fills variables into messages | `ChatPromptTemplate.from_messages([...])` |
| Output parser | Turns model text into data | `StrOutputParser()`, `JsonOutputParser()` |
| Tool | A function the model may call | `@tool` decorator |
| Retriever | Fetches documents for RAG | a vector store's `.as_retriever()` |

Every Runnable has `invoke` (one input), `batch` (many inputs) and `stream` (chunks as they arrive), plus async
versions (`ainvoke`).

## LCEL: composing with `|`

The pipe operator chains Runnables: the output of the left becomes the input of the right.

```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_ollama import ChatOllama

prompt = ChatPromptTemplate.from_messages([
    ("system", "You are an SRE assistant."),
    ("human", "Summarise this alert: {alert}"),
])
chain = prompt | ChatOllama(model="qwen3.5:9b") | StrOutputParser()
chain.invoke({"alert": "CPU 97% on checkout-7d9f for 10m"})
```

`RunnableParallel(a=..., b=...)` runs branches on the same input and returns a dict; `RunnableLambda(fn)` wraps any
function.

## Tools

```python
from langchain_core.tools import tool

@tool
def error_budget(slo: float, total_requests: int) -> float:
    \"\"\"Failed requests allowed under an SLO.\"\"\"
    return (1 - slo) * total_requests
```

The **name, docstring and type hints become the schema** the model sees, so write them for the model.
`llm.bind_tools([error_budget])` lets a chat model request calls; your code (or LangGraph) executes them.

## Testing without a real model

`FakeListChatModel(responses=[...])` (from `langchain_core.language_models.fake_chat_models`) returns scripted
replies, so chains can be unit-tested deterministically. Every exercise here uses it.

## Where LangChain stops

A chain runs left to right, once. For loops, branching, retries, shared state and human approval, use LangGraph
(stage 6), which uses these same components inside its nodes.
"""),
    Unit("b5.chain", "code", "Your first chain", body="""
Write two functions:

- `build_prompt()` returning a `ChatPromptTemplate` with a system message `"You are an SRE assistant."` and a human
  message `"Summarise this alert: {alert}"`;
- `build_chain(llm)` returning `prompt | llm | StrOutputParser()`.

The test passes a fake model, so `chain.invoke({"alert": "..."})` returns the fake's reply as a string.
""", starter="""from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate


def build_prompt():
    ...


def build_chain(llm):
    ...
""", tests="""from langchain_core.language_models.fake_chat_models import FakeListChatModel
from solution import build_chain, build_prompt

def test_prompt_messages():
    msgs = build_prompt().invoke({"alert": "disk full"}).to_messages()
    assert [type(m).__name__ for m in msgs] == ["SystemMessage", "HumanMessage"]
    assert msgs[0].content == "You are an SRE assistant."
    assert msgs[1].content == "Summarise this alert: disk full"

def test_chain_returns_text():
    chain = build_chain(FakeListChatModel(responses=["Disk on node-3 is full."]))
    assert chain.invoke({"alert": "disk full"}) == "Disk on node-3 is full."
""", reference="""from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate


def build_prompt():
    return ChatPromptTemplate.from_messages([
        ("system", "You are an SRE assistant."),
        ("human", "Summarise this alert: {alert}"),
    ])


def build_chain(llm):
    return build_prompt() | llm | StrOutputParser()
"""),
    Unit("b5.json", "code", "Structured output with a JSON parser", body="""
Write `build_classifier(llm)` returning a chain that asks the model to classify an incident and parses its reply as
JSON with `JsonOutputParser()`, so `invoke({"evidence": "..."})` returns a **dict**.

Use any prompt that includes `{evidence}`. Then write `classify(llm, evidence)` that runs the chain and returns the
dict, but returns `{"category": "unknown"}` when the category isn't one of `"oom"`, `"bad_rollout"`, `"bad_image"`.
That last part is a guardrail: never trust the label blindly.
""", starter="""from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import ChatPromptTemplate

ALLOWED = {"oom", "bad_rollout", "bad_image"}


def build_classifier(llm):
    ...


def classify(llm, evidence):
    ...
""", tests="""from langchain_core.language_models.fake_chat_models import FakeListChatModel
from solution import build_classifier, classify

def test_parses_json():
    llm = FakeListChatModel(responses=['{"category": "oom", "confidence": 0.9}'])
    assert build_classifier(llm).invoke({"evidence": "OOMKilled"}) == {"category": "oom", "confidence": 0.9}

def test_guardrail_on_unknown_label():
    llm = FakeListChatModel(responses=['{"category": "solar_flare"}'])
    assert classify(llm, "weird")["category"] == "unknown"

def test_allowed_label_passes():
    llm = FakeListChatModel(responses=['{"category": "bad_image"}'])
    assert classify(llm, "ImagePullBackOff") == {"category": "bad_image"}
""", reference="""from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import ChatPromptTemplate

ALLOWED = {"oom", "bad_rollout", "bad_image"}


def build_classifier(llm):
    prompt = ChatPromptTemplate.from_messages([
        ("system", "Classify the incident. Reply with JSON: {{\\"category\\": ...}}"),
        ("human", "{evidence}"),
    ])
    return prompt | llm | JsonOutputParser()


def classify(llm, evidence):
    result = build_classifier(llm).invoke({"evidence": evidence})
    if result.get("category") not in ALLOWED:
        return {"category": "unknown"}
    return result
"""),
    Unit("b5.tool", "code", "Define a tool for the model", body="""
Use the `@tool` decorator to define `error_budget(slo: float, total_requests: int) -> float`, returning the number
of requests allowed to fail. Give it a clear docstring: the model reads it to decide when to call the tool.
""", starter="from langchain_core.tools import tool\n\n\n# @tool goes here\ndef error_budget(slo: float, total_requests: int) -> float:\n    ...\n",
         tests="""from solution import error_budget

def test_is_a_tool_with_schema():
    assert error_budget.name == "error_budget"
    assert error_budget.description.strip()
    assert set(error_budget.args) == {"slo", "total_requests"}

def test_invoke():
    assert round(error_budget.invoke({"slo": 0.999, "total_requests": 1_000_000})) == 1000
""", reference="""from langchain_core.tools import tool


@tool
def error_budget(slo: float, total_requests: int) -> float:
    \"\"\"Number of requests allowed to fail under an SLO (e.g. slo=0.999) over total_requests.\"\"\"
    return (1 - slo) * total_requests
"""),
    Unit("b5.quiz", "quiz", "Stage 5 check", questions=[
        Q("In `prompt | llm | parser`, what does `|` do?", ["Runs them in parallel", "Feeds each step's output into the next",
          "Picks the first that succeeds", "Logical OR"], 1, "LCEL composes Runnables into a sequence."),
        Q("Which three methods does every Runnable share?", ["get, put, delete", "invoke, batch, stream", "run, call, apply",
          "fit, predict, score"], 1, "Plus async versions: ainvoke, abatch, astream."),
        Q("Where does a `@tool`'s schema come from?", ["A YAML file", "Its name, docstring and type hints",
          "The model invents it", "LangSmith"], 1, "So write docstrings and hints for the model to read."),
        Q("Why use `FakeListChatModel` in tests?", ["It's more accurate", "Deterministic, free and offline tests of your chain logic",
          "It's required by LangChain", "It caches real answers"], 1, "Test your wiring without paying for or depending on a model."),
        Q("What does `StrOutputParser` do?", ["Validates JSON", "Extracts the message text as a plain string",
          "Translates languages", "Counts tokens"], 1, "It turns the AIMessage into its text content."),
        Q("When do you need LangGraph rather than a chain?", ["Never", "When you need loops, branching, state, retries or human approval",
          "Only for RAG", "When using Ollama"], 1, "Chains are one pass, left to right."),
        Q("Does `llm.bind_tools([...])` execute the tools?", ["Yes, automatically", "No: the model only requests calls; your code or LangGraph runs them",
          "Only async tools", "Only in streaming"], 1, "The model emits tool calls; something must execute them and return results."),
    ]),
], level="Intermediate")

B6 = Stage("b6", "LangGraph: state, nodes, edges, approval", "The framework the JD names first. Build it, then explain it.", [
    Unit("b6.lesson", "lesson", "LangGraph from first principles", body="""
## The model

A LangGraph app is a **state machine**:

- **State**: a typed dict shared by every step.
- **Nodes**: plain functions `state -> partial update`. They return only the keys they change.
- **Edges**: which node runs next. **Conditional edges** call a router function to choose.
- `START` and `END` mark the entry and exit.

```python
import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    evidence: str
    category: str
    log: Annotated[list, operator.add]     # reducer: updates are APPENDED, not overwritten

def classify(state):
    cat = "oom" if "OOMKilled" in state["evidence"] else "unknown"
    return {"category": cat, "log": ["classified"]}

def route(state):
    return "act" if state["category"] != "unknown" else "escalate"

g = StateGraph(State)
g.add_node("classify", classify)
g.add_node("act", lambda s: {"log": ["proposed fix"]})
g.add_node("escalate", lambda s: {"log": ["paged a human"]})
g.add_edge(START, "classify")
g.add_conditional_edges("classify", route, {"act": "act", "escalate": "escalate"})
g.add_edge("act", END)
g.add_edge("escalate", END)
app = g.compile()
app.invoke({"evidence": "OOMKilled", "category": "", "log": []})
```

Without a reducer, a key is **overwritten** by each update. With `Annotated[list, operator.add]`, updates are added
on. `MessagesState` gives you a `messages` key with the `add_messages` reducer, which is the usual chat-agent setup.

## Cycles

Edges can point backwards: `classify → gather_more_evidence → classify`. That's what chains can't do, and it's how
agents loop (stop it with a step limit or a condition).

## Persistence and human-in-the-loop

```python
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt, Command

def approve(state):
    ok = interrupt({"question": f"Run {state['action']}?"})    # pauses the graph here
    return {"approved": ok}

app = g.compile(checkpointer=InMemorySaver())
cfg = {"configurable": {"thread_id": "INC-42"}}
app.invoke(initial_state, cfg)           # result contains "__interrupt__"
app.invoke(Command(resume=True), cfg)    # a human approved: continues from the pause
```

- A **checkpointer** saves state after every step, per **thread_id**. `interrupt` needs one, because the graph must
  be resumed later, possibly by another process.
- In production use a durable checkpointer (Postgres, Redis); `InMemorySaver` is for tests and demos.
- The same checkpoints give you time-travel debugging and recovery after a crash.

## Explaining it in an interview

"I model the agent as an explicit graph: typed state, small testable nodes, conditional routing, and a checkpointer
so approvals can pause and resume. That gives auditability, retries and human control that a free-running agent loop
doesn't."
"""),
    Unit("b6.loop", "code", "A graph with a loop", body="""
Write `build_graph()` returning a **compiled** graph with state:

```python
class State(TypedDict):
    attempts: int
    healthy: bool
    log: Annotated[list, operator.add]
```

One node, `"probe"`, adds 1 to `attempts`, sets `healthy` to `attempts >= 3` (using the new value), and appends
`"probe"` to `log`. After `"probe"`, loop back to it until `healthy` is true, then end.
""", starter="""import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph


class State(TypedDict):
    attempts: int
    healthy: bool
    log: Annotated[list, operator.add]


def build_graph():
    ...
""", tests="""from solution import build_graph

def test_loops_until_healthy():
    out = build_graph().invoke({"attempts": 0, "healthy": False, "log": []})
    assert out["attempts"] == 3 and out["healthy"] is True
    assert out["log"] == ["probe", "probe", "probe"]

def test_already_close():
    out = build_graph().invoke({"attempts": 2, "healthy": False, "log": []})
    assert out["attempts"] == 3 and out["log"] == ["probe"]
""", reference="""import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph


class State(TypedDict):
    attempts: int
    healthy: bool
    log: Annotated[list, operator.add]


def probe(state):
    attempts = state["attempts"] + 1
    return {"attempts": attempts, "healthy": attempts >= 3, "log": ["probe"]}


def build_graph():
    g = StateGraph(State)
    g.add_node("probe", probe)
    g.add_edge(START, "probe")
    g.add_conditional_edges("probe", lambda s: "done" if s["healthy"] else "again", {"again": "probe", "done": END})
    return g.compile()
"""),
    Unit("b6.triage", "code", "A triage graph with routing", body="""
Write `build_triage_graph()` (compiled) with state keys `evidence: str`, `category: str`, `action: str`.

- Node `classify`: category `"oom"` if the evidence contains `"OOMKilled"`, `"bad_image"` if it contains
  `"ImagePullBackOff"`, otherwise `"unknown"`.
- Route by category to one of three nodes:
  - `propose_bump` sets action `"bump_memory_limit"`;
  - `propose_none` (for `bad_image`) sets action `"none"`;
  - `escalate` (for `unknown`) sets action `"escalate"`.
- All three end the graph.

This is the AI SRE agent's core shape, rebuilt in LangGraph.
""", starter="""from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class State(TypedDict):
    evidence: str
    category: str
    action: str


def build_triage_graph():
    ...
""", tests="""import pytest
from solution import build_triage_graph

@pytest.mark.parametrize("evidence,category,action", [
    ("container OOMKilled exit 137", "oom", "bump_memory_limit"),
    ("Back-off pulling image: ImagePullBackOff", "bad_image", "none"),
    ("something odd", "unknown", "escalate"),
])
def test_routes(evidence, category, action):
    out = build_triage_graph().invoke({"evidence": evidence, "category": "", "action": ""})
    assert (out["category"], out["action"]) == (category, action)
""", reference="""from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class State(TypedDict):
    evidence: str
    category: str
    action: str


def classify(state):
    ev = state["evidence"]
    if "OOMKilled" in ev:
        return {"category": "oom"}
    if "ImagePullBackOff" in ev:
        return {"category": "bad_image"}
    return {"category": "unknown"}


def build_triage_graph():
    g = StateGraph(State)
    g.add_node("classify", classify)
    g.add_node("propose_bump", lambda s: {"action": "bump_memory_limit"})
    g.add_node("propose_none", lambda s: {"action": "none"})
    g.add_node("escalate", lambda s: {"action": "escalate"})
    g.add_edge(START, "classify")
    g.add_conditional_edges("classify", lambda s: s["category"],
                            {"oom": "propose_bump", "bad_image": "propose_none", "unknown": "escalate"})
    for node in ("propose_bump", "propose_none", "escalate"):
        g.add_edge(node, END)
    return g.compile()
"""),
    Unit("b6.approval", "code", "Human approval with interrupt", body="""
Write `build_approval_graph()` compiled **with an `InMemorySaver` checkpointer**, state keys `action: str`,
`approved: bool`, `executed: bool`:

1. `propose` sets `action` to `"rollout_undo"`;
2. `approve` calls `interrupt(...)` (with any payload) and stores the resume value in `approved`;
3. `execute` sets `executed` to the value of `approved`.

The test starts it, checks it paused, then resumes with `Command(resume=True)` on one thread and
`Command(resume=False)` on another.
""", starter="""from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt


class State(TypedDict):
    action: str
    approved: bool
    executed: bool


def build_approval_graph():
    ...
""", tests="""from langgraph.types import Command
from solution import build_approval_graph

START = {"action": "", "approved": False, "executed": False}

def test_pauses_then_executes_when_approved():
    app = build_approval_graph()
    cfg = {"configurable": {"thread_id": "yes"}}
    first = app.invoke(START, cfg)
    assert "__interrupt__" in first and first["executed"] is False
    out = app.invoke(Command(resume=True), cfg)
    assert out == {"action": "rollout_undo", "approved": True, "executed": True}

def test_rejection_does_not_execute():
    app = build_approval_graph()
    cfg = {"configurable": {"thread_id": "no"}}
    app.invoke(START, cfg)
    assert app.invoke(Command(resume=False), cfg)["executed"] is False
""", reference="""from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt


class State(TypedDict):
    action: str
    approved: bool
    executed: bool


def approve(state):
    return {"approved": interrupt({"question": f"Run {state['action']}?"})}


def build_approval_graph():
    g = StateGraph(State)
    g.add_node("propose", lambda s: {"action": "rollout_undo"})
    g.add_node("approve", approve)
    g.add_node("execute", lambda s: {"executed": s["approved"]})
    g.add_edge(START, "propose")
    g.add_edge("propose", "approve")
    g.add_edge("approve", "execute")
    g.add_edge("execute", END)
    return g.compile(checkpointer=InMemorySaver())
"""),
    Unit("b6.quiz", "quiz", "Stage 6 check", questions=[
        Q("What should a LangGraph node return?", ["The whole new state", "A partial update: only the keys it changes",
          "A string", "The next node's name"], 1, "LangGraph merges the update into the state, using reducers where declared."),
        Q("What does `Annotated[list, operator.add]` on a state key do?", ["Type-checks it", "Appends updates instead of overwriting",
          "Sums numbers", "Makes it read-only"], 1, "It's a reducer: how updates combine with the existing value."),
        Q("What does a conditional-edge router function return?", ["A bool", "A key from the mapping (or node name) to go to next",
          "The new state", "Nothing"], 1, "The returned value selects the next node."),
        Q("Why does `interrupt` need a checkpointer?", ["For speed", "The paused state must be saved to resume later",
          "To log tokens", "It doesn't"], 1, "Resuming loads the saved checkpoint for that thread."),
        Q("What is `thread_id` for?", ["CPU threads", "Identifies one conversation or run, so its checkpoints are kept separately",
          "Logging only", "Rate limiting"], 1, "Each thread has its own state history."),
        Q("What can a graph do that a chain can't?", ["Call an LLM", "Loop back, branch on state and pause for humans",
          "Use prompts", "Parse JSON"], 1, "Cycles plus persistent state."),
        Q("Which checkpointer for production?", ["InMemorySaver", "A durable one such as Postgres",
          "None", "Print statements"], 1, "In-memory state disappears when the process restarts."),
    ]),
], level="Intermediate")

B7 = Stage("b7", "Agents and multi-agent patterns", "The agent loop by hand, then the patterns on top.", [
    Unit("b7.lesson", "lesson", "The agent loop, ReAct and multi-agent designs", body="""
## The agent loop

1. Send the model the goal, history and tool descriptions.
2. The model replies with either a **tool call** or a **final answer**.
3. Run the tool, append the result (an "observation") to the history, and go back to 1.
4. Stop at the final answer, or at a **step limit, token budget or timeout**.

**ReAct** (reason + act) is this loop with the model thinking briefly before each action.
`create_react_agent` in LangGraph's prebuilt module builds exactly this graph for you.

## Workflow or agent?

| Use a **workflow** (fixed graph) when | Use an **agent** (model chooses steps) when |
|---|---|
| Steps are known in advance | The path depends on what's discovered |
| Auditability and cost predictability matter most | Flexibility matters more than predictability |
| Regulated actions | Open-ended investigation |

In a bank, a common answer is: **workflow outside, agent inside**. Fixed approval and control steps surround a bounded
agent that investigates.

## Multi-agent patterns

- **Router**: classify once, send to the right specialist.
- **Supervisor**: one coordinator delegates to workers and combines their results.
- **Planner–executor**: one model plans steps, another carries them out.
- **Reflection / critic**: a second pass checks the first answer against evidence or policy.
- **Swarm / hand-off**: agents pass control to each other directly.

More agents mean more coordination cost, latency and failure modes. Split only when context, tools or permissions
genuinely differ, for example a read-only investigator and a separately permissioned remediator.
"""),
    Unit("b7.loop", "code", "Write the agent loop yourself", body="""
Write `run_agent(model, tools, question, max_steps=5)`.

- `model(history)` returns either `{"final": "text"}` or `{"tool": "name", "args": {...}}`.
- `history` starts as `[{"role": "user", "content": question}]`.
- On a tool call, run `tools[name](**args)` and append `{"role": "tool", "name": name, "content": result}`.
  If the tool name is unknown, append `{"role": "tool", "name": name, "content": "error: unknown tool"}` instead of crashing.
- Return the final text. If `max_steps` model calls pass without a final answer, return `"stopped: step limit"`.
""", starter="def run_agent(model, tools, question, max_steps=5):\n    history = [{\"role\": \"user\", \"content\": question}]\n    ...\n",
         tests="""from solution import run_agent

def scripted(*replies):
    seen = []
    def model(history):
        seen.append(list(history))
        return replies[len(seen) - 1]
    return model, seen

def test_tool_then_answer():
    model, seen = scripted({"tool": "rate", "args": {"d": 36000, "t": 300}}, {"final": "120 req/s"})
    out = run_agent(model, {"rate": lambda d, t: d / t}, "how busy?")
    assert out == "120 req/s"
    assert seen[1][-1] == {"role": "tool", "name": "rate", "content": 120.0}

def test_unknown_tool_is_reported_not_raised():
    model, seen = scripted({"tool": "rm_rf", "args": {}}, {"final": "ok"})
    assert run_agent(model, {}, "q") == "ok"
    assert seen[1][-1]["content"] == "error: unknown tool"

def test_step_limit():
    model = lambda history: {"tool": "noop", "args": {}}
    assert run_agent(model, {"noop": lambda: "x"}, "q", max_steps=3) == "stopped: step limit"
""", reference="""def run_agent(model, tools, question, max_steps=5):
    history = [{"role": "user", "content": question}]
    for _ in range(max_steps):
        reply = model(history)
        if "final" in reply:
            return reply["final"]
        name = reply["tool"]
        if name in tools:
            result = tools[name](**reply.get("args", {}))
        else:
            result = "error: unknown tool"
        history.append({"role": "tool", "name": name, "content": result})
    return "stopped: step limit"
"""),
    Unit("b7.quiz", "quiz", "Stage 7 check", questions=[
        Q("What stops an agent loop running forever?", ["Nothing", "A step limit, token budget or timeout",
          "The model always stops", "LangChain"], 1, "Always bound the loop; models can repeat themselves."),
        Q("ReAct means…", ["React.js frontends", "Interleaving reasoning and tool actions", "Reactive programming",
          "Retry on error"], 1, "Reason, act, observe, repeat."),
        Q("When is a fixed workflow better than an agent?", ["Never", "When steps are known and auditability matters",
          "Only for chatbots", "When using GPUs"], 1, "Predictable, testable, cheaper and easier to approve."),
        Q("In the supervisor pattern, the supervisor…", ["executes every tool", "delegates to workers and combines results",
          "is always a human", "only logs"], 1, "It routes work and merges outputs."),
        Q("Good reason to split into multiple agents?", ["It sounds advanced", "Different tools or permissions need separating",
          "To use more tokens", "Each agent is faster"], 1, "Least privilege and focused context, not novelty."),
        Q("An unknown tool name from the model should…", ["crash the agent", "be returned to the model as an error observation",
          "be executed anyway", "be ignored silently"], 1, "Let the model correct itself; never run what isn't allow-listed."),
    ]),
    Unit("b7.task", "task", "Build: Plan Day 1 and Day 2", body=f"""
From [{PLAN}]({PLAN}): design note for the AI SRE agent, then rebuild its triage as a LangGraph graph on Ollama with an
approval interrupt. Tick each item when it's done and working.
""", items=["Drew the AI SRE agent's flow and marked deterministic vs model-driven steps",
            "Wrote a one-page design note: trust boundaries, failure modes, controls",
            "Built the triage graph running on ChatOllama(model=\"qwen3.5:9b\")",
            "Added an interrupt before any action, and resumed it",
            "Answered the Day 1 and Day 2 interview questions out loud"]),
], level="Intermediate")

B8 = Stage("b8", "MCP and tool integration", "Model Context Protocol: build a server, use it from Claude.", [
    Unit("b8.lesson", "lesson", "MCP in practice", body="""
## What MCP is

The **Model Context Protocol** is an open standard for connecting AI applications to tools and data. Instead of
writing a plugin per tool per framework, you write one **MCP server**, and any MCP **client** can use it: Claude
Code, Claude Desktop, IDEs, or your LangGraph agent through an adapter.

- **Host**: the AI app the user works in. It runs one **client** per server connection.
- **Server**: exposes capabilities through three primitives:
  - **Tools**: actions the model can call (`query_prometheus`).
  - **Resources**: read-only data the app can load (a config file, a runbook).
  - **Prompts**: reusable templates the user can pick.
- **Transports**: **stdio** (a local subprocess, simplest) or **streamable HTTP** (a remote service, which needs
  authentication, usually OAuth).

## A server in a few lines (Python SDK)

```python
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("ai-sre-lab")

@mcp.tool()
def open_incidents() -> list[dict]:
    \"\"\"List open incidents from the AI SRE agent.\"\"\"
    ...

@mcp.resource("config://agent")
def agent_config() -> str:
    \"\"\"The agent's current configuration.\"\"\"
    ...

if __name__ == "__main__":
    mcp.run()          # stdio by default
```

Connect it to Claude Code: `claude mcp add ai-sre-lab -- python server.py`.

## How tools are described

The model sees a **name, a description and a JSON schema** of the parameters, the same idea as LangChain's `@tool`.
Good tools have specific names, descriptions written for the model, typed and required parameters, small outputs,
and timeouts.

## Securing MCP in a bank

- **Least privilege**: read-only tools by default; writes behind human approval.
- **Prompt injection** arrives through tool *results* (logs, tickets, web pages). Treat them as untrusted data.
- Authenticate remote servers (OAuth), scope tokens per user, and log every call for audit.
- Keep an **approved-server registry**: no unreviewed third-party servers on production data.
- Never return secrets in tool output; cap output size.
"""),
    Unit("b8.schema", "code", "Describe a function as a tool schema", body="""
This is what `@tool` and `@mcp.tool()` do for you. Write `tool_schema(fn)` returning:

```python
{"name": fn.__name__,
 "description": <the function's docstring, stripped, or "">,
 "parameters": {"type": "object",
                "properties": {<param>: {"type": <json type>}, ...},
                "required": [<params without a default>]}}
```

Map annotations `int → "integer"`, `float → "number"`, `str → "string"`, `bool → "boolean"`; anything else → `"string"`.
Use `inspect.signature(fn)`.
""", starter="import inspect\n\nJSON_TYPES = {int: \"integer\", float: \"number\", str: \"string\", bool: \"boolean\"}\n\n\ndef tool_schema(fn):\n    ...\n",
         tests="""from solution import tool_schema

def promql(query: str, range_minutes: int = 5, step: float = 15.0) -> dict:
    \"\"\"  Run a read-only PromQL query.  \"\"\"

def test_schema():
    assert tool_schema(promql) == {
        "name": "promql",
        "description": "Run a read-only PromQL query.",
        "parameters": {"type": "object",
                       "properties": {"query": {"type": "string"}, "range_minutes": {"type": "integer"},
                                      "step": {"type": "number"}},
                       "required": ["query"]},
    }

def test_no_docstring_or_hints():
    def f(x): pass
    s = tool_schema(f)
    assert s["description"] == "" and s["parameters"]["properties"] == {"x": {"type": "string"}}
""", reference="""import inspect

JSON_TYPES = {int: "integer", float: "number", str: "string", bool: "boolean"}


def tool_schema(fn):
    sig = inspect.signature(fn)
    props, required = {}, []
    for name, p in sig.parameters.items():
        props[name] = {"type": JSON_TYPES.get(p.annotation, "string")}
        if p.default is inspect.Parameter.empty:
            required.append(name)
    return {"name": fn.__name__, "description": (fn.__doc__ or "").strip(),
            "parameters": {"type": "object", "properties": props, "required": required}}
"""),
    Unit("b8.quiz", "quiz", "Stage 8 check", questions=[
        Q("Which are MCP's three server primitives?", ["Tools, resources, prompts", "Agents, chains, graphs",
          "GET, POST, DELETE", "Models, embeddings, vectors"], 0, "Tools act, resources provide data, prompts are templates."),
        Q("What problem does MCP solve?", ["Training models", "One standard way to plug tools and data into any AI app",
          "Faster GPUs", "Vector search"], 1, "Write a server once, use it from many clients."),
        Q("Which transport suits a local tool used only by your IDE?", ["streamable HTTP with OAuth", "stdio",
          "WebSockets only", "gRPC"], 1, "stdio runs the server as a local subprocess."),
        Q("Main injection risk with MCP tools?", ["Slow responses", "Untrusted text in tool results steering the model",
          "Too many tools", "JSON size"], 1, "Treat results as data, not instructions."),
        Q("A safe default for tools on production systems is…", ["full admin", "read-only, with writes behind approval",
          "no auth inside the VPC", "let the model decide"], 1, "Least privilege plus human approval for change."),
        Q("What does the model see about a tool?", ["Its source code", "Name, description and parameter schema",
          "Nothing until it runs", "Only the name"], 1, "That's why descriptions are written for the model."),
    ]),
    Unit("b8.task", "task", "Build: Plan Day 3", body=f"From [{PLAN}]({PLAN}), Day 3.", items=[
        "Built an MCP server with promql, list_open_incidents and incident_report tools",
        "Added one resource (the agent's config)",
        "Connected it to Claude Code and investigated an injected fault with it",
        "Used the same server from the LangGraph agent",
        "Answered the Day 3 questions out loud, and recorded it"]),
], level="Intermediate")

B9 = Stage("b9", "Evaluation, hallucinations and guardrails", "Numbers that prove an agent is safe enough.", [
    Unit("b9.lesson", "lesson", "Evaluating agents and layering guardrails", body="""
## Evaluation types

- **Offline replay**: a **golden set** of inputs with known right answers, run on every prompt or model change, and
  used to **gate releases**.
- **LLM-as-judge**: a model grades outputs against a rubric. Cheap and scalable, but calibrate it against human
  labels and watch for bias (it tends to favour long and confident answers).
- **Trajectory evaluation**: score the *steps* (tool choice, order, arguments), not just the final answer.
- **Online monitoring**: escalation rate, override rate, cost and latency per task, drift over time.
- **Red-teaming**: injection, jailbreaks and data-exfiltration attempts.

## Metrics

**Precision** = TP / (TP + FP): when it acts, how often is it right? **Recall** = TP / (TP + FN): of the cases it
should catch, how many does it? Auto-approval needs **high precision** for that action, because a wrong automated
change costs more than a missed one, which a human can still catch.

**Groundedness**: every specific claim (pod names, numbers, revisions) must appear in the evidence.

## Reducing hallucinations

- Constrain the output: schemas, enums, candidate lists (the model picks an option, it doesn't invent a command).
- Ground answers in retrieved evidence with citations; "insufficient evidence" is a valid answer.
- Verify with code: re-check any number or claim that would drive an action.
- Lower the temperature for decisions; use a separate critic pass for high-stakes outputs.

## Guardrails in layers

| Layer | Examples |
|---|---|
| Input | Injection detection, PII redaction, size limits |
| Tool | Allow-list, argument bounds, rate limits, human approval for writes |
| Output | Schema validation, policy checks, groundedness |
| Runtime | Budgets, cooldowns, kill switch, audit log |
"""),
    Unit("b9.metrics", "code", "Precision, recall and F1 from a replay", body="""
Write `report(pairs, positive)`. `pairs` is a list of `(expected, predicted)` labels; `positive` is the label you're
scoring (e.g. `"rollout_undo"`). Return `{"precision": p, "recall": r, "f1": f}`, using `0.0` wherever the denominator is 0.
""", starter="def report(pairs, positive):\n    ...\n", tests="""import pytest
from solution import report

def test_scores():
    pairs = [("rollout_undo", "rollout_undo")] * 8 + [("none", "rollout_undo")] * 2 + [("rollout_undo", "none")] * 2
    out = report(pairs, "rollout_undo")
    assert out["precision"] == pytest.approx(0.8) and out["recall"] == pytest.approx(0.8)
    assert out["f1"] == pytest.approx(0.8)

def test_never_predicted():
    assert report([("rollout_undo", "none")], "rollout_undo") == {"precision": 0.0, "recall": 0.0, "f1": 0.0}
""", reference="""def report(pairs, positive):
    tp = sum(1 for e, p in pairs if p == positive and e == positive)
    fp = sum(1 for e, p in pairs if p == positive and e != positive)
    fn = sum(1 for e, p in pairs if p != positive and e == positive)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": precision, "recall": recall, "f1": f1}
"""),
    Unit("b9.grounded", "code", "Catch invented numbers", body="""
Write `ungrounded_numbers(answer, evidence)` returning the numbers that appear in `answer` but nowhere in `evidence`,
unique, in the order they first appear in the answer. Treat `"3"` and `"3.5"` as different numbers. Use `re.findall`.

`ungrounded_numbers("Pod restarted 7 times at 93.5% CPU", "restarts=7 cpu=91.2")` → `["93.5"]`
""", starter="import re\n\n\ndef ungrounded_numbers(answer, evidence):\n    ...\n", tests="""from solution import ungrounded_numbers

def test_finds_invented_number():
    assert ungrounded_numbers("Pod restarted 7 times at 93.5% CPU", "restarts=7 cpu=91.2") == ["93.5"]

def test_unique_in_order():
    assert ungrounded_numbers("revision 4, then 9, then 4 and 9", "revision 2") == ["4", "9"]

def test_all_grounded():
    assert ungrounded_numbers("limit 64 to 128", "limit 64 proposed 128") == []
""", reference="""import re

NUMBER = re.compile(r"\\d+(?:\\.\\d+)?")


def ungrounded_numbers(answer, evidence):
    known = set(NUMBER.findall(evidence))
    out = []
    for num in NUMBER.findall(answer):
        if num not in known and num not in out:
            out.append(num)
    return out
"""),
    Unit("b9.guard", "code", "A policy guard for proposed actions", body="""
Write `check_action(proposal, allowed, max_replicas)` returning `(ok, reason)`:

- if `proposal["type"]` isn't in `allowed`: `(False, "action not allowed")`;
- if the type is `"scale"` and `proposal["replicas"]` is greater than `max_replicas`: `(False, "replicas above cap")`;
- otherwise `(True, "ok")`.

Same idea as `agent/ai_sre/guardrails.py` in this repo.
""", starter="def check_action(proposal, allowed, max_replicas):\n    ...\n", tests="""from solution import check_action

ALLOWED = {"rollout_undo", "scale", "none"}

def test_unknown_action():
    assert check_action({"type": "delete_namespace"}, ALLOWED, 5) == (False, "action not allowed")

def test_scale_cap():
    assert check_action({"type": "scale", "replicas": 9}, ALLOWED, 5) == (False, "replicas above cap")
    assert check_action({"type": "scale", "replicas": 5}, ALLOWED, 5) == (True, "ok")

def test_allowed():
    assert check_action({"type": "rollout_undo"}, ALLOWED, 5) == (True, "ok")
""", reference="""def check_action(proposal, allowed, max_replicas):
    if proposal.get("type") not in allowed:
        return False, "action not allowed"
    if proposal["type"] == "scale" and proposal.get("replicas", 0) > max_replicas:
        return False, "replicas above cap"
    return True, "ok"
"""),
    Unit("b9.quiz", "quiz", "Stage 9 check", questions=[
        Q("To auto-approve an action, which metric matters most?", ["Recall", "Precision for that action",
          "Tokens per second", "BLEU"], 1, "When it acts automatically, it must almost always be right."),
        Q("What is a golden set?", ["Expensive GPUs", "Inputs with known correct answers, replayed on every change",
          "The best prompts", "A vector index"], 1, "It turns 'seems fine' into numbers that can gate releases."),
        Q("A known weakness of LLM-as-judge?", ["Too slow", "It can favour long or confident answers; calibrate it against humans",
          "It can't read JSON", "It's always right"], 1, "Validate the judge before trusting it."),
        Q("Trajectory evaluation scores…", ["only the final answer", "the steps: tools chosen, order and arguments",
          "token cost only", "latency only"], 1, "A right answer reached unsafely is still a problem."),
        Q("Which most directly reduces hallucinated actions?", ["A higher temperature", "Constraining outputs to a validated candidate list or schema",
          "Longer prompts", "More agents"], 1, "The model can only pick from options you built."),
        Q("Where do guardrails belong?", ["Only in the prompt", "In layers: input, tool, output and runtime",
          "Only in the UI", "Nowhere; the model is safe"], 1, "Defence in depth: no single layer is enough."),
    ]),
    Unit("b9.task", "task", "Build: Plan Day 4", body=f"From [{PLAN}]({PLAN}), Day 4.", items=[
        "Made a 20-case golden set (JSONL)",
        "Replayed it through the graph and recorded accuracy, precision and recall",
        "Added a groundedness check and counted violations",
        "Showed that a prompt-injection log line can't push the action outside the allow-list",
        "Can quote my numbers from memory"]),
], level="Intermediate")

B10 = Stage("b10", "Vector databases and RAG", "Retrieval you can measure, in a bank.", [
    Unit("b10.lesson", "lesson", "Embeddings, chunking, retrieval and vector stores", body="""
## Embeddings

An **embedding model** turns text into a vector (a list of numbers) so that similar meanings land close together.
Closeness is usually **cosine similarity**: `a·b / (|a| |b|)`, from -1 to 1. You have `bge-m3` and
`nomic-embed-text` in Ollama.

## RAG in four steps

1. **Chunk** documents (by headings or sections, with some overlap so ideas aren't cut in half).
2. **Embed** each chunk and store it with **metadata** (service, date, category, access level).
3. At question time, embed the query and retrieve the **top-k** most similar chunks, **filtered** by metadata.
4. Put them in the prompt and ask the model to answer **only from them, with citations**.

Improvements: **hybrid search** (keyword BM25 plus vectors; catches exact error codes that embeddings blur),
**re-ranking** (a second model reorders the top results), and query rewriting.

## Measuring it

- **Retrieval**: recall@k (did the right chunk make the top k?).
- **Answers**: groundedness and correctness against a golden set.
- Measure retrieval separately: a bad answer may be a retrieval failure, not a model failure.

## Choosing a vector store in a bank

pgvector fits an existing Postgres estate: its backups, encryption, access control and audit already exist. Dedicated
stores (Weaviate, Milvus, Pinecone) win at very large scale. Either way, check **data residency**, encryption,
row-level access, retention and deletion (embeddings of personal data are still personal data), and lineage.
"""),
    Unit("b10.cosine", "code", "Cosine similarity", body="""
Write `cosine(a, b)` for two equal-length lists of numbers: `sum(a·b) / (|a| × |b|)`. If either vector is all zeros,
return `0.0`. Use `math.sqrt`.
""", starter="import math\n\n\ndef cosine(a, b):\n    ...\n", tests="""import pytest
from solution import cosine

def test_identical_and_opposite():
    assert cosine([1, 2, 3], [1, 2, 3]) == pytest.approx(1.0)
    assert cosine([1, 0], [-1, 0]) == pytest.approx(-1.0)

def test_orthogonal():
    assert cosine([1, 0], [0, 5]) == pytest.approx(0.0)

def test_zero_vector():
    assert cosine([0, 0], [1, 1]) == 0.0
""", reference="""import math


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(y * y for y in b))
    return 0.0 if na == 0 or nb == 0 else dot / (na * nb)
"""),
    Unit("b10.chunk", "code", "Chunk text with overlap", body="""
Write `chunk_words(text, size, overlap)`: split `text` into words and return chunks (strings) of `size` words, each
starting `size - overlap` words after the previous one. Stop once a chunk reaches the last word.
Raise `ValueError` if `overlap >= size`.

`chunk_words("a b c d e f", 3, 1)` → `["a b c", "c d e", "e f"]`
""", starter="def chunk_words(text, size, overlap):\n    ...\n", tests="""import pytest
from solution import chunk_words

def test_overlap():
    assert chunk_words("a b c d e f", 3, 1) == ["a b c", "c d e", "e f"]

def test_no_overlap():
    assert chunk_words("a b c d", 2, 0) == ["a b", "c d"]

def test_short_text():
    assert chunk_words("a b", 5, 1) == ["a b"]

def test_bad_overlap():
    with pytest.raises(ValueError):
        chunk_words("a b c", 2, 2)
""", reference="""def chunk_words(text, size, overlap):
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")
    words = text.split()
    chunks, start = [], 0
    while start < len(words):
        chunks.append(" ".join(words[start:start + size]))
        if start + size >= len(words):
            break
        start += size - overlap
    return chunks
"""),
    Unit("b10.topk", "code", "Top-k retrieval with a metadata filter", body="""
Write `top_k(query, docs, k, service=None)`. Each doc is a dict `{"id": str, "vector": [...], "service": str}`.

Return the ids of the `k` docs most similar to `query` (cosine, highest first). If `service` is given, consider only
docs with that service. Break ties by id, alphabetically. Write your own cosine or reuse the one from the previous exercise.
""", starter="import math\n\n\ndef top_k(query, docs, k, service=None):\n    ...\n", tests="""from solution import top_k

DOCS = [
    {"id": "oom-runbook", "vector": [1, 0, 0], "service": "checkout"},
    {"id": "dns-runbook", "vector": [0, 1, 0], "service": "checkout"},
    {"id": "oom-postmortem", "vector": [0.9, 0.1, 0], "service": "payments"},
    {"id": "image-runbook", "vector": [0, 0, 1], "service": "checkout"},
]

def test_ranking():
    assert top_k([1, 0, 0], DOCS, 2) == ["oom-runbook", "oom-postmortem"]

def test_metadata_filter():
    assert top_k([1, 0, 0], DOCS, 2, service="checkout") == ["oom-runbook", "dns-runbook"]

def test_ties_by_id():
    docs = [{"id": "b", "vector": [1, 0], "service": "s"}, {"id": "a", "vector": [2, 0], "service": "s"}]
    assert top_k([1, 0], docs, 2) == ["a", "b"]
""", reference="""import math


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(y * y for y in b))
    return 0.0 if na == 0 or nb == 0 else dot / (na * nb)


def top_k(query, docs, k, service=None):
    pool = [d for d in docs if service is None or d["service"] == service]
    ranked = sorted(pool, key=lambda d: (-cosine(query, d["vector"]), d["id"]))
    return [d["id"] for d in ranked[:k]]
"""),
    Unit("b10.quiz", "quiz", "Stage 10 check", questions=[
        Q("Why overlap chunks?", ["Saves storage", "So an idea split across a boundary still appears whole in one chunk",
          "Required by vector databases", "Faster embedding"], 1, "Overlap trades a little storage for recall."),
        Q("Hybrid search combines…", ["two LLMs", "keyword (e.g. BM25) and vector similarity", "GPU and CPU",
          "cache and database"], 1, "Keywords catch exact identifiers that embeddings can blur."),
        Q("recall@5 measures…", ["answer fluency", "whether the right chunk is in the top 5 results", "latency",
          "token cost"], 1, "It's a retrieval metric, separate from answer quality."),
        Q("Why metadata filters?", ["Prettier results", "Restrict retrieval by service, date or access level",
          "Compress vectors", "Avoid embeddings"], 1, "They're also an access-control tool."),
        Q("A strong bank argument for pgvector is…", ["it's newest", "it reuses existing Postgres controls: backup, encryption, access, audit",
          "it's the fastest at any scale", "it needs no indexes"], 1, "Fit with existing governance often beats raw speed."),
        Q("A RAG answer is wrong. What do you check first?", ["Buy a bigger model", "Whether retrieval returned the right chunks",
          "Raise the temperature", "Remove citations"], 1, "Separate retrieval failures from generation failures."),
    ]),
    Unit("b10.task", "task", "Build: Plan Day 5", body=f"From [{PLAN}]({PLAN}), Day 5.", items=[
        "Embedded past incident reports with bge-m3 and stored them with metadata",
        "Added a similar_incidents tool to the graph or MCP server",
        "Re-ran the eval with and without memory and compared the numbers",
        "Answered the Day 5 questions out loud"]),
], level="Intermediate")

B11 = Stage("b11", "Production platform, Kubernetes and risk", "Run agents like any other critical service.", [
    Unit("b11.lesson", "lesson", "Deploying and governing agentic systems", body="""
## Running agents on Kubernetes

- **Stateless workers + durable state**: keep conversation and graph state in a checkpointer (Postgres or Redis), so
  any replica can resume any thread. Then scale out with a Deployment.
- **Long tasks**: put them on a queue; workers pull jobs; the HTTP request returns a job id.
- **Singletons** (anything that must not run twice, like a remediation loop) need **leader election** (a
  Kubernetes `Lease`), or two replicas will both act.
- **Probes**: readiness says "send me traffic"; liveness says "restart me". Liveness should check the control loop is
  progressing, not just that HTTP answers.
- **Security**: a ServiceAccount per agent with the narrowest RBAC; secrets from a vault; NetworkPolicy so only the
  gateway can reach model endpoints; non-root, read-only file systems.

## The platform around the agents

- **Model gateway**: one front door for all model calls: routing, quotas, cost per team, fallback between models, PII
  redaction and logging.
- **Tool/MCP registry**: approved servers, owners, scopes, review status.
- **Prompt and agent versioning**, with **eval-gated CI/CD**: no deployment if the golden-set score drops.
- **Observability**: OpenTelemetry traces per step and tool call; metrics for cost, latency, escalations and
  overrides; the agent's own health (did the loop run?).
- **Kill switch** and incident runbooks for agents themselves.

## Governance in a bank

Model risk management (the PRA's SS1/23 in the UK) expects an inventory of models, validation, monitoring and clear
ownership; agents and their prompts fit in that framework. Add operational resilience (impact tolerances, testing),
data protection, explainability (why did it act?), a full audit trail, and segregation of duties: whoever writes a
change shouldn't approve it.
"""),
    Unit("b11.quiz", "quiz", "Stage 11 check", questions=[
        Q("Two replicas of a remediation agent both act on one incident. The fix?", ["More memory",
          "Leader election with a Kubernetes Lease", "A bigger model", "A longer liveness timeout"], 1,
          "Only the leader runs the loop; others stand by."),
        Q("What should a liveness probe for an agent check?", ["That HTTP answers", "That the control loop is still making progress",
          "Model accuracy", "Disk space"], 1, "A wedged loop with a working HTTP thread is still dead."),
        Q("Why keep graph state in Postgres or Redis?", ["Faster tokens", "So any replica can resume any thread after restarts or scaling",
          "Required by Kubernetes", "To save money"], 1, "Durable checkpoints make workers stateless."),
        Q("What does a model gateway give a bank?", ["Better prompts", "One control point for routing, quotas, cost, redaction and audit",
          "Free GPUs", "Vector search"], 1, "Central policy instead of each team calling models directly."),
        Q("Eval-gated CI/CD means…", ["Manual testing", "A release is blocked if golden-set scores drop",
          "Running evals once a year", "Only unit tests"], 1, "Prompt and model changes are code changes."),
        Q("Segregation of duties for agent actions means…", ["Agents in separate namespaces",
          "The person or agent proposing a change isn't the one approving it", "Separate GPUs", "Two models"], 1,
          "A core control in regulated change management."),
    ]),
    Unit("b11.task", "task", "Build: Plan Day 6", body=f"From [{PLAN}]({PLAN}), Day 6.", items=[
        "Containerised the MCP server and deployed it to kind with a read-only ServiceAccount and probes",
        "Did the 45-minute platform system design on paper",
        "Wrote a one-page risk register: 6 risks, each with a control and a metric",
        "Answered the Day 6 questions out loud, and recorded it"]),
], level="VP")

B12 = Stage("b12", "VP behaviours and the full mock interview", "Barclays' values, LEAD, and your stories.", [
    Unit("b12.lesson", "lesson", "What Barclays assesses at VP level", body="""
## The frameworks, from the job description

- **Values**: Respect, Integrity, Service, Excellence, Stewardship.
- **Mindset**: Empower, Challenge, Drive.
- **LEAD** (for people leaders): Listen and be authentic, Energise and inspire, Align across the enterprise, Develop others.
- **Assessed skills**: risk and controls, change and transformation, business acumen, strategic thinking, digital and
  technology, plus the job-specific technical skills.

## STAR, done well

**S**ituation (one or two lines) → **T**ask (your responsibility) → **A**ction (what *you* did: most of the time
goes here) → **R**esult (with a number, plus what you'd do differently). Aim for about 2 minutes.

## Prepare 6–8 stories

Risk and controls; change and transformation; business acumen (money terms); strategic thinking (a multi-year
roadmap); developing others; aligning conflicting stakeholders; a failure; and this week's AI agent work with its
numbers.

## The VP difference

At VP level, every technical answer should also say: **who it affects, what it costs or saves, what the risk is and
how it's controlled, and how you'd bring people with you.**
"""),
    Unit("b12.quiz", "quiz", "Stage 12 check", questions=[
        Q("Barclays' five values are…", ["Respect, Integrity, Service, Excellence, Stewardship", "Trust, Speed, Innovation, Growth, Care",
          "Empower, Challenge, Drive, Lead, Deliver", "Listen, Energise, Align, Develop, Own"], 0, "From the job description."),
        Q("The Barclays Mindset is…", ["Empower, Challenge, Drive", "Plan, Do, Check", "Respect, Integrity, Service",
          "Think, Build, Ship"], 0, "The 'operating manual for how we behave'."),
        Q("In LEAD, the 'A' stands for…", ["Act with pace", "Align across the enterprise", "Automate", "Accountability"], 1,
          "Listen and be authentic, Energise and inspire, Align across the enterprise, Develop others."),
        Q("In a STAR answer, where should most of the time go?", ["Situation", "Task", "Action", "Result"], 2,
          "Interviewers assess what you did; keep the context short."),
        Q("A strong STAR result includes…", ["Only praise received", "A measurable outcome and what you learned",
          "The team's names", "Technical jargon"], 1, "Numbers plus reflection."),
        Q("At VP level, a technical answer should also cover…", ["Nothing else", "Impact, cost, risk and controls, and stakeholders",
          "Only the code", "Only the timeline"], 1, "That's what distinguishes VP from senior engineer."),
    ]),
    Unit("b12.task", "task", "Build: Plan Day 7", body=f"From [{PLAN}]({PLAN}), Day 7. Use the tutor to give feedback on a story you paste in the notes.", items=[
        "Wrote 6–8 STAR stories, each tagged to what it proves",
        "Wrote a 30-60-90 day plan for the role",
        "Did a full 60-minute mock interview (technical, design, behavioural)",
        "Fixed and re-recorded the two weakest answers",
        "Prepared my questions for the panel"]),
], level="VP")

STAGES = [B5, B6, B7, B8, B9, B10, B11, B12]
