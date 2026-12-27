import json
import re
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html import unescape

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/128.0.0.0 Safari/537.36"
    ),
    "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml;q=0.9, */*;q=0.8",
}

FEEDS = [
    # --- Wrestling (all working) ---
    {"name": "F4WOnline", "url": "https://www.f4wonline.com/feed/", "category": "auto", "limit": 14},
    {"name": "Fightful", "url": "https://www.fightful.com/wrestling/feed/", "category": "auto", "limit": 12},
    {"name": "POST Wrestling", "url": "https://www.postwrestling.com/feed/", "category": "auto", "limit": 14},
    {"name": "Wrestlenomics", "url": "https://wrestlenomics.com/feed/", "category": "Business", "limit": 14},

    # --- Marvel (Swapped to reliable RSS + Google News RSS) ---
    {"name": "Marvel.com News", "url": "https://www.marvel.com/feeds/rss/news", "category": "Marvel", "limit": 10},
    {"name": "MCU / Marvel Wire", "url": "https://news.google.com/rss/search?q=Marvel+MCU+Avengers+when:7d&hl=en-US&gl=US&ceid=US:en", "category": "Marvel", "limit": 12},
    {"name": "ComicBook Movie", "url": "https://comicbookmovie.com/rss/", "category": "Marvel", "limit": 8},

    # --- NFL: NY Jets & NY Giants (Google News RSS bypasses ESPN/SB Nation blocks) ---
    {"name": "NY Jets Wire", "url": "https://news.google.com/rss/search?q=%22New+York+Jets%22+NFL+when:7d&hl=en-US&gl=US&ceid=US:en", "category": "Jets", "limit": 12},
    {"name": "NY Giants Wire", "url": "https://news.google.com/rss/search?q=%22New+York+Giants%22+NFL+when:7d&hl=en-US&gl=US&ceid=US:en", "category": "Giants", "limit": 12},

    # --- YouTube Channels (XML feeds) ---
    {"name": "YouTube • AEW Wrestling", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCFN4JkGP_bVhAdBsoV9xftA", "category": "YouTube", "type": "video", "limit": 6},
    {"name": "YouTube • WWE", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCJ5v_MCY6GNUBTO8-D3XoAg", "category": "YouTube", "type": "video", "limit": 6},
    {"name": "YouTube • Marvel Entertainment", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCvC4D8onUfXzvjTOM-dBfEA", "category": "YouTube", "type": "video", "limit": 6},
    {"name": "YouTube • Smosh", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCY30JRSgfhYXA6i6xX1erWg", "category": "YouTube", "type": "video", "limit": 6},
]

SPOILER_RE = re.compile(
    r"\b(live results|spoilers?|quick results|play-by-play|full results|post-show recap)\b",
    re.IGNORECASE,
)

def strip_html(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    text = unescape(text)
    return re.sub(r"\s+", " ", text).strip()

def classify_wrestling(title: str, summary: str) -> str:
    blob = f"{title} {summary}".lower()
    if any(k in blob for k in ["wrestletix", "tv ratings", "viewers", "p18-49", "box office", "media rights", "contract", "valuation"]):
        return "Business"
    if any(k in blob for k in ["aew", "dynamite", "collision", "rampage", "worlds end", "full gear", "all in", "revolution", "mjf", "jon moxley", "mercedes mon", "young bucks", "death riders", "tbs title", "queen aminata"]):
        return "AEW"
    if any(k in blob for k in ["wwe", "smackdown", "raw", "nxt", "wrestlemania", "royal rumble", "cody rhodes", "seth rollins", "rey mysterio", "aaa ", "guerra de titanes", "john cena", "intercontinental"]):
        return "WWE"
    return "Business"

def fetch_url(url: str):
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except Exception:
        return 0, b""

def local_tag(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag

def find_text(elem, names):
    for child in elem:
        if local_tag(child.tag) in names and child.text:
            return child.text.strip()
    return ""

def extract_image(elem) -> str:
    for child in elem.iter():
        tag = local_tag(child.tag)
        if tag in ("thumbnail", "content") and child.attrib.get("url"):
            return child.attrib["url"]
        if tag == "enclosure" and "image" in child.attrib.get("type", "") and child.attrib.get("url"):
            return child.attrib["url"]
    return ""

def parse_feed(xml_bytes: bytes, feed_cfg: dict):
    items = []
    if not xml_bytes:
        return items
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return items

    entries = [el for el in root.iter() if local_tag(el.tag) in ("item", "entry")]
    for entry in entries[: feed_cfg.get("limit", 12)]:
        title = strip_html(find_text(entry, ("title",)))
        if not title:
            continue

        link = find_text(entry, ("link",))
        if not link:
            for child in entry:
                if local_tag(child.tag) == "link" and child.attrib.get("href"):
                    link = child.attrib["href"]
                    break

        pub = find_text(entry, ("pubDate", "published", "updated"))
        raw_desc = find_text(entry, ("description", "summary", "content"))
        summary = strip_html(raw_desc)[:220]
        image = extract_image(entry)

        if feed_cfg.get("type") == "video" and not image and "v=" in link:
            vid = link.split("v=", 1)[1].split("&", 1)[0]
            image = f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"

        category = feed_cfg["category"]
        if category == "auto":
            category = classify_wrestling(title, summary)

        items.append({
            "title": title,
            "link": link,
            "source": feed_cfg["name"],
            "category": category,
            "pubDate": pub,
            "summary": summary or f"Latest update from {feed_cfg['name']}.",
            "content": [strip_html(raw_desc)] if raw_desc else [],
            "image": image,
            "type": feed_cfg.get("type", "article"),
            "spoiler": bool(SPOILER_RE.search(title)),
        })
    return items

def main():
    all_items = []
    stats = {}
    errors = []

    for cfg in FEEDS:
        status, data = fetch_url(cfg["url"])
        parsed = parse_feed(data, cfg) if status == 200 else []
        stats[cfg["name"]] = {"count": len(parsed), "http": status}
        if len(parsed) == 0:
            errors.append(f"{cfg['name']}: HTTP {status}")
        all_items.extend(parsed)

    # Deduplicate by link
    seen = set()
    unique_items = []
    for it in all_items:
        if it["link"] in seen:
            continue
        seen.add(it["link"])
        unique_items.append(it)

    ticker = [
        {"title": it["title"], "link": it["link"], "source": it["source"], "pubDate": it["pubDate"]}
        for it in unique_items[:20]
    ]

    output = {
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "count": len(unique_items),
        "stats": stats,
        "errors": errors,
        "ticketBanner": {
            "event": "AEW Revolution 2027 • SoFi Stadium",
            "distributed": "17,643",
            "setup": "25,358",
            "available": "7,715",
            "getIn": "$78.95",
            "delta": "+699",
        },
        "ticker": ticker,
        "items": unique_items,
    }

    with open("feed.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

    print(f"Wrote {len(unique_items)} items to feed.json")

if __name__ == "__main__":
    main()
