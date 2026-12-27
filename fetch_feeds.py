#!/usr/bin/env python3
"""Fetch web-wide RSS & YouTube feeds across all desks, auto-discover all future
AEW & WWE ticket sales, sort newest-first, log hourly snapshots, and write feed.json."""

import copy
import datetime as dt
import html
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from email.utils import parsedate_to_datetime
from pathlib import Path

OUT_FILE = Path("feed.json")
HISTORY_FILE = Path("ticket_history.json")
USER_AGENT = "Mozilla/5.0 (compatible; GrzzerWireBot/4.5)"
TIMEOUT = 15

FEEDS = [
    # --- AEW (Web-Wide + Direct) ---
    {
        "source": "F4WOnline",
        "category": "AEW",
        "type": "article",
        "url": "https://www.f4wonline.com/feed/",
    },
    {
        "source": "AEW Web Wire",
        "category": "AEW",
        "type": "article",
        "url": "https://news.google.com/rss/search?q=(AEW+OR+%22All+Elite+Wrestling%22)+when:2d&hl=en-US&gl=US&ceid=US:en",
    },
    {
        "source": "PWInsider / Fightful",
        "category": "AEW",
        "type": "article",
        "url": "https://news.google.com/rss/search?q=AEW+(site:pwinsider.com+OR+site:fightful.com+OR+site:ringsidenews.com+OR+site:wrestlinginc.com)&hl=en-US&gl=US&ceid=US:en",
    },
    # --- WWE (Web-Wide + Direct) ---
    {
        "source": "WWE Web Wire",
        "category": "WWE",
        "type": "article",
        "url": "https://news.google.com/rss/search?q=WWE+(news+OR+rumors+OR+Raw+OR+SmackDown+OR+NXT)+when:2d&hl=en-US&gl=US&ceid=US:en",
    },
    {
        "source": "PWInsider / Fightful",
        "category": "WWE",
        "type": "article",
        "url": "https://news.google.com/rss/search?q=WWE+(site:pwinsider.com+OR+site:fightful.com+OR+site:ringsidenews.com+OR+site:wrestlinginc.com)&hl=en-US&gl=US&ceid=US:en",
    },
    {
        "source": "Cageside Seats",
        "category": "WWE",
        "type": "article",
        "url": "https://www.cagesideseats.com/rss/current",
    },
    {
        "source": "F4WOnline",
        "category": "WWE",
        "type": "article",
        "url": "https://news.google.com/rss/search?q=site:f4wonline.com+WWE&hl=en-US&gl=US&ceid=US:en",
    },
    # --- Dedicated Ticket Sales Wire (All Future AEW & WWE Events) ---
    {
        "source": "WrestleTix Wire",
        "category": "Business",
        "type": "article",
        "url": "https://news.google.com/rss/search?q=(AEW+OR+WWE)+(WrestleTix+OR+%22tickets+distributed%22+OR+%22tickets+sold%22+OR+%22ticket+sales%22)+when:14d&hl=en-US&gl=US&ceid=US:en",
    },
    # --- NY Jets (Web-Wide + Beat Outlets) ---
    {
        "source": "Jets Web Wire",
        "category": "Jets",
        "type": "article",
        "url": "https://news.google.com/rss/search?q=%22New+York+Jets%22+(news+OR+rumors+OR+injury+OR+roster+OR+odds)+when:2d&hl=en-US&gl=US&ceid=US:en",
    },
    {
        "source": "Jets Beat / SNY / Post",
        "category": "Jets",
        "type": "article",
        "url": "https://news.google.com/rss/search?q=Jets+(site:jetsxfactor.com+OR+site:ganggreennation.com+OR+site:sny.tv+OR+site:nypost.com)&hl=en-US&gl=US&ceid=US:en",
    },
    # --- NY Giants (Web-Wide + Beat Outlets) ---
    {
        "source": "Giants Web Wire",
        "category": "Giants",
        "type": "article",
        "url": "https://news.google.com/rss/search?q=%22New+York+Giants%22+(news+OR+rumors+OR+injury+OR+roster+OR+odds)+when:2d&hl=en-US&gl=US&ceid=US:en",
    },
    {
        "source": "Giants Beat / SNY / Post",
        "category": "Giants",
        "type": "article",
        "url": "https://news.google.com/rss/search?q=Giants+(site:bigblueview.com+OR+site:giantswire.usatoday.com+OR+site:sny.tv+OR+site:nypost.com)&hl=en-US&gl=US&ceid=US:en",
    },
    # --- Marvel / MCU (Web-Wide + Trades) ---
    {
        "source": "Marvel Web Wire",
        "category": "Marvel",
        "type": "article",
        "url": "https://news.google.com/rss/search?q=(Marvel+OR+MCU+OR+%22Avengers+Doomsday%22+OR+%22Secret+Wars%22)+when:3d&hl=en-US&gl=US&ceid=US:en",
    },
    {
        "source": "Marvel Trades & Comics",
        "category": "Marvel",
        "type": "article",
        "url": "https://news.google.com/rss/search?q=(Marvel+OR+MCU+OR+Omnibus)+(site:variety.com+OR+site:deadline.com+OR+site:hollywoodreporter.com+OR+site:ign.com+OR+site:comicbook.com)&hl=en-US&gl=US&ceid=US:en",
    },
    # --- WRESTLING BUSINESS (Major + Independent) ---
    {
        "source": "Wrestlenomics",
        "category": "Business",
        "type": "article",
        "url": "https://wrestlenomics.com/feed/",
    },
    {
        "source": "Pro Wrestling Biz",
        "category": "Business",
        "type": "article",
        "url": (
            "https://news.google.com/rss/search?q="
            "(AEW+OR+WWE+OR+TKO)+"
            "(%22media+rights%22+OR+valuation+OR+ratings+OR+WBD+OR+Skydance+OR+Netflix+OR+%22ticket+sales%22+OR+gate+OR+revenue)"
            "&hl=en-US&gl=US&ceid=US:en"
        ),
    },
    {
        "source": "Contracts & Gates",
        "category": "Business",
        "type": "article",
        "url": (
            "https://news.google.com/rss/search?q="
            "(AEW+OR+WWE)+"
            "(contract+OR+expiration+OR+attendance+OR+WrestleTix+OR+%22TV+ratings%22)"
            "&hl=en-US&gl=US&ceid=US:en"
        ),
    },
    {
        "source": "Indie Biz Wire",
        "category": "Business",
        "type": "article",
        "url": (
            "https://news.google.com/rss/search?q="
            "(GCW+OR+%22Game+Changer+Wrestling%22+OR+ROH+OR+TNA+OR+MLW+OR+NJPW+OR+CMLL)+"
            "(business+OR+rights+OR+deal+OR+streaming+OR+Triller+OR+%22ticket+sales%22+OR+sellout+OR+gate+OR+venue+OR+attendance+OR+contract+OR+partnership)"
            "&hl=en-US&gl=US&ceid=US:en"
        ),
    },
    {
        "source": "Collective & Indie Week",
        "category": "Business",
        "type": "article",
        "url": (
            "https://news.google.com/rss/search?q="
            "(%22The+Collective%22+OR+%22Spring+Break%22+OR+DEFY+OR+%22Maple+Leaf+Pro%22+OR+Kitsune)+"
            "(wrestling+AND+(tickets+OR+sellout+OR+venue+OR+streaming+OR+Triller+OR+deal))"
            "&hl=en-US&gl=US&ceid=US:en"
        ),
    },
    # --- YouTube Channels ---
    {
        "source": "YouTube • AEW Wrestling",
        "category": "AEW",
        "type": "video",
        "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCFN4JkGP_bVhAdBsoV9xftA",
    },
    {
        "source": "YouTube • WWE",
        "category": "WWE",
        "type": "video",
        "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCJ5v_MCY6GNUBTO8-D3XoAg",
    },
    {
        "source": "YouTube • Marvel Entertainment",
        "category": "Marvel",
        "type": "video",
        "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCvC4D8onUfXzvjTOM-dBfEA",
    },
    {
        "source": "YouTube • Smosh",
        "category": "YouTube",
        "type": "video",
        "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCY30JRSgfhYXA6i6xX1erWg",
    },
    {
        "source": "YouTube • NY Jets",
        "category": "Jets",
        "type": "video",
        "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCROj9vBjc4ZW3AL4cd_BjHg",
    },
    {
        "source": "YouTube • NY Jets 2",
        "category": "Jets",
        "type": "video",
        "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCL_OEjsHTwsHK6WKWs7s7Uw",
    },
    {
        "source": "YouTube • NY Giants",
        "category": "Giants",
        "type": "video",
        "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCk2FqoG8dN5EAz5WU3A0D7A",
    },
    {
        "source": "YouTube • Wrestlenomics",
        "category": "Business",
        "type": "video",
        "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCD_WfonwdEwz91hcv3Mhsog",
    },
    {
        "source": "YouTube • POST Wrestling",
        "category": "Business",
        "type": "video",
        "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UChHKLv3oQQT4hwWtZjXbfyg",
    },
]

