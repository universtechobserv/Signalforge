"""Runs a learner's code against an exercise's pytest file, in a throwaway directory with a time limit.

This executes the learner's own code on their own machine (inside the portal's container when run with Docker).
It is a learning tool, not a sandbox for untrusted users: the portal only listens on localhost.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

TIMEOUT_S = 30
MAX_OUTPUT = 8000


def run_tests(code: str, tests: str, timeout: int = TIMEOUT_S) -> dict:
    with tempfile.TemporaryDirectory(prefix="sf-run-") as tmp:
        Path(tmp, "solution.py").write_text(code, encoding="utf-8")
        Path(tmp, "test_solution.py").write_text(tests, encoding="utf-8")
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
        try:
            proc = subprocess.run(
                [sys.executable, "-m", "pytest", "-q", "--no-header", "-p", "no:cacheprovider", "--tb=short",
                 "test_solution.py"], cwd=tmp, capture_output=True, text=True, timeout=timeout, env=env,
                encoding="utf-8", errors="replace")
        except subprocess.TimeoutExpired:
            return {"passed": False, "summary": f"timed out after {timeout} s (an infinite loop?)", "output": ""}
        output = (proc.stdout + proc.stderr).replace(tmp, "<tmp>").strip()
        lines = output.splitlines()
        return {"passed": proc.returncode == 0, "summary": lines[-1] if lines else "", "output": output[-MAX_OUTPUT:]}
