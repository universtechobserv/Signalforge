"""Python first: ten chapters from zero, before anything else.

The chapters follow the four modules of DeepLearning.AI's free "AI Python for Beginners" (Andrew Ng):
  Module 1 (basics, prompts with variables)      -> chapters 1-4
  Module 2 (lists, loops, dictionaries, decisions) -> chapters 5-7
  Module 3 (files, your own data, functions)     -> chapters 8-9
  Module 4 (packages, APIs, calling AI models)   -> chapter 10
Same ideas, but the examples are monitoring data, and the AI model is your own local Ollama. Each chapter names the
course lessons to watch if you want the video version.

The exercises run in the editor (no project folder or container), except chapter 9, which is your first real project.
"""
from __future__ import annotations

from .model import Path, Stage, Unit

COURSE = "https://www.deeplearning.ai/courses/ai-python-for-beginners"

# Script-style tests: run solution.py as a program, typing answers into input() and reading what it prints.
_RUN = '''import builtins
import runpy
from pathlib import Path

import pytest


def run(monkeypatch, capsys, *typed):
    feed = list(typed)

    def fake_input(prompt=""):
        if not feed:
            raise AssertionError("your program asked for more input than this test types in")
        return feed.pop(0)

    monkeypatch.setattr(builtins, "input", fake_input)
    names = runpy.run_path("solution.py")
    return names, capsys.readouterr().out


def source():
    return Path("solution.py").read_text(encoding="utf-8")

'''


def _course(module: int, lessons: str) -> str:
    return (f"\n\n---\n**Video version (optional):** [AI Python for Beginners]({COURSE}), Module {module}: {lessons}. "
            "Free; watch it before or after this chapter if a second explanation helps.")


# ------------------------------------------------------------------ chapter 1
C1_LESSON = """\
A **program** is a list of instructions that Python runs from top to bottom, one line at a time.

```python
print("SignalForge")         # print() shows something on the screen
print(42)
# a line starting with # is a comment: Python ignores it, it's a note for humans
```

## Data has types

Every value has a **type**, and the type decides what you can do with it:

| Type | What it is | Examples |
|---|---|---|
| `str` | text (a *string*), always in quotes | `"checkout"`, `'500'` |
| `int` | whole number | `36000`, `-3` |
| `float` | number with a decimal point | `0.25`, `120.0` |
| `bool` | yes or no | `True`, `False` (capital first letter) |

`type(value)` tells you which: `type("500")` is `str`, `type(500)` is `int`. `"500"` and `500` look alike but are
different things: you can do maths with the second one only.

## Errors are normal

When Python can't run a line it stops and prints an **error** (a *traceback*). Read the **last line** first: it names
the problem, and the line above it shows where. Every programmer sees errors all day. Fix one thing, run again.

## How to use the editor and the tutor

Type in the editor, press **Run tests**. Green means done; red tells you what's still wrong. The tutor on the right
explains and gives hints; ask it *why* something works. Don't ask it to write the code: the typing is the learning
(the course's lesson "Writing code with chatbots" says the same: use the chatbot to understand and debug)."""

C1_EX = Unit("p1.first", "code", "Your first program: print and data types", steps=(), body="""\
Make four variables with the right types:
- `service` = the text `checkout`
- `requests` = the whole number `36000`
- `latency_s` = the decimal `0.25`
- `healthy` = `True`

Then print exactly these three lines (use the variables in the second and third):

```
SignalForge
Service: checkout
Healthy: True
```

Hint: `print("Service:", service)` prints two things with a space between them.""",
    starter="""# 1. the four variables


# 2. the three lines
""",
    tests=_RUN + '''
def test_types(monkeypatch, capsys):
    names, _ = run(monkeypatch, capsys)
    assert names["service"] == "checkout" and type(names["service"]) is str
    assert names["requests"] == 36000 and type(names["requests"]) is int, "36000 without quotes is an int"
    assert names["latency_s"] == 0.25 and type(names["latency_s"]) is float
    assert names["healthy"] is True, "True, capital T, no quotes"


def test_three_lines(monkeypatch, capsys):
    _, out = run(monkeypatch, capsys)
    assert out.splitlines()[:3] == ["SignalForge", "Service: checkout", "Healthy: True"], f"you printed: {out!r}"


def test_uses_the_variables():
    assert "checkout" not in source().split("print", 1)[1], "print the variables, don't type checkout again"
''',
    reference="""service = "checkout"
requests = 36000
latency_s = 0.25
healthy = True

print("SignalForge")
print("Service:", service)
print("Healthy:", healthy)
""")

