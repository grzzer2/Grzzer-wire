import json
import xml.etree.ElementTree as ET
import urllib.request
from datetime import datetime, timezone

FEEDS = [
    {"url": "https://www.f4wonline.com/feed", "source": "F4WOnline", "default_cat": "AEW"},
    {"url": "https://www.fightful.com/wrestling/feed", "source": "Fightful", "default_cat": "WWE"},
    {"url": "https://wrestlenomics.com/feed/", "source": "Wrestlenomics", "default_cat": "Business"},
    {"url": "https://comicbook.com/marvel/feed/", "source": "ComicBook.com", "default_cat": "Marvel"},
    {
        "url": "https://news.google.com/rss/search?q=AEW+Revolution+2027+OR+WrestleTix&hl=en-US&gl=US&ceid=US:en",
        "source": "Google News Tickets",
        "default_cat": "Tickets",
    },
]

def detect_category(title, default_cat):
    t = title.lower()
    if any(k in t for k in ["wrestletix", "ticket", "sofi stadium", "attendance", "gate"]):
        return "Tickets"
    if any(k in t for k in ["rating", "viewership", "wbd", "skydance", "tko", "media rights", "box office", "million", "billion"]):
        return "Business"
    if any(k in t for k in ["marvel", "avengers", "doomsday", "secret wars", "x-men", "mcu"]):
        return "Marvel"
    if any(k in t for k in ["rumor", "report:", "backstage", "expected to"]):
        return "Rumors"
    if "aew" in t or "dynamite" in t or "collision" in t:
        return "AEW"
    if "wwe" in t or "raw" in t or "smackdown" in t or "wrestlemania" in t:
        return "WWE"
    return default_cat

def fetch_all():
    items = []
    headers = {"User-Agent": "Mozilla/5.0 GrzzerWire/1.0"}
    for feed in FEEDS:
        try:
            req = urllib.request.Request(feed["url"], headers=headers)
            with urllib.request.urlopen(req, timeout=15) as resp:
                xml_data = resp.read()
            root = ET.fromstring(xml_data)
            for entry in root.findall(".//item")[:10]:
                title = (entry.findtext("title") or "").strip()
                link = (entry.findtext("link") or "").strip()
                pub_date = (entry.findtext("pubDate") or "").strip()
                desc = (entry.findtext("description") or "").strip()
                if not title:
                    continue
                is_spoiler = any(w in title.lower() for w in ["spoiler", "result", "winner", "title change", "returns"])
                items.append({
                    "title": title,
                    "link": link,
                    "source": feed["source"],
                    "category": detect_category(title, feed["default_cat"]),
                    "pubDate": pub_date,
                    "summary": desc[:220],
                    "spoiler": is_spoiler,
                })
        except Exception as e:
            print(f"Skipping {feed['source']}: {e}")

    output = {
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "count": len(items),
        "items": items[:60],
    }
    with open("feed.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

if __name__ == "__main__":
    fetch_all()
