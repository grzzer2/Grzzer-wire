import html
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

USER_AGENT = "Mozilla/5.0 (compatible; GrzzerWire/4.3)"

def gn_rss(query, window="when:7d"):
    q = f"{query} {window}".strip()
    return f"https://news.google.com/rss/search?q={urllib.parse.quote(q)}&hl=en-US&gl=US&ceid=US:en"

AEW_FEEDS = [
    ("AEW News", gn_rss("AEW OR All Elite Wrestling", "when:7d"), "AEW"),
    ("AEW Dynamite & Collision", gn_rss("AEW Dynamite OR AEW Collision OR AEW Revolution", "when:14d"), "AEW"),
    ("AEW Roster & News", gn_rss("AEW signing OR contract OR injury OR return OR promo", "when:14d"), "AEW"),
]

WWE_FEEDS = [
    ("WWE News", gn_rss("WWE Raw OR SmackDown OR WrestleMania OR NXT", "when:7d"), "WWE"),
]

MARVEL_FEEDS = [
    ("Marvel News", gn_rss("Marvel OR MCU OR Avengers Doomsday OR Secret Wars", "when:7d"), "Marvel"),
    ("Marvel Comics", gn_rss("Marvel Comics omnibus OR Hickman OR Fantastic Four OR X-Men", "when:14d"), "Marvel"),
    ("Marvel Studios", gn_rss("Marvel Studios casting OR trailer OR box office OR Disney Plus", "when:7d"), "Marvel"),
]

TICKET_FEEDS = [
    ("WrestleTix", gn_rss("WrestleTix AEW OR WWE", "when:14d"), "Tickets"),
    ("Wrestlenomics", gn_rss("site:wrestlenomics.com AEW OR WWE tickets OR attendance", "when:14d"), "Tickets"),
    ("AEW Events & Tickets", gn_rss("AEW tickets on sale OR announced OR Revolution OR Dynamite OR Collision OR PPV", "when:14d"), "Tickets"),
    ("WWE Events & Tickets", gn_rss("WWE tickets on sale OR announced OR Raw OR SmackDown OR WrestleMania OR PLE", "when:14d"), "Tickets"),
]

BUSINESS_FEEDS = [
    ("Wrestling Business", gn_rss("AEW OR WWE media rights OR WBD OR Skydance OR Netflix OR Prime Video OR valuation OR revenue", "when:7d"), "Business"),
    ("TV Ratings & Quarters", gn_rss("AEW Dynamite OR Collision OR WWE Raw OR SmackDown ratings OR viewership", "when:7d"), "Business"),
]

# Direct YouTube Atom feeds (ONLY these give real yt:videoId thumbnails + playable embeds)
YOUTUBE_ATOM_FEEDS = [
    ("YouTube • Smosh", "https://www.youtube.com/feeds/videos.xml?channel_id=UCY30JRSgfhYXA6i6xX1erWg", "YouTube"),
    ("YouTube • Smosh Pit", "https://www.youtube.com/feeds/videos.xml?channel_id=UCYJPby9DRCteNS53x3r2T7A", "YouTube"),
    ("YouTube • Smosh Games", "https://www.youtube.com/feeds/videos.xml?channel_id=UCJ2ZDzMRgSrxmwphstrm8Ww", "YouTube"),
    ("YouTube • Marvel Entertainment", "https://www.youtube.com/feeds/videos.xml?channel_id=UCvC4D8onUfXzvjTOM-dBfEA", "YouTube"),
    ("YouTube • New Rockstars", "https://www.youtube.com/feeds/videos.xml?channel_id=UC7yRILFFJ2QZCykYmJR8S0A", "YouTube"),
    ("YouTube • ScreenCrush", "https://www.youtube.com/feeds/videos.xml?channel_id=UCgMJDy6N7Q2LQQDYr9bCHhA", "YouTube"),
    ("YouTube • AEW Wrestling", "https://www.youtube.com/feeds/videos.xml?channel_id=UCFN4JkGP_bVhAdBsoV9xftA", "YouTube"),
    ("YouTube • WWE", "https://www.youtube.com/feeds/videos.xml?channel_id=UCJ5v_MCY6GNUBTO8-D3XoAg", "YouTube"),
]

