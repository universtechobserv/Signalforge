"""The project step: every code exercise is also built as a proper Python project on disk, by the learner.

For unit `b1.rate` the learner creates `Signalforge/learning/b1-rate/` with a venv, pyproject.toml, .gitignore,
README, a `src/b1_rate/` package whose `core.py` holds the solution, and their own tests. `check()` inspects that
folder and runs two test suites: the learner's own tests, and the exercise's tests against their `core.py`.

Nothing here creates the project: building it by hand each time is the practice.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

from .paths import Unit
from .runner import MAX_OUTPUT, TIMEOUT_S, run_tests

ROOT = Path(os.getenv("SIGNALFORGE_PROJECTS") or Path(__file__).resolve().parents[1] / "learning")
REQUIRED = os.getenv("SIGNALFORGE_PROJECT_STEP", "1") != "0"     # set to 0 to complete code units in the editor alone
PIP_NAMES = {"langchain_core": "langchain-core", "langgraph": "langgraph", "langchain_ollama": "langchain-ollama",
             "pydantic": "pydantic", "yaml": "pyyaml", "mcp": "mcp"}
SKIP_COPY = shutil.ignore_patterns(".venv", "venv", ".git", "__pycache__", ".pytest_cache", "*.egg-info", "*.pyc")


def names(u: Unit) -> tuple[str, str]:
    """('b1-rate', 'b1_rate'): the folder name and the package name."""
    return u.id.replace(".", "-").replace("_", "-"), re.sub(r"\W", "_", u.id.replace(".", "_").replace("-", "_"))


def dependencies(u: Unit) -> list[str]:
    """Third-party libraries the exercise imports: these go in pyproject.toml `dependencies`."""
    mods = re.findall(r"^\s*(?:from|import)\s+(\w+)", u.tests + "\n" + u.reference, re.M)
    out = []
    for m in mods:
        if m in sys.stdlib_module_names or m in ("solution", "pytest", "__future__"):
            continue
        pip = PIP_NAMES.get(m, m)
        if pip not in out:
            out.append(pip)
    return out


def project_tests(u: Unit) -> str:
    """The exercise's tests, rewritten to import from the learner's package instead of `solution`."""
    _, pkg = names(u)
    t = re.sub(r"^(\s*)from solution import", rf"\1from {pkg}.core import", u.tests, flags=re.M)
    return re.sub(r"^(\s*)import solution\b", rf"\1import {pkg}.core as solution", t, flags=re.M)


def layout(u: Unit, root: Path = ROOT) -> dict:
    folder, pkg = names(u)
    deps = dependencies(u)
    tree = f"""learning/{folder}/
├── .venv/                  py -3.12 -m venv .venv
├── .gitignore              must ignore .venv
├── pyproject.toml          name, requires-python{', dependencies' if deps else ''}, [dev] extra with pytest
├── README.md               what it does, how to run the tests
├── src/{pkg}/
│   ├── __init__.py
│   └── core.py             your solution (the same code as the editor)
└── tests/
    └── test_core.py        tests that import from {pkg}.core"""
    return {"folder": folder, "package": pkg, "path": f"Signalforge/learning/{folder}", "dependencies": deps,
            "tree": tree, "tests": project_tests(u), "required": REQUIRED, "root_found": root.is_dir()}


def _run_pytest(project: Path, timeout: int = TIMEOUT_S) -> dict:
    """Runs the learner's own tests on a copy of the project (minus the venv), with `src` on the import path."""
    with tempfile.TemporaryDirectory(prefix="sf-proj-") as tmp:
        dst = Path(tmp, "p")
        shutil.copytree(project, dst, ignore=SKIP_COPY)
        env = {**os.environ, "PYTHONPATH": str(dst / "src"), "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
        try:
            proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "--no-header", "-p", "no:cacheprovider",
                                   "--tb=short", "tests"], cwd=dst, capture_output=True, text=True, timeout=timeout,
                                  env=env, encoding="utf-8", errors="replace")
        except subprocess.TimeoutExpired:
            return {"passed": False, "summary": f"timed out after {timeout} s", "output": ""}
        output = (proc.stdout + proc.stderr).replace(str(dst), "<project>").strip()
        lines = output.splitlines()
        return {"passed": proc.returncode == 0, "summary": lines[-1] if lines else "", "output": output[-MAX_OUTPUT:]}


def check(u: Unit, root: Path = ROOT) -> dict:
    folder, pkg = names(u)
    p = root / folder
    checks: list[dict] = []

    def add(name: str, ok: bool, detail: str = "") -> bool:
        checks.append({"name": name, "ok": bool(ok), "detail": "" if ok else detail})
        return bool(ok)

    if not add("Project folder", p.is_dir(), f"create Signalforge/learning/{folder}/"):
        return {"ok": False, "checks": checks, "output": ""}

    add("Virtual environment", (p / ".venv" / "pyvenv.cfg").is_file(),
        "no .venv/pyvenv.cfg: run  py -3.12 -m venv .venv  inside the folder")

    gi = p / ".gitignore"
    add(".gitignore ignores the venv", gi.is_file() and ".venv" in gi.read_text(encoding="utf-8", errors="replace"),
        "add a .gitignore containing the line  .venv/")

    problems = []
    try:
        meta = tomllib.loads((p / "pyproject.toml").read_text(encoding="utf-8"))
        proj = meta.get("project", {})
        if not proj.get("name"):
            problems.append("[project] needs a name")
        if not proj.get("requires-python"):
            problems.append('[project] needs requires-python, e.g. ">=3.12"')
        declared = " ".join(proj.get("dependencies", [])).lower()
        problems += [f"add {d!r} to dependencies (the exercise imports it)" for d in dependencies(u) if d not in declared]
        dev = " ".join(proj.get("optional-dependencies", {}).get("dev", [])).lower()
        if "pytest" not in dev:
            problems.append('add [project.optional-dependencies] dev = ["pytest"]')
    except FileNotFoundError:
        problems.append("create pyproject.toml")
    except tomllib.TOMLDecodeError as e:
        problems.append(f"pyproject.toml isn't valid TOML: {e}")
    add("pyproject.toml", not problems, "; ".join(problems))

    readme = p / "README.md"
    add("README.md", readme.is_file() and len(readme.read_text(encoding="utf-8", errors="replace").strip()) >= 20,
        "write a README.md: what it does and how to run the tests")

    add("Package", (p / "src" / pkg / "__init__.py").is_file(), f"create src/{pkg}/__init__.py (it can be empty)")
    core = p / "src" / pkg / "core.py"
    has_core = add("Solution in core.py", core.is_file(), f"put your solution in src/{pkg}/core.py")
    tests = [t for t in (p / "tests").glob("test_*.py")
             if "def test_" in t.read_text(encoding="utf-8", errors="replace")] if (p / "tests").is_dir() else []
    has_tests = add("Your tests", bool(tests), "create tests/test_core.py with at least one  def test_...")

    output = []
    if has_tests:
        own = _run_pytest(p)
        add("Your tests pass", own["passed"], own["summary"])
        output.append("== your tests ==\n" + own["output"])
    if has_core:
        ex = run_tests(core.read_text(encoding="utf-8", errors="replace"), u.tests)
        add("The exercise's tests pass on your core.py", ex["passed"], ex["summary"])
        output.append("== the exercise's tests ==\n" + ex["output"])
    return {"ok": all(c["ok"] for c in checks), "checks": checks, "output": "\n\n".join(output)[-MAX_OUTPUT:]}