TAG_RE = re.compile(r"<[^>]+>")
IMG_RE = re.compile(r'<img[^>]+src=["\']([^"\']+)["\']', re.I)

TREND_KEYWORDS = [
    ("Revolution", r"\brevolution\b"),
    ("WrestleMania", r"\bwrestlemania\b"),
    ("WBD / Skydance", r"\b(?:wbd|warner|skydance)\b"),
    ("TKO / Netflix", r"\b(?:tko|netflix)\b"),
    ("Ratings", r"\b(?:ratings?|viewers?|demo)\b"),
    ("Tickets / Gate", r"\b(?:wrestletix|ticket|gate|sellout|attendance)\b"),
    ("GCW / Indie", r"\b(?:gcw|triller|collective|roh|tna|njpw|cmll)\b"),
    ("Doomsday / MCU", r"\b(?:doomsday|avengers|secret wars|mcu)\b"),
    ("Jets", r"\bjets\b"),
    ("Giants", r"\bgiants\b"),
    ("Contracts", r"\b(?:contract|expir\w*|re-sign\w*)\b"),
]

# Pre-seeded upcoming AEW & WWE slate (updated automatically if RSS reports live counts)
DEFAULT_TICKET_EVENTS = [
    {
        "id": "rev2027",
        "promo": "AEW",
        "label": "AEW Rev",
        "event": "AEW Revolution 2027 • SoFi Stadium",
        "date": "Apr 10, 2027",
        "distributed": "17,643",
        "setup": "25,358",
        "available": "7,715",
        "getIn": "$78.95",
        "delta": "+699",
    },
    {
        "id": "wm43",
        "promo": "WWE",
        "label": "WM 43",
        "event": "WWE WrestleMania 43 • Night One",
        "date": "Apr 10, 2027",
        "distributed": "—",
        "setup": "—",
        "available": "—",
        "getIn": "—",
        "delta": "Tracking",
    },
    {
        "id": "royalrumble2027",
        "promo": "WWE",
        "label": "Rumble 27",
        "event": "WWE Royal Rumble 2027",
        "date": "Jan 2027",
        "distributed": "—",
        "setup": "—",
        "available": "—",
        "getIn": "—",
        "delta": "Tracking",
    },
    {
        "id": "chamber2027",
        "promo": "WWE",
        "label": "Chamber 27",
        "event": "WWE Elimination Chamber 2027",
        "date": "Early 2027",
        "distributed": "—",
        "setup": "—",
        "available": "—",
        "getIn": "—",
        "delta": "Tracking",
    },
    {
        "id": "dynasty2027",
        "promo": "AEW",
        "label": "Dynasty 27",
        "event": "AEW Dynasty 2027",
        "date": "Spring 2027",
        "distributed": "—",
        "setup": "—",
        "available": "—",
        "getIn": "—",
        "delta": "Tracking",
    },
    {
        "id": "don2027",
        "promo": "AEW",
        "label": "DoN 27",
        "event": "AEW Double or Nothing 2027",
        "date": "May 2027",
        "distributed": "—",
        "setup": "—",
        "available": "—",
        "getIn": "—",
        "delta": "Tracking",
    },
    {
        "id": "summerslam2027",
        "promo": "WWE",
        "label": "S'Slam 27",
        "event": "WWE SummerSlam 2027",
        "date": "Aug 2027",
        "distributed": "—",
        "setup": "—",
        "available": "—",
        "getIn": "—",
        "delta": "Tracking",
    },
    {
        "id": "allin2027",
        "promo": "AEW",
        "label": "All In 27",
        "event": "AEW All In 2027",
        "date": "Late 2027",
        "distributed": "—",
        "setup": "—",
        "available": "—",
        "getIn": "—",
        "delta": "Tracking",
    },
]

