# p9-calculator

Calculator v2 from Python First, chapter 9: functions and exceptions.

- `parse_number(text)` turns text into a float, or raises `ValueError` ("not a number").
- `calculate(a, op, b)` does `+ - * / **`, and raises `ValueError` for divide by zero or an unknown operator.
- Run it: `python -m p9_calculator.core` asks for two numbers and an operator, and prints errors instead of crashing.

## Set up and test (PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest
```
