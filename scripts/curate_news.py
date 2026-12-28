#!/usr/bin/env python3
"""
scripts/curate_news.py - Automated News Ingest & Importance Scorer for DEFLOCK NWA.
Fetches public RSS feeds, scores relevance/authority/locality, and maintains data/news.json.
Runs via GitHub Actions or locally without external dependencies.
"""

import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import format_datetime, parsedate_to_datetime
from xml.sax.saxutils import escape as xml_escape
import html

MIN_ARTICLE_YEAR = 2025
SITE_URL = 'https://deflocknwa.org'

DATA_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'news.json')
INDEX_PATH = os.path.join(os.path.dirname(__file__), '..', 'index.html')
FEED_PATH = os.path.join(os.path.dirname(__file__), '..', 'feed.xml')

STATS_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'stats.json')
IJ_DATABASE_URL = 'https://ij.org/the-ij-database-of-alpr-abuse/'
ABUSE_COUNT_PATTERNS = [
    r'([\d,]{2,6})\s+(?:documented|confirmed|known)?\s*(?:cases|incidents|entries)\s+of\s+(?:ALPR|license\s+plate)',
    r'(?:cases|incidents|entries)\s*[:\-]\s*([\d,]{2,6})',
    r'showing\s+\d+\s+(?:to|-)\s+\d+\s+of\s+([\d,]{2,6})',
]

RSS_FEEDS = [
    'https://news.google.com/rss/search?q=Flock+Safety+license+plate+after:2025-01-01&hl=en-US&gl=US&ceid=US:en',
    'https://news.google.com/rss/search?q=ALPR+surveillance+Arkansas+after:2025-01-01&hl=en-US&gl=US&ceid=US:en',
]

RELEVANCE_PATTERNS = [
    r'\bflock\s+safety\b',
    r'\bflock\s+(?:camera|cameras|alpr|lpr|system|network|contract|surveillance|search|searches|data|tag|reader|readers)\b',
    r'\balpr\b',
    r'\blpr\b',
    r'\blicense[\s-]+plate\s+reader(?:s)?\b',
    r'\bplate\s+reader(?:s)?\b',
    r'\bsurveillance\s+camera(?:s)?\b',
]

LOCAL_KEYWORDS = [
    'arkansas', 'benton', 'washington county', 'fayetteville', 'springdale',
    'rogers', 'bentonville', 'pea ridge', 'centerton', 'farmington',
    'bella vista', 'siloam springs', 'nwa', 'northwest arkansas'
]

LOCAL_PATTERNS = [
    re.compile(r'\b' + re.escape(kw) + r'\b', re.IGNORECASE)
    for kw in LOCAL_KEYWORDS
]

EXCLUSION_PATTERNS = [
    r'\bfireworks?\b',
    r'\bsexual\s+abuse\b',
    r'\brape\b',
    r'\binternet\s+stalking\b',
    r'\bminor\b',
]

AUTHORITY_DOMAINS = [
    'eff.org', 'aclu.org', 'ij.org', 'washingtonpost.com', 'wired.com',
    'forbes.com', '404media.co', 'apnews.com', 'reuters.com', 'cbsnews.com',
    'nbcnews.com', 'theintercept.com', 'gizmodo.com', 'techdirt.com'
]

WIN_KEYWORDS = [
    'ban', 'banned', 'bans', 'discontinue', 'discontinues', 'reject', 'rejects',
    'terminate', 'terminates', 'cancel', 'canceled', 'expire', 'unanimous',
    'halt', 'halts', 'end contract', 'prohibit', 'prohibits', 'removal', 'walk away'
]

FLAG_KEYWORDS = [
    'abuse', 'misuse', 'stalking', 'stalk', 'charged', 'arrested', 'fired',
    'wrongful', 'innocent', 'warrantless', 'ice', 'abortion', 'lawsuit', 'sued',
    'secret', 'leak', 'investigation', 'lied', 'tracking', 'hack', 'breach'
]