KNOWN_EVENTS = [
    ("rev2027", "AEW", "AEW Rev", "AEW Revolution 2027 • SoFi Stadium", "Apr 10, 2027", r"revolution.*(?:sofi|2027|inglewood)|aew\s+revolution"),
    ("wm43", "WWE", "WM 43", "WWE WrestleMania 43 • Night One", "Apr 10, 2027", r"wrestlemania\s*43"),
    ("royalrumble2027", "WWE", "Rumble 27", "WWE Royal Rumble 2027", "Jan 2027", r"royal\s+rumble"),
    ("chamber2027", "WWE", "Chamber 27", "WWE Elimination Chamber 2027", "Early 2027", r"elimination\s+chamber"),
    ("dynasty2027", "AEW", "Dynasty 27", "AEW Dynasty 2027", "Spring 2027", r"aew\s+dynasty"),
    ("don2027", "AEW", "DoN 27", "AEW Double or Nothing 2027", "May 2027", r"double\s+or\s+nothing"),
    ("summerslam2027", "WWE", "S'Slam 27", "WWE SummerSlam 2027", "Aug 2027", r"summerslam"),
    ("allin2027", "AEW", "All In 27", "AEW All In 2027", "Late 2027", r"aew\s+all\s+in"),
    ("survivorseries2027", "WWE", "Survivor 27", "WWE Survivor Series 2027", "Nov 2027", r"survivor\s+series"),
    ("fullgear2027", "AEW", "Full Gear 27", "AEW Full Gear 2027", "Fall 2027", r"full\s+gear"),
]


