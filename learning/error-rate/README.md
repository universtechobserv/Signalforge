# error-rate: your first proper Python project

**The problem:** read a web server's access log, work out the error rate, and say whether the 99.5% SLO is breached.
You write four small functions in `src/error_rate/core.py`. The tests already say what "correct" means.

## What every Python project must have

```
error-rate/
├── .venv/                  1. the virtual environment (this project's own Python + libraries)
├── .gitignore              2. what git must never save (.venv, caches, secrets)
├── pyproject.toml          3. the project's ID card: name, Python version, dependencies, commands
├── README.md               4. what it is and how to run it (this file)
├── src/error_rate/         5. the code, as a package
│   ├── __init__.py            marks the folder as a package, so `import error_rate` works
│   ├── core.py                the logic: pure functions, easy to test   <- YOU WRITE THIS
│   └── cli.py                 the entry point: reads the file, prints the report
├── tests/                  6. the tests: they prove the code works
│   └── test_core.py
└── data/                   7. input data (here: a sample access log)
```

| Piece | Why it's a must |
|---|---|
| **venv** | See below. Without it, projects fight over library versions. |
| **pyproject.toml** | Anyone (or Docker, or CI) can rebuild the exact setup with one command: `pip install -e ".[dev]"`. |
| **`src/` package** | Code lives in a package with a name, so you import it the same way in tests, scripts and other projects. |
| **logic separate from input/output** | `core.py` never reads files or prints. That's why it's easy to test. `cli.py` does the I/O. |
| **tests** | "It works on my machine" isn't proof. `pytest` is. In an interview, "production-grade" starts here. |
| **.gitignore** | Keeps the venv (hundreds of MB, machine-specific) and secrets (`.env`) out of git. |
| **README** | The first thing a reviewer opens. |

## Why the venv is necessary

Without a venv, every `pip install` goes into **one shared Python** for the whole machine. Then:

1. **Version clash.** Project A needs `langchain-core 0.3`, project B needs `1.8`. One shared Python can hold only
   one version, so one project breaks.
2. **"Works on my machine."** Your code silently uses some library you installed months ago for something else. A
   colleague, Docker or CI doesn't have it, and the code fails there.
3. **No clean list.** You can't tell which libraries *this* project needs, so you can't rebuild it.
4. **Breaking the system.** On Linux and macOS the OS itself uses the shared Python, so installing into it can break
   system tools.

A venv is just a folder (`.venv/`) holding a private copy of Python plus **only this project's libraries**. Delete
it and rebuild it any time from `pyproject.toml`; that's why it never goes into git. It's the same idea as a
container image: an isolated, reproducible environment, but only for Python.

> SRE way to say it: the venv is the project's **isolated runtime**, and `pyproject.toml` is its **declared
> config**. You never hand-patch the runtime; you change the config and rebuild.

## Run it (Git Bash, from this folder)

Already done once for you:
```bash
py -3.12 -m venv .venv                 # 1. create the venv
.venv/Scripts/python.exe -m pip install -e ".[dev]"   # 2. install this project + pytest into it
```

Every time you work on it:
```bash
source .venv/Scripts/activate          # turn the venv on: now `python` and `pytest` mean the venv's ones
pytest                                 # run the tests (8 fail now; make them all pass)
error-rate data/access.log             # run the program on the sample log
deactivate                             # turn the venv off
```

In VS Code: `Ctrl+Shift+P` → **Python: Select Interpreter** → pick `.venv`. Then the editor uses the same Python
the tests use.

`-e` means *editable*: Python uses your `src/` folder directly, so your edits apply without reinstalling.

## Your task

Open `src/error_rate/core.py` and replace each `raise NotImplementedError`, **one function at a time**, running
`pytest` after each one. Do them in this order:

1. `parse_status`: split the line, take word 3, turn it into an `int`; broken line → `None`.
2. `count_errors`: count statuses from 500 to 599.
3. `error_rate`: errors / total × 100, and `0.0` when there are no requests.
4. `slo_breached`: the budget is `100 - slo_percent`; breached when the rate is **more** than the budget.

When all 8 pass, run `error-rate data/access.log`. Before you run it, work out by hand what it should print: how
many requests, how many lines skipped, the error rate, and whether the SLO is breached. Then check your answer
against the program.
