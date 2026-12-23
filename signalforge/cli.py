"""signalforge portal | chat | maths | drill | status | plan [N] | families"""
from __future__ import annotations

import argparse
import datetime as dt
import sys

from . import curriculum, drill
from .exercises import FAMILIES
from .progress import Store
from .tools import Toolbox

HELP = """Type to talk. Try "Start SignalForge", "Continue", "Session 5", "Weekly review", "Mock interview",
"Show full solution". For a multi-line answer, type \"\"\" on its own line, paste, then \"\"\" again.
/status shows progress, /quit leaves (ask the tutor to log the session first)."""


def read_message() -> str | None:
    try:
        line = input("\nyou> ")
    except EOFError:
        return None
    if line.strip() != '"""':
        return line
    lines = []
    while (nxt := input()).strip() != '"""':
        lines.append(nxt)
    return "\n".join(lines)


def chat(store: Store) -> int:
    import anthropic

    from .tutor import MODEL, Refused, Tutor, transcript_line

    tutor = Tutor(anthropic.Anthropic(), Toolbox(store))
    log_dir = store.root / "sessions"
    log_dir.mkdir(exist_ok=True)
    log = log_dir / f"{dt.date.today().isoformat()}.jsonl"
    print(f"SignalForge tutor ({MODEL}). {HELP}")
    while True:
        msg = read_message()
        if msg is None or msg.strip() in ("/quit", "/exit"):
            return 0
        if not msg.strip():
            continue
        if msg.strip() == "/status":
            status(store)
            continue
        if msg.strip() == "/help":
            print(HELP)
            continue
        print("\ntutor> ", end="")
        try:
            reply = tutor.send(msg)
        except Refused as e:
            print(f"\n[the model declined this turn: {e}. Rephrase and try again.]")
            continue
        except anthropic.AuthenticationError:
            print("\n[no valid Anthropic credentials. Set ANTHROPIC_API_KEY, or use `drill` mode offline.]")
            return 1
        except anthropic.RateLimitError:
            print("\n[rate limited; wait a minute and resend.]")
            continue
        except anthropic.APIConnectionError:
            print("\n[can't reach the Anthropic API; check your connection and resend.]")
            continue
        except anthropic.APIStatusError as e:
            print(f"\n[API error {e.status_code}: {e.message}]")
            continue
        except TypeError as e:   # the SDK raises this when it finds no credentials at all
            if "auth" not in str(e).lower():
                raise
            print("\n[no Anthropic credentials found. Set ANTHROPIC_API_KEY, or use `drill` mode offline.]")
            return 1
        print()
        with log.open("a", encoding="utf-8") as f:
            f.write(transcript_line("learner", msg) + "\n" + transcript_line("tutor", reply) + "\n")


def status(store: Store) -> None:
    nxt = curriculum.session(store.next_session())
    print(f"Next: session {nxt.number}: {nxt.title} (phase {nxt.phase}: {nxt.phase_title})")
    for row in store.data["log"][-10:]:
        print(f"  {row['date']} | {row['session']} | {row['topic']} | {row['score']} | {row['gap']}")
    due = store.due_reviews(nxt.number)
    if due:
        print("Reviews due: " + ", ".join(r["topic"] for r in due))
    weak = store.weak_topics()
    if weak:
        print("Weak topics: " + ", ".join(f"{r['topic']} ({r['score']})" for r in weak))


def plan(number: int | None, store: Store) -> None:
    s = curriculum.session(number or store.next_session())
    print(f"Session {s.number}: {s.title}{'  [closed-notes assessment]' if s.assessment else ''}")
    print(f"  phase {s.phase}: {s.phase_title}")
    print(f"  30 min maths: {s.maths}\n  20 min engineering: {s.engineering}\n  10 min architecture: {s.architecture}")
    print(f"  exercises: {', '.join(s.families)}")
    if s.lab:
        print(f"  live lab: {s.lab}")
    if s.deliverable:
        print(f"  deliverable: {s.deliverable}")


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="signalforge")
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("chat", help="talk to the Claude tutor (needs an Anthropic API key)")
    d = sub.add_parser("drill", help="offline practice: numbers and units checked, no API key needed")
    d.add_argument("--session", type=int)
    d.add_argument("--family", choices=sorted(FAMILIES))
    d.add_argument("--difficulty", type=int, default=1, choices=[1, 2, 3])
    sub.add_parser("status", help="progress summary")
    pl = sub.add_parser("plan", help="show a session's plan")
    pl.add_argument("session", type=int, nargs="?")
    sub.add_parser("families", help="list exercise families")
    sub.add_parser("maths", help="foundation maths web UI with a local Ollama tutor (http://localhost:8095)")
    sub.add_parser("portal", help="the learning portal: every path, stages unlock in order (http://localhost:8088)")
    sh = sub.add_parser("ship", help="containers, Kubernetes and GCP for one exercise (PLATFORM_TRACK.md)")
    sh.add_argument("unit", help="exercise id, e.g. b1.rate")
    sh.add_argument("--step", default="container", choices=["container", "k8s", "gcp"])
    sh.add_argument("--break", dest="broken", action="store_true", help="start a broken copy to diagnose")
    sh.add_argument("--clean", action="store_true", help="remove this exercise's containers and namespaces")
    sh.add_argument("--region", default="europe-west2", help="GCP region for --step gcp (a live Cloud Run check)")
    args = p.parse_args(argv)
    if args.cmd == "ship":
        from . import ship
        return ship.main(args.unit, args.step, args.broken, args.clean, args.region)
    store = Store()
    if args.cmd == "portal":
        from .portal import serve as serve_portal
        serve_portal(store)
    elif args.cmd == "maths":
        from .mathui import serve
        serve(store)
    elif args.cmd == "drill":
        drill.run(store, args.session, args.family, args.difficulty)
    elif args.cmd == "status":
        status(store)
    elif args.cmd == "plan":
        plan(args.session, store)
    elif args.cmd == "families":
        for name, (_, desc) in sorted(FAMILIES.items()):
            print(f"  {name:<24} {desc}")
    else:
        return chat(store)
    return 0
