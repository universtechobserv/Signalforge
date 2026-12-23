"""Barclays path, stages 1-4: Python from a long gap to production level."""
from .model import Q, Stage, Unit

B1 = Stage("b1", "Python basics I: values, strings, lists, dicts, loops", "Forgotten Python, rebuilt with monitoring data.", [
    Unit("b1.lesson", "lesson", "Python in one hour: the core you need", body="""
## Values and variables

A **variable** is a name pointing at a value. Python works out the type from the value:

```python
requests = 156_000        # int   (underscores are just for readability)
latency_s = 0.25          # float
service = "checkout"      # str
healthy = True            # bool
```

`type(latency_s)` tells you the type. Dividing with `/` always gives a float; `//` divides and rounds down; `%` is the remainder:

```python
36_000 / 300    # 120.0
7 // 2          # 3
7 % 2           # 1
```

## Strings and f-strings

An **f-string** puts values into text. A format spec after `:` controls how they print:

```python
rate = 120.0
print(f"{service}: {rate:.1f} req/s")   # checkout: 120.0 req/s
print(f"{0.005:.2%}")                   # 0.50%
```

Useful methods: `"a b".split()` gives `["a", "b"]`, `"x=1".split("=")` gives `["x", "1"]`, `s.strip()`, `s.lower()`, `s.startswith("ERR")`.

## Lists

A **list** is an ordered, changeable sequence. Indexes start at 0; negative indexes count from the end.

```python
latencies = [120, 95, 800, 110]
latencies[0]       # 120
latencies[-1]      # 110
latencies[1:3]     # [95, 800]   (slice: from index 1 up to, not including, 3)
latencies.append(130)
len(latencies)     # 5
```

## Dictionaries

A **dict** maps keys to values: the shape of almost every JSON payload you'll handle.

```python
labels = {"service": "checkout", "pod": "checkout-7d9f"}
labels["service"]            # "checkout"
labels.get("region", "n/a")  # "n/a": .get avoids a KeyError when the key is missing
labels["region"] = "eu-west"
for key, value in labels.items():
    print(key, value)
```

## Decisions and loops

```python
for ms in latencies:
    if ms > 500:
        print("slow", ms)
    elif ms > 200:
        print("warn", ms)
    else:
        pass                 # do nothing

for i in range(3):           # 0, 1, 2
    print(i)
```

Indentation (4 spaces) is part of the syntax: it marks what belongs inside the `if` or `for`.

## Functions, briefly

```python
def request_rate(start, end, seconds):
    return (end - start) / seconds
```

`def` defines a function; `return` sends a value back. Stage 2 goes deeper.
"""),
    Unit("b1.rate", "code", "Request rate from two counter readings", body="""
Write `request_rate(start, end, seconds)` returning the average per-second rate between two counter readings.

`request_rate(120_000, 156_000, 300)` → `120.0`
""", starter='def request_rate(start, end, seconds):\n    # (end - start) is ΔR, seconds is Δt\n    ...\n',
         tests="""from solution import request_rate

def test_first_exercise():
    assert request_rate(120_000, 156_000, 300) == 120.0

def test_zero_traffic():
    assert request_rate(5, 5, 60) == 0.0
""", reference="def request_rate(start, end, seconds):\n    return (end - start) / seconds\n"),
    Unit("b1.errors", "code", "Error percentage, safely", body="""
Write `error_pct(requests, errors)` returning errors as a percentage of requests.
If `requests` is 0, return `0.0` instead of crashing with a ZeroDivisionError.
""", starter="def error_pct(requests, errors):\n    ...\n", tests="""from solution import error_pct

def test_basic():
    assert error_pct(36_000, 180) == 0.5

def test_no_traffic():
    assert error_pct(0, 0) == 0.0
""", reference="def error_pct(requests, errors):\n    if requests == 0:\n        return 0.0\n    return 100 * errors / requests\n"),
    Unit("b1.status", "code", "Count HTTP status classes", body="""
Write `count_by_status(codes)` that takes a list of HTTP status codes and returns a dict counting
each class: `"2xx"`, `"4xx"`, `"5xx"` (and any other class that appears, e.g. `"3xx"`).

`count_by_status([200, 201, 404, 500, 503])` → `{"2xx": 2, "4xx": 1, "5xx": 2}`

Hint: `code // 100` gives the first digit.
""", starter="def count_by_status(codes):\n    counts = {}\n    ...\n    return counts\n", tests="""from solution import count_by_status

def test_classes():
    assert count_by_status([200, 201, 404, 500, 503]) == {"2xx": 2, "4xx": 1, "5xx": 2}

def test_empty():
    assert count_by_status([]) == {}

def test_redirects_too():
    assert count_by_status([301]) == {"3xx": 1}
""", reference="""def count_by_status(codes):
    counts = {}
    for code in codes:
        key = f"{code // 100}xx"
        counts[key] = counts.get(key, 0) + 1
    return counts
"""),
    Unit("b1.slow", "code", "Find slow requests", body="""
Write `slow_requests(latencies_ms, threshold)` returning the latencies strictly above `threshold`,
in their original order.

`slow_requests([120, 950, 80, 1200], 500)` → `[950, 1200]`
""", starter="def slow_requests(latencies_ms, threshold):\n    ...\n", tests="""from solution import slow_requests

def test_keeps_order():
    assert slow_requests([120, 950, 80, 1200], 500) == [950, 1200]

def test_strictly_above():
    assert slow_requests([500, 501], 500) == [501]

def test_none_slow():
    assert slow_requests([1, 2], 10) == []
""", reference="def slow_requests(latencies_ms, threshold):\n    return [ms for ms in latencies_ms if ms > threshold]\n"),
    Unit("b1.quiz", "quiz", "Stage 1 check", questions=[
        Q("What is `7 // 2`?", ["3.5", "3", "4", "1"], 1, "`//` is floor division: divide, then round down."),
        Q("What is `7 % 2`?", ["1", "3", "0", "3.5"], 0, "`%` is the remainder: 7 = 3 × 2 + 1."),
        Q("`latencies = [10, 20, 30]`. What is `latencies[-1]`?", ["10", "an IndexError", "30", "20"], 2,
          "Negative indexes count from the end; -1 is the last item."),
        Q("`labels = {\"pod\": \"a\"}`. What does `labels.get(\"region\", \"n/a\")` return?",
          ["None", "a KeyError", "\"n/a\"", "\"pod\""], 2, ".get returns the default when the key is missing."),
        Q("What does `f\"{0.005:.2%}\"` produce?", ["0.005%", "0.50%", "0.01%", "5.00%"], 1,
          "The % format multiplies by 100 and adds a percent sign: 0.005 → 0.50%."),
        Q("Which values does `for i in range(3)` give?", ["1, 2, 3", "0, 1, 2, 3", "0, 1, 2", "3"], 2,
          "range(n) starts at 0 and stops before n."),
        Q("What is the type of `36_000 / 300`?", ["int", "float", "str", "it depends on the values"], 1,
          "`/` always returns a float in Python 3, even when it divides exactly (120.0)."),
    ]),
], level="Python beginner")

