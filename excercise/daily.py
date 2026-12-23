"""Daily practice generator: a fresh Chapter 2 file each day (operators, conversions, f-strings).

Run it from this folder:   python .\\daily.py
It writes src/daily/day_YYYY-MM-DD.py with 4 new tasks. Running it again the same day opens the same file
(it never overwrites your work).

    python .\\daily.py           today's file (makes it if needed)
    python .\\daily.py extra     one more set today
    python .\\daily.py status    your level and how close the next one is
    python .\\daily.py level 2   force a level for today's file (1-3)

Levels go up by themselves. Before making a new file, it marks your earlier files: 3 files in a row with
every check ok moves you up one level. A file with a WRONG resets the count (you never drop a level).
Files you didn't touch are skipped.
  Level 1  the facts (1 MB = ...) are given, and the tasks are single conversions
  Level 2  no facts given: you must know the rates. Adds "reverse" tasks (how long until...?)
  Level 3  multi-step chains: bits and bytes and 1024 and time all in one task, clock arithmetic
"""
from __future__ import annotations

import datetime
import random
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
FOLDER = HERE / "src" / "daily"
CLEAN_TO_LEVEL_UP = 3
MAX_LEVEL = 3
MARK = "@@GRADE@@"

HEADER = '''# Daily practice {day}  level {level}  (Chapter 2: operators, conversions, f-strings)
#
# The two questions for every conversion:
#   1. What's the RATE?      (how many small units make 1 big unit)
#   2. BIGGER or SMALLER?    going to a bigger unit -> divide, to a smaller unit -> multiply
# Then pick:  /  exact     //  whole units only     %  what's left over
#
# Units cancel like fractions. Write them next to the numbers:
#   5300 ms x (1 s / 1000 ms) = 5.3 s      ms on top and bottom cancel, s is left
#   wrong way: 5300 ms x (1000 ms / 1 s) = ms*ms/s   a nonsense unit means flip the rate
#
# Rules: use the variable names, never type the numbers in. Predict the answer in your head first.
# Run it:  python .\\{name}      The check block at the bottom tells you if you're right.
'''