def load_existing():
    if os.path.exists(DATA_PATH):
        try:
            with open(DATA_PATH, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading {DATA_PATH}: {e}")
    return []

def save_data(articles):
    os.makedirs(os.path.dirname(DATA_PATH), exist_ok=True)
    with open(DATA_PATH, 'w', encoding='utf-8') as f:
        json.dump(articles, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(articles)} articles to {DATA_PATH}")

def fetch_rss(url):
    req = urllib.request.Request(
        url,
        headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            xml_text = resp.read()
            return ET.fromstring(xml_text)
    except Exception as e:
        print(f"Failed to fetch RSS from {url}: {e}")
        return None

def is_local_match(text):
    return any(p.search(text) for p in LOCAL_PATTERNS)

def is_relevant(title, snippet, url=''):
    text = f"{title} {snippet} {url}".lower()
    if any(re.search(pattern, text) for pattern in EXCLUSION_PATTERNS):
        return False
    return any(re.search(pattern, text) for pattern in RELEVANCE_PATTERNS)

def parse_pub_date(pub_date):
    if not isinstance(pub_date, str) or not pub_date.strip():
        return None
    try:
        return parsedate_to_datetime(pub_date.strip())
    except Exception:
        pass
    try:
        return datetime.strptime(pub_date.strip()[:16], '%a, %d %b %Y')
    except Exception:
        return None

def is_date_allowed(date_str, min_year=MIN_ARTICLE_YEAR):
    if not isinstance(date_str, str):
        return False
    years = [int(y) for y in re.findall(r'\b(19\d{2}|20\d{2})\b', date_str)]
    if not years:
        return False
    return min(years) >= min_year

def score_article(title, snippet, url):
    text = f"{title} {snippet} {url}".lower()

    # Locality check (word-boundary matched to avoid false positives like 'nwa' in 'Onward')
    is_local = is_local_match(text)
    locality_score = 40 if is_local else 0

    # Authority check
    is_authority = any(dom in url.lower() for dom in AUTHORITY_DOMAINS)
    authority_score = 25 if is_authority else 0

    # Type detection
    win_matches = sum(1 for kw in WIN_KEYWORDS if re.search(r'\b' + re.escape(kw) + r'\b', text))
    flag_matches = sum(1 for kw in FLAG_KEYWORDS if re.search(r'\b' + re.escape(kw) + r'\b', text))

    if win_matches > flag_matches:
        art_type = 'win'
        type_score = min(win_matches * 8, 25)
    else:
        art_type = 'flag'
        type_score = min(flag_matches * 8, 25)

    base_score = 30 + locality_score + authority_score + type_score
    return min(base_score, 100), art_type, ('local' if is_local else 'national')

def clean_source(title):
    parts = title.rsplit(' - ', 1)
    if len(parts) == 2:
        return parts[0].strip(), parts[1].strip()
    return title.strip(), 'News Report'

def normalize_title(title):
    return re.sub(r'[^a-z0-9]', '', title.lower())

def load_stats():
    if os.path.exists(STATS_PATH):
        try:
            with open(STATS_PATH, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except Exception as e:
            print(f"Error loading {STATS_PATH}: {e}")
    return {}

def fetch_abuse_count():
    """Scrape the IJ ALPR abuse database case count. Returns int or None.
    Does not attempt to bypass bot protection; returns None if blocked."""
    req = urllib.request.Request(
        IJ_DATABASE_URL,
        headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            html = resp.read().decode('utf-8', errors='replace')
    except Exception as e:
        print(f"Could not fetch IJ database page: {e}")
        return None

    for pattern in ABUSE_COUNT_PATTERNS:
        m = re.search(pattern, html, re.IGNORECASE)
        if m:
            return int(m.group(1).replace(',', ''))
    print("IJ database page fetched but no case count found.")
    return None

def sync_index_abuse_count(count):
    """Keep the fallback #ij-abuse-count in index.html synchronized with data/stats.json."""
    if not isinstance(count, int) or count <= 0 or not os.path.exists(INDEX_PATH):
        return
    try:
        with open(INDEX_PATH, 'r', encoding='utf-8') as f:
            html = f.read()
    except Exception as e:
        print(f"Error reading {INDEX_PATH}: {e}")
        return

    updated = re.sub(
        r'(<span id="ij-abuse-count"[^>]*>)\d+(</span>)',
        rf'\g<1>{count}\g<2>',
        html,
        count=1,
    )
    updated = re.sub(
        r'(updated nightly by scripts/curate_news\.py;\s*)\d+(\s+is the fallback)',
        rf'\g<1>{count}\g<2>',
        updated,
        count=1,
    )
    if updated != html:
        with open(INDEX_PATH, 'w', encoding='utf-8') as f:
            f.write(updated)
        print(f"Synced index.html #ij-abuse-count fallback to {count}")

def update_stats():
    """Refresh data/stats.json and index.html fallback. Manual override: ABUSE_CASES env var."""
    stats = load_stats()
    current = stats.get('abuse_cases')

    count = None
    override = os.environ.get('ABUSE_CASES', '').strip()
    if override:
        if override.isdigit() and int(override) > 0:
            count = int(override)
        else:
            print(f"Ignoring invalid ABUSE_CASES override: {override!r}")
    if count is None:
        count = fetch_abuse_count()

    # Sanity bounds: count must be positive and not drop sharply (parse error guard)
    if count is None or count <= 0 or (isinstance(current, int) and count < current * 0.8):
        print(f"Abuse case count unchanged ({current}).")
        sync_index_abuse_count(current)
        return

    if count == current:
        print(f"Abuse case count unchanged ({current}).")
        sync_index_abuse_count(current)
        return

    stats['abuse_cases'] = count
    stats['source'] = IJ_DATABASE_URL
    stats['updated_at'] = datetime.now(timezone.utc).isoformat()
    os.makedirs(os.path.dirname(STATS_PATH), exist_ok=True)
    with open(STATS_PATH, 'w', encoding='utf-8') as f:
        json.dump(stats, f, indent=2, ensure_ascii=False)
        f.write('\n')
    print(f"Abuse case count updated: {current} -> {count}")
    sync_index_abuse_count(count)

def generate_rss_feed(articles):
    """Write a static zero-dependency RSS 2.0 feed for privacy-friendly subscriptions."""
    now_rfc = format_datetime(datetime.now(timezone.utc), usegmt=True)
    items_xml = []
    for a in articles[:20]:
        title = xml_escape(str(a.get('headline', '')).strip())
        desc = xml_escape(str(a.get('excerpt', '')).strip())
        raw_url = str(a.get('url', '')).strip()
        if raw_url.startswith('#'):
            link = f"{SITE_URL}/{raw_url}"
        elif raw_url.startswith(('http://', 'https://')):
            link = raw_url
        else:
            link = f"{SITE_URL}/#news"
        link_esc = xml_escape(link)
        source = xml_escape(str(a.get('source', 'DEFLOCK NWA')).strip())
        category = 'Win' if a.get('type') == 'win' else 'Flag'
        scope = 'Local' if a.get('scope') == 'local' else 'National'
        added_at = a.get('added_at', '')
        pub_tag = ''
        if isinstance(added_at, str) and added_at:
            try:
                dt = datetime.fromisoformat(added_at.replace('Z', '+00:00'))
                pub_tag = f"\n      <pubDate>{format_datetime(dt, usegmt=True)}</pubDate>"
            except Exception:
                pub_tag = ''
        items_xml.append(
            "    <item>\n"
            f"      <title>{title}</title>\n"
            f"      <link>{link_esc}</link>\n"
            f"      <guid isPermaLink=\"false\">{link_esc}</guid>\n"
            f"      <description>{desc}</description>\n"
            f"      <category>{category}</category>\n"
            f"      <category>{scope}</category>\n"
            f"      <source url=\"{link_esc}\">{source}</source>{pub_tag}\n"
            "    </item>"
        )

    rss_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
        '  <channel>\n'
        '    <title>DEFLOCK NWA — ALPR Surveillance Intelligence Feed</title>\n'
        f'    <link>{SITE_URL}/</link>\n'
        '    <description>Curated reporting on Flock Safety ALPR rollouts, community bans, FOIA records, and civil-liberties abuses in Northwest Arkansas and nationwide.</description>\n'
        '    <language>en-us</language>\n'
        f'    <lastBuildDate>{now_rfc}</lastBuildDate>\n'
        f'    <atom:link href="{SITE_URL}/feed.xml" rel="self" type="application/rss+xml"/>\n'
        + '\n'.join(items_xml) + '\n'
        '  </channel>\n'
        '</rss>\n'
    )
    with open(FEED_PATH, 'w', encoding='utf-8') as f:
        f.write(rss_xml)
    print(f"Saved RSS feed with {min(len(articles), 20)} items to {FEED_PATH}")

def run():
    update_stats()
    existing = []
    for a in load_existing():
        if a.get('pinned'):
            existing.append(a)
            continue
        if not is_date_allowed(a.get('date', '')):
            continue
        if not is_relevant(a.get('headline', ''), a.get('excerpt', ''), a.get('url', '')):
            continue
        # Re-normalize scope & excerpt for unpinned entries
        excerpt = html.unescape(str(a.get('excerpt', '')))
        excerpt = re.sub(r'\s+', ' ', excerpt).strip()
        a['excerpt'] = excerpt
        text = f"{a.get('headline', '')} {excerpt} {a.get('url', '')}".lower()
        a['scope'] = 'local' if is_local_match(text) else 'national'
        existing.append(a)
    existing_titles = {normalize_title(a.get('headline', '')): a for a in existing}
    existing_urls = {a.get('url', ''): a for a in existing}

    new_candidates = []

    for feed_url in RSS_FEEDS:
        root = fetch_rss(feed_url)
        if root is None:
            continue

        channel = root.find('channel')
        if channel is None:
            continue

        for item in channel.findall('item'):
            raw_title = item.findtext('title', '')
            link = item.findtext('link', '')
            pub_date = item.findtext('pubDate', '')
            desc = item.findtext('description', '')

            headline, source = clean_source(raw_title)
            norm = normalize_title(headline)

            if norm in existing_titles or link in existing_urls:
                continue

            # Enforce historical date constraint (2025 - Future)
            dt = parse_pub_date(pub_date)
            if dt is None or dt.year < MIN_ARTICLE_YEAR:
                continue
            date_str = dt.strftime('%b %Y')

            clean_excerpt = html.unescape(re.sub(r'<[^>]+>', '', desc)).strip()
            clean_excerpt = re.sub(r'\s+', ' ', clean_excerpt)
            if len(clean_excerpt) > 180:
                clean_excerpt = clean_excerpt[:177] + '...'

            # Require Flock/ALPR/surveillance-camera topical relevance
            if not is_relevant(headline, clean_excerpt, link):
                continue

            score, art_type, scope = score_article(headline, clean_excerpt, link)

            # Only accept stories with a reasonable significance score
            if score < 50:
                continue

            candidate = {
                "type": art_type,
                "scope": scope,
                "headline": headline,
                "excerpt": clean_excerpt or headline,
                "source": source,
                "date": date_str,
                "url": link,
                "score": score,
                "pinned": False,
                "added_at": datetime.now(timezone.utc).isoformat()
            }
            new_candidates.append(candidate)
            existing_titles[norm] = candidate
            existing_urls[link] = candidate

    print(f"Ingested {len(new_candidates)} new candidate articles.")

    # Merge candidates into existing list
    all_articles = existing + new_candidates

    # Partition by type
    wins = [a for a in all_articles if a.get('type') == 'win']
    flags = [a for a in all_articles if a.get('type') == 'flag']

    # Sort each list: pinned first, then by score descending
    def sort_key(a):
        return (1 if a.get('pinned') else 0, a.get('score', 50))

    wins.sort(key=sort_key, reverse=True)
    flags.sort(key=sort_key, reverse=True)

    # Keep top 12 wins and top 16 flags (while preserving ALL pinned items)
    final_wins = [a for a in wins if a.get('pinned')]
    for a in wins:
        if not a.get('pinned') and len(final_wins) < 12:
            final_wins.append(a)

    final_flags = [a for a in flags if a.get('pinned')]
    for a in flags:
        if not a.get('pinned') and len(final_flags) < 16:
            final_flags.append(a)

    final_articles = final_wins + final_flags
    save_data(final_articles)
    generate_rss_feed(final_articles)

if __name__ == '__main__':
    run()