B2 = Stage("b2", "Python basics II: functions, comprehensions, errors, JSON", "The tools every agent codebase leans on.", [
    Unit("b2.lesson", "lesson", "Functions, comprehensions, exceptions, files and JSON", body="""
## Functions

```python
def burn_rate(error_ratio, slo=0.999):
    \"\"\"How many times faster than budget we are failing.\"\"\"
    return error_ratio / (1 - slo)

burn_rate(0.0144)            # slo uses its default
burn_rate(0.0144, slo=0.99)  # keyword argument
```

- A function without `return` returns `None`.
- **Don't** use a mutable default like `def f(items=[])`: the same list is shared across every call. Use `items=None` and create the list inside.
- `*args` collects extra positional arguments into a tuple; `**kwargs` collects extra keyword arguments into a dict.

## Comprehensions

A compact way to build lists, sets and dicts:

```python
slow = [ms for ms in latencies if ms > 500]            # list
services = {line.split()[0] for line in lines}          # set (unique)
by_pod = {p["name"]: p["restarts"] for p in pods}       # dict
```

## Exceptions

```python
try:
    value = int(raw)
except ValueError:
    value = 0              # handle the failure you expect
finally:
    print("always runs")   # cleanup, success or failure
```

Catch the specific exception you expect. A bare `except:` hides bugs. `raise` re-raises the current exception, and
`raise RuntimeError("msg")` raises a new one.

## Modules and files

```python
import json
from pathlib import Path

config = json.loads('{"slo": 0.999}')        # str  -> Python object
text = json.dumps(config, indent=2)          # Python object -> str

with open("alerts.json") as f:               # `with` closes the file even on errors
    alerts = json.load(f)                     # file -> Python object
```

`json.loads` takes a **string**; `json.load` takes a **file**. Malformed JSON raises `json.JSONDecodeError`,
which matters every time you parse an LLM's output.
"""),
    Unit("b2.parse", "code", "Parse a structured log line", body="""
Log lines look like this:

```
2026-12-03T10:00:01Z level=error svc=checkout msg=timeout
```

Write `parse_log_line(line)` returning a dict with key `"ts"` for the first token, plus one key per `key=value` token:

`{"ts": "2026-12-03T10:00:01Z", "level": "error", "svc": "checkout", "msg": "timeout"}`

Assume values contain no spaces.
""", starter="def parse_log_line(line):\n    ...\n", tests="""from solution import parse_log_line

def test_parses_all_fields():
    line = "2026-12-03T10:00:01Z level=error svc=checkout msg=timeout"
    assert parse_log_line(line) == {"ts": "2026-12-03T10:00:01Z", "level": "error", "svc": "checkout", "msg": "timeout"}

def test_value_may_contain_equals():
    assert parse_log_line("t q=a=b")["q"] == "a=b"
""", reference="""def parse_log_line(line):
    ts, *pairs = line.split()
    out = {"ts": ts}
    for pair in pairs:
        key, value = pair.split("=", 1)
        out[key] = value
    return out
"""),
    Unit("b2.services", "code", "Which services are erroring?", body="""
Write `error_services(records)` where `records` is a list of dicts like
`{"svc": "checkout", "level": "error"}`. Return the **sorted, unique** service names that have at least one `"error"`.

Try it with a set comprehension.
""", starter="def error_services(records):\n    ...\n", tests="""from solution import error_services

def test_unique_and_sorted():
    recs = [{"svc": "pay", "level": "error"}, {"svc": "cart", "level": "info"},
            {"svc": "auth", "level": "error"}, {"svc": "pay", "level": "error"}]
    assert error_services(recs) == ["auth", "pay"]

def test_none():
    assert error_services([{"svc": "a", "level": "info"}]) == []
""", reference="def error_services(records):\n    return sorted({r[\"svc\"] for r in records if r[\"level\"] == \"error\"})\n"),
    Unit("b2.json", "code", "Parse JSON from an untrusted source", body="""
LLM output and API payloads are untrusted. Write `load_config(text, default)`:

- parse `text` as JSON;
- if it isn't valid JSON, or isn't a JSON object (dict), return `default`.
""", starter="import json\n\n\ndef load_config(text, default):\n    ...\n", tests="""from solution import load_config

def test_valid():
    assert load_config('{"slo": 0.999}', {}) == {"slo": 0.999}

def test_invalid_json():
    assert load_config("{oops", {"slo": 0.99}) == {"slo": 0.99}

def test_not_an_object():
    assert load_config("[1, 2]", {"x": 1}) == {"x": 1}
""", reference="""import json


def load_config(text, default):
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        return default
    return value if isinstance(value, dict) else default
"""),
    Unit("b2.retry", "code", "Retry a flaky call", body="""
Write `call_with_retries(fn, attempts=3)`:

- call `fn()` and return its result;
- if it raises an `Exception`, try again, up to `attempts` calls in total;
- if every attempt fails, re-raise the **last** exception.
""", starter="def call_with_retries(fn, attempts=3):\n    ...\n", tests="""import pytest
from solution import call_with_retries

def flaky(fail_times):
    state = {"calls": 0}
    def fn():
        state["calls"] += 1
        if state["calls"] <= fail_times:
            raise ConnectionError(f"fail {state['calls']}")
        return "ok"
    return fn, state

def test_succeeds_after_failures():
    fn, state = flaky(2)
    assert call_with_retries(fn, attempts=3) == "ok" and state["calls"] == 3

def test_gives_up_with_last_error():
    fn, state = flaky(5)
    with pytest.raises(ConnectionError, match="fail 3"):
        call_with_retries(fn, attempts=3)
    assert state["calls"] == 3
""", reference="""def call_with_retries(fn, attempts=3):
    last = None
    for _ in range(attempts):
        try:
            return fn()
        except Exception as e:
            last = e
    raise last
"""),
    Unit("b2.quiz", "quiz", "Stage 2 check", questions=[
        Q("What does a function return if it has no `return` statement?", ["0", "None", "an empty string", "an error"], 1,
          "Every Python function returns None by default."),
        Q("What's wrong with `def add_alert(a, alerts=[])`?",
          ["Nothing", "Lists can't be default values", "The same list is shared across calls", "It's slower"], 2,
          "Defaults are evaluated once. Use `alerts=None` and create the list inside."),
        Q("What is `[x * x for x in range(5) if x % 2 == 0]`?", ["[0, 4, 16]", "[1, 9]", "[0, 1, 4, 9, 16]", "[4, 16]"], 0,
          "Even x from 0..4 is 0, 2, 4; squared: 0, 4, 16."),
        Q("`json.loads` takes…", ["a file object", "a string", "a dict", "a path"], 1,
          "loads = load from string; load takes a file."),
        Q("Why catch `json.JSONDecodeError` rather than use a bare `except:`?",
          ["It's faster", "A bare except also hides unrelated bugs, even Ctrl+C", "Bare except isn't valid Python",
           "JSONDecodeError can't be caught otherwise"], 1, "Catch only what you expect; let real bugs surface."),
        Q("When does a `finally` block run?", ["Only on success", "Only on exception", "Always", "Only if there's no except"], 2,
          "finally runs on success, on a handled exception and on an unhandled one."),
        Q("In `def f(*args, **kwargs)`, what is `kwargs`?", ["a tuple", "a list", "a dict", "a set"], 2,
          "**kwargs collects extra keyword arguments into a dict."),
    ]),
], level="Python beginner")