def merge_default_tickets(prev_events: list[dict]) -> list[dict]:
    by_id = {ev["id"]: ev for ev in prev_events}
    merged = list(prev_events)
    for d in DEFAULT_TICKET_EVENTS:
        if d["id"] not in by_id:
            merged.append(copy.deepcopy(d))
            by_id[d["id"]] = merged[-1]
    return merged


def load_previous_tickets() -> list[dict]:
    if OUT_FILE.exists():
        try:
            old = json.loads(OUT_FILE.read_text(encoding="utf-8"))
            if isinstance(old.get("ticketEvents"), list) and old["ticketEvents"]:
                return merge_default_tickets(old["ticketEvents"])
        except Exception:
            pass
    return copy.deepcopy(DEFAULT_TICKET_EVENTS)


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:32]


def short_label(promo: str, title: str) -> str:
    clean = re.sub(r"\s*[-–|].*$", "", title)
    clean = re.sub(r"(?i)\b(?:wrestletix|ticket(?:s|ing)?|update|sales|distributed|report|for|sold|out)\b", "", clean)
    clean = re.sub(r"\s+", " ", clean).strip()
    return (clean[:14].rstrip() if len(clean) > 14 else clean) or promo


def parse_count_token(num_str: str, suffix: str | None) -> int:
    val = float(num_str.replace(",", ""))
    if suffix and suffix.lower() == "k":
        val *= 1000
    return int(round(val))


