"""Latest releases for the AI journey page: pulled from public RSS/Atom feeds when you open the page.

Each post is sorted under the eras it talks about (by keywords in its title and summary). Posts that match no era are
dropped, so a general Kubernetes post doesn't show up, but one about tracing LLM apps does. Results are cached in the
data folder for a few hours and merged with earlier fetches, so a feed that is down today doesn't empty the list.
No API keys and no LLM: this is headlines and summaries from the sources themselves, with links to read the full post.
"""
from __future__ import annotations

import datetime as dt
import email.utils
import gzip
import html
import json
import re
import threading
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FEEDS = [  # name, url: official labs and the standards you use, plus one practitioner who tracks releases daily
    ("OpenAI", "https://openai.com/news/rss.xml"),
    ("Google DeepMind", "https://deepmind.google/blog/rss.xml"),
    ("Google Research", "https://research.google/blog/rss/"),
    ("Microsoft Research", "https://www.microsoft.com/en-us/research/feed/"),
    ("Hugging Face", "https://huggingface.co/blog/feed.xml"),
    ("AWS Machine Learning", "https://aws.amazon.com/blogs/machine-learning/feed/"),
    ("GitHub: AI & ML", "https://github.blog/ai-and-ml/feed/"),
    ("Model Context Protocol", "https://blog.modelcontextprotocol.io/index.xml"),
    ("OpenTelemetry", "https://opentelemetry.io/blog/index.xml"),
    ("CNCF", "https://www.cncf.io/feed/"),
    ("Simon Willison", "https://simonwillison.net/atom/everything/"),
]
# era id (from journey.ERAS) or deep-dive id -> keyword patterns (matched on lower-case title + summary)
TAGS = {
    "prompt": [r"\bprompt", r"structured output", r"json mode"],
    "rag": [r"\brag\b", r"retrieval", r"embedding", r"vector (?:db|database|search|store)", r"graphrag"],
    "tools": [r"tool use", r"tool[- ]calling", r"function calling", r"computer use"],
    "agents": [r"\bagents?\b", r"agentic"],
    "mcp": [r"\bmcp\b", r"model context protocol", r"agent skills?"],
    "context": [r"context (?:window|engineering|length)", r"long[- ]context", r"\bmemory\b", r"prompt caching"],
    "multi": [r"multi[- ]agent", r"\ba2a\b", r"agent2agent", r"agent-to-agent"],
    "harness": [r"\bharness"],
    "quality": [r"\bevals?\b", r"evaluation", r"benchmark", r"guardrail", r"red[- ]team", r"\bsafety\b",
                r"observability", r"opentelemetry", r"\btracing\b", r"hallucinat",
                r"(?:inference|token|llm|model) (?:cost|latency)"],
    "finetune": [r"fine[- ]?tun", r"\blora\b", r"distill", r"post-training", r"reinforcement learning"],
    "ontology": [r"ontolog", r"knowledge graph", r"semantic layer"],
}
TTL_HOURS = 6
KEEP = 300
PER_SOURCE = 30          # some feeds return their whole archive; keep each source's newest posts only
MAX_AGE_DAYS = 180
MAX_BYTES = 4_000_000
_lock = threading.Lock()


def fetch_url(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (SignalForge learning portal; feed reader)"})
    with urllib.request.urlopen(req, timeout=12) as r:
        return r.read(MAX_BYTES)


def _text(s: str | None, limit: int = 260) -> str:
    s = html.unescape(re.sub(r"<[^>]+>", " ", s or ""))
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= limit else s[:limit].rsplit(" ", 1)[0] + "…"


def _date(s: str | None) -> str:
    if not s:
        return ""
    s = s.strip()
    try:
        d = email.utils.parsedate_to_datetime(s)                       # RSS: "Tue, 08 Dec 2026 10:00:00 GMT"
    except (TypeError, ValueError):
        try:
            d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))    # Atom: "2026-12-08T10:00:00Z"
        except ValueError:
            return ""
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(dt.timezone.utc).isoformat(timespec="minutes")


