# rss_mcp

A stateless FastMCP server for reading RSS and Atom feeds. Each tool call
fetches fresh data directly from the feed URL — no background threads, no
persistence. Supports named feed aliases so you can say `"hn"` instead of a
full URL.

---

## Files

| File | Purpose |
|------|---------|
| `server.py` | FastMCP server with feed tools |
| `agent.py` | Interactive REPL for testing against Ollama |
| `requirements.txt` | Python dependencies |
| `.env.example` | Configuration template |

---

## Quick start

```bash
pip install -r requirements.txt
python server.py
```

No `.env` is required — you can pass feed URLs directly to every tool. To set
up named aliases:

```bash
cp .env.example .env
# Edit .env and set RSS_FEEDS
```

---

## Configuration (.env)

| Variable | Default | Description |
|----------|---------|-------------|
| `RSS_FEEDS` | `{}` | JSON map of alias → URL for named feeds |

`RSS_FEEDS` is optional. When set, you can pass the alias name anywhere a URL
is accepted.

Example:

```dotenv
RSS_FEEDS={"hn": "https://news.ycombinator.com/rss", "bbc": "https://feeds.bbci.co.uk/news/rss.xml", "lobsters": "https://lobste.rs/rss"}
```

---

## Tools

### `fetch_feed(url, limit)`

Fetch and summarise entries from a feed. Returns feed metadata and a list of
entries with title, link, published date, summary, author, and tags.

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `url` | `str` | required | Feed URL or named alias |
| `limit` | `int` | `20` | Maximum entries to return (max 100) |

Returns:

```json
{
  "feed": {
    "title": "Hacker News",
    "link": "https://news.ycombinator.com/",
    "description": "Links for the intellectually curious",
    "updated": ""
  },
  "count": 20,
  "entries": [
    {
      "title": "...",
      "link": "https://...",
      "published": "Mon, 19 Mar 2026 12:00:00 +0000",
      "summary": "...",
      "author": "",
      "tags": []
    }
  ]
}
```

---

### `read_entry(url, index)`

Read the full content of a specific entry by its position in the feed.
Unlike `fetch_feed`, this includes the full `content` field (falls back to
`summary` if no separate content is present).

| Parameter | Type | Description |
|-----------|------|-------------|
| `url` | `str` | Feed URL or named alias |
| `index` | `int` | Zero-based index — `0` is the most recent entry |

Returns the same shape as a `fetch_feed` entry plus a `content` field with
the full article body (may be HTML depending on the feed).

---

### `search_feed(url, query, limit)`

Search entries in a feed by a case-insensitive string matched against each
entry's title and summary.

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `url` | `str` | required | Feed URL or named alias |
| `query` | `str` | required | Search string (case-insensitive, substring match) |
| `limit` | `int` | `20` | Maximum results (max 100) |

Each result includes an `index` field so you can pass it to `read_entry` for
full content.

Returns:

```json
{"query": "python", "count": 3, "entries": [...]}
```

---

### `fetch_multiple(urls, limit_per_feed)`

Fetch recent entries from several feeds in a single call. Useful for
aggregating a morning briefing across sources.

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `urls` | `str` | required | Comma-separated list of URLs or named aliases |
| `limit_per_feed` | `int` | `5` | Entries per feed (max 20) |

Returns:

```json
{
  "feeds": [
    {"feed": "Hacker News", "url": "hn", "entries": [...]},
    {"feed": "BBC News", "url": "bbc", "entries": [...]}
  ]
}
```

---

### `list_named_feeds()`

List the named aliases configured in `RSS_FEEDS`. Returns an empty dict if
no aliases are configured.

Returns:

```json
{"feeds": {"hn": "https://news.ycombinator.com/rss", "bbc": "..."}}
```

---

## Entry shape

All tools that return entries use this common structure:

| Field | Description |
|-------|-------------|
| `title` | Entry title |
| `link` | URL to the full article |
| `published` | Publication date string as provided by the feed |
| `summary` | Short description or excerpt |
| `author` | Author name (empty string if not provided) |
| `tags` | List of tag/category strings |
| `content` | Full body — only present when `read_entry` is called |
| `index` | Zero-based position in the feed — only present in `search_feed` results |

---

## agent.py

Interactive REPL that connects to `server.py` as a subprocess (JSON-RPC over
stdio) and drives an Ollama model with its tools.

### Usage

```
python agent.py [--model <model>] [--url <url>]
```

| Argument | Default | Description |
|----------|---------|-------------|
| `--model` | `qwen2.5:latest` | Ollama model name |
| `--url` | `http://localhost:11434/v1` | Ollama API base URL |

### Example session

```
RSS Agent ready (model: qwen2.5:latest). Type 'quit' to exit.

Tools: ['fetch_feed', 'read_entry', 'search_feed', 'fetch_multiple', 'list_named_feeds']

You: what's trending on Hacker News?
  [tool] fetch_feed({"url": "hn", "limit": 10})
  [result] {"feed": {"title": "Hacker News"}, "count": 10, "entries": [...]}
```

Type `quit` or `exit` to close the session.
