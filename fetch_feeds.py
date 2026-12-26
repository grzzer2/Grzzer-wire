import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html import unescape

USER_AGENT = "Mozilla/5.0 (compatible; GrzzerWire/1.0)"

# General news + YouTube RSS feeds
FEEDS = [
    ("YouTube • Smosh", "https://www.youtube.com/feeds/videos.xml?channel_id=UCY30JRSgfhYXA6i6xX1erWg", "YouTube"),
    ("YouTube • Smosh Pit", "https://www.youtube.com/feeds/videos.xml?channel_id=UCYJPby9DRCteNS53x3r2T7A", "YouTube"),
    ("YouTube • Smosh Games", "https://www.youtube.com/feeds/videos.xml?channel_id=UCJ2ZDzMRgSrxmwphstrm8Ww", "YouTube"),
    ("YouTube • ScreenCrush", "https://www.youtube.com/feeds/videos.xml?channel_id=UCgMJDy6N7Q2LQQDYr9bCHhA", "Marvel"),
    ("YouTube • AEW Wrestling", "https://www.youtube.com/feeds/videos.xml?channel_id=UCFN4JkGP_bVhAdBsoV9xftA", "AEW"),
    ("F4WOnline", "https://www.f4wonline.com/feed/", "AEW"),
    ("Fightful", "https://www.fightful.com/wrestling/feed", "WWE"),
]

# Targeted Google News RSS queries for ALL upcoming AEW & WWE ticket sales / WrestleTix
def gn_rss(query):
    return f"https://news.google.com/rss/search?q={urllib.parse.quote(query)}&hl=en-US&gl=US&ceid=US:en"

TICKET_FEEDS = [
    ("WrestleTix Wire", gn_rss("WrestleTix AEW OR WWE"), "Tickets"),
    ("Wrestlenomics", gn_rss("site:wrestlenomics.com AEW OR WWE tickets OR attendance"), "Tickets"),
    ("AEW Ticket Sales", gn_rss("AEW Dynamite OR Collision OR PPV ticket sales OR distributed"), "Tickets"),
    ("WWE Ticket Sales", gn_rss("WWE Raw OR SmackDown OR PLE OR WrestleMania ticket sales OR distributed"), "Tickets"),
]

SPOILER_RE = re.compile(r"\b(results|live results|spoilers|recap|winner|wins title|new champion|returns to)\b", re.I)

def strip_html(text):
    if not text:
        return ""
    cleaned = re.sub(r"<[^>]+>", " ", unescape(text))
    return re.sub(r"\s+", " ", cleaned).strip()

def detect_category(title, default_cat, source):
    t = (title or "").lower()
    if default_cat == "Tickets" or "wrestletix" in t or "ticket" in t or "distributed" in t or "sold" in t:
        if any(k in t for k in ["ticket", "wrestletix", "distributed", "attendance", "on sale", "queue", "gate"]):
            return "Tickets"
    if "aew" in t or "dynamite" in t or "collision" in t or "revolution" in t or "all in" in t or "double or nothing" in t:
        return "AEW" if default_cat != "Tickets" else "Tickets"
    if "wwe" in t or "raw" in t or "smackdown" in t or "wrestlemania" in t or "royal rumble" in t or "nxt" in t:
        return "WWE" if default_cat != "Tickets" else "Tickets"
    if any(k in t for k in ["marvel", "avengers", "doomsday", "secret wars", "mcu"]):
        return "Marvel"
    if any(k in t for k in ["rights deal", "wbd", "warner", "netflix", "prime video", "valuation", "revenue", "ratings"]):
        return "Business"
    if any(k in t for k in ["rumor", "report:", "backstage", "leaving", "contract", "free agent"]):
        return "Rumors"
    return default_cat

def fetch_xml(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read()

def parse_feed(source, url, default_cat, limit=12):
    results = []
    try:
        raw = fetch_xml(url)
        root = ET.fromstring(raw)
    except Exception as e:
        print(f"WARN: Failed {source}: {e}")
        return results

    ns = {"atom": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}

    # Atom (YouTube)
    atom_entries = root.findall("atom:entry", ns)
    if atom_entries:
        for entry in atom_entries[:limit]:
            title = entry.findtext("atom:title", "", ns).strip()
            link_el = entry.find("atom:link", ns)
            link = link_el.attrib.get("href", "") if link_el is not None else ""
            pub = entry.findtext("atom:published", "", ns).strip()
            results.append({
                "title": f"NEW VIDEO: {title}",
                "link": link,
                "source": source,
                "category": default_cat,
                "pubDate": pub,
                "summary": f"New upload from {source.replace('YouTube • ', '')}.",
                "spoiler": False,
            })
        return results

    # RSS (News & Google News)
    for item in root.findall("./channel/item")[:limit]:
        title = strip_html(item.findtext("title", ""))
        link = (item.findtext("link", "") or "").strip()
        pub = (item.findtext("pubDate", "") or "").strip()
        desc = strip_html(item.findtext("description", ""))
        cat = detect_category(title, default_cat, source)
        results.append({
            "title": title,
            "link": link,
            "source": source,
            "category": cat,
            "pubDate": pub,
            "summary": desc[:200],
            "spoiler": bool(SPOILER_RE.search(title)),
        })
    return results

def main():
    seen = set()
    items = []
    ticker = []

    for source, url, cat in TICKET_FEEDS:
        for entry in parse_feed(source, url, cat, limit=10):
            key = entry["title"].lower()
            if key in seen or not entry["link"]:
                continue
            seen.add(key)
            ticker.append({
                "title": entry["title"],
                "link": entry["link"],
                "source": entry["source"],
                "pubDate": entry["pubDate"],
            })
            items.append(entry)

    for source, url, cat in FEEDS:
        for entry in parse_feed(source, url, cat, limit=10):
            key = entry["title"].lower()
            if key in seen or not entry["link"]:
                continue
            seen.add(key)
            items.append(entry)

    out = {
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "count": len(items),
        "ticker": ticker[:24],
        "items": items[:100],
    }

    with open("feed.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"Wrote feed.json with {len(items)} items and {len(ticker[:24])} ticker items.")

if __name__ == "__main__":
    main()