# ------------------------------------------------------------------ chapter 2
C2_LESSON = """\
## Calculations

| Operator | Meaning | Example | Result |
|---|---|---|---|
| `+` `-` `*` | add, subtract, multiply | `4 * 3` | `12` |
| `/` | divide (always gives a float) | `7 / 2` | `3.5` |
| `//` | divide and drop the remainder | `7 // 2` | `3` |
| `%` | the remainder only | `7 % 2` | `1` |
| `**` | power | `2 ** 3` | `8` |

Brackets work as in maths: `(2 + 3) * 4` is `20`, but `2 + 3 * 4` is `14`.

## Text and numbers together: f-strings

Put an `f` before the quotes, and anything in `{curly brackets}` is worked out and dropped into the text:

```python
total_ms = 1250
count = 4
print(f"Average: {total_ms / count} ms")        # Average: 312.5 ms
print(f"Average: {total_ms / count:.0f} ms")    # Average: 312 ms   (:.0f = no decimals)
print(f"Errors: {0.0123:.1%}")                  # Errors: 1.2%      (:.1% = as a percentage, 1 decimal)
```

Without the `f` you'd literally print `{total_ms / count}`. And `"Average: " + 312.5` is an error (text plus a
number); f-strings avoid that."""

C2_EX = Unit("p2.calc", "code", "Text and calculations together", steps=(), body="""\
Four requests took `total_ms = 1250` milliseconds in total, and `count = 4`. Make:
- `average` = the average time per request (312.5)
- `whole_seconds` = how many whole seconds are in `total_ms` (1)
- `leftover_ms` = the milliseconds left over after those whole seconds (250)
- `squared` = `count` to the power 2 (16)

Use the operators: don't type the answers in. Then print this line with an f-string:

```
Average: 312.5 ms over 4 requests
```""",
    starter="""total_ms = 1250
count = 4

average = ...
whole_seconds = ...
leftover_ms = ...
squared = ...

# print the line with an f-string
""",
    tests=_RUN + '''
def test_average(monkeypatch, capsys):
    names, _ = run(monkeypatch, capsys)
    assert names["average"] == 312.5


def test_whole_and_leftover(monkeypatch, capsys):
    names, _ = run(monkeypatch, capsys)
    assert names["whole_seconds"] == 1, "use // 1000"
    assert names["leftover_ms"] == 250, "use % 1000"


def test_power(monkeypatch, capsys):
    names, _ = run(monkeypatch, capsys)
    assert names["squared"] == 16


def test_fstring_line(monkeypatch, capsys):
    _, out = run(monkeypatch, capsys)
    assert "Average: 312.5 ms over 4 requests" in out, f"you printed: {out!r}"
    assert 'f"' in source() or "f'" in source(), "use an f-string"


def test_uses_operators_not_typed_answers():
    src = source()
    assert "312.5" not in src and "//" in src and "%" in src and "**" in src
''',
    reference="""total_ms = 1250
count = 4

average = total_ms / count
whole_seconds = total_ms // 1000
leftover_ms = total_ms % 1000
squared = count ** 2

print(f"Average: {average} ms over {count} requests")
""")

# ------------------------------------------------------------------ chapter 3
C3_LESSON = """\
## Variables

A **variable** is a name for a value. `=` means "store this value under this name", not "equals":

```python
requests = 36000
seconds = 300
rate = requests / seconds    # Python works out the right side first, then stores 120.0 in rate
rate = rate * 60             # reuse it: the old value (120.0) times 60, stored back: now 7200.0
```

Names: lower case, words joined with `_` (`error_rate`, not `ErrorRate` or `error rate`), no starting digit, and
make them say what they hold. `x` is a bad name; `latency_ms` is a good one (it even carries the unit).

## Prompts are just strings built from variables

An LLM prompt is text. Build it with an f-string, and the same code writes a different prompt for every service.
Triple quotes `\"\"\"...\"\"\"` let a string run over several lines:

```python
service = "checkout"
error_pct = 4.2
prompt = f\"\"\"You are an SRE assistant.
Service {service} has an error rate of {error_pct}%.
In two sentences: what should the on-call engineer check first?\"\"\"
print(prompt)
```

That's the whole idea behind the course's "Building LLM prompts with variables". In chapter 10 you'll send a prompt
like this to your own local model."""

C3_EX = Unit("p3.prompt", "code", "Variables and an LLM prompt", steps=(), body="""\
Make `service` = `"checkout"`, `requests` = `36000`, `seconds` = `300`, and `rate` worked out from the other two.

Then build `prompt`: a multi-line f-string that says the service name and its rate (in requests per second), and
asks the model a question about it (end it with `?`). Print the prompt.""",
    starter="""service = "checkout"
requests = 36000
seconds = 300

rate = ...

prompt = ...

print(prompt)
""",
    tests=_RUN + '''
def test_rate(monkeypatch, capsys):
    names, _ = run(monkeypatch, capsys)
    assert names["rate"] == 120.0, "rate = requests / seconds"


def test_prompt_uses_the_variables(monkeypatch, capsys):
    names, out = run(monkeypatch, capsys)
    p = names["prompt"]
    assert isinstance(p, str) and "checkout" in p and "120" in p, f"your prompt: {p!r}"
    assert p.rstrip().endswith("?"), "end the prompt with a question"
    assert "\\n" in p, "make it more than one line (triple quotes)"
    assert "120" not in source(), "work the rate out and put the variable in the prompt; don't type 120"
    assert p.strip() in out
''',
    reference='''service = "checkout"
requests = 36000
seconds = 300

rate = requests / seconds

prompt = f"""You are an SRE assistant.
Service {service} is handling {rate} requests per second.
Is that normal for a checkout service, and what would you watch next?"""

print(prompt)
''')

