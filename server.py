"""
rss_mcp — FastMCP server for reading RSS/Atom feeds.

Usage:
    python server.py

Environment variables (set in .env):
    RSS_FEEDS   JSON map of name → URL for named feeds, e.g.
                {"hn": "https://news.ycombinator.com/rss",
                 "bbc": "https://feeds.bbci.co.uk/news/rss.xml"}
                (optional — you can also pass URLs directly to tools)
"""

import json
import os
from datetime import datetime
from typing import Optional

import feedparser
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv()

mcp = FastMCP("rss")

# ── Config ────────────────────────────────────────────────────────────────────

def _load_named_feeds() -> dict[str, str]:
    raw = os.environ.get("RSS_FEEDS", "{}")
    try:
        return json.loads(raw)
    except Exception:
        return {}

NAMED_FEEDS: dict[str, str] = _load_named_feeds()


# ── Helpers ───────────────────────────────────────────────────────────────────

def _resolve_feed(url_or_name: str) -> str:
    """Return a URL, resolving a named feed alias if needed."""
    if url_or_name in NAMED_FEEDS:
        return NAMED_FEEDS[url_or_name]
    return url_or_name


def _entry_to_dict(entry, include_content: bool = False) -> dict:
    published = ""
    for field in ("published", "updated", "created"):
        val = getattr(entry, field, None)
        if val:
            published = val
            break

    result = {
        "title": entry.get("title", ""),
        "link": entry.get("link", ""),
        "published": published,
        "summary": entry.get("summary", ""),
        "author": entry.get("author", ""),
        "tags": [t.get("term", "") for t in entry.get("tags", [])],
    }

    if include_content:
        content_list = entry.get("content", [])
        if content_list:
            result["content"] = content_list[0].get("value", "")
        else:
            result["content"] = entry.get("summary", "")

    return result


# ── Tools ─────────────────────────────────────────────────────────────────────

@mcp.tool()
def fetch_feed(url: str, limit: int = 20) -> dict:
    """
    Fetch and summarise entries from an RSS or Atom feed.

    Args:
        url: Feed URL or named feed alias (see list_named_feeds).
        limit: Maximum entries to return (default: 20, max: 100).
    """
    try:
        limit = min(limit, 100)
        parsed = feedparser.parse(_resolve_feed(url))
        if parsed.bozo and not parsed.entries:
            return {"error": f"Failed to parse feed: {parsed.bozo_exception}"}

        feed_meta = {
            "title": parsed.feed.get("title", ""),
            "link": parsed.feed.get("link", ""),
            "description": parsed.feed.get("subtitle", parsed.feed.get("description", "")),
            "updated": parsed.feed.get("updated", ""),
        }

        entries = [_entry_to_dict(e) for e in parsed.entries[:limit]]
        return {
            "feed": feed_meta,
            "count": len(entries),
            "entries": entries,
        }
    except Exception as e:
        return {"error": str(e)}


@mcp.tool()
def read_entry(url: str, index: int) -> dict:
    """
    Read the full content of a specific feed entry by index.

    Args:
        url: Feed URL or named feed alias.
        index: Zero-based entry index (0 = most recent).
    """
    try:
        parsed = feedparser.parse(_resolve_feed(url))
        if parsed.bozo and not parsed.entries:
            return {"error": f"Failed to parse feed: {parsed.bozo_exception}"}

        if index < 0 or index >= len(parsed.entries):
            return {"error": f"Index {index} out of range (feed has {len(parsed.entries)} entries)"}

        entry = parsed.entries[index]
        return _entry_to_dict(entry, include_content=True)
    except Exception as e:
        return {"error": str(e)}


@mcp.tool()
def search_feed(url: str, query: str, limit: int = 20) -> dict:
    """
    Search a feed for entries matching a query string (title + summary).

    Args:
        url: Feed URL or named feed alias.
        query: Case-insensitive search string.
        limit: Maximum results (default: 20).
    """
    try:
        limit = min(limit, 100)
        parsed = feedparser.parse(_resolve_feed(url))
        if parsed.bozo and not parsed.entries:
            return {"error": f"Failed to parse feed: {parsed.bozo_exception}"}

        q = query.lower()
        matches = []
        for i, entry in enumerate(parsed.entries):
            text = (entry.get("title", "") + " " + entry.get("summary", "")).lower()
            if q in text:
                d = _entry_to_dict(entry)
                d["index"] = i
                matches.append(d)
                if len(matches) >= limit:
                    break

        return {"query": query, "count": len(matches), "entries": matches}
    except Exception as e:
        return {"error": str(e)}


@mcp.tool()
def fetch_multiple(urls: str, limit_per_feed: int = 5) -> dict:
    """
    Fetch recent entries from multiple feeds at once.

    Args:
        urls: Comma-separated list of feed URLs or named aliases.
        limit_per_feed: Entries per feed (default: 5, max: 20).
    """
    try:
        limit_per_feed = min(limit_per_feed, 20)
        feed_list = [u.strip() for u in urls.split(",") if u.strip()]
        results = []
        for url in feed_list:
            parsed = feedparser.parse(_resolve_feed(url))
            title = parsed.feed.get("title", url)
            entries = [_entry_to_dict(e) for e in parsed.entries[:limit_per_feed]]
            results.append({"feed": title, "url": url, "entries": entries})
        return {"feeds": results}
    except Exception as e:
        return {"error": str(e)}


@mcp.tool()
def list_named_feeds() -> dict:
    """List the named feed aliases configured in RSS_FEEDS."""
    return {"feeds": NAMED_FEEDS}


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    mcp.run()


if __name__ == "__main__":
    main()
