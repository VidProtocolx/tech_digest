"""Builds today's tech digest.

Steps: fetch every feed -> keep the last ~30 hours -> remove duplicates ->
ask the AI to pick what matters and summarise it -> add tech jobs ->
save JSON for the website -> send a phone notification.

Run:  python backend/build_digest.py
Env:  ANTHROPIC_API_KEY  (optional - without it you get headlines + snippets)
      NTFY_TOPIC         (optional - your private ntfy.sh topic name)
      SITE_URL           (optional - link opened when you tap the notification)
"""

from __future__ import annotations

import difflib
import html
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import feedparser
import requests

sys.path.insert(0, str(Path(__file__).parent))
from sources import FEEDS, HOURS_BACK, JOB_KEYWORDS, JOBS_URL, MAX_JOBS, MAX_PER_FEED  # noqa: E402

IST = timezone(timedelta(hours=5, minutes=30))
DATA_DIR = Path(__file__).resolve().parent.parent / "frontend" / "public" / "data"
HEADERS = {"User-Agent": "Mozilla/5.0 (personal tech-digest bot)"}
MODEL = os.getenv("DIGEST_MODEL", "claude-haiku-5-5")
KEEP_DAYS = 30


# ---------- 1. Collect ----------

def clean_text(raw: str, limit: int = 400) -> str:
    text = re.sub(r"<[^>]+>", " ", raw or "")
    text = re.sub(r"\s+", " ", html.unescape(text)).strip()
    return text[:limit].rsplit(" ", 1)[0] + "…" if len(text) > limit else text


def fetch_feed(feed: dict, cutoff: datetime) -> list[dict]:
    try:
        resp = requests.get(feed["url"], headers=HEADERS, timeout=20)
        resp.raise_for_status()
        parsed = feedparser.parse(resp.content)
    except Exception as exc:  # one broken site should never stop the digest
        print(f"  ! {feed['name']}: {exc}")
        return []

    items = []
    for entry in parsed.entries[:MAX_PER_FEED * 2]:
        stamp = entry.get("published_parsed") or entry.get("updated_parsed")
        published = datetime.fromtimestamp(time.mktime(stamp), tz=timezone.utc) if stamp else None
        if published and published < cutoff:
            continue
        title = clean_text(entry.get("title", ""), 200)
        if not title or not entry.get("link"):
            continue
        items.append({
            "title": title,
            "link": entry["link"],
            "source": feed["name"],
            "category": feed["category"],
            "snippet": clean_text(entry.get("summary") or entry.get("description", "")),
            "published": published.isoformat() if published else None,
        })
        if len(items) >= MAX_PER_FEED:
            break
    print(f"  {feed['name']}: {len(items)} stories")
    return items


def dedupe(items: list[dict]) -> list[dict]:
    """Same story from two sites -> keep one, remember the other source."""
    kept: list[dict] = []
    for item in items:
        norm = re.sub(r"[^a-z0-9 ]", "", item["title"].lower())
        dup = None
        for k in kept:
            if k["link"] == item["link"] or difflib.SequenceMatcher(None, norm, k["_norm"]).ratio() > 0.8:
                dup = k
                break
        if dup:
            dup.setdefault("also_on", []).append({"source": item["source"], "link": item["link"]})
        else:
            kept.append({**item, "_norm": norm})
    for k in kept:
        k.pop("_norm")
    return kept


def fetch_jobs() -> list[dict]:
    try:
        resp = requests.get(JOBS_URL, headers=HEADERS, timeout=20)
        resp.raise_for_status()
        rows = [r for r in resp.json() if isinstance(r, dict) and r.get("position")]
    except Exception as exc:
        print(f"  ! jobs: {exc}")
        return []
    jobs = []
    for r in rows:
        haystack = (r.get("position", "") + " " + " ".join(r.get("tags") or [])).lower()
        if not any(word in haystack for word in JOB_KEYWORDS):
            continue
        jobs.append({
            "title": r["position"],
            "company": r.get("company", ""),
            "location": r.get("location") or "Remote",
            "tags": (r.get("tags") or [])[:4],
            "link": r.get("url") or f"https://remoteok.com/remote-jobs/{r.get('id')}",
        })
        if len(jobs) >= MAX_JOBS:
            break
    print(f"  jobs: {len(jobs)}")
    return jobs


# ---------- 2. Summarise ----------