# ------------------------------------------------------------------ chapter 4
C4_LESSON = """\
## Functions are actions on data

A **function** does something with the values you give it (its *arguments*, in brackets) and usually gives a value
back. You've used one already: `print()`. Python has many built in:

| Function | Does | Example | Result |
|---|---|---|---|
| `len()` | length | `len("checkout")` | `8` |
| `round()` | round a number | `round(333.333, 1)` | `333.3` |
| `max()` `min()` | biggest, smallest | `max(3, 9, 4)` | `9` |
| `abs()` | drop the minus sign | `abs(-5)` | `5` |
| `type()` | the type | `type(2.5)` | `float` |
| `int()` `float()` `str()` | convert | `float("36000")` | `36000.0` |
| `input()` | ask the user | `input("Requests: ")` | whatever they type, **as text** |

Methods are functions that belong to a value, written with a dot: `"CheckOut".lower()` gives `"checkout"`,
`" 42 ".strip()` gives `"42"`.

## input() always gives text

```python
typed = input("Requests: ")     # the user types 36000; typed is the text "36000"
requests = float(typed)         # now it's the number 36000.0
```

`"36000" / 300` is an error: convert first. You can do it in one line: `requests = float(input("Requests: "))`."""

C4_EX = Unit("p4.input", "code", "Ask the user, convert, round", steps=(), body="""\
Ask for `Requests: ` and then `Seconds: `, turn both into numbers, and make `rate` = requests ÷ seconds,
**rounded to 1 decimal place** with `round()`. Print it.

The tests type in numbers for you: `1000` and `3` should give `rate` = `333.3`.""",
    starter="""# ask (input gives text), convert with float(), divide, round to 1 decimal, print
""",
    tests=_RUN + '''
def test_rate_from_typed_numbers(monkeypatch, capsys):
    names, out = run(monkeypatch, capsys, "36000", "300")
    assert names["rate"] == 120.0, "turn the typed text into numbers with float(), then divide"
    assert "120" in out


def test_rounded(monkeypatch, capsys):
    names, out = run(monkeypatch, capsys, "1000", "3")
    assert names["rate"] == 333.3, "round(..., 1)"
    assert "333.3" in out
''',
    reference="""requests = float(input("Requests: "))
seconds = float(input("Seconds: "))
rate = round(requests / seconds, 1)
print(f"Rate: {rate} per second")
""")

# ------------------------------------------------------------------ chapter 5
C5_LESSON = """\
## Lists

A **list** holds many values in order, in square brackets:

```python
latencies = [120, 95, 800, 110]
latencies[0]          # 120  (counting starts at 0)
latencies[-1]         # 110  (negative counts from the end)
latencies[1:3]        # [95, 800]  (a slice: from index 1 up to, not including, 3)
len(latencies)        # 4
latencies.append(90)  # add to the end: [120, 95, 800, 110, 90]
```

## for loops: do something for each item

```python
total = 0
for ms in latencies:          # ms takes each value in turn: 120, then 95, ...
    total = total + ms        # the indented lines run once per item
print(total)                  # not indented: runs once, after the loop
```

The **indentation** (4 spaces) is how Python knows what's inside the loop. Building a new list in a loop:

```python
slow = []                     # start empty
for ms in latencies:
    if ms > 500:              # (decisions are chapter 7; this one reads like English)
        slow.append(ms)
```

`range(5)` gives 0, 1, 2, 3, 4, for when you need to repeat a number of times: `for i in range(3): print(i)`.
This is the course's "Repeating tasks with for loops"; it works through a to-do list, you'll work through requests."""

C5_EX = Unit("p5.loops", "code", "Lists and for loops", steps=(), body="""\
Start with `latencies = [120, 95, 800, 110, 1500, 90]` (milliseconds). Using **for loops** (not `sum()`):
- `count` = how many latencies there are (use `len()`)
- `total` = all of them added up, with a for loop
- `average` = total ÷ count
- `slow` = a new list of the ones over 500, built with a for loop and `.append()`
- `first_three` = the first three, with a slice

Print the average and the slow list.""",
    starter="""latencies = [120, 95, 800, 110, 1500, 90]

count = ...

total = 0
# for loop here

average = ...

slow = []
# for loop here

first_three = ...
""",
    tests=_RUN + '''
def test_count_total_average(monkeypatch, capsys):
    names, _ = run(monkeypatch, capsys)
    assert names["count"] == 6 and names["total"] == 2715 and names["average"] == 452.5


def test_slow_list(monkeypatch, capsys):
    names, _ = run(monkeypatch, capsys)
    assert names["slow"] == [800, 1500]


def test_slice(monkeypatch, capsys):
    names, _ = run(monkeypatch, capsys)
    assert names["first_three"] == [120, 95, 800]


def test_uses_loops_not_sum():
    src = source()
    assert "for " in src and "sum(" not in src and ".append(" in src and "2715" not in src
''',
    reference="""latencies = [120, 95, 800, 110, 1500, 90]

count = len(latencies)

total = 0
for ms in latencies:
    total = total + ms

average = total / count

slow = []
for ms in latencies:
    if ms > 500:
        slow.append(ms)

first_three = latencies[:3]

print(f"Average {average} ms, slow: {slow}")
""")