B3 = Stage("b3", "Production Python: classes, types, decorators, generators", "What 'production-grade Python' means in the JD.", [
    Unit("b3.lesson", "lesson", "Classes, dataclasses, type hints, decorators, generators, context managers", body="""
## Classes and dataclasses

A **class** bundles data with behaviour. A **dataclass** writes the boilerplate (`__init__`, `__repr__`, `__eq__`) for you:

```python
from dataclasses import dataclass, field

@dataclass
class Incident:
    id: str
    severity: int
    resolved: bool = False
    tags: list[str] = field(default_factory=list)   # never a bare [] default

    def resolve(self) -> None:
        self.resolved = True
```

## Type hints

`def rate(start: float, end: float, seconds: float) -> float:` documents intent and lets tools such as mypy and
your IDE check it. **Python does not enforce hints at runtime**; libraries like pydantic (stage 4) do. LangGraph
state is declared with type hints (`TypedDict`), so you'll read them constantly.

## Decorators

A decorator wraps a function to add behaviour. `@tool` in LangChain and `@mcp.tool()` in MCP are decorators.

```python
import functools, time

def timed(fn):
    @functools.wraps(fn)                 # keep fn's name and docstring
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            print(fn.__name__, time.perf_counter() - start)
    return wrapper

@timed
def query(): ...
```

## Generators

`yield` produces values one at a time, lazily: ideal for streaming tokens or reading huge logs.

```python
def errors(path):
    with open(path) as f:
        for line in f:
            if "ERROR" in line:
                yield line
```

## Context managers

`with` guarantees cleanup. You can write your own with `__enter__` and `__exit__` (or `contextlib.contextmanager`).
`__exit__` runs even when the block raises.

## Testing with pytest

Files named `test_*.py`, functions named `test_*`, plain `assert`. `pytest.raises(SomeError)` checks an exception.
Every exercise in this portal is graded by pytest, so you're already using it.
"""),
    Unit("b3.dataclass", "code", "An Incident dataclass", body="""
Write a dataclass `Incident` with fields `id: str`, `service: str`, `severity: int` and `resolved: bool = False`, plus:

- `priority()` returning `"P1"` for severity 1, `"P2"` for 2, and `"P3"` for anything else;
- `resolve()` setting `resolved` to `True`.
""", starter="from dataclasses import dataclass\n\n\n@dataclass\nclass Incident:\n    ...\n", tests="""from solution import Incident

def test_fields_and_defaults():
    inc = Incident("INC-1", "checkout", 1)
    assert inc.resolved is False and inc == Incident("INC-1", "checkout", 1)

def test_priority():
    assert [Incident("i", "s", s).priority() for s in (1, 2, 3, 9)] == ["P1", "P2", "P3", "P3"]

def test_resolve():
    inc = Incident("INC-2", "pay", 2)
    inc.resolve()
    assert inc.resolved
""", reference="""from dataclasses import dataclass


@dataclass
class Incident:
    id: str
    service: str
    severity: int
    resolved: bool = False

    def priority(self) -> str:
        return {1: "P1", 2: "P2"}.get(self.severity, "P3")

    def resolve(self) -> None:
        self.resolved = True
"""),
    Unit("b3.decorator", "code", "A call-counting decorator", body="""
Write a decorator `counted(fn)`. The wrapped function must:

- return whatever `fn` returns;
- count its calls in an attribute `calls` on the wrapper (starting at 0);
- keep the original name (`__name__`); use `functools.wraps`.
""", starter="import functools\n\n\ndef counted(fn):\n    ...\n", tests="""from solution import counted

@counted
def add(a, b):
    return a + b

def test_passes_through_and_counts():
    assert add.calls == 0
    assert add(2, 3) == 5 and add(1, 1) == 2
    assert add.calls == 2

def test_keeps_name():
    assert add.__name__ == "add"
""", reference="""import functools


def counted(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        wrapper.calls += 1
        return fn(*args, **kwargs)
    wrapper.calls = 0
    return wrapper
"""),
    Unit("b3.generator", "code", "Sliding windows with a generator", body="""
Write a generator `sliding_windows(values, size)` that yields each run of `size` consecutive values as a tuple.

`list(sliding_windows([1, 2, 3, 4], 2))` → `[(1, 2), (2, 3), (3, 4)]`

If `size` is larger than the input, it yields nothing. This is how you'd compute rolling rates over samples.
""", starter="def sliding_windows(values, size):\n    ...\n", tests="""import inspect
from solution import sliding_windows

def test_windows():
    assert list(sliding_windows([1, 2, 3, 4], 2)) == [(1, 2), (2, 3), (3, 4)]

def test_too_big():
    assert list(sliding_windows([1], 3)) == []

def test_is_a_generator():
    assert inspect.isgeneratorfunction(sliding_windows)
""", reference="""def sliding_windows(values, size):
    for i in range(len(values) - size + 1):
        yield tuple(values[i:i + size])
"""),
    Unit("b3.budget", "code", "A token-budget context manager", body="""
Agents need spending limits. Write:

- an exception class `BudgetExceeded(Exception)`;
- a class `TokenBudget(limit)` usable as `with TokenBudget(100) as budget:`, whose `spend(n)` adds to `budget.used`
  and raises `BudgetExceeded` if `used` would go over `limit` (leaving `used` unchanged in that case).
""", starter="class BudgetExceeded(Exception):\n    pass\n\n\nclass TokenBudget:\n    ...\n", tests="""import pytest
from solution import BudgetExceeded, TokenBudget

def test_spend_within_budget():
    with TokenBudget(100) as b:
        b.spend(60)
        b.spend(40)
    assert b.used == 100

def test_over_budget_raises_and_keeps_total():
    with pytest.raises(BudgetExceeded):
        with TokenBudget(100) as b:
            b.spend(60)
            b.spend(50)
    assert b.used == 60
""", reference="""class BudgetExceeded(Exception):
    pass


class TokenBudget:
    def __init__(self, limit):
        self.limit, self.used = limit, 0

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False          # don't swallow exceptions

    def spend(self, n):
        if self.used + n > self.limit:
            raise BudgetExceeded(f"{self.used + n} > {self.limit}")
        self.used += n
"""),
    Unit("b3.quiz", "quiz", "Stage 3 check", questions=[
        Q("What does `@dataclass` generate for you?", ["Only __init__", "__init__, __repr__ and __eq__",
          "A database table", "Type checking at runtime"], 1, "Those three by default; ordering and hashing are opt-in."),
        Q("Does Python enforce `def f(x: int)` at runtime?", ["Yes, it raises TypeError", "No, hints are for tools and readers",
          "Only in strict mode", "Only for built-in types"], 1, "Hints aren't enforced; pydantic or mypy do the checking."),
        Q("Why use `functools.wraps` in a decorator?", ["Speed", "To keep the wrapped function's name and docstring",
          "It's required syntax", "To make it async"], 1, "Without it, every decorated function looks like 'wrapper'."),
        Q("What does a generator do differently from a function returning a list?",
          ["Produces values lazily, one at a time", "Runs in parallel", "Caches results", "Nothing"], 0,
          "Values are produced on demand, so memory stays flat even for huge inputs."),
        Q("If the body of a `with` block raises, does `__exit__` run?", ["No", "Yes", "Only if it returns True", "Only for files"], 1,
          "Always. That's the whole point: guaranteed cleanup."),
        Q("Which dataclass default is safe for a list field?", ["tags: list = []", "tags: list = list",
          "tags: list[str] = field(default_factory=list)", "tags = None only"], 2,
          "default_factory builds a new list per instance; a bare [] is rejected by dataclasses."),
        Q("How does pytest find tests?", ["Files test_*.py, functions test_*", "Any function with assert",
          "Only classes named Test", "Functions listed in tests.txt"], 0, "Naming conventions; plain asserts give rich diffs."),
    ]),
], level="Python intermediate")