def parse_ticket_updates(all_items: list[dict], events: list[dict]) -> list[dict]:
    dist_patterns = [
        re.compile(r"(?:tickets?\s+)?(?:distributed|sold|out)[:\s]+([\d,]+(?:\.\d+)?)\s*(k)?", re.I),
        re.compile(r"([\d,]+(?:\.\d+)?)\s*(k)?\s+tickets?\s+(?:distributed|sold|out)", re.I),
    ]
    setup_pat = re.compile(r"(?:current\s+)?setup[:\s]+([\d,]+(?:\.\d+)?)\s*(k)?", re.I)
    avail_pat = re.compile(r"available(?:\s+tickets)?[:\s]+([\d,]+(?:\.\d+)?)\s*(k)?", re.I)
    getin_pat = re.compile(r"(?:cheapest|get[- ]in|from)[^$]{0,20}(\$[\d,]+(?:\.\d{2})?)", re.I)

    by_id = {ev["id"]: ev for ev in events}

    for item in all_items:
        title = item.get("title", "")
        content_blob = " ".join(item.get("content") or [])
        blob = f"{title} {item.get('summary', '')} {content_blob}"
        if not re.search(r"\b(AEW|WWE)\b", blob, re.I):
            continue

        new_dist = None
        for pat in dist_patterns:
            m = pat.search(blob)
            if m:
                candidate = parse_count_token(m.group(1), m.group(2))
                if candidate >= 500:
                    new_dist = candidate
                    break
        if new_dist is None:
            continue

        matched_ev = None
        for ev_id, promo, label, name, date_str, regex in KNOWN_EVENTS:
            if re.search(regex, blob, re.I):
                if ev_id not in by_id:
                    ev = {
                        "id": ev_id,
                        "promo": promo,
                        "label": label,
                        "event": name,
                        "date": date_str,
                        "distributed": f"{new_dist:,}",
                        "setup": "—",
                        "available": "—",
                        "getIn": "—",
                        "delta": "New",
                    }
                    events.append(ev)
                    by_id[ev_id] = ev
                matched_ev = by_id[ev_id]
                break

        if matched_ev is None:
            promo = "AEW" if re.search(r"\bAEW\b", title, re.I) else "WWE"
            ev_id = slugify(f"{promo}-{short_label(promo, title)}")
            if ev_id not in by_id:
                ev = {
                    "id": ev_id,
                    "promo": promo,
                    "label": short_label(promo, title),
                    "event": re.sub(r"\s*[-–|]\s*[^-–|]+$", "", title)[:64],
                    "date": "Upcoming",
                    "distributed": f"{new_dist:,}",
                    "setup": "—",
                    "available": "—",
                    "getIn": "—",
                    "delta": "New",
                }
                events.append(ev)
                by_id[ev_id] = ev
            matched_ev = by_id[ev_id]

        old_dist_str = str(matched_ev.get("distributed", "")).replace(",", "")
        if old_dist_str.isdigit() and new_dist != int(old_dist_str):
            diff = new_dist - int(old_dist_str)
            matched_ev["delta"] = f"+{diff:,}" if diff > 0 else f"{diff:,}"
        matched_ev["distributed"] = f"{new_dist:,}"

        m_setup = setup_pat.search(blob)
        if m_setup:
            matched_ev["setup"] = f"{parse_count_token(m_setup.group(1), m_setup.group(2)):,}"
        m_avail = avail_pat.search(blob)
        if m_avail:
            matched_ev["available"] = f"{parse_count_token(m_avail.group(1), m_avail.group(2)):,}"
        m_getin = getin_pat.search(blob)
        if m_getin:
            matched_ev["getIn"] = m_getin.group(1)

    return events[:16]