# ------------------------------------------------------------------ chapter 6
C6_LESSON = """\
## Dictionaries: look things up by name

A **dictionary** (`dict`) stores *key: value* pairs in curly brackets. You look values up by key, not by position:

```python
alert = {"name": "HighErrorRate", "service": "checkout", "priority": "high"}
alert["service"]                   # "checkout"
alert["priority"] = "critical"     # change a value
alert["owner"] = "payments"        # add a new key
alert.get("runbook", "none")       # "none": .get gives a default instead of an error when the key is missing
```

Loop over a dict's pairs with `.items()`:

```python
for key, value in alert.items():
    print(key, "=", value)
```

## Counting with a dict

The most useful pattern in monitoring code: count how often each thing appears.

```python
counts = {}
for status in [200, 500, 200, 404]:
    counts[status] = counts.get(status, 0) + 1     # 0 the first time, then add 1
# counts is {200: 2, 500: 1, 404: 1}
```

## A list of dicts

Real data is often a list of records, each one a dict. The course prioritises a task list this way; here it's alerts:

```python
alerts = [{"name": "DiskFull", "priority": "high"}, {"name": "CertExpiry", "priority": "low"}]
for a in alerts:
    print(a["name"], a["priority"])
```"""

C6_EX = Unit("p6.dicts", "code", "Dictionaries: count and group", steps=(), body="""\
1. `statuses = [200, 200, 500, 404, 200, 503]`. Build `counts`: a dict from each status code to how many times it
   appears, with a for loop and `.get()`.
2. `alerts` is a list of dicts (in the starter). Build `by_priority`: a dict from each priority to a **list of alert
   names** with that priority, e.g. `{"high": ["HighErrorRate", "DiskFull"], "low": [...]}`, in the order they appear.

Print both.""",
    starter="""statuses = [200, 200, 500, 404, 200, 503]
alerts = [
    {"name": "HighErrorRate", "priority": "high"},
    {"name": "CertExpiry", "priority": "low"},
    {"name": "DiskFull", "priority": "high"},
    {"name": "SlowQueries", "priority": "medium"},
    {"name": "PodRestarts", "priority": "low"},
]

counts = {}
# loop here

by_priority = {}
# loop here: if the priority isn't a key yet, start it with an empty list, then append the name
""",
    tests=_RUN + '''
def test_counts(monkeypatch, capsys):
    names, _ = run(monkeypatch, capsys)
    assert names["counts"] == {200: 3, 500: 1, 404: 1, 503: 1}


def test_by_priority(monkeypatch, capsys):
    names, _ = run(monkeypatch, capsys)
    assert names["by_priority"] == {"high": ["HighErrorRate", "DiskFull"], "low": ["CertExpiry", "PodRestarts"],
                                    "medium": ["SlowQueries"]}


def test_built_with_loops():
    src = source()
    assert src.count("for ") >= 2 and "{200: 3" not in src
''',
    reference="""statuses = [200, 200, 500, 404, 200, 503]
alerts = [
    {"name": "HighErrorRate", "priority": "high"},
    {"name": "CertExpiry", "priority": "low"},
    {"name": "DiskFull", "priority": "high"},
    {"name": "SlowQueries", "priority": "medium"},
    {"name": "PodRestarts", "priority": "low"},
]

counts = {}
for status in statuses:
    counts[status] = counts.get(status, 0) + 1

by_priority = {}
for alert in alerts:
    if alert["priority"] not in by_priority:
        by_priority[alert["priority"]] = []
    by_priority[alert["priority"]].append(alert["name"])

print(counts)
print(by_priority)
""")

# ------------------------------------------------------------------ chapter 7
C7_LESSON = """\
## Comparing

Comparisons give `True` or `False`: `<` `<=` `>` `>=`, `==` (equal: **two** `=` signs; one `=` stores a value) and
`!=` (not equal). Combine them with `and`, `or`, `not`:

```python
error_pct > 5 and service == "checkout"
status == 500 or status == 503
```

## Decisions: if, elif, else

```python
if error_pct < 1:
    print("OK")
elif error_pct < 5:        # "else if": only checked when everything above was False
    print("WARN")
else:                      # whatever's left
    print("PAGE")
```

Don't forget the `:` and the indentation.

## while loops and break

A `while` loop repeats as long as its condition is True. `while True:` repeats for ever, until a `break`:

```python
total = 0
while True:
    typed = input("Number (q to stop): ")
    if typed == "q":
        break                       # leave the loop now
    total += float(typed)           # += is short for total = total + ...
print(total)
```

## Code decides, the AI suggests

The course's "Helping AI make decisions" lets an LLM's answer steer the program. In operations, keep the decision in
code you can test: the model can suggest a priority, but an `if` checks it against the allowed values before
anything happens. Your own AI SRE agent in this repo works exactly that way.

This chapter ends with **your calculator**, the Phase 0 checkpoint of Maths for AI."""