B4 = Stage("b4", "Async Python and validated data (pydantic)", "How agents call many tools at once, and trust nothing.", [
    Unit("b4.lesson", "lesson", "async/await and pydantic", body="""
## Why async

Agents spend most of their time **waiting**: on the model, on APIs, on databases. `async` lets one thread start
many waits at once instead of one after another.

```python
import asyncio

async def fetch(url):
    await asyncio.sleep(0.1)          # stands in for network I/O
    return url

async def main():
    results = await asyncio.gather(fetch("a"), fetch("b"), fetch("c"))   # ~0.1 s, not 0.3 s
    return results                     # in the same order as the calls

asyncio.run(main())
```

- `async def` defines a **coroutine function**; calling it gives a coroutine object that does nothing until awaited.
- `await` is only allowed inside `async def`.
- Async helps **I/O-bound** work. It doesn't make CPU-heavy code faster.
- `asyncio.wait_for(coro, timeout)` raises `TimeoutError` when the time runs out. Every tool call needs a timeout.

LangChain and LangGraph have async twins of their methods: `ainvoke`, `astream`.

## pydantic: types that are enforced

pydantic validates data at runtime and converts it where safe. LangChain uses it for tool schemas and structured output.

```python
from typing import Literal
from pydantic import BaseModel, Field, ValidationError

class Diagnosis(BaseModel):
    category: Literal["oom", "bad_rollout", "unknown"]
    confidence: float = Field(ge=0, le=1)

Diagnosis.model_validate({"category": "oom", "confidence": "0.9"})   # "0.9" becomes 0.9
Diagnosis.model_validate({"category": "magic", "confidence": 2})     # raises ValidationError
```

`model_dump()` turns a model back into a dict. Validating LLM output against a schema like this is a core
hallucination guardrail: anything outside the allowed shape is rejected before it can act.
"""),
    Unit("b4.gather", "code", "Fetch concurrently with asyncio.gather", body="""
Write `async def fetch_all(fetch, urls)` that calls the async function `fetch(url)` for **every** url concurrently
and returns the results in the same order as `urls`.
""", starter="import asyncio\n\n\nasync def fetch_all(fetch, urls):\n    ...\n", tests="""import asyncio, time
from solution import fetch_all

async def slow_fetch(url):
    await asyncio.sleep(0.2)
    return url.upper()

def test_order_and_concurrency():
    start = time.perf_counter()
    out = asyncio.run(fetch_all(slow_fetch, ["a", "b", "c", "d", "e"]))
    assert out == ["A", "B", "C", "D", "E"]
    assert time.perf_counter() - start < 0.6     # sequential would take 1.0 s
""", reference="""import asyncio


async def fetch_all(fetch, urls):
    return await asyncio.gather(*(fetch(u) for u in urls))
"""),
    Unit("b4.timeout", "code", "Give every tool call a timeout", body="""
Write `async def with_timeout(make_call, seconds, default)`. `make_call` is an async function taking no arguments.
Await it, but if it takes longer than `seconds`, return `default` instead.
""", starter="import asyncio\n\n\nasync def with_timeout(make_call, seconds, default):\n    ...\n", tests="""import asyncio
from solution import with_timeout

async def fast():
    return "ok"

async def hangs():
    await asyncio.sleep(5)
    return "late"

def test_fast_call():
    assert asyncio.run(with_timeout(fast, 1, "fallback")) == "ok"

def test_slow_call_falls_back():
    assert asyncio.run(with_timeout(hangs, 0.1, "fallback")) == "fallback"
""", reference="""import asyncio


async def with_timeout(make_call, seconds, default):
    try:
        return await asyncio.wait_for(make_call(), seconds)
    except asyncio.TimeoutError:
        return default
"""),
    Unit("b4.pydantic", "code", "Validate an alert with pydantic", body="""
Define a pydantic model `Alert` with:

- `name: str`
- `severity`: one of `"info"`, `"warning"`, `"critical"`
- `value: float`, which must be ≥ 0
- `labels: dict[str, str]`, defaulting to empty

Then write `parse_alert(data)` returning an `Alert`, or `None` if the data is invalid.
""", starter="from typing import Literal\n\nfrom pydantic import BaseModel, Field, ValidationError\n\n\nclass Alert(BaseModel):\n    ...\n\n\ndef parse_alert(data):\n    ...\n", tests="""from solution import Alert, parse_alert

def test_valid_and_coerced():
    a = parse_alert({"name": "HighCPU", "severity": "critical", "value": "93.5"})
    assert isinstance(a, Alert) and a.value == 93.5 and a.labels == {}

def test_rejects_bad_severity():
    assert parse_alert({"name": "x", "severity": "panic", "value": 1}) is None

def test_rejects_negative_value():
    assert parse_alert({"name": "x", "severity": "info", "value": -1}) is None
""", reference="""from typing import Literal

from pydantic import BaseModel, Field, ValidationError


class Alert(BaseModel):
    name: str
    severity: Literal["info", "warning", "critical"]
    value: float = Field(ge=0)
    labels: dict[str, str] = {}


def parse_alert(data):
    try:
        return Alert.model_validate(data)
    except ValidationError:
        return None
"""),
    Unit("b4.quiz", "quiz", "Stage 4 check", questions=[
        Q("What does calling an `async def` function return before it's awaited?", ["Its result", "A coroutine object",
          "None", "A thread"], 1, "Nothing runs until the coroutine is awaited or scheduled."),
        Q("`asyncio.gather(a(), b(), c())` returns results…", ["in completion order", "in the order passed",
          "randomly", "only the first"], 1, "gather preserves argument order."),
        Q("Which workload does async speed up?", ["CPU-heavy maths", "Waiting on network and disk I/O", "Both equally",
          "Neither"], 1, "Async overlaps waiting; CPU-bound work needs processes or native code."),
        Q("pydantic differs from plain type hints because it…", ["is faster", "validates and converts at runtime",
          "only works with async", "replaces dataclasses entirely"], 1, "It enforces the schema when data comes in."),
        Q("Why validate an LLM's JSON output against a schema?", ["To make it shorter",
          "So malformed or out-of-policy output is rejected before it can act", "Models require it", "For caching"], 1,
          "Schema validation is a basic hallucination and safety guardrail."),
        Q("`await` can be used…", ["anywhere", "only inside async def", "only at module level", "only with gather"], 1,
          "Outside an async function you use asyncio.run(...) to start the event loop."),
    ]),
], level="Python intermediate")