NEWS_RSS_FEEDS = [
    ("F4WOnline", "https://www.f4wonline.com/feed/", "AEW"),
    ("Fightful", "https://www.fightful.com/wrestling/feed", "WWE"),
]

SPOILER_RE = re.compile(r"\b(results|live results|spoilers|recap|winner|wins title|new champion|returns to)\b", re.I)
PROMO_RE = re.compile(r"(\$\d+\.\d{2}|months for \$|christmas sale|flash sale|ends tonight|subscribe now)", re.I)
RATINGS_ONLY_RE = re.compile(r"\b(ratings|viewership|quarter-hours|global views|p18-49)\b", re.I)

def parse_pub_ts(date_str):
    if not date_str:
        return 0.0
    try:
        dt = datetime.fromisoformat(str(date_str).replace("Z", "+00:00"))
    except ValueError:
        try:
            dt = parsedate_to_datetime(str(date_str))
        except Exception:
            return 0.0
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.timestamp()

def clean_text(text):
    if not text:
        return ""
    s = html.unescape(str(text))
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"https?://\S+", "", s)
    return re.sub(r"\s+", " ", s).strip()

def clean_summary(desc, title, source):
    s = clean_text(desc)
    if not s or len(s) < 25 or s.lower().startswith("<a") or "news.google.com" in s.lower():
        return f"Latest update via {source}. Tap Full story to read the report."
    if s.lower() == clean_text(title).lower():
        return f"Coverage via {source}. Tap Full story for full details."
    if len(s) > 175:
        cut = s[:175].rsplit(" ", 1)[0]
        return (cut or s[:175]) + "…"
    return s

def extract_image(item, ns):
    for tag in ("media:thumbnail", "media:content"):
        el = item.find(tag, ns)
        if el is not None and el.attrib.get("url"):
            return el.attrib["url"]
    enc = item.find("enclosure")
    if enc is not None and enc.attrib.get("url") and enc.attrib.get("type", "").startswith("image"):
        return enc.attrib["url"]
    desc = item.findtext("description", "") or ""
    m = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', desc, re.I)
    return m.group(1) if m else ""

def detect_category(title, default_cat):
    t = (title or "").lower()
    if default_cat == "YouTube":
        return "YouTube"
    if default_cat == "Business" or RATINGS_ONLY_RE.search(t):
        return "Business"
    if default_cat == "Tickets" or any(k in t for k in ["wrestletix", "ticket", "distributed", "attendance", "on sale", "presale", "queue", "gate"]):
        return "Tickets"
    if any(k in t for k in ["rights deal", "wbd", "warner", "skydance", "netflix", "prime video", "valuation", "revenue"]):
        return "Business"
    if any(k in t for k in ["aew", "dynamite", "collision", "revolution", "all in", "double or nothing", "worlds end", "full gear"]):
        return "AEW"
    if any(k in t for k in ["wwe", "raw", "smackdown", "wrestlemania", "royal rumble", "nxt", "summerslam"]):
        return "WWE"
    if default_cat == "Marvel" or any(k in t for k in ["marvel", "avengers", "doomsday", "secret wars", "mcu", "x-men", "fantastic four"]):
        return "Marvel"
    if any(k in t for k in ["rumor", "report:", "backstage", "leaving", "contract", "free agent"]):
        return "Rumors"
    return default_cat