C7_IF = Unit("p7.if", "code", "if, elif, else", steps=(), body="""\
Ask for `Error %: `, turn it into a number, and print exactly one word:
`OK` under 1, `WARN` from 1 up to (not including) 5, `PAGE` at 5 or more.""",
    starter="""error_pct = float(input("Error %: "))

# if / elif / else here
""",
    tests=_RUN + '''
@pytest.mark.parametrize("typed, word", [("0.4", "OK"), ("1", "WARN"), ("4.9", "WARN"), ("5", "PAGE"), ("30", "PAGE")])
def test_level(monkeypatch, capsys, typed, word):
    _, out = run(monkeypatch, capsys, typed)
    words = out.split()
    assert words and words[-1] == word, f"for {typed}% expected {word}, you printed {out!r}"
''',
    reference="""error_pct = float(input("Error %: "))

if error_pct < 1:
    print("OK")
elif error_pct < 5:
    print("WARN")
else:
    print("PAGE")
""")

C7_WHILE = Unit("p7.while", "code", "while loops", steps=(), body="""\
Write the loop from the lesson yourself (type it, don't paste): keep asking for numbers until the user types `q`,
then print the total. If they type `q` straight away, print `0`.""",
    starter="""total = 0

# loop: ask, stop on q, otherwise add to total

print(total)
""",
    tests=_RUN + '''
def test_adds_until_q(monkeypatch, capsys):
    names, out = run(monkeypatch, capsys, "5", "7", "q")
    assert names["total"] == 12 and "12" in out


def test_q_straight_away(monkeypatch, capsys):
    names, out = run(monkeypatch, capsys, "q")
    assert names["total"] == 0 and "0" in out


def test_decimals(monkeypatch, capsys):
    names, _ = run(monkeypatch, capsys, "0.5", "0.25", "q")
    assert names["total"] == 0.75
''',
    reference="""total = 0
while True:
    typed = input("Number (q to stop): ")
    if typed == "q":
        break
    total += float(typed)
print(total)
""")

C7_CALC = Unit("p7.calculator", "code", "Chapter project: your calculator (Phase 0 checkpoint)", steps=(), body="""\
Everything from chapters 1 to 7 in one program. This is also the Phase 0 checkpoint in LEARNING_PLAN.md.

**What it does**, in this order:
1. ask for the first number, then the operator (`+`, `-`, `*` or `/`), then the second number
2. print the result
3. if the operator is `/` and the second number is 0, print a message containing **divide by zero** instead of
   crashing
4. if the operator is anything else, print a message containing **unknown operator**
5. ask `Again? (y/n)`: on `y` go back to step 1, on `n` stop

**How to work:** small pieces, run the tests after each. First one calculation with `+` only. Then the other
operators with `if/elif`. Then divide by zero. Then the `while` loop around everything. The tests are in that order.

When it passes, save it as `calculator.py` in your `maths-for-ai` repository and commit it: the other half of the
Phase 0 outcome ("write and run a small Python program and commit it to Git").""",
    starter="""# Your calculator. Build it in small steps and run the tests after each one.

""",
    tests=_RUN + '''
def test_add(monkeypatch, capsys):
    _, out = run(monkeypatch, capsys, "6", "+", "3", "n")
    assert "9" in out


@pytest.mark.parametrize("a, op, b, result", [("10", "-", "4", "6"), ("7", "*", "6", "42"), ("7", "/", "2", "3.5")])
def test_other_operators(monkeypatch, capsys, a, op, b, result):
    _, out = run(monkeypatch, capsys, a, op, b, "n")
    assert result in out, f"{a} {op} {b} should show {result}; you printed {out!r}"


def test_divide_by_zero_does_not_crash(monkeypatch, capsys):
    _, out = run(monkeypatch, capsys, "1", "/", "0", "n")
    assert "divide by zero" in out.lower()


def test_unknown_operator(monkeypatch, capsys):
    _, out = run(monkeypatch, capsys, "2", "^", "3", "n")
    assert "unknown operator" in out.lower()


def test_again_loops(monkeypatch, capsys):
    _, out = run(monkeypatch, capsys, "1", "+", "1", "y", "5", "-", "2", "n")
    assert "2" in out and "3" in out
''',
    reference="""while True:
    a = float(input("First number: "))
    op = input("Operator (+ - * /): ")
    b = float(input("Second number: "))

    if op == "+":
        print(a + b)
    elif op == "-":
        print(a - b)
    elif op == "*":
        print(a * b)
    elif op == "/":
        if b == 0:
            print("Cannot divide by zero")
        else:
            print(a / b)
    else:
        print(f"Unknown operator: {op}")

    if input("Again? (y/n): ") != "y":
        break
""")

