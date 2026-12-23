"""Answer checking: numbers, units, and the likely mistake behind a wrong number (rule 3 of the tutoring rules).

Rates of different things stay different units on purpose: req/s, msg/s, sample/s and byte/s never match each other.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

WHOLE = {"rps": "req/s", "qps": "req/s", "percent": "%", "pct": "%", "x": "", "times": "", "none": "",
         "dimensionless": "", "ratio": "", "-": "", "usd": "$", "dollars": "$", "mbit/s": "Mbps", "mbps": "Mbps",
         "gbit/s": "Gbps", "gbps": "Gbps"}
TOKENS = {
    "req": ("request", "requests", "req", "reqs"),
    "msg": ("message", "messages", "msg", "msgs"),
    "item": ("item", "items"),
    "sample": ("sample", "samples"),
    "event": ("event", "events"),
    "trace": ("trace", "traces"),
    "series": ("series",),
    "consumer": ("consumer", "consumers"),
    "pod": ("pod", "pods", "replica", "replicas"),
    "attempt": ("attempt", "attempts"),
    "byte": ("byte", "bytes", "b"),
    "KB": ("kb",), "MB": ("mb",), "GB": ("gb",), "TB": ("tb",),
    "KiB": ("kib",), "MiB": ("mib",), "GiB": ("gib",),
    "ms": ("ms", "msec", "millisecond", "milliseconds"),
    "s": ("s", "sec", "secs", "second", "seconds"),
    "min": ("min", "mins", "minute", "minutes", "m"),
    "h": ("h", "hr", "hrs", "hour", "hours"),
    "day": ("d", "day", "days"),
    "$": ("$", "usd", "dollar", "dollars"),
    "%": ("%",),
}
ALIAS = {alias: canon for canon, aliases in TOKENS.items() for alias in aliases}
TIME = {"ms": 0.001, "s": 1, "min": 60, "h": 3600, "day": 86400}
DATA = {"byte": 1, "KB": 1e3, "MB": 1e6, "GB": 1e9, "TB": 1e12, "KiB": 1024, "MiB": 1024 ** 2, "GiB": 1024 ** 3}
SUSPECTS = [(60, "×60: seconds vs minutes?"), (1 / 60, "÷60: minutes vs seconds?"),
            (3600, "×3600: seconds vs hours?"), (1 / 3600, "÷3600: hours vs seconds?"),
            (100, "×100: percent vs fraction?"), (0.01, "÷100: fraction given where a percent was asked?"),
            (1000, "×1000: ms vs s, or k vs unit?"), (0.001, "÷1000: s vs ms?"),
            (1024, "×1024: binary vs decimal prefix?"), (1 / 1024, "÷1024: binary vs decimal prefix?"),
            (8, "×8: bits vs bytes?"), (0.125, "÷8: bytes vs bits?"), (86400, "×86400: per second vs per day?"),
            (-1, "sign flipped: check which term is ingress and which is egress"), (2, "×2: counted something twice?"),
            (0.5, "÷2: missed half of something?")]


def canon(unit: str | None) -> str:
    """Normalise a unit string: 'requests per second' -> 'req/s', 'Minutes' -> 'min', 'x' -> ''."""
    u = (unit or "").strip().lower().replace("per second", "/s").replace("per minute", "/min").replace("per day", "/day")
    u = u.replace(" per ", "/").replace(" ", "").replace("/sec", "/s").replace("/second", "/s")
    if u in WHOLE:
        return WHOLE[u]
    num, _, den = u.partition("/")
    num = ALIAS.get(num, num)
    if not den:
        return num
    return f"{num}/{ALIAS.get(den, den)}"


def _convert(value: float, given: str, wanted: str) -> float | None:
    """Value in `wanted` units, if `given` is a convertible spelling of the same quantity."""
    if given == wanted:
        return value
    for table in (TIME, DATA):
        if given in table and wanted in table:
            return value * table[given] / table[wanted]
    gn, _, gd = given.partition("/")
    wn, _, wd = wanted.partition("/")
    if gd and wd and gd in TIME and wd in TIME:
        num = value if gn == wn else (_convert(value, gn, wn) if gn in DATA and wn in DATA else None)
        return None if num is None else num * TIME[wd] / TIME[gd]
    return None


@dataclass
class PartResult:
    part: str
    correct: bool
    unit_ok: bool
    note: str = ""


def check_part(value: float | None, unit: str | None, answer: float, units: tuple[str, ...],
               rel_tol: float = 0.01, abs_tol: float = 0.0, part: str = "") -> PartResult:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return PartResult(part, False, False, "no answer given")
    wanted = units[0]
    given = canon(unit)
    notes = []
    unit_ok = True
    compared = value
    if not given and "" in units:
        pass
    elif wanted and not given:
        unit_ok = False
        notes.append("units missing (state them: rule 4)")
    elif given and not wanted and given not in units:
        unit_ok = given == ""
        if given == "%":
            compared = value / 100
            notes.append("answer is dimensionless; you gave a percent")
    elif given and given not in units:
        converted = _convert(value, given, wanted)
        if converted is None:
            unit_ok = False
            notes.append(f"unit '{unit}' doesn't measure the asked quantity")
        else:
            compared = converted
            notes.append(f"converted from {unit}")
    correct = math.isclose(compared, answer, rel_tol=rel_tol, abs_tol=abs_tol)
    if not correct and answer:
        ratio = compared / answer
        hint = next((msg for k, msg in SUSPECTS if math.isclose(ratio, k, rel_tol=0.02)), None)
        if hint:
            notes.append(f"off by {hint}")
        elif math.isclose(compared, answer, rel_tol=0.05):
            notes.append("close but outside tolerance: rounding too early?")
        else:
            notes.append("not a simple unit slip: recheck the relationship or the equation")
    return PartResult(part, correct, unit_ok, "; ".join(notes))
