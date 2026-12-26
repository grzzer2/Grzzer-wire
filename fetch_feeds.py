import json
import xml.etree.ElementTree as ET
import urllib.request
from datetime import datetime, timezone

RSS_FEEDS = [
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

YOUTUBE_FEEDS = [
    # Smosh channels
    {"channel_id": "UCY30JRSgfhYXA6i6xX1erWg", "source": "Smosh", "category": "YouTube"},
    {"channel_id": "UCYJPby9DRCteedh5tfxVbrw", "source": "Smosh Pit", "category": "YouTube"},
    {"channel_id": "UCJ2ZDzMRgSrxmwphstrm8Ww", "source": "Smosh Games", "category": "YouTube"},
    # Breakdown & wrestling channels
    {"channel_id": "UCgMJGv4cQl8-q71AyFeFmtg", "source": "ScreenCrush", "category": "Marvel"},
    {"channel_id": "UCFN4JkGP_bVhAdBsoV9xftA", "source": "AEW Wrestling", "category": "AEW"},
    {"channel_id": "UC7yRILFFJ2QZCykymr8LPwA", "source": "New Rockstars", "category": "Marvel"},
]

VALID_CATEGORIES = {"AEW", "WWE", "Tickets", "Business", "Marvel", "Rumors", "YouTube"}
ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}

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
    return default_cat if default_cat in VALID_CATEGORIES else "Rumors"

def fetch_rss(headers):
    items = []
    for feed in RSS_FEEDS:
        try:
            req = urllib.request.Request(feed["url"], headers=headers)
            with urllib.request.urlopen(req, timeout=15) as resp:
                root = ET.fromstring(resp.read())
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
            print(f"Skipping RSS {feed['source']}: {e}")
    return items

def fetch_youtube(headers):
    items = []
    for ch in YOUTUBE_FEEDS:
        cid = ch["channel_id"].strip()
        if not cid or cid.startswith("UC_REPLACE"):
            continue
        url = f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}"
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=15) as resp:
                root = ET.fromstring(resp.read())
            for entry in root.findall("atom:entry", ATOM_NS)[:6]:
                title = (entry.findtext("atom:title", namespaces=ATOM_NS) or "").strip()
                link_el = entry.find("atom:link", ATOM_NS)
                link = link_el.attrib.get("href", "") if link_el is not None else ""
                pub_date = (entry.findtext("atom:published", namespaces=ATOM_NS) or "").strip()
                if not title:
                    continue
                cat = detect_category(title, ch["category"]) if ch["source"] == "ScreenCrush" else ch["category"]
                if cat not in VALID_CATEGORIES:
                    cat = "YouTube"
                items.append({
                    "title": f"NEW VIDEO: {title}",
                    "link": link,
                    "source": f"YouTube • {ch['source']}",
                    "category": cat,
                    "pubDate": pub_date,
                    "summary": f"New upload from {ch['source']}.",
                    "spoiler": False,
                })
        except Exception as e:
            print(f"Skipping YouTube {ch['source']}: {e}")
    return items

def fetch_all():
    headers = {"User-Agent": "Mozilla/5.0 GrzzerWire/1.0"}
    items = fetch_youtube(headers) + fetch_rss(headers)
    output = {
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "count": len(items),
        "items": items[:80],
    }
    with open("feed.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

if __name__ == "__main__":
    fetch_all()