# ------------------------------------------------------------------ chapter 8
C8_LESSON = """\
## Reading a file

```python
with open("app.log") as f:        # open the file; "with" closes it for you afterwards
    text = f.read()               # the whole file as one string

with open("app.log") as f:
    for line in f:                # or one line at a time (each ends with "\\n"; .strip() removes it)
        print(line.strip())
```

Writing is the same with `"w"` (replaces the file) or `"a"` (adds to the end):

```python
with open("report.txt", "w") as f:
    f.write("errors: 3\\n")
```

## CSV files: your own data

A CSV file is a table as text: a header row, then one row per record, values separated by commas.

```
service,status,latency_ms
checkout,200,120
checkout,500,900
```

The built-in `csv` module turns each row into a dict, keyed by the header:

```python
import csv

with open("requests.csv") as f:
    for row in csv.DictReader(f):
        print(row["service"], row["status"])      # every value is TEXT: "500", not 500
        if int(row["status"]) >= 500:             # so convert before comparing
            ...
```

This is the course's Module 3 ("Using files", "Loading your own data", "Vacation planning using CSV files"), with
request logs instead of travel plans."""

C8_EX = Unit("p8.files", "code", "Files and CSV: a request report", steps=(), body="""\
The test puts a file `requests.csv` next to your program, with columns `service,status,latency_ms`. Read it with
`csv.DictReader` and make:
- `total` = the number of rows (requests)
- `errors` = how many have status 500 or above
- `errors_by_service` = a dict from service name to its number of errors (only services that had errors)
- `slowest` = the service of the single slowest request

Then write a file `report.txt` whose first line is `errors: N of M` (for example `errors: 2 of 5`).

Remember: every value from the CSV is text. Convert `status` and `latency_ms` with `int()`.""",
    starter="""import csv

total = 0
errors = 0
errors_by_service = {}
slowest = None
slowest_ms = -1

with open("requests.csv") as f:
    for row in csv.DictReader(f):
        ...

# write report.txt
""",
    tests=_RUN + '''
CSV = """service,status,latency_ms
checkout,200,120
checkout,500,900
search,200,80
payments,503,2400
search,200,95
checkout,502,300
"""


def test_counts(monkeypatch, capsys):
    Path("requests.csv").write_text(CSV)
    names, _ = run(monkeypatch, capsys)
    assert names["total"] == 6 and names["errors"] == 3, "status is text: int(row['status']) >= 500"
    assert names["errors_by_service"] == {"checkout": 2, "payments": 1}


def test_slowest(monkeypatch, capsys):
    Path("requests.csv").write_text(CSV)
    names, _ = run(monkeypatch, capsys)
    assert names["slowest"] == "payments", "compare int(row['latency_ms']), not the text"


def test_report_file(monkeypatch, capsys):
    Path("requests.csv").write_text(CSV)
    Path("report.txt").unlink(missing_ok=True)
    run(monkeypatch, capsys)
    assert Path("report.txt").read_text().splitlines()[0] == "errors: 3 of 6"


def test_reads_the_file_not_typed_answers():
    src = source()
    assert "DictReader" in src and "payments" not in src
''',
    reference="""import csv

total = 0
errors = 0
errors_by_service = {}
slowest = None
slowest_ms = -1

with open("requests.csv") as f:
    for row in csv.DictReader(f):
        total += 1
        status = int(row["status"])
        latency = int(row["latency_ms"])
        if status >= 500:
            errors += 1
            errors_by_service[row["service"]] = errors_by_service.get(row["service"], 0) + 1
        if latency > slowest_ms:
            slowest_ms = latency
            slowest = row["service"]

with open("report.txt", "w") as f:
    f.write(f"errors: {errors} of {total}\\n")
""")

# ------------------------------------------------------------------ chapter 9
C9_LESSON = """\
## Your own functions

Turn a block of code into a **function** when you'll use it more than once, or to give it a name:

```python
def error_rate(errors, total):            # def, the name, the parameters, a colon
    \"\"\"Errors as a percentage of total.\"\"\"   # a docstring: what it does
    if total == 0:
        return 0.0
    return 100 * errors / total            # return hands the answer back

print(error_rate(3, 60))                   # 5.0
pct = error_rate(1, 400)                   # store the result: 0.25
```

Variables made inside a function stay inside it. A function that `return`s a value and doesn't print or ask for
input is easy to test, and easy to reuse. Parameters can have defaults: `def round_to(x, places=1):`.

## Errors on purpose: raise and try/except

Your code can **raise** an error when it's given something it can't handle, and the caller can **catch** it:

```python
def parse_number(text):
    try:
        return float(text)                 # try this...
    except ValueError:                     # ...and if float() fails with ValueError, do this instead
        raise ValueError(f"{text!r} is not a number") from None

try:
    n = parse_number("abc")
except ValueError as e:
    print("Error:", e)                     # Error: 'abc' is not a number
```

## if __name__ == "__main__":

Code under this line runs when you run the file as a program, but not when another file (or a test) imports it.
Put your input/print loop there, and keep the logic in functions above it.

## Your first real project

This chapter's exercise is also built as a project folder, like the worked example in `learning/error-rate/`: a
virtual environment, `pyproject.toml`, a README, your code in `src/`, and your own tests. Read that example's
README first; it explains every file and why a venv exists. From here on, every exercise is built this way."""

