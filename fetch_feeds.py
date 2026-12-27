import gzip
import html
import json
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
import zlib
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

FEEDS = [
    ("F4WOnline", "https://www.f4wonline.com/feed/", "AEW"),
    ("Fightful", "https://www.fightful.com/wrestling/feed", "WWE"),
    ("POST Wrestling", "https://www.postwrestling.com/feed/", "Business"),
    ("Wrestlenomics", "https://wrestlenomics.com/feed/", "Business"),
    ("Cageside Seats", "https://www.cagesideseats.com/rss/current", "AEW"),
    ("ComicBook Marvel", "https://comicbook.com/marvel/feed/", "Marvel"),
    ("Screen Rant Marvel", "https://screenrant.com/feed/marvel/", "Marvel"),
    ("ESPN NY Jets", "https://www.espn.com/espn/rss/nfl/team?team=nyj", "Jets"),
    ("ESPN NY Giants", "https://www.espn.com/espn/rss/nfl/team?team=nyg", "Giants"),
    ("Gang Green Nation", "https://www.ganggreennation.com/rss/current", "Jets"),
    ("Big Blue View", "https://www.bigblueview.com/rss/current", "Giants"),
]

YT_CHANNELS = [
    ("YouTube • AEW Wrestling", "UCFN4JkGP_bVhAdBsoV9xftA"),
    ("YouTube • WWE", "UCJ5v_MCY6GNUBTO8-D3XoAg"),
    ("YouTube • Marvel Entertainment", "UCvC4D8onUfXzvjTOM-dBfEA"),
    ("YouTube • ScreenCrush", "UCgMJDy6N7Q2LQQDYr9bCHhA"),
    ("YouTube • New Rockstars", "UC7yRILFFJ2QZCykYmJR8S0A"),
    ("YouTube • New York Jets", "UCROj9vBjc4ZW3AL4Cd_BjHg"),
    ("YouTube • New York Giants", "UCk2FqoG8dN5EAz5ei3bInWw"),
    ("YouTube • Smosh", "UCY30JRSgfhYXA6i6xX1erWg"),
]

SPOILER_RE = re.compile(r"\b(live results|spoiler|winner|wins title|new champion)\b", re.I)
YT_ID_RE = re.compile(r"(?:v=|/embed/|youtu\.be/|/shorts/)([a-zA-Z0-9_-]{11})")


def clean(s):
    if not s:
        return ""
    s = html.unescape(re.sub(r"<[^>]+>", " ", str(s)))
    return re.sub(r"\s+", " ", s).strip()


def parse_ts(v):
    if not v:
        return 0.0
    try:
        dt = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError:
        try:
            dt = parsedate_to_datetime(str(v))
        except Exception:
            return 0.0
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.timestamp()


def http_get(url, timeout=14):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": UA,
            "Accept": "application/atom+xml,application/rss+xml,application/xml,text/xml;q=0.9,*/*;q=0.8",
            "Accept-Encoding": "gzip, deflate",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
        enc = (r.headers.get("Content-Encoding") or "").lower()
        if "gzip" in enc or raw[:2] == b"\x1f\x8b":
            raw = gzip.decompress(raw)
        elif "deflate" in enc:
            try:
                raw = zlib.decompress(raw)
            except zlib.error:
                raw = zlib.decompress(raw, -zlib.MAX_WBITS)
        return r.status, raw


def extract_img(node, ns):
    for tag in ("media:thumbnail", "media:content"):
        el = node.find(tag, ns)
        if el is not None and el.attrib.get("url"):
            return el.attrib["url"]
    enc = node.find("enclosure")
    if enc is not None and enc.attrib.get("url"):
        return enc.attrib["url"]
    blob = (node.findtext("content:encoded", "", ns) or "") + " " + (node.findtext("description", "") or "")
    m = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', blob, re.I)
    return m.group(1) if m else ""


def parse_xml_feed(source, url, cat, limit=14):
    out = []
    try:
        status, raw = http_get(url)
        text = raw.decode("utf-8", errors="replace").lstrip("\ufeff \t\r\n")
        # Strip stray control chars that break ElementTree
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
        root = ET.fromstring(text)
    except Exception as e:
        print(f"[ERR] {source} ({url}): {e}")
        return out, 0

    ns = {
        "atom": "http://www.w3.org/2005/Atom",
        "yt": "http://www.youtube.com/xml/schemas/2015",
        "media": "http://search.yahoo.com/mrss/",
        "content": "http://purl.org/rss/1.0/modules/content/",
    }

    entries = root.findall(".//atom:entry", ns)
    if entries:
        for e in entries[:limit]:
            title = clean(e.findtext("atom:title", "", ns))
            lnk = e.find("atom:link", ns)
            link = lnk.attrib.get("href", "") if lnk is not None else ""
            pub = (e.findtext("atom:published", "", ns) or e.findtext("atom:updated", "", ns) or "").strip()
            vid = (e.findtext("yt:videoId", "", ns) or "").strip()
            if not vid:
                m = YT_ID_RE.search(link)
                vid = m.group(1) if m else ""
            if not title or not link:
                continue
            if vid:
                out.append({
                    "title": title,
                    "link": f"https://www.youtube.com/watch?v={vid}",
                    "source": source,
                    "category": "YouTube",
                    "pubDate": pub,
                    "summary": f"Latest upload from {source.replace('YouTube • ', '')}.",
                    "content": [],
                    "image": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
                    "type": "video",
                    "spoiler": False,
                })
        return out, status

    items = root.findall("./channel/item") or root.findall(".//item")
    for it in items[:limit]:
        title = clean(it.findtext("title", ""))
        link = (it.findtext("link", "") or "").strip()
        pub = (it.findtext("pubDate", "") or "").strip()
        desc = clean(it.findtext("description", ""))
        if not title or not link:
            continue
        out.append({
            "title": title,
            "link": link,
            "source": source,
            "category": cat,
            "pubDate": pub,
            "summary": desc[:190] if desc else f"Latest update via {source}.",
            "content": [desc] if len(desc) > 40 else [],
            "image": extract_img(it, ns),
            "type": "article",
            "spoiler": bool(SPOILER_RE.search(title)),
        })
    return out, status


def main():
    seen = set()
    items = []
    stats = {}
    errors = []

    for source, url, cat in FEEDS:
        got, status = parse_xml_feed(source, url, cat)
        stats[source] = {"count": len(got), "http": status}
        if not got:
            errors.append(f"{source}: HTTP {status}")
        for x in got:
            k = x["title"].lower()
            if k in seen:
                continue
            seen.add(k)
            items.append(x)

    for idx, (source, cid) in enumerate(YT_CHANNELS):
        if idx:
            time.sleep(0.35)
        url = f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}"
        got, status = parse_xml_feed(source, url, "YouTube", limit=6)
        stats[source] = {"count": len(got), "http": status}
        for x in got:
            k = x["link"]
            if k in seen:
                continue
            seen.add(k)
            items.append(x)

    items.sort(key=lambda x: parse_ts(x.get("pubDate")), reverse=True)

    ticker = [
        {"title": x["title"], "link": x["link"], "source": x["source"], "pubDate": x["pubDate"]}
        for x in items if x["type"] == "article"
    ][:20]

    payload = {
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "count": len(items),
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
        "items": items[:200],
    }

    with open("feed.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    print(f"Wrote {len(payload['items'])} items. Errors: {len(errors)}")


if __name__ == "__main__":
    main()