def parse(body: bytes, source: str) -> list[dict]:
    if body[:2] == b"\x1f\x8b":                                        # some servers send gzip even unasked
        body = gzip.decompress(body)
    root = ET.fromstring(body.lstrip(b"\xef\xbb\xbf \t\r\n"))
    for el in root.iter():                                             # drop namespaces: {http://...}entry -> entry
        if isinstance(el.tag, str) and "}" in el.tag:
            el.tag = el.tag.split("}", 1)[1]
    out = []
    for it in root.iter("item"):                                       # RSS 2.0
        out.append({"title": it.findtext("title"), "link": it.findtext("link"),
                    "date": it.findtext("pubDate") or it.findtext("date"), "summary": it.findtext("description")})
    for it in root.iter("entry"):                                      # Atom
        links = it.findall("link")
        href = next((l.get("href") for l in links if l.get("rel", "alternate") == "alternate"), None)
        out.append({"title": it.findtext("title"), "link": href or (links[0].get("href") if links else None),
                    "date": it.findtext("published") or it.findtext("updated"),
                    "summary": it.findtext("summary") or it.findtext("content")})
    items = []
    for x in out:
        link = (x["link"] or "").strip()
        if not x["title"] or not link.startswith(("https://", "http://")):
            continue
        items.append({"title": _text(x["title"], 200), "link": link, "source": source, "date": _date(x["date"]),
                      "summary": _text(x["summary"])})
    return items


def tag(item: dict) -> list[str]:
    hay = (item["title"] + " " + item["summary"]).lower()
    return [t for t, pats in TAGS.items() if any(re.search(p, hay) for p in pats)]


def _cache_path(root: Path) -> Path:
    return Path(root) / "news_cache.json"


def _load(root: Path) -> dict:
    try:
        return json.loads(_cache_path(root).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"fetched_at": "", "items": [], "sources": []}


def latest(root: Path, force: bool = False, now: dt.datetime | None = None, fetch=None) -> dict:
    """Cached result if it's fresh, otherwise fetch every feed (in parallel) and merge with what we had."""
    now = now or dt.datetime.now(dt.timezone.utc)
    fetch = fetch or fetch_url
    with _lock:
        cache = _load(root)
        fresh = cache["fetched_at"] and now - dt.datetime.fromisoformat(cache["fetched_at"]) < dt.timedelta(hours=TTL_HOURS)
        if fresh and not force:
            return {**cache, "cached": True}

        def one(feed):
            name, url = feed
            try:
                return name, parse(fetch(url), name), None
            except Exception as e:                                     # noqa: BLE001 - one bad feed mustn't stop the rest
                return name, [], f"{type(e).__name__}: {str(e)[:80]}"

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(one, FEEDS))
        known = {x["link"]: x for x in cache["items"]}
        stamp = now.isoformat(timespec="minutes")
        cutoff = (now - dt.timedelta(days=MAX_AGE_DAYS)).isoformat(timespec="minutes")
        for _, items, _ in results:
            items = sorted(items, key=lambda x: x["date"], reverse=True)[:PER_SOURCE]
            for x in items:
                if x["date"] and x["date"] < cutoff:
                    continue
                tags = tag(x)
                if not tags:
                    continue
                old = known.get(x["link"])
                known[x["link"]] = {**x, "tags": tags, "first_seen": old["first_seen"] if old else stamp}
        items, per = [], {}
        for x in sorted((x for x in known.values() if not x["date"] or x["date"] >= cutoff),
                        key=lambda x: x["date"] or x["first_seen"], reverse=True):
            per[x["source"]] = per.get(x["source"], 0) + 1
            if per[x["source"]] <= 2 * PER_SOURCE:                    # old fetches add up; no source may crowd out the rest
                items.append(x)
        items = items[:KEEP]
        cache = {"fetched_at": stamp, "items": items,
                 "sources": [{"name": n, "ok": err is None, "count": len(i), "error": err} for n, i, err in results]}
        try:
            Path(root).mkdir(parents=True, exist_ok=True)
            _cache_path(root).write_text(json.dumps(cache, indent=1), encoding="utf-8")
        except OSError:
            pass
        return {**cache, "cached": False}