C9_EX = Unit("p9.calculator", "code", "Calculator v2: functions and errors (your first project)", steps=("project",),
             body="""\
Your chapter 7 calculator, rebuilt with functions and exceptions.

- `parse_number(text)` returns the text as a float. For anything that isn't a number (like `"abc"` or `""`), raise
  `ValueError` with a message containing **not a number**.
- `calculate(a, op, b)` returns `a op b` for `+ - * /` and `**` (power: new this time). Raise `ValueError` with
  **divide by zero** in the message for `/` with `b == 0`, and with **unknown operator** for anything else.

The functions don't print or ask for input. Under `if __name__ == "__main__":` write the loop that asks the user,
calls them, and prints the error message from `except ValueError as e:` instead of crashing.

When the tests pass, step 2 below: build it as a project in `learning/p9-calculator/`.""",
             starter='''def parse_number(text):
    ...


def calculate(a, op, b):
    ...


if __name__ == "__main__":
    # the loop: ask, parse_number, calculate, print; catch ValueError and print its message
    ...
''',
             tests='''import pytest

from solution import calculate, parse_number


def test_parse_number():
    assert parse_number("3.5") == 3.5 and parse_number(" 42 ") == 42.0


@pytest.mark.parametrize("bad", ["abc", "", "1,000"])
def test_parse_rejects_text(bad):
    with pytest.raises(ValueError, match="(?i)not a number"):
        parse_number(bad)


@pytest.mark.parametrize("a, op, b, want", [(6, "+", 3, 9), (10, "-", 4, 6), (7, "*", 6, 42), (7, "/", 2, 3.5),
                                            (2, "**", 10, 1024)])
def test_calculate(a, op, b, want):
    assert calculate(a, op, b) == want


def test_divide_by_zero():
    with pytest.raises(ValueError, match="(?i)divide by zero"):
        calculate(1, "/", 0)


def test_unknown_operator():
    with pytest.raises(ValueError, match="(?i)unknown operator"):
        calculate(2, "^", 3)
''',
             reference='''def parse_number(text):
    try:
        return float(text)
    except ValueError:
        raise ValueError(f"{text!r} is not a number") from None


def calculate(a, op, b):
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if op == "**":
        return a ** b
    if op == "/":
        if b == 0:
            raise ValueError("cannot divide by zero")
        return a / b
    raise ValueError(f"unknown operator {op!r}")


if __name__ == "__main__":
    while True:
        try:
            a = parse_number(input("First number: "))
            op = input("Operator (+ - * / **): ").strip()
            b = parse_number(input("Second number: "))
            print(calculate(a, op, b))
        except ValueError as e:
            print(f"Error: {e}")
        if input("Again? (y/n): ").strip().lower() != "y":
            break
''')

# ------------------------------------------------------------------ chapter 10
C10_LESSON = """\
## import: code someone else wrote

```python
import statistics                       # a built-in package: comes with Python
statistics.median([120, 95, 800])       # 120

from math import sqrt                   # or take just one thing from it
sqrt(16)                                # 4.0

from core import error_rate             # your own file core.py works the same way
```

Useful built-in packages: `math`, `statistics`, `json`, `csv`, `datetime`, `random`, `pathlib`.

**Third-party packages** come from the internet, installed with pip **into your project's venv** (activate it
first, so they don't leak into the whole machine): `pip install requests`. Then `import requests`. You list them in
`pyproject.toml` under `dependencies`, which is how the next person gets the same ones.

## APIs: asking another program over HTTP

An **API** is a program you talk to over the network: you send a request, it answers, usually in **JSON**, which is
text that looks like Python dicts and lists. The `json` package converts both ways:

```python
import json
data = json.loads('{"model": "qwen", "response": "Check the database pool."}')   # text -> dict
data["response"]                       # "Check the database pool."
json.dumps({"a": 1})                   # dict -> text
```

## Calling an AI model: your own, on your machine

Ollama runs on your PC and has an API at `http://localhost:11434`. This is all it takes (the course does the same
with a hosted model):

```python
import json
import urllib.request

def ask(prompt, model="qwen3.5:9b"):
    body = json.dumps({"model": model, "prompt": prompt, "stream": False}).encode()
    request = urllib.request.Request("http://localhost:11434/api/generate", body,
                                     {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as reply:
        return json.loads(reply.read())["response"]

print(ask("In one sentence: what is an error budget?"))
```

The exercise tests the parts that don't need a network (summarising, building the prompt, reading the reply), so it
runs anywhere. Then run the whole thing for real on your machine.

**That's the last chapter.** From here, the route moves you to Barclays B1–B2 (the same ideas at interview speed),
then on. You know enough to write programs yourself now: the rest is practice."""

