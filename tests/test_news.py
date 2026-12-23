import datetime as dt
import gzip
import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer

from signalforge import news
from signalforge.portal import Portal, make_handler
from signalforge.progress import Store

NOW = dt.datetime(2026, 12, 9, 12, 0, tzinfo=dt.timezone.utc)

RSS = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>Lab</title>
<item><title>New agent harness for long tasks</title><link>https://lab.example/a</link>
<pubDate>Tue, 08 Dec 2026 10:00:00 GMT</pubDate><description>&lt;p&gt;Agents that run for hours.&lt;/p&gt;</description></item>
<item><title>Our new office in Paris</title><link>https://lab.example/b</link><pubDate>Tue, 08 Dec 2026 09:00:00 GMT</pubDate></item>
<item><title>Old RAG post</title><link>https://lab.example/old</link><pubDate>Mon, 01 Jan 2024 09:00:00 GMT</pubDate></item>
<item><title>Bad link</title><link>javascript:alert(1)</link><description>prompt</description></item>
</channel></rss>"""

ATOM = b"""<?xml version="1.0" encoding="utf-8"?><feed xmlns="http://www.w3.org/2005/Atom"><title>Std</title>
<entry><title>MCP spec update</title><link rel="alternate" href="https://std.example/mcp"/>
<published>2026-12-07T08:00:00Z</published><summary>Model Context Protocol changes.</summary></entry>
<entry><title>Tracing LLM apps with OpenTelemetry and knowledge graphs</title><link href="https://std.example/otel"/>
<updated>2026-12-06T08:00:00Z</updated></entry>
</feed>"""


def fake(feeds):
    def fetch(url):
        if url not in feeds:
            raise OSError("down")
        return feeds[url]
    return fetch


def test_parse_rss_and_atom_and_drop_unsafe_links():
    r = news.parse(RSS, "Lab")
    assert [x["link"] for x in r] == ["https://lab.example/a", "https://lab.example/b", "https://lab.example/old"]
    assert r[0]["summary"] == "Agents that run for hours." and r[0]["date"] == "2026-12-08T10:00+00:00"
    a = news.parse(ATOM, "Std")
    assert a[0]["link"] == "https://std.example/mcp" and a[1]["date"].startswith("2026-12-06")


def test_tags_sort_posts_under_eras_and_drop_off_topic_ones():
    assert news.tag({"title": "New agent harness for long tasks", "summary": ""}) == ["agents", "harness"]
    assert news.tag({"title": "Our new office in Paris", "summary": ""}) == []
    assert set(news.tag({"title": "Tracing LLM apps with OpenTelemetry and knowledge graphs", "summary": ""})) == {"quality", "ontology"}


def test_latest_fetches_caches_merges_and_survives_a_dead_feed(tmp_path, monkeypatch):
    urls = [u for _, u in news.FEEDS]
    monkeypatch.setattr(news, "FEEDS", [("Lab", urls[0]), ("Std", urls[1]), ("Dead", "https://dead.example/feed")])
    fetch = fake({urls[0]: gzip.compress(RSS), urls[1]: ATOM})
    n = news.latest(tmp_path, now=NOW, fetch=fetch)
    links = [x["link"] for x in n["items"]]
    assert links == ["https://lab.example/a", "https://std.example/mcp", "https://std.example/otel"]  # newest first
    assert [s["ok"] for s in n["sources"]] == [True, True, False] and not n["cached"]
    assert news.latest(tmp_path, now=NOW + dt.timedelta(hours=1), fetch=fake({}))["cached"]       # fresh: no fetch
    later = NOW + dt.timedelta(hours=news.TTL_HOURS + 1)
    n2 = news.latest(tmp_path, now=later, fetch=fake({urls[1]: ATOM}))                          # Lab is down now
    assert "https://lab.example/a" in [x["link"] for x in n2["items"]]                            # kept from before
    first = {x["link"]: x["first_seen"] for x in n2["items"]}
    assert first["https://std.example/mcp"] == NOW.isoformat(timespec="minutes")                  # not "new" again


def test_no_source_crowds_out_the_rest(tmp_path, monkeypatch):
    items = "".join(f"<item><title>Agent post {i}</title><link>https://big.example/{i}</link>"
                    f"<pubDate>Tue, 08 Dec 2026 {i % 24:02d}:{i % 60:02d}:00 GMT</pubDate></item>" for i in range(200))
    big = f"<rss><channel>{items}</channel></rss>".encode()
    monkeypatch.setattr(news, "FEEDS", [("Big", "https://big.example/feed"), ("Std", "https://std.example/feed")])
    n = news.latest(tmp_path, now=NOW, fetch=fake({"https://big.example/feed": big, "https://std.example/feed": ATOM}))
    assert sum(x["source"] == "Big" for x in n["items"]) == news.PER_SOURCE
    assert any(x["source"] == "Std" for x in n["items"])


def test_http_news(tmp_path, monkeypatch):
    monkeypatch.setattr(news, "FEEDS", [("Std", "https://std.example/feed")])
    monkeypatch.setattr(news, "fetch_url", fake({"https://std.example/feed": ATOM}))
    a = Portal(Store(tmp_path), models_fn=lambda: {}, projects_root=tmp_path / "l", require_project=False, require_ship=False)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(a))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        n = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{srv.server_port}/api/news?refresh=1", timeout=10).read())
        assert [x["link"] for x in n["items"]] == ["https://std.example/mcp", "https://std.example/otel"]
    finally:
        srv.shutdown()
