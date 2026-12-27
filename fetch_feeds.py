import gzip
import html
import json
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zlib
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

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

NFL_FEEDS = [
    ("NY Jets News", gn_rss("New York Jets OR NY Jets NFL", "when:7d"), "Jets"),
    ("NY Giants News", gn_rss("New York Giants OR NY Giants NFL", "when:7d"), "Giants"),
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

YOUTUBE_ATOM_FEEDS = [
    ("YouTube • Marvel Entertainment", "UCvC4D8onUfXzvjTOM-dBfEA", "YouTube"),
    ("YouTube • ScreenCrush", "UCgMJDy6N7Q2LQQDYr9bCHhA", "YouTube"),
    ("YouTube • New Rockstars", "UC7yRILFFJ2QZCykYmJR8S0A", "YouTube"),
    ("YouTube • AEW Wrestling", "UCFN4JkGP_bVhAdBsoV9xftA", "YouTube"),
    ("YouTube • WWE", "UCJ5v_MCY6GNUBTO8-D3XoAg", "YouTube"),
    ("YouTube • New York Jets", "UCROj9vBjc4ZW3AL4Cd_BjHg", "YouTube"),
    ("YouTube • New York Giants", "UCk2FqoG8dN5EAz5ei3bInWw", "YouTube"),
    ("YouTube • Smosh", "UCY30JRSgfhYXA6i6xX1erWg", "YouTube"),
    ("YouTube • Smosh Pit", "UCYJPby9DRCteNS53x3r2T7A", "YouTube"),
    ("YouTube • Smosh Games", "UCJ2ZDzMRgSrxmwphstrm8Ww", "YouTube"),
]

NEWS_RSS_FEEDS = [
    ("F4WOnline", "https://www.f4wonline.com/feed/", "AEW"),
    ("Fightful", "https://www.fightful.com/wrestling/feed", "WWE"),
]

SPOILER_RE = re.compile(r"\b(results|live results|spoilers|recap|winner|wins title|new champion|returns to)\b", re.I)
PROMO_RE = re.compile(r"(\$\d+\.\d{2}|months for \$|christmas sale|flash sale|ends tonight|subscribe now)", re.I)
RATINGS_ONLY_RE = re.compile(r"\b(ratings|viewership|quarter-hours|global views|p18-49)\b", re.I)
YT_ID_RE = re.compile(r"(?:v=|/embed/|youtu\.be/|/shorts/|/vi/)([a-zA-Z0-9_-]{11})")
VIDEO_RENDERER_RE = re.compile(
    r'"videoId":"([a-zA-Z0-9_-]{11})".{0,1200}?"title":\{"runs":\[\{"text":"([^"]+)"\}\]',
    re.S,
)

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

def extract_paragraphs(raw_html, title="", max_paras=16):
    if not raw_html:
        return []
    s = html.unescape(str(raw_html))
    if "news.google.com" in s.lower():
        return []
    s = re.sub(r"<(script|style|iframe|figure|aside|nav|footer)[^>]*>.*?</\1>", " ", s, flags=re.I | re.S)
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"</(p|div|li|h[1-6]|blockquote)>", "\n\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"[ \t]+", " ", s)
    norm_title = clean_text(title).lower()[:35]
    paras = []
    for chunk in re.split(r"\n\s*\n", s):
        p = chunk.strip()
        if len(p) < 35:
            continue
        if p.lower().startswith("read more") or p.lower().startswith("click here"):
            continue
        if norm_title and p.lower().startswith(norm_title) and len(p) < len(norm_title) + 25:
            continue
        paras.append(p)
        if len(paras) >= max_paras:
            break
    return paras

def clean_summary(desc, title, source):
    s = clean_text(desc)
    if not s or len(s) < 25 or s.lower().startswith("<a") or "news.google.com" in s.lower():
        return f"Latest update via {source}. Tap Read story to view the report."
    if s.lower() == clean_text(title).lower():
        return f"Coverage via {source}. Tap Read story for full details."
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
    desc = (item.findtext("content:encoded", "", ns) or "") + " " + (item.findtext("description", "") or "")
    m = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', desc, re.I)
    return m.group(1) if m else ""

def detect_category(title, default_cat):
    t = (title or "").lower()
    if default_cat in ("YouTube", "Jets", "Giants"):
        return default_cat
    if default_cat == "Business" or RATINGS_ONLY_RE.search(t):
        return "Business"
    if default_cat == "Tickets" or any(k in t for k in ["wrestletix", "ticket", "distributed", "attendance", "on sale", "presale", "queue", "gate"]):
        return "Tickets"
    if any(k in t for k in ["ny jets", "new york jets", "jets "]):
        return "Jets"
    if any(k in t for k in ["ny giants", "new york giants", "giants "]):
        return "Giants"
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

def fetch_bytes(url, accept="*/*", retries=2):
    last_err = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": USER_AGENT,
                    "Accept": accept,
                    "Accept-Language": "en-US,en;q=0.9",
                    "Accept-Encoding": "gzip, deflate",
                },
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                raw = resp.read()
                enc = (resp.headers.get("Content-Encoding") or "").lower()
                if "gzip" in enc or raw[:2] == b"\x1f\x8b":
                    raw = gzip.decompress(raw)
                elif "deflate" in enc:
                    try:
                        raw = zlib.decompress(raw)
                    except zlib.error:
                        raw = zlib.decompress(raw, -zlib.MAX_WBITS)
                return raw
        except Exception as e:
            last_err = e
            if attempt < retries:
                time.sleep(1.0 * (attempt + 1))
    raise last_err