C10_EX = Unit("p10.ai", "code", "Packages and an AI model: an incident helper", steps=(), body="""\
Write three functions:

1. `latency_summary(values)`: given a list of latencies in ms, return a dict with keys `count`, `mean`, `median`
   and `max`. Use the `statistics` package for mean and median; round mean and median to 1 decimal.
2. `build_prompt(service, summary)`: return a prompt (a string) that names the service, includes the mean, median
   and max, and asks the model what to check first (end with `?`).
3. `parse_reply(raw)`: `raw` is the JSON text Ollama sends back, like `{"model": "qwen", "response": " Check the
   pool. "}`. Return the `response` value without surrounding spaces. If the text isn't valid JSON or has no
   `response`, raise `ValueError` (catch `json.JSONDecodeError` and `KeyError` and raise `ValueError` instead).

**Then, on your machine:** add the `ask()` function from the lesson, and under `if __name__ == "__main__":` read
latencies, summarise, build the prompt, ask Ollama, print the answer. That's a working AI tool you wrote yourself.""",
              starter='''import json
import statistics


def latency_summary(values):
    ...


def build_prompt(service, summary):
    ...


def parse_reply(raw):
    ...
''',
              tests='''import json

import pytest

from solution import build_prompt, latency_summary, parse_reply


def test_summary():
    s = latency_summary([120, 95, 800, 110, 1500, 90])
    assert s == {"count": 6, "mean": 452.5, "median": 115.0, "max": 1500}


def test_summary_rounds():
    assert latency_summary([1, 2, 2])["mean"] == 1.7


def test_prompt():
    p = build_prompt("checkout", {"count": 6, "mean": 452.5, "median": 115.0, "max": 1500})
    assert isinstance(p, str) and "checkout" in p and "452.5" in p and "115.0" in p and "1500" in p
    assert p.rstrip().endswith("?")


def test_parse_reply():
    raw = json.dumps({"model": "qwen", "response": "  Check the connection pool.  ", "done": True})
    assert parse_reply(raw) == "Check the connection pool."


@pytest.mark.parametrize("raw", ["not json", json.dumps({"model": "qwen"})])
def test_parse_reply_errors(raw):
    with pytest.raises(ValueError):
        parse_reply(raw)


def test_uses_statistics():
    assert "statistics." in open("solution.py", encoding="utf-8").read()
''',
              reference='''import json
import statistics


def latency_summary(values):
    return {"count": len(values), "mean": round(statistics.mean(values), 1),
            "median": round(statistics.median(values), 1), "max": max(values)}


def build_prompt(service, summary):
    return (f"You are an SRE assistant. Service {service} served {summary['count']} requests: "
            f"mean latency {summary['mean']} ms, median {summary['median']} ms, max {summary['max']} ms.\\n"
            "What should the on-call engineer check first?")


def parse_reply(raw):
    try:
        return json.loads(raw)["response"].strip()
    except (json.JSONDecodeError, KeyError) as e:
        raise ValueError(f"unexpected reply from the model: {e}") from None
''')

# ------------------------------------------------------------------ the path
CHAPTERS = [
    ("p1", "1. Your first program, and data in Python", C1_LESSON + _course(1, "\"Running your first program\", \"Data in Python\", \"Writing code with chatbots\""), [C1_EX]),
    ("p2", "2. Combining text and calculations", C2_LESSON + _course(1, "\"Combining text and calculations\""), [C2_EX]),
    ("p3", "3. Variables, and LLM prompts built from them", C3_LESSON + _course(1, "\"Variables\", \"Building LLM prompts with variables\""), [C3_EX]),
    ("p4", "4. Functions: actions on data, and input()", C4_LESSON + _course(1, "\"Functions: Actions on Data\""), [C4_EX]),
    ("p5", "5. Lists and for loops", C5_LESSON + _course(2, "\"Completing a task list with AI\", \"Repeating tasks with for loops\""), [C5_EX]),
    ("p6", "6. Dictionaries", C6_LESSON + _course(2, "\"Prioritizing tasks with dictionaries and AI\", \"Customizing recipes with lists, dictionaries and AI\""), [C6_EX]),
    ("p7", "7. Comparing, deciding and repeating, then your calculator", C7_LESSON + _course(2, "\"Comparing data in Python\", \"Helping AI make decisions\""), [C7_IF, C7_WHILE, C7_CALC]),
    ("p8", "8. Files and your own data", C8_LESSON + _course(3, "\"Using files in Python\", \"Loading and using your own data\", \"Vacation planning using CSV files\""), [C8_EX]),
    ("p9", "9. Your own functions, errors, and your first project", C9_LESSON + _course(3, "\"Turning code blocks into reusable functions\""), [C9_EX]),
    ("p10", "10. Packages, APIs and calling an AI model", C10_LESSON + _course(4, "\"Built-in packages\", \"Installing packages\", \"APIs to get data from the web\", \"APIs to use AI models\""), [C10_EX]),
]

EXERCISES = [u for *_, exs in CHAPTERS for u in exs]


def python_path() -> Path:
    stages = []
    for sid, title, lesson, exercises in CHAPTERS:
        units = [Unit(f"{sid}.lesson", "lesson", title.split(". ", 1)[1], body=lesson)] + exercises
        stages.append(Stage(sid, title, f"Chapter {sid[1:]} of 10", units))
    return Path("python", "Python first · 10 chapters",
                "Python from zero in ten chapters, following DeepLearning.AI's AI Python for Beginners with monitoring "
                "examples and your local AI model. Do this first; everything else builds on it.", stages)