def fetch_xml(url):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept": "application/atom+xml,application/rss+xml,application/xml;q=0.9,*/*;q=0.8",
        },
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.read()

def parse_feed(source, url, default_cat, limit=12):
    results = []
    try:
        raw = fetch_xml(url)
        root = ET.fromstring(raw)
    except Exception as e:
        print(f"WARN: Failed {source}: {e}")
        return results

    ns = {
        "atom": "http://www.w3.org/2005/Atom",
        "yt": "http://www.youtube.com/xml/schemas/2015",
        "media": "http://search.yahoo.com/mrss/",
    }

    atom_entries = root.findall("atom:entry", ns)
    if atom_entries:
        for entry in atom_entries[:limit]:
            title = clean_text(entry.findtext("atom:title", "", ns))
            if not title or PROMO_RE.search(title):
                continue
            link_el = entry.find("atom:link", ns)
            link = link_el.attrib.get("href", "") if link_el is not None else ""
            pub = (entry.findtext("atom:published", "", ns) or "").strip()
            vid_id = (entry.findtext("yt:videoId", "", ns) or "").strip()
            if not vid_id:
                m = re.search(r"v=([a-zA-Z0-9_-]{11})", link)
                vid_id = m.group(1) if m else ""
            thumb = f"https://i.ytimg.com/vi/{vid_id}/hqdefault.jpg" if vid_id else ""
            if vid_id and not link:
                link = f"https://www.youtube.com/watch?v={vid_id}"
            results.append({
                "title": title,
                "link": link,
                "source": source,
                "category": "YouTube",
                "pubDate": pub,
                "summary": f"New video from {source.replace('YouTube • ', '')}.",
                "image": thumb,
                "type": "video",
                "spoiler": False,
            })
        return results

    for item in root.findall("./channel/item")[:limit]:
        title = clean_text(item.findtext("title", ""))
        if not title or PROMO_RE.search(title):
            continue
        link = (item.findtext("link", "") or "").strip()
        pub = (item.findtext("pubDate", "") or "").strip()
        desc = item.findtext("description", "") or ""
        img = extract_image(item, ns)
        cat = detect_category(title, default_cat)
        results.append({
            "title": title,
            "link": link,
            "source": source,
            "category": cat,
            "pubDate": pub,
            "summary": clean_summary(desc, title, source),
            "image": img,
            "type": "article",
            "spoiler": bool(SPOILER_RE.search(title)),
        })
    return results

def main():
    seen = set()
    items = []
    ticker = []
    source_counts = {}
    now_iso = datetime.now(timezone.utc).isoformat()

    for group in (AEW_FEEDS, WWE_FEEDS, TICKET_FEEDS, BUSINESS_FEEDS, MARVEL_FEEDS, NEWS_RSS_FEEDS):
        for source, url, cat in group:
            limit = 16 if source in ("F4WOnline", "Fightful") else 10
            got = parse_feed(source, url, cat, limit=limit)
            source_counts[source] = len(got)
            for entry in got:
                key = entry["title"].lower()
                if key in seen or not entry["link"]:
                    continue
                seen.add(key)
                if entry["category"] == "Tickets" and not RATINGS_ONLY_RE.search(entry["title"]):
                    ticker.append({
                        "title": entry["title"],
                        "link": entry["link"],
                        "source": entry["source"],
                        "pubDate": entry["pubDate"],
                    })
                items.append(entry)

    # Pull real, playable YouTube videos with thumbnails only
    videos = []
    for source, url, cat in YOUTUBE_ATOM_FEEDS:
        got = parse_feed(source, url, cat, limit=10)
        source_counts[source] = len(got)
        for entry in got:
            key = entry["link"] or entry["title"].lower()
            if key in seen or not entry["image"]:
                continue
            seen.add(key)
            videos.append(entry)

    ticker.sort(key=lambda x: parse_pub_ts(x.get("pubDate", "")), reverse=True)
    videos.sort(key=lambda x: parse_pub_ts(x.get("pubDate", "")), reverse=True)
    items.sort(key=lambda x: parse_pub_ts(x.get("pubDate", "")), reverse=True)

    merged = videos[:60] + items[:150]
    merged.sort(key=lambda x: parse_pub_ts(x.get("pubDate", "")), reverse=True)

    out = {
        "updatedAt": now_iso,
        "count": len(merged),
        "stats": source_counts,
        "ticker": ticker[:24],
        "items": merged,
    }

    with open("feed.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"Wrote feed.json with {len(videos)} playable videos and {len(items)} articles.")
    print("Source counts:", json.dumps(source_counts))

if __name__ == "__main__":
    main()