def update_ticket_history(events: list[dict]) -> dict[str, list[dict]]:
    history: dict[str, list[dict]] = {}
    if HISTORY_FILE.exists():
        try:
            history = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        except Exception:
            history = {}

    now_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    for ev in events:
        dist_raw = str(ev.get("distributed", "")).replace(",", "")
        if not dist_raw.isdigit():
            continue
        dist_val = int(dist_raw)
        series = history.setdefault(ev["id"], [])
        if not series or series[-1].get("t", "")[:13] != now_iso[:13] or series[-1].get("v") != dist_val:
            series.append({"t": now_iso, "v": dist_val})
        history[ev["id"]] = series[-48:]

    HISTORY_FILE.write_text(json.dumps(history, indent=2), encoding="utf-8")
    return history


def compute_trending(all_items: list[dict]) -> list[dict]:
    articles = [x for x in all_items if x["type"] == "article"]
    results = []
    for label, regex in TREND_KEYWORDS:
        pat = re.compile(regex, re.I)
        count = sum(1 for a in articles if pat.search(f"{a.get('title', '')} {a.get('summary', '')}"))
        if count >= 2:
            query_term = label.split("/")[0].strip()
            results.append({"label": label, "query": query_term, "count": count})
    results.sort(key=lambda x: x["count"], reverse=True)
    return results[:7]


def clean_text(raw: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(TAG_RE.sub(" ", raw or ""))).strip()


def extract_paragraphs(raw_html: str, max_chars: int = 1500) -> list[str]:
    if not raw_html:
        return []
    spaced = re.sub(r"</?(?:p|div|br|li|h[1-6]|blockquote)[^>]*>", "\n", raw_html, flags=re.I)
    text = html.unescape(TAG_RE.sub(" ", spaced))
    paras = [re.sub(r"\s+", " ", p).strip() for p in text.splitlines()]
    paras = [p for p in paras if len(p) > 25]

    out: list[str] = []
    total = 0
    for p in paras:
        if total + len(p) > max_chars and out:
            remaining = max_chars - total
            if remaining > 80:
                out.append(p[:remaining].rsplit(" ", 1)[0] + "…")
            break
        out.append(p)
        total += len(p) + 1
    return out


def fetch_xml(url: str) -> ET.Element:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        data = resp.read()
    return ET.fromstring(data)


