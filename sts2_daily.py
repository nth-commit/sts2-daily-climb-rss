#!/usr/bin/env python3
"""Slay the Spire 2 daily challenge generator + RSS feed writer.

There is no daily-challenge API. The game derives the daily from the UTC date,
so this script computes it locally with no network calls. Each reverse-engineered
game version is a module in game_versions/; --game-version picks one (default:
the newest).

Usage:
  python3 sts2_daily.py                      # print today's daily
  python3 sts2_daily.py --date 2026-10-31    # print a past day (future dates are rejected)
  python3 sts2_daily.py --rss feed.xml       # write an RSS feed of the last 14 days
  python3 sts2_daily.py --game-version v0.107.1 --rss feed.xml
  python3 sts2_daily.py --list-versions
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from email.utils import format_datetime
from types import ModuleType
from xml.sax.saxutils import escape

import game_versions


def utc_today(lead_hours: int = 0) -> dt.date:
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=lead_hours)).date()


def daily(game: ModuleType, date: dt.date) -> dict:
    return {**game.generate_daily(date), "game_version": game.VERSION}


def recent_dailies(game: ModuleType, today: dt.date, days: int) -> list[dict]:
    return [daily(game, today - dt.timedelta(days=i)) for i in range(days)]


# --- Output -----------------------------------------------------------------

def format_text(game: ModuleType, d: dict) -> str:
    lines = [
        f"Slay the Spire 2 daily: {d['date']} (seed {d['seed']})",
        f"Game version: {d['game_version']}",
        f"Character: {game.CHARACTER_NAMES[d['character']]}",
        f"Ascension: {d['ascension']} ({game.ASCENSION_TITLES[d['ascension']]})",
        "Modifiers:",
    ]
    for m in d["modifiers"]:
        title, desc = game.describe_modifier(m)
        lines.append(f"  - {title}: {desc}")
    return "\n".join(lines)


def rss_item(game: ModuleType, d: dict, site_url: str, repost_at: dt.datetime | None = None) -> str:
    """One feed item. With repost_at, the item gets a one-off guid, link and pubDate
    so Slack treats it as new and posts it to the channel again."""
    char = game.CHARACTER_NAMES[d["character"]]
    mods = [game.describe_modifier(m) for m in d["modifiers"]]
    title = f"{d['date']}: {char}, A{d['ascension']}, " + " / ".join(t for t, _ in mods)
    # Slack's RSS app strips HTML tags but turns <br/> into line breaks.
    lines = [
        f"Character: {escape(char)}",
        f"Ascension: {d['ascension']} ({escape(game.ASCENSION_TITLES[d['ascension']])})",
        "Modifiers:",
    ] + [f"• {escape(t)}: {escape(desc)}" for t, desc in mods] + [
        f"Game version: {escape(d['game_version'])}",
    ]
    body = "<br/>".join(lines)
    day = dt.date.fromisoformat(d["date"])
    # The guid has no version, so a feed that moves to a new version does not
    # post its past days again.
    guid = f"sts2-daily-{d['date']}"
    link = f"{site_url}#{d['date']}"
    published = dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc)
    if repost_at:
        stamp = repost_at.strftime("%Y%m%dT%H%M%S")
        guid += f"-repost-{stamp}"
        link = f"{site_url}?repost={stamp}#{d['date']}"
        published = repost_at
    pub = format_datetime(published)
    return (
        "<item>"
        f"<title>{escape(title)}</title>"
        f"<link>{escape(link)}</link>"
        f"<guid isPermaLink=\"false\">{guid}</guid>"
        f"<pubDate>{pub}</pubDate>"
        f'<category domain="game-version">{escape(d["game_version"])}</category>'
        f"<description><![CDATA[{body}]]></description>"
        "</item>"
    )


def build_rss(game: ModuleType, today: dt.date, days: int, site_url: str, repost: bool = False) -> str:
    dailies = recent_dailies(game, today, days)
    items = [rss_item(game, d, site_url) for d in dailies]
    now_dt = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    if repost:
        items.insert(0, rss_item(game, dailies[0], site_url, repost_at=now_dt))
    now = format_datetime(now_dt)
    version = escape(game.VERSION)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0"><channel>'
        f"<title>Slay the Spire 2 Daily Challenge ({version})</title>"
        f"<link>{escape(site_url)}</link>"
        "<description>Character, ascension and modifiers for each Slay the Spire 2 daily run, "
        f"computed for game version {version}. Resets at 00:00 UTC.</description>"
        f'<category domain="game-version">{version}</category>'
        f"<lastBuildDate>{now}</lastBuildDate>"
        "<ttl>60</ttl>"
        + "".join(items)
        + "</channel></rss>\n"
    )


HTML_PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>STS2 Daily Climb ({version})</title>
<link rel="alternate" type="application/rss+xml" title="Slay the Spire 2 Daily Challenge ({version})" href="feed.xml">
<style>
  :root {{ --bg: #f7f5f2; --card: #fff; --text: #1d1b19; --muted: #6b6560; --accent: #b3402a; --border: #e4dfd8; }}
  @media (prefers-color-scheme: dark) {{
    :root {{ --bg: #161412; --card: #201d1a; --text: #ece7e1; --muted: #a39b93; --accent: #e0745c; --border: #34302c; }}
  }}
  body {{ margin: 0; background: var(--bg); color: var(--text); font: 16px/1.5 system-ui, sans-serif; }}
  main {{ max-width: 720px; margin: 0 auto; padding: 32px 16px; }}
  h1 {{ margin: 0 0 4px; font-size: 1.6rem; }}
  .sub {{ color: var(--muted); margin: 0 0 24px; }}
  a {{ color: var(--accent); }}
  article {{ background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 16px 20px; margin-bottom: 12px; scroll-margin-top: 16px; }}
  article:target {{ border-color: var(--accent); }}
  h2 {{ margin: 0 0 8px; font-size: 1.05rem; }}
  h2 a {{ color: inherit; text-decoration: none; }}
  .meta {{ margin: 0 0 8px; }}
  ul {{ margin: 0; padding-left: 20px; }}
  li span {{ color: var(--muted); }}
</style>
</head>
<body>
<main>
<h1>Slay the Spire 2 Daily Climb</h1>
<p class="sub">Character, ascension and modifiers for each daily run, computed for game version {version}. Resets at 00:00 UTC. <a href="feed.xml">RSS feed</a></p>
{articles}
</main>
</body>
</html>
"""