def fetch_channel_videos_html(source, channel_id, limit=8):
    url = f"https://www.youtube.com/channel/{channel_id}/videos"
    try:
        raw = fetch_bytes(url, accept="text/html,application/xhtml+xml;q=0.9,*/*;q=0.8", retries=1)
        text = raw.decode("utf-8", errors="ignore")
    except Exception as e:
        print(f"WARN: HTML fallback failed {source}: {e}")
        return []

    seen_ids = set()
    results = []
    now_iso = datetime.now(timezone.utc).isoformat()
    for vid_id, raw_title in VIDEO_RENDERER_RE.findall(text):
        if vid_id in seen_ids:
            continue
        seen_ids.add(vid_id)
        try:
            title = clean_text(json.loads(f'"{raw_title}"'))
        except Exception:
            title = clean_text(raw_title)
        if not title or PROMO_RE.search(title):
            continue
        results.append({
            "title": title,
            "link": f"https://www.youtube.com/watch?v={vid_id}",
            "source": source,
            "category": "YouTube",
            "pubDate": now_iso,
            "summary": f"New video from {source.replace('YouTube • ', '')}.",
            "content": [],
            "image": f"https://i.ytimg.com/vi/{vid_id}/hqdefault.jpg",
            "type": "video",
            "spoiler": False,
        })
        if len(results) >= limit:
            break
    return results

def parse_feed(source, url, default_cat, limit=12):
    results = []
    try:
        raw = fetch_bytes(url, accept="application/atom+xml,application/rss+xml,application/xml;q=0.9,*/*;q=0.8")
        root = ET.fromstring(raw)
    except Exception as e:
        print(f"WARN: Failed {source}: {e}")
        return results

    ns = {
        "atom": "http://www.w3.org/2005/Atom",
        "yt": "http://www.youtube.com/xml/schemas/2015",
        "media": "http://search.yahoo.com/mrss/",
        "content": "http://purl.org/rss/1.0/modules/content/",
    }

    atom_entries = root.findall("atom:entry", ns)
    if atom_entries:
        for entry in atom_entries[:limit]:
            title = clean_text(entry.findtext("atom:title", "", ns))
            if not title or PROMO_RE.search(title):
                continue
            link_el = entry.find("atom:link", ns)
            link = link_el.attrib.get("href", "") if link_el is not None else ""
            pub = (entry.findtext("atom:published", "", ns) or entry.findtext("atom:updated", "", ns) or "").strip()
            vid_id = (entry.findtext("yt:videoId", "", ns) or "").strip()
            if not vid_id:
                m = YT_ID_RE.search(link)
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
                "content": [],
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
        encoded = item.findtext("content:encoded", "", ns) or ""
        img = extract_image(item, ns)
        cat = detect_category(title, default_cat)
        paras = extract_paragraphs(encoded or desc, title)
        results.append({
            "title": title,
            "link": link,
            "source": source,
            "category": cat,
            "pubDate": pub,
            "summary": clean_summary(desc, title, source),
            "content": paras,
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

    for group in (AEW_FEEDS, WWE_FEEDS, NFL_FEEDS, TICKET_FEEDS, BUSINESS_FEEDS, MARVEL_FEEDS, NEWS_RSS_FEEDS):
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

    by_channel = {}
    for idx, (source, channel_id, cat) in enumerate(YOUTUBE_ATOM_FEEDS):
        if idx > 0:
            time.sleep(0.5)
        atom_url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
        got = parse_feed(source, atom_url, cat, limit=10)
        source_counts[source] = len(got)
        if not got:
            got = fetch_channel_videos_html(source, channel_id, limit=8)
            source_counts[f"{source} (html)"] = len(got)
        bucket = []
        for entry in got:
            key = entry["link"] or entry["title"].lower()
            if key in seen or not entry["image"]:
                continue
            seen.add(key)
            bucket.append(entry)
        by_channel[source] = bucket

    videos = []
    for source in by_channel:
        videos.extend(by_channel[source][:6])
    seen_vid_links = {v["link"] for v in videos}
    for source in by_channel:
        for entry in by_channel[source][6:]:
            if entry["link"] not in seen_vid_links:
                videos.append(entry)
                seen_vid_links.add(entry["link"])

    ticker.sort(key=lambda x: parse_pub_ts(x.get("pubDate", "")), reverse=True)
    videos.sort(key=lambda x: parse_pub_ts(x.get("pubDate", "")), reverse=True)
    items.sort(key=lambda x: parse_pub_ts(x.get("pubDate", "")), reverse=True)

    # Fallback ticker so the marquee is never blank
    if not ticker:
        ticker = [
            {"title": i["title"], "link": i["link"], "source": i["source"], "pubDate": i["pubDate"]}
            for i in items if i["category"] in ("AEW", "WWE", "Tickets", "Jets", "Giants")
        ][:16]

    marvel_articles = [i for i in items if i.get("category") == "Marvel"][:20]
    nfl_articles = [i for i in items if i.get("category") in ("Jets", "Giants")][:24]
    other_articles = [i for i in items if i.get("category") not in ("Marvel", "Jets", "Giants")][:130]
    balanced_articles = marvel_articles + nfl_articles + other_articles

    merged = videos[:70] + balanced_articles
    merged.sort(key=lambda x: parse_pub_ts(x.get("pubDate", "")), reverse=True)

    out = {
        "updatedAt": now_iso,
        "count": len(merged),
        "stats": source_counts,
        "ticketBanner": {
            "event": "AEW Revolution 2027 • SoFi Stadium",
            "distributed": "17,643",
            "setup": "25,358",
            "available": "7,715",
            "getIn": "$78.95",
            "delta": "+699",
        },
        "ticker": ticker[:24],
        "items": merged,
    }

    with open("feed.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"Wrote feed.json with {len(videos)} playable videos and {len(balanced_articles)} articles.")
    print("Source counts:", json.dumps(source_counts))

if __name__ == "__main__":
    main()