def local_name(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def extract_image(item: ET.Element, raw_html: str) -> str:
    for el in item.iter():
        ln = local_name(el.tag)
        if ln in ("thumbnail", "content", "enclosure"):
            url = el.attrib.get("url", "")
            if url and not url.endswith(".mp3"):
                return url
    m = IMG_RE.search(raw_html or "")
    return m.group(1) if m else ""


def parse_feed(cfg: dict, limit: int = 12) -> list[dict]:
    items = []
    root = fetch_xml(cfg["url"])

    if local_name(root.tag) == "feed":
        entries = [el for el in root if local_name(el.tag) == "entry"]
        for entry in entries[:limit]:
            title = link = pub = summary = image = ""
            for el in entry:
                ln = local_name(el.tag)
                if ln == "title":
                    title = clean_text(el.text or "")
                elif ln == "link" and el.attrib.get("href"):
                    link = el.attrib["href"]
                elif ln in ("published", "updated") and not pub:
                    pub = (el.text or "").strip()
                elif ln == "group":
                    for sub in el:
                        sln = local_name(sub.tag)
                        if sln == "description":
                            summary = clean_text(sub.text or "")[:240]
                        elif sln == "thumbnail" and sub.attrib.get("url"):
                            image = sub.attrib["url"]
            if title and link:
                items.append({
                    "title": title,
                    "link": link,
                    "source": cfg["source"],
                    "category": cfg["category"],
                    "pubDate": pub or dt.datetime.now(dt.timezone.utc).isoformat(),
                    "summary": summary,
                    "content": [summary] if summary else [],
                    "image": image,
                    "type": cfg["type"],
                    "spoiler": False,
                })
        return items

    channel_items = [el for el in root.iter() if local_name(el.tag) == "item"]
    for it in channel_items[:limit]:
        title = link = pub = desc_html = encoded_html = ""
        for el in it:
            ln = local_name(el.tag)
            if ln == "title":
                title = clean_text(el.text or "")
            elif ln == "link":
                link = (el.text or "").strip()
            elif ln == "pubDate":
                pub = (el.text or "").strip()
            elif ln == "description" and not desc_html:
                desc_html = el.text or ""
            elif ln == "encoded" and not encoded_html:
                encoded_html = el.text or ""
        if not title or not link:
            continue
        rich_html = encoded_html or desc_html
        paras = extract_paragraphs(rich_html, max_chars=1500)
        summary = " ".join(paras)[:320] if paras else clean_text(desc_html)[:320]
        image = extract_image(it, rich_html)
        items.append({
            "title": title,
            "link": link,
            "source": cfg["source"],
            "category": cfg["category"],
            "pubDate": pub or dt.datetime.now(dt.timezone.utc).isoformat(),
            "summary": summary,
            "content": paras or ([summary] if summary else []),
            "image": image,
            "type": cfg["type"],
            "spoiler": False,
        })
    return items


def sort_key(item: dict) -> float:
    raw = item.get("pubDate", "")
    try:
        return parsedate_to_datetime(raw).timestamp()
    except Exception:
        try:
            return dt.datetime.fromisoformat(raw.replace("Z", "+00:00")).timestamp()
        except Exception:
            return 0.0


def write_summary(health_rows: list[str], total: int, ticket_events: list[dict]) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_path:
        return
    tix_lines = [
        f"- **{ev['label']}**: {ev['distributed']} dist ({ev['delta']}) | Setup: {ev['setup']} | Avail: {ev['available']} | Get-in: {ev['getIn']}"
        for ev in ticket_events
    ]
    lines = [
        "### Grzzer Wire v4.5 Hourly Feed & Ticket Sync",
        f"Total unique items written: **{total}**",
        "",
        "#### Ticket Tracker (All Future AEW & WWE Events)",
        *tix_lines,
        "",
        "| Source | Category | Status | Items |",
        "| :--- | :--- | :--- | :---: |",
        *health_rows,
        "",
    ]
    with open(summary_path, "a", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main() -> None:
    seen_titles: set[str] = set()
    all_items: list[dict] = []
    health_rows: list[str] = []

    for cfg in FEEDS:
        try:
            fetched = parse_feed(cfg, limit=12)
            print(f"[OK] {cfg['source']} ({cfg['category']}): {len(fetched)} items")
            health_rows.append(f"| {cfg['source']} | {cfg['category']} | OK | {len(fetched)} |")
            for item in fetched:
                key = item["title"].lower().strip()
                if key in seen_titles:
                    continue
                seen_titles.add(key)
                all_items.append(item)
        except Exception as exc:
            print(f"[WARN] {cfg['source']} failed: {exc}")
            health_rows.append(f"| {cfg['source']} | {cfg['category']} | WARN | 0 |")

    all_items.sort(key=sort_key, reverse=True)

    counts_by_cat = dict(Counter(x["category"] for x in all_items if x["type"] == "article"))
    ticket_events = parse_ticket_updates(all_items, load_previous_tickets())
    ticket_history = update_ticket_history(ticket_events)
    trending = compute_trending(all_items)

    output = {
        "updatedAt": dt.datetime.now(dt.timezone.utc).isoformat(),
        "countsByCategory": counts_by_cat,
        "trending": trending,
        "ticketBanner": ticket_events[0],
        "ticketEvents": ticket_events,
        "ticketHistory": ticket_history,
        "ticker": [
            {"title": x["title"], "link": x["link"]}
            for x in all_items
            if x["type"] == "article"
        ][:16],
        "items": all_items,
    }

    OUT_FILE.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")
    write_summary(health_rows, len(all_items), ticket_events)
    print(f"Wrote {len(all_items)} unique items to {OUT_FILE}")


if __name__ == "__main__":
    main()
