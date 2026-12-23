"""The entry point: reads the file, calls core.py, prints a report. You don't need to change this."""
import sys
from pathlib import Path

from error_rate.core import error_rate, parse_status, slo_breached


def main() -> None:
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "data/access.log")
    statuses, skipped = [], 0
    for line in path.read_text().splitlines():
        status = parse_status(line)
        if status is None:
            skipped += 1
        else:
            statuses.append(status)
    rate = error_rate(statuses)
    print(f"requests: {len(statuses)}  skipped lines: {skipped}")
    print(f"error rate: {rate:.2f}%")
    print("SLO 99.5%:", "BREACHED" if slo_breached(rate) else "ok")


if __name__ == "__main__":
    main()