# ---------------------------------------------------------------- level 1: single conversions
def latency(r):
    count = r.randint(200, 900)
    total_ms = count * r.randint(40, 400) + r.randint(1, 999)
    return {
        "story": "A service handled some requests. You have the total time they took.",
        "inputs": {"total_ms": total_ms, "count": count},
        "make": ["avg_ms = average milliseconds per request",
                 "total_s = the total time in seconds (exact)",
                 "whole_s = whole seconds only",
                 "left_ms = the milliseconds left over after the whole seconds"],
        "print": "Average {avg_ms:.1f} ms; total {whole_s} s and {left_ms} ms",
        "expect": {"avg_ms": total_ms / count, "total_s": total_ms / 1000,
                   "whole_s": total_ms // 1000, "left_ms": total_ms % 1000},
    }


def uptime(r):
    s = r.randint(90_000, 900_000)
    return {
        "story": "A server's uptime counter is in seconds. Turn it into days, hours and minutes.",
        "inputs": {"uptime_s": s},
        "make": ["days = whole days", "hours = whole hours left after the days",
                 "minutes = whole minutes left after the days and hours"],
        "print": "Up {days} days, {hours} hours, {minutes} minutes",
        "expect": {"days": s // 86400, "hours": s % 86400 // 3600, "minutes": s % 3600 // 60},
    }


def incident(r):
    m = r.randint(70, 1500)
    return {
        "story": "An incident lasted some minutes. The report wants hours and minutes.",
        "inputs": {"incident_min": m},
        "make": ["inc_hours = whole hours", "inc_minutes = minutes left over",
                 "inc_hours_exact = hours as a decimal"],
        "print": "Incident lasted {inc_hours} h {inc_minutes} min ({inc_hours_exact:.2f} h)",
        "expect": {"inc_hours": m // 60, "inc_minutes": m % 60, "inc_hours_exact": m / 60},
    }


def disk(r):
    total = r.choice([250, 500, 1000, 2000])
    used = r.randint(total // 3, total - 5)
    return {
        "story": "A disk is filling up.",
        "inputs": {"disk_total_gb": total, "disk_used_gb": used},
        "make": ["free_gb = gigabytes free", "used_fraction = used / total (a number between 0 and 1)",
                 "used_pct = the same as a percentage number (0 to 100)"],
        "print": "Disk {used_fraction:.1%} used, {free_gb} GB free",
        "expect": {"free_gb": total - used, "used_fraction": used / total, "used_pct": used / total * 100},
    }


def throughput(r):
    seconds = r.choice([60, 300, 600, 3600])
    mb_s = r.choice([2.5, 5, 10, 12.5, 25, 40, 62.5])
    sent = int(mb_s * 1_000_000 * seconds)
    return {
        "story": "You measured how many bytes went over the network.",
        "facts": "1 MB = 1_000_000 bytes. 1 byte = 8 bits.",
        "inputs": {"bytes_sent": sent, "seconds": seconds},
        "make": ["bytes_per_s = bytes per second", "mb_per_s = megabytes per second",
                 "mbit_per_s = megabits per second"],
        "print": "Throughput {mb_per_s} MB/s = {mbit_per_s:.0f} Mbit/s",
        "expect": {"bytes_per_s": sent / seconds, "mb_per_s": sent / seconds / 1_000_000,
                   "mbit_per_s": sent / seconds / 1_000_000 * 8},
    }


def budget(r):
    requests = r.choice([500_000, 1_000_000, 2_000_000, 5_000_000])
    slo = r.choice([0.99, 0.995, 0.999])
    errors = r.randint(1, int(requests * (1 - slo) * 1.5))
    return {
        "story": "Error budget check. The SLO says what fraction of requests must succeed.",
        "inputs": {"requests": requests, "errors": errors, "slo": slo},
        "make": ["error_rate = errors / requests", "allowed_errors = how many errors the SLO allows",
                 "budget_used = errors as a fraction of allowed_errors (1.0 = all gone)"],
        "print": "Error rate {error_rate:.3%}; budget used {budget_used:.0%}",
        "expect": {"error_rate": errors / requests, "allowed_errors": requests * (1 - slo),
                   "budget_used": errors / (requests * (1 - slo))},
    }


def logsize(r):
    lines = r.randint(100_000, 9_000_000)
    per_line = r.randint(80, 400)
    return {
        "story": "How big is a log file?",
        "facts": "1 KiB = 1024 bytes, 1 MiB = 1024 KiB.",
        "inputs": {"lines": lines, "bytes_per_line": per_line},
        "make": ["total_bytes = size of the file in bytes", "kib = size in KiB", "mib = size in MiB"],
        "print": "Log is {mib:.1f} MiB",
        "expect": {"total_bytes": lines * per_line, "kib": lines * per_line / 1024,
                   "mib": lines * per_line / 1024 / 1024},
    }


def rate_up(r):
    rps = r.randint(5, 900)
    return {
        "story": "Per second -> per minute -> per day. (Careful: which way now?)",
        "inputs": {"requests_per_s": rps},
        "make": ["per_minute = requests in one minute", "per_hour = requests in one hour",
                 "per_day = requests in one day"],
        "print": "{requests_per_s} req/s = {per_day:,} requests a day",
        "expect": {"per_minute": rps * 60, "per_hour": rps * 3600, "per_day": rps * 86400},
    }


def cost(r):
    per_day = r.randint(20_000, 3_000_000)
    price = r.choice([0.20, 0.40, 1.50, 3.00])
    return {
        "story": "An AI API charges per million requests. How much is a 30-day month?",
        "inputs": {"requests_per_day": per_day, "price_per_million": price},
        "make": ["per_month = requests in 30 days", "millions = per_month in millions",
                 "monthly_cost = what the month costs"],
        "print": "{per_month:,} requests a month cost ${monthly_cost:.2f}",
        "expect": {"per_month": per_day * 30, "millions": per_day * 30 / 1_000_000,
                   "monthly_cost": per_day * 30 / 1_000_000 * price},
    }


# ---------------------------------------------------------------- level 2: reverse questions, no facts
def disk_full(r):
    free = r.randint(40, 900)
    growth = r.choice([0.5, 1.2, 2.5, 4, 7.5])
    h = free / growth
    return {
        "story": "A disk has some space left and grows at a steady rate. When is it full?",
        "inputs": {"free_space_gb": free, "growth_gb_per_hour": growth},
        "make": ["hours_to_full = hours until the disk is full (exact)",
                 "full_days = whole days of that", "full_hours = hours left over after the days"],
        "print": "Full in {full_days:.0f} days {full_hours:.0f} hours",
        "expect": {"hours_to_full": h, "full_days": h // 24, "full_hours": h % 24},
    }


def transfer(r):
    gb = r.choice([2, 5, 8, 15, 40, 120])
    link = r.choice([50, 100, 250, 500, 1000])
    s = gb * 1_000_000_000 * 8 / (link * 1_000_000)
    return {
        "story": "Copy a file (decimal GB) over a network link measured in Mbit/s. How long does it take?",
        "facts": "1 GB = 1_000_000_000 bytes. 1 byte = 8 bits. 1 Mbit = 1_000_000 bits.",
        "inputs": {"file_gb": gb, "link_mbit_s": link},
        "make": ["file_bits = the size of the file in bits", "copy_s = seconds to copy it",
                 "copy_min = whole minutes", "copy_sec = seconds left over"],
        "print": "Copy takes {copy_min:.0f} min {copy_sec:.0f} s",
        "expect": {"file_bits": gb * 8_000_000_000, "copy_s": s, "copy_min": s // 60, "copy_sec": s % 60},
    }


def budget_left(r):
    total = r.choice([800_000, 3_000_000, 10_000_000])
    target = r.choice([0.99, 0.995, 0.999])
    failed = r.randint(1, int(total * (1 - target) * 0.9))
    allowed = total * (1 - target)
    return {
        "story": "Mid-month: how many more failures can we take before the SLO is breached?",
        "inputs": {"month_requests": total, "failed_so_far": failed, "slo_target": target},
        "make": ["allowed_failures = failures the SLO allows this month",
                 "failures_left = how many more we can take",
                 "left_fraction = failures_left as a fraction of allowed_failures"],
        "print": "{failures_left:,.0f} failures left ({left_fraction:.0%} of the budget)",
        "expect": {"allowed_failures": allowed, "failures_left": allowed - failed,
                   "left_fraction": (allowed - failed) / allowed},
    }


# ---------------------------------------------------------------- level 3: chains
def gib_over_link(r):
    gib = r.choice([1, 3, 6, 10, 25])
    link = r.choice([100, 200, 400, 1000])
    s = gib * 1024 ** 3 * 8 / (link * 1_000_000)
    return {
        "story": "A backup is in GiB (binary). The link is in Mbit/s (decimal). How long, in m:ss?",
        "facts": "1 GiB = 1024 ** 3 bytes. 1 byte = 8 bits. 1 Mbit = 1_000_000 bits.",
        "inputs": {"backup_gib": gib, "backup_link_mbit_s": link},
        "make": ["backup_bytes = size in bytes", "backup_s = seconds to send it",
                 "backup_m = whole minutes", "backup_ss = whole seconds left over (use //, not round)"],
        "print": "Backup takes {backup_m:.0f}:{backup_ss:02.0f}",
        "expect": {"backup_bytes": gib * 1024 ** 3, "backup_s": s, "backup_m": s // 60, "backup_ss": s % 60 // 1},
    }


def burn(r):
    rps = r.randint(20, 2000)
    target = r.choice([0.99, 0.999])
    now_rate = r.choice([0.002, 0.005, 0.01, 0.02, 0.05])
    allowed = rps * 86400 * 30 * (1 - target)
    per_hour = rps * 3600 * now_rate
    h = allowed / per_hour
    return {
        "story": "Errors spiked. At today's error rate, how long until the whole 30-day budget is gone?",
        "inputs": {"traffic_rps": rps, "slo_30d": target, "error_rate_now": now_rate},
        "make": ["budget_30d = failures allowed in 30 days", "failing_per_hour = failures per hour right now",
                 "hours_left = hours until budget_30d is used up",
                 "burn_days = whole days of that", "burn_hours = whole hours left over"],
        "print": "Budget gone in {burn_days:.0f} d {burn_hours:.0f} h",
        "expect": {"budget_30d": allowed, "failing_per_hour": per_hour, "hours_left": h,
                   "burn_days": h // 24, "burn_hours": h % 24 // 1},
    }


def clock(r):
    hh, mm = r.randint(0, 23), r.randint(0, 59)
    dur = r.randint(45, 2000)
    t = hh * 60 + mm + dur
    return {
        "story": "A maintenance window starts at a clock time and runs for some minutes. When does it end?",
        "inputs": {"start_hour": hh, "start_minute": mm, "duration_min": dur},
        "make": ["start_total = start time as minutes after midnight", "end_total = end time, same way",
                 "end_hour = the clock hour it ends (0-23; it may run past midnight!)",
                 "end_minute = the clock minute it ends"],
        "print": "Ends at {end_hour:02d}:{end_minute:02d}",
        "expect": {"start_total": hh * 60 + mm, "end_total": t, "end_hour": t // 60 % 24, "end_minute": t % 60},
    }


LEVEL1 = [latency, uptime, incident, disk, throughput, budget, logsize, rate_up, cost]
LEVEL2 = [disk_full, transfer, budget_left]
LEVEL3 = [gib_over_link, burn, clock]


def pick(r: random.Random, level: int) -> list:
    if level == 1:
        tasks = r.sample(LEVEL1, 4)
        if not any(t in (rate_up, cost) for t in tasks):  # always one "multiply" direction task
            tasks[-1] = r.choice([rate_up, cost])
        return tasks
    if level == 2:
        return r.sample(LEVEL2, 2) + r.sample(LEVEL1, 2)
    return r.sample(LEVEL3, 2) + r.sample(LEVEL2, 1) + r.sample(LEVEL1, 1)


def render(day: str, name: str, level: int, tasks: list[dict]) -> str:
    out = [HEADER.format(day=day, name=name, level=level)]
    for i, t in enumerate(tasks, 1):
        out.append(f"# ---- Task {i}: {t['story']}")
        if t.get("facts") and level == 1:
            out.append(f"# {t['facts']}")
        out += [f"{k} = {v:_}" if isinstance(v, int) and v >= 10_000 else f"{k} = {v!r}"
                for k, v in t["inputs"].items()]
        out.append("# Make:")
        out += [f"#   {m}" for m in t["make"]]
        out.append("# Then print (an f-string):")
        out.append("#   " + t["print"].replace("{", "<").replace("}", ">"))
        out.append("#   (the <...> parts are your variables, with the format shown after the colon)")
        out.append("# Say it first (fill in before any code):")
        out.append("#   I have ____ and I want ____. The rate is ____ per ____.")
        out.append("#   So I (divide / multiply) by ____, because the number should go (down / up).")
        out.append(f"\n# your code for task {i} here\n\n\n")
    out.append("# ---- Check (don't edit). Uncomment when all tasks are done.")
    out.append("# def check(name, want):")
    out.append("#     got = globals().get(name)")
    out.append("#     ok = got is not None and abs(got - want) <= max(1e-6, abs(want) * 1e-6)")
    out.append("#     print(('ok    ' if ok else 'WRONG ') + name + ('' if ok else f'  got {got}, want {want}'))")
    for t in tasks:
        for k, v in t["expect"].items():
            out.append(f"# check({k!r}, {v!r})")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- marking past files and levels
def grade(path: Path) -> str:
    """'clean', 'wrong' or 'skipped' (untouched). Runs your file plus its check block in a separate Python."""
    src = path.read_text(encoding="utf-8")
    lines = src.splitlines()
    checks = [ln[2:] for ln in lines if ln.startswith("# def check") or ln.startswith("#     ")
              or ln.startswith("# check(")]
    code = src + f"\nprint({MARK!r})\n" + "\n".join(checks) + "\n"
    try:
        res = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=20,
                             cwd=path.parent)
    except subprocess.TimeoutExpired:
        return "wrong"
    if MARK not in res.stdout:
        return "wrong"  # your code crashed: that counts as a try that needs another go
    after = res.stdout.split(MARK, 1)[1].splitlines()
    results = [ln for ln in after if ln.startswith(("ok", "WRONG"))]
    if results and all("got None" in ln for ln in results):
        return "skipped"
    return "clean" if results and all(ln.startswith("ok") for ln in results) else "wrong"


def level_info() -> tuple[int, int, list[tuple[str, str]]]:
    level, streak, marks = 1, 0, []
    for f in sorted(FOLDER.glob("day_*.py")):
        g = grade(f)
        marks.append((f.name, g))
        if g == "clean":
            streak += 1
            if streak >= CLEAN_TO_LEVEL_UP and level < MAX_LEVEL:
                level, streak = level + 1, 0
        elif g == "wrong":
            streak = 0
    return level, streak, marks


def main(argv: list[str]) -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    cmd = argv[1] if len(argv) > 1 else ""
    level, streak, marks = level_info()
    if cmd == "status":
        for name, g in marks:
            print(f"  {name:28} {g}")
        print(f"Level {level}." + ("" if level == MAX_LEVEL else
              f" {streak}/{CLEAN_TO_LEVEL_UP} clean files in a row towards level {level + 1}."))
        return
    if cmd == "level" and len(argv) > 2:
        level = max(1, min(MAX_LEVEL, int(argv[2])))
    today = datetime.date.today().isoformat()
    n, name = 1, f"day_{today}.py"
    if cmd == "extra":
        while (FOLDER / name).exists():
            n += 1
            name = f"day_{today}_{n}.py"
    path = FOLDER / name
    if path.exists():
        print(f"Today's file is already there: {path}")
        return
    r = random.Random(f"{today}-{n}-{level}")
    path.write_text(render(today, name, level, [t(r) for t in pick(r, level)]), encoding="utf-8")
    print(f"New practice (level {level}): {path}")
    if level < MAX_LEVEL:
        print(f"  {streak}/{CLEAN_TO_LEVEL_UP} clean files in a row towards level {level + 1}.")


if __name__ == "__main__":
    main(sys.argv)