PROMPT = """You are the editor of a personal morning tech briefing for a developer in India.
Below are today's stories (id | source | category | title | snippet).

Pick only what genuinely matters: real AI model/product launches, major tech company moves,
important policy or security news, notable funding or Indian startup news. Skip filler,
opinion pieces, deals/discount posts, minor gadget reviews and rumours.

Return ONLY valid JSON, no markdown, in exactly this shape:
{{
  "overview": "3-4 sentence plain-English summary of the day",
  "top_stories": [
    {{"ids": [ids], "title": "short clear headline", "summary": "2-3 sentences, straight to the point",
      "why_it_matters": "1 sentence"}}
  ],
  "sections": [
    {{"name": "AI", "stories": [{{"ids": [ids], "title": "...", "summary": "1-2 sentences"}}]}},
    {{"name": "Tech & Startups", "stories": [...]}},
    {{"name": "India", "stories": [...]}}
  ]
}}
Rules: 3-5 top stories; up to 6 stories per section; a story appears in only one place;
merge stories about the same event into one item listing all their ids; never invent facts
that are not in the input; leave a section's list empty if nothing important happened.

Stories:
{stories}
"""


def summarise_with_ai(items: list[dict]) -> dict | None:
    key = os.getenv("ANTHROPIC_API_KEY")
    if not key:
        print("  (no ANTHROPIC_API_KEY - using simple mode)")
        return None
    import anthropic

    lines = [f"{i} | {it['source']} | {it['category']} | {it['title']} | {it['snippet'][:300]}"
             for i, it in enumerate(items)]
    client = anthropic.Anthropic(api_key=key)
    try:
        msg = client.messages.create(
            model=MODEL, max_tokens=4000,
            messages=[{"role": "user", "content": PROMPT.format(stories="\n".join(lines))}],
        )
        text = "".join(block.text for block in msg.content if block.type == "text")
        return json.loads(text[text.index("{"): text.rindex("}") + 1])
    except Exception as exc:
        print(f"  ! AI summary failed, using simple mode: {exc}")
        return None


def attach_links(story: dict, items: list[dict]) -> dict:
    links = []
    for i in story.pop("ids", []):
        if isinstance(i, int) and 0 <= i < len(items):
            it = items[i]
            links.append({"source": it["source"], "link": it["link"]})
            links += it.get("also_on", [])
    seen, unique = set(), []
    for l in links:
        if l["link"] not in seen:
            seen.add(l["link"])
            unique.append(l)
    return {**story, "links": unique}


def simple_digest(items: list[dict]) -> dict:
    """No AI: newest stories per category with their own short snippet."""
    sections = []
    for name in ["AI", "Tech & Startups", "India"]:
        stories = [{"title": it["title"], "summary": it["snippet"][:220],
                    "links": [{"source": it["source"], "link": it["link"]}] + it.get("also_on", [])}
                   for it in items if it["category"] == name][:8]
        sections.append({"name": name, "stories": stories})
    return {"overview": "", "top_stories": [], "sections": sections}


# ---------- 3. Save + notify ----------

def save(digest: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    day = digest["date"]
    for name in (f"{day}.json", "latest.json"):
        (DATA_DIR / name).write_text(json.dumps(digest, ensure_ascii=False, indent=2))
    dates = sorted({p.stem for p in DATA_DIR.glob("20*.json")}, reverse=True)
    for old in dates[KEEP_DAYS:]:
        (DATA_DIR / f"{old}.json").unlink()
    (DATA_DIR / "index.json").write_text(json.dumps({"dates": dates[:KEEP_DAYS]}))


def notify(digest: dict) -> None:
    topic = os.getenv("NTFY_TOPIC")
    if not topic:
        return
    count = len(digest["top_stories"]) + sum(len(s["stories"]) for s in digest["sections"])
    first = (digest["top_stories"] or [{}])[0].get("title", "")
    body = f"{count} stories ready." + (f" Top: {first}" if first else "")
    headers = {"Title": "Your tech digest is ready", "Tags": "newspaper"}
    if os.getenv("SITE_URL"):
        headers["Click"] = os.getenv("SITE_URL")
    try:
        requests.post(f"https://ntfy.sh/{topic}", data=body.encode(), headers=headers, timeout=15)
        print("  notification sent")
    except Exception as exc:
        print(f"  ! notification failed: {exc}")


def main() -> None:
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=HOURS_BACK)
    print("Fetching feeds…")
    items = dedupe([it for feed in FEEDS for it in fetch_feed(feed, cutoff)])
    print(f"{len(items)} unique stories")

    result = summarise_with_ai(items) if items else None
    if result:
        digest = {
            "overview": result.get("overview", ""),
            "top_stories": [attach_links(s, items) for s in result.get("top_stories", [])],
            "sections": [{"name": sec.get("name", ""), "stories": [attach_links(s, items) for s in sec.get("stories", [])]}
                         for sec in result.get("sections", [])],
        }
        mode = "ai"
    else:
        digest, mode = simple_digest(items), "simple"

    digest.update({
        "date": now.astimezone(IST).strftime("%Y-%m-%d"),
        "generated_at": now.isoformat(),
        "mode": mode,
        "story_count": len(items),
        "jobs": fetch_jobs(),
    })
    save(digest)
    notify(digest)
    print(f"Saved digest for {digest['date']} ({mode} mode)")


if __name__ == "__main__":
    main()