def html_article(game: ModuleType, d: dict) -> str:
    char = game.CHARACTER_NAMES[d["character"]]
    mods = "".join(
        f"<li><b>{escape(t)}</b> <span>{escape(desc)}</span></li>"
        for t, desc in map(game.describe_modifier, d["modifiers"])
    )
    return (
        f'<article id="{d["date"]}">'
        f'<h2><a href="#{d["date"]}">{d["date"]}</a></h2>'
        f'<p class="meta">{escape(char)} · Ascension {d["ascension"]} '
        f'({escape(game.ASCENSION_TITLES[d["ascension"]])}) · Game {escape(d["game_version"])}</p>'
        f"<ul>{mods}</ul>"
        "</article>"
    )


def build_html(game: ModuleType, today: dt.date, days: int) -> str:
    return HTML_PAGE.format(
        version=escape(game.VERSION),
        articles="\n".join(html_article(game, d) for d in recent_dailies(game, today, days)),
    )


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--date", help="UTC date YYYY-MM-DD, today or earlier (default: today in UTC)")
    p.add_argument("--game-version", metavar="VERSION",
                   help=f"game version to compute the daily for (default: newest, {game_versions.latest().VERSION})")
    p.add_argument("--list-versions", action="store_true",
                   help="print the known game versions, oldest first (a JSON array with --json), then exit")
    p.add_argument("--json", action="store_true", help="print JSON")
    p.add_argument("--rss", metavar="PATH", help="write an RSS feed to PATH")
    p.add_argument("--html", metavar="PATH", help="write an HTML page of recent dailies to PATH")
    p.add_argument("--days", type=int, default=14, help="days in the RSS feed and HTML page (default 14)")
    p.add_argument("--repost", action="store_true",
                   help="add a copy of the latest daily with a one-off ID so Slack posts it again")
    p.add_argument("--site-url", default="https://nth-commit.github.io/sts2-daily-climb-rss/",
                   help="URL of the HTML page; feed items link to <site-url>#<date>")
    # Used by the scheduled workflow so the feed is ready before the daily resets.
    p.add_argument("--lead-hours", type=int, default=0, help=argparse.SUPPRESS)
    args = p.parse_args()
    if not 0 <= args.lead_hours <= 24:
        p.error("--lead-hours must be between 0 and 24")

    if args.list_versions:
        versions = game_versions.names()
        print(json.dumps(versions) if args.json else "\n".join(versions))
        return 0

    try:
        game = game_versions.get(args.game_version) if args.game_version else game_versions.latest()
    except KeyError as e:
        p.error(e.args[0])

    today = utc_today(args.lead_hours)
    day = dt.date.fromisoformat(args.date) if args.date else today
    if day > today:
        p.error(f"{day} is in the future (today is {today} UTC); future dailies are not shown")

    outputs = []
    if args.rss:
        outputs.append((args.rss, build_rss(game, day, args.days, args.site_url, args.repost)))
    if args.html:
        outputs.append((args.html, build_html(game, day, args.days)))
    for path, content in outputs:
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"Wrote {path} ({game.VERSION}, {args.days} days ending {day})")
    if outputs:
        return 0

    d = daily(game, day)
    print(json.dumps(d, indent=2) if args.json else format_text(game, d))
    return 0


if __name__ == "__main__":
    sys.exit(main())
