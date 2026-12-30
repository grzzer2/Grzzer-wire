#!/usr/bin/env python3
"""Grzzer Wire v5.7 — Fetch web-wide RSS & YouTube feeds, auto-reclassify
mixed wrestling/gaming feeds (AEW/WWE/NFL/Marvel/Gaming), filter out
casino/gambling/sportsbook noise, scope ticket counts per event, follow
direct article links for full WrestleTix counts, log hourly snapshots,
and write feed.json."""

import copy
import datetime as dt
import html
import json
import os
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from email.utils import parsedate_to_datetime
from pathlib import Path

OUT_FILE = Path("feed.json")
HISTORY_FILE = Path("ticket_history.json")
SOCIAL_FALLBACK_FILE = Path("social_posts.json")
OVERRIDE_FILE = Path("tickets_override.json")
USER_AGENT = "Mozilla/5.0 (compatible; GrzzerWireBot/5.7)"
TIMEOUT = 15

# Optional RSS/Atom bridge feeds for the X Timeline rail card.
SOCIAL_FEEDS: list[dict] = []

FEEDS = [
    # --- AEW (Direct + Web-Wide) ---
    {"source": "F4WOnline", "category": "AEW", "type": "article", "url": "https://www.f4wonline.com/feed/"},
    {"source": "411MANIA", "category": "AEW", "type": "article", "url": "https://411mania.com/feed/"},
    {"source": "AEW Web Wire", "category": "AEW", "type": "article", "url": "https://news.google.com/rss/search?q=(AEW+OR+%22All+Elite+Wrestling%22+OR+%22AEW+Dynamite%22+OR+%22AEW+Collision%22+OR+%22AEW+Rampage%22+OR+%22Ring+of+Honor%22)+when:2d&hl=en-US&gl=US&ceid=US:en"},
    {"source": "PWInsider / Fightful", "category": "AEW", "type": "article", "url": "https://news.google.com/rss/search?q=AEW+(site:pwinsider.com+OR+site:fightful.com+OR+site:ringsidenews.com+OR+site:wrestlinginc.com)&hl=en-US&gl=US&ceid=US:en"},
    # --- WWE (Direct + Web-Wide) ---
    {"source": "Cageside Seats", "category": "WWE", "type": "article", "url": "https://www.cagesideseats.com/rss/current"},
    {"source": "Ringside News", "category": "WWE", "type": "article", "url": "https://www.ringsidenews.com/wwe-news/feed/"},
    {"source": "WWE Web Wire", "category": "WWE", "type": "article", "url": "https://news.google.com/rss/search?q=WWE+(news+OR+rumors+OR+Raw+OR+SmackDown+OR+NXT+OR+PLE)+when:2d&hl=en-US&gl=US&ceid=US:en"},
    {"source": "PWInsider / Fightful", "category": "WWE", "type": "article", "url": "https://news.google.com/rss/search?q=WWE+(site:pwinsider.com+OR+site:fightful.com+OR+site:ringsidenews.com+OR+site:wrestlinginc.com)&hl=en-US&gl=US&ceid=US:en"},
    {"source": "F4WOnline", "category": "WWE", "type": "article", "url": "https://news.google.com/rss/search?q=site:f4wonline.com+WWE&hl=en-US&gl=US&ceid=US:en"},
    # --- Dedicated Ticket Sales Wire ---
    {"source": "WrestleTix Wire", "category": "Business", "type": "article", "url": "https://news.google.com/rss/search?q=(AEW+OR+WWE+OR+WrestleTix)+(tickets+OR+distributed+OR+attendance+OR+sellout+OR+gate)+when:30d&hl=en-US&gl=US&ceid=US:en"},
    # --- NY Jets ---
    {"source": "Jets Web Wire", "category": "Jets", "type": "article", "url": "https://news.google.com/rss/search?q=%22New+York+Jets%22+(news+OR+rumors+OR+injury+OR+roster+OR+odds)+when:2d&hl=en-US&gl=US&ceid=US:en"},
    {"source": "Jets Beat / SNY / Post", "category": "Jets", "type": "article", "url": "https://news.google.com/rss/search?q=Jets+(site:jetsxfactor.com+OR+site:ganggreennation.com+OR+site:sny.tv+OR+site:nypost.com)&hl=en-US&gl=US&ceid=US:en"},
    # --- NY Giants ---
    {"source": "Giants Web Wire", "category": "Giants", "type": "article", "url": "https://news.google.com/rss/search?q=%22New+York+Giants%22+(news+OR+rumors+OR+injury+OR+roster+OR+odds)+when:2d&hl=en-US&gl=US&ceid=US:en"},
    {"source": "Giants Beat / SNY / Post", "category": "Giants", "type": "article", "url": "https://news.google.com/rss/search?q=Giants+(site:bigblueview.com+OR+site:giantswire.usatoday.com+OR+site:sny.tv+OR+site:nypost.com)&hl=en-US&gl=US&ceid=US:en"},
    # --- Marvel / MCU ---
    {"source": "Marvel Web Wire", "category": "Marvel", "type": "article", "url": "https://news.google.com/rss/search?q=(Marvel+OR+MCU+OR+%22Avengers+Doomsday%22+OR+%22Secret+Wars%22)+when:3d&hl=en-US&gl=US&ceid=US:en"},
    {"source": "Marvel Trades & Comics", "category": "Marvel", "type": "article", "url": "https://news.google.com/rss/search?q=(Marvel+OR+MCU+OR+Omnibus)+(site:variety.com+OR+site:deadline.com+OR+site:hollywoodreporter.com+OR+site:ign.com+OR+site:comicbook.com)&hl=en-US&gl=US&ceid=US:en"},
    # --- Gaming & Gaming Hardware (No Casino / Gambling / Sportsbook) ---
    {"source": "Gaming Web Wire", "category": "Gaming", "type": "article", "url": "https://news.google.com/rss/search?q=(%22video+games%22+OR+%22Grand+Theft+Auto%22+OR+%22World+of+Warcraft%22+OR+%22Final+Fantasy+XIV%22)+-casino+-gambling+-betting+-sportsbook+-operator+when:3d&hl=en-US&gl=US&ceid=US:en"},
    {"source": "Hardware & Handhelds", "category": "Gaming", "type": "article", "url": "https://news.google.com/rss/search?q=(PS5+OR+PlayStation+OR+%22Steam+Deck%22+OR+GPU+OR+Radeon+OR+GeForce+OR+DLSS+OR+FSR)+(gaming+OR+hardware+OR+patch+OR+driver)+-casino+-gambling+-betting+when:4d&hl=en-US&gl=US&ceid=US:en"},
    {"source": "PC Gamer / IGN / DF", "category": "Gaming", "type": "article", "url": "https://news.google.com/rss/search?q=(site:pcgamer.com+OR+site:eurogamer.net+OR+site:videocardz.com+OR+site:tomshardware.com)+(gaming+OR+GPU+OR+console+OR+handheld)&hl=en-US&gl=US&ceid=US:en"},
    # --- Wrestling Business ---
    {"source": "Wrestlenomics", "category": "Business", "type": "article", "url": "https://wrestlenomics.com/feed/"},
    {"source": "Pro Wrestling Biz", "category": "Business", "type": "article", "url": "https://news.google.com/rss/search?q=(AEW+OR+WWE+OR+TKO)+(%22media+rights%22+OR+valuation+OR+ratings+OR+WBD+OR+Skydance+OR+Netflix+OR+%22ticket+sales%22+OR+gate+OR+revenue)&hl=en-US&gl=US&ceid=US:en"},
    {"source": "Contracts & Gates", "category": "Business", "type": "article", "url": "https://news.google.com/rss/search?q=(AEW+OR+WWE)+(contract+OR+expiration+OR+attendance+OR+WrestleTix+OR+%22TV+ratings%22)&hl=en-US&gl=US&ceid=US:en"},
    {"source": "Indie Biz Wire", "category": "Business", "type": "article", "url": "https://news.google.com/rss/search?q=(GCW+OR+%22Game+Changer+Wrestling%22+OR+ROH+OR+TNA+OR+MLW+OR+NJPW+OR+CMLL)+(business+OR+rights+OR+deal+OR+streaming+OR+Triller+OR+%22ticket+sales%22+OR+sellout+OR+gate+OR+venue+OR+attendance+OR+contract+OR+partnership)&hl=en-US&gl=US&ceid=US:en"},
    {"source": "Collective & Indie Week", "category": "Business", "type": "article", "url": "https://news.google.com/rss/search?q=(%22The+Collective%22+OR+%22Spring+Break%22+OR+DEFY+OR+%22Maple+Leaf+Pro%22+OR+Kitsune)+(wrestling+AND+(tickets+OR+sellout+OR+venue+OR+streaming+OR+Triller+OR+deal))&hl=en-US&gl=US&ceid=US:en"},
    # --- YouTube Channels ---
    {"source": "YouTube • AEW Wrestling", "category": "AEW", "type": "video", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCFN4JkGP_bVhAdBsoV9xftA"},
    {"source": "YouTube • WWE", "category": "WWE", "type": "video", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCJ5v_MCY6GNUBTO8-D3XoAg"},
    {"source": "YouTube • Marvel Entertainment", "category": "Marvel", "type": "video", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCvC4D8onUfXzvjTOM-dBfEA"},
    {"source": "YouTube • ScreenCrush", "category": "Marvel", "type": "video", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCgMJGv4cQl8-q71AyFeFmtg"},
    {"source": "YouTube • New Rockstars", "category": "Marvel", "type": "video", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UC7yRILFFJ2QZCykymr8LPwA"},
    {"source": "YouTube • Digital Foundry", "category": "Gaming", "type": "video", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UC9PBzalIcEQCsiJxDlu6zGw"},
    {"source": "YouTube • Gameranx", "category": "Gaming", "type": "video", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCNvzD7Z-g64bPXxGzaQaaJQ"},
    {"source": "YouTube • Smosh", "category": "YouTube", "type": "video", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCY30JRSgfhYXA6i6xX1erWg"},
    {"source": "YouTube • NY Jets", "category": "Jets", "type": "video", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCROj9vBjc4ZW3AL4cd_BjHg"},
    {"source": "YouTube • NY Jets 2", "category": "Jets", "type": "video", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCL_OEjsHTwsHK6WKWs7s7Uw"},
    {"source": "YouTube • NY Giants", "category": "Giants", "type": "video", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCk2FqoG8dN5EAz5WU3A0D7A"},
    {"source": "YouTube • Wrestlenomics", "category": "Business", "type": "video", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCD_WfonwdEwz91hcv3Mhsog"},
    {"source": "YouTube • POST Wrestling", "category": "Business", "type": "video", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UChHKLv3oQQT4hwWtZjXbfyg"},
]

TAG_RE = re.compile(r"<[^>]+>")
SCRIPT_STYLE_RE = re.compile(r"<(script|style)[^>]*>.*?</\1>", re.I | re.S)
IMG_RE = re.compile(r'<img[^>]+src=["\']([^"\']+)["\']', re.I)

AEW_RE = re.compile(r"\b(?:aew|all elite|dynamite|collision|rampage|ring of honor|roh|tony khan|mjf|swerve|ospreay|okada|mercedes mone|darby|hangman|revolution|dynasty|double or nothing|all in|full gear|worlds end)\b", re.I)
WWE_RE = re.compile(r"\b(?:wwe|raw|smackdown|nxt|wrestlemania|royal rumble|elimination chamber|liv morgan|bayley|rey mysterio|cody rhodes|roman reigns|rhea ripley|gunther|tko|netflix)\b", re.I)
NFL_JETS_RE = re.compile(r"\b(?:ny jets|new york jets|jets)\b", re.I)
NFL_GIANTS_RE = re.compile(r"\b(?:ny giants|new york giants|giants)\b", re.I)
MARVEL_RE = re.compile(r"\b(?:marvel|mcu|avengers|doomsday|secret wars|spider-man|x-men|fantastic four|omnibus)\b", re.I)
GAMING_RE = re.compile(r"\b(?:ps5|playstation|xbox|nintendo|switch|steam deck|bazzite|gpu|rtx|radeon|geforce|dlss|fsr|vram|ssd|frame rate|fps|gta vi|grand theft auto|world of warcraft|final fantasy xiv|rpg|mmorpg|console|handheld|pc gaming)\b", re.I)
GAMING_BLOCK_RE = re.compile(r"\b(?:casino|casinos|gambling|sportsbook|wagering|poker|slots?|jackpot|gaming operator|gaming resort|macau|las vegas strip|draftkings|betmgm|bally bet)\b", re.I)

TREND_KEYWORDS = [
    ("Revolution", r"\brevolution\b"),
    ("WrestleMania", r"\bwrestlemania\b"),
    ("WBD / Skydance", r"\b(?:wbd|warner|skydance)\b"),
    ("TKO / Netflix", r"\b(?:tko|netflix)\b"),
    ("Ratings", r"\b(?:ratings?|viewers?|demo)\b"),
    ("Tickets / Gate", r"\b(?:wrestletix|ticket|gate|sellout|attendance)\b"),
    ("GCW / Indie", r"\b(?:gcw|triller|collective|roh|tna|njpw|cmll)\b"),
    ("Doomsday / MCU", r"\b(?:doomsday|avengers|secret wars|mcu)\b"),
    ("Gaming / HW", r"\b(?:ps5|steam deck|gpu|rtx|radeon|gta|warcraft|final fantasy|console|handheld)\b"),
    ("Jets", r"\bjets\b"),
    ("Giants", r"\bgiants\b"),
    ("Contracts", r"\b(?:contract|expir\w*|re-sign\w*)\b"),
]

# AEW Revolution 2027 is pinned FIRST so it is always the default active tab.
DEFAULT_TICKET_EVENTS = [
    {"id": "rev2027", "promo": "AEW", "label": "AEW Rev", "event": "AEW Revolution 2027 • SoFi Stadium", "date": "2027-04-10T19:00:00-07:00", "query": '"AEW Revolution" 2027', "distributed": "18,021", "setup": "25,358", "available": "7,337", "getIn": "$78.95", "delta": "+378"},
    {"id": "aew-dynasty-27", "promo": "AEW", "label": "Dynasty", "event": "AEW Dynasty • M&S Bank Arena (Liverpool)", "date": "2027-02-07T17:00:00Z", "query": '"AEW Dynasty" Liverpool', "distributed": "—", "setup": "10,297", "available": "—", "getIn": "—", "delta": "Tracking"},
    {"id": "aew-grandslam-uk-27", "promo": "AEW", "label": "Grand Slam", "event": "AEW Grand Slam: London • The O2 Arena", "date": "2027-02-10T19:00:00Z", "query": '"Grand Slam" AEW London', "distributed": "—", "setup": "—", "available": "—", "getIn": "—", "delta": "Tracking"},
    {"id": "aew-don-27", "promo": "AEW", "label": "DoN", "event": "AEW Double or Nothing 2027", "date": "TBA 2027", "query": '"Double or Nothing" AEW 2027', "distributed": "—", "setup": "—", "available": "—", "getIn": "—", "delta": "Tracking"},
    {"id": "aew-allin-27", "promo": "AEW", "label": "All In", "event": "AEW All In 2027", "date": "TBA 2027", "query": '"AEW All In" 2027', "distributed": "—", "setup": "—", "available": "—", "getIn": "—", "delta": "Tracking"},
    {"id": "aew-fullgear-27", "promo": "AEW", "label": "Full Gear", "event": "AEW Full Gear 2027", "date": "TBA 2027", "query": '"AEW Full Gear" 2027', "distributed": "—", "setup": "—", "available": "—", "getIn": "—", "delta": "Tracking"},
    {"id": "aew-worldsend-27", "promo": "AEW", "label": "Worlds End", "event": "AEW Worlds End 2027", "date": "TBA 2027", "query": '"Worlds End" AEW 2027', "distributed": "—", "setup": "—", "available": "—", "getIn": "—", "delta": "Tracking"},
    {"id": "aew-dynamite", "promo": "AEW", "label": "Dynamite", "event": "AEW Dynamite (Weekly TV / Specials)", "date": "Wednesdays", "query": '"AEW Dynamite" tickets', "distributed": "—", "setup": "—", "available": "—", "getIn": "—", "delta": "Tracking"},
    {"id": "aew-collision", "promo": "AEW", "label": "Collision", "event": "AEW Collision (Weekly TV / Specials)", "date": "Saturdays", "query": '"AEW Collision" tickets', "distributed": "—", "setup": "—", "available": "—", "getIn": "—", "delta": "Tracking"},
    {"id": "aew-roh", "promo": "AEW", "label": "ROH", "event": "Ring of Honor (Weekly / HonorClub)", "date": "Weekly", "query": '"Ring of Honor" tickets', "distributed": "—", "setup": "—", "available": "—", "getIn": "—", "delta": "Tracking"},
    {"id": "aew-shockwave", "promo": "AEW", "label": "Shockwave", "event": "AEW Shockwave", "date": "TBA", "query": '"AEW Shockwave" tickets', "distributed": "—", "setup": "—", "available": "—", "getIn": "—", "delta": "Tracking"},
    {"id": "wwe-rumble-27", "promo": "WWE", "label": "Rumble", "event": "WWE Royal Rumble • State Farm Stadium", "date": "2027-02-06T15:30:00-07:00", "query": '"Royal Rumble" 2027 tickets', "distributed": "—", "setup": "—", "available": "—", "getIn": "—", "delta": "Tracking"},
    {"id": "wwe-chamber-27", "promo": "WWE", "label": "Chamber", "event": "WWE Elimination Chamber • Bell Centre", "date": "2027-02-27T19:00:00-05:00", "query": '"Elimination Chamber" 2027 tickets', "distributed": "—", "setup": "—", "available": "—", "getIn": "—", "delta": "Tracking"},
    {"id": "wwe-snme-27", "promo": "WWE", "label": "SNME", "event": "Saturday Night's Main Event • Orlando", "date": "2027-03-06T19:00:00-05:00", "query": '"Saturday Night\'s Main Event" 2027 tickets', "distributed": "—", "setup": "—", "available": "—", "getIn": "—", "delta": "Tracking"},
    {"id": "wm43", "promo": "WWE", "label": "WM 43", "event": "WWE WrestleMania 43 • Riyadh", "date": "2027-04-10T19:00:00+03:00", "query": '"WrestleMania 43" tickets', "distributed": "—", "setup": "—", "available": "—", "getIn": "—", "delta": "Tracking"},
    {"id": "nxt-stand-27", "promo": "WWE", "label": "Stand&Del", "event": "NXT Stand & Deliver • MSG Infosys Theater", "date": "Apr 2027", "query": '"Stand & Deliver" NXT 2027 tickets', "distributed": "—", "setup": "—", "available": "—", "getIn": "—", "delta": "Tracking"},
    {"id": "wwe-mexico-27", "promo": "WWE", "label": "Mexico", "event": "WWE in Mexico City • Estadio Banorte", "date": "2027-06-12T19:00:00-06:00", "query": 'WWE "Mexico City" 2027 tickets', "distributed": "—", "setup": "—", "available": "—", "getIn": "—", "delta": "Tracking"},
    {"id": "wwe-mitb-27", "promo": "WWE", "label": "MITB", "event": "WWE Money in the Bank 2027", "date": "TBA 2027", "query": '"Money in the Bank" WWE 2027 tickets', "distributed": "—", "setup": "—", "available": "—", "getIn": "—", "delta": "Tracking"},
    {"id": "wwe-summerslam-27", "promo": "WWE", "label": "S'Slam", "event": "WWE SummerSlam 2027", "date": "TBA 2027", "query": '"SummerSlam" WWE 2027 tickets', "distributed": "—", "setup": "—", "available": "—", "getIn": "—", "delta": "Tracking"},
    {"id": "wwe-survivor-27", "promo": "WWE", "label": "Survivor", "event": "WWE Survivor Series 2027", "date": "TBA 2027", "query": '"Survivor Series" WWE 2027 tickets', "distributed": "—", "setup": "—", "available": "—", "getIn": "—", "delta": "Tracking"},
    {"id": "wwe-raw", "promo": "WWE", "label": "Raw", "event": "WWE Raw (Weekly Broadcast)", "date": "Mondays", "query": '"WWE Raw" tickets WrestleTix', "distributed": "—", "setup": "—", "available": "—", "getIn": "—", "delta": "Tracking"},
    {"id": "wwe-nxt", "promo": "WWE", "label": "NXT", "event": "WWE NXT (Weekly Broadcast)", "date": "Tuesdays", "query": '"WWE NXT" tickets WrestleTix', "distributed": "—", "setup": "—", "available": "—", "getIn": "—", "delta": "Tracking"},
    {"id": "wwe-smackdown", "promo": "WWE", "label": "SmackDown", "event": "WWE SmackDown (Weekly Broadcast)", "date": "Fridays", "query": '"SmackDown" tickets WrestleTix', "distributed": "—", "setup": "—", "available": "—", "getIn": "—", "delta": "Tracking"},
]

CANONICAL_IDS = {ev["id"] for ev in DEFAULT_TICKET_EVENTS}
MIN_TRUSTED_COUNTS = {"rev2027": 16944}

KNOWN_EVENTS = [
    ("rev2027", r"revolution.*(?:sofi|2027|inglewood)|aew\s+revolution"),
    ("aew-dynasty-27", r"\baew\s+dynasty\b"),
    ("aew-grandslam-uk-27", r"\bgrand\s+slam\b"),
    ("aew-don-27", r"\bdouble\s+or\s+nothing\b"),
    ("aew-allin-27", r"\baew\s+all\s+in\b"),
    ("aew-fullgear-27", r"\bfull\s+gear\b"),
    ("aew-worldsend-27", r"\bworlds\s+end\b"),
    ("aew-dynamite", r"\baew\s+dynamite\b|\bnew\s+year'?s\s+smash\b|\bmaximum\s+carnage\b"),
    ("aew-collision", r"\baew\s+collision\b"),
    ("aew-roh", r"\bring\s+of\s+honor\b|\broh\b"),
    ("aew-shockwave", r"\bshockwave\b"),
    ("wwe-rumble-27", r"\broyal\s+rumble\b"),
    ("wwe-chamber-27", r"\belimination\s+chamber\b"),
    ("wwe-snme-27", r"\bsaturday\s+night'?s\s+main\s+event\b"),
    ("wm43", r"\bwrestlemania\s*43\b"),
    ("nxt-stand-27", r"\bstand\s*&\s*deliver\b"),
    ("wwe-mexico-27", r"\bmexico\s+city\b|\bbanorte\b"),
    ("wwe-mitb-27", r"\bmoney\s+in\s+the\s+bank\b"),
    ("wwe-summerslam-27", r"\bsummerslam\b"),
    ("wwe-survivor-27", r"\bsurvivor\s+series\b"),
    ("wwe-raw", r"\bwwe\s+raw\b|\bmonday\s+night\s+raw\b"),
    ("wwe-nxt", r"\bwwe\s+nxt\b"),
    ("wwe-smackdown", r"\bsmackdown\b"),
]
KNOWN_EVENT_MAP = dict(KNOWN_EVENTS)

CORRECTION_RE = re.compile(r"\b(?:corrected|revised|refund|cancelled|postponed|lowered|drop(?:ped)?\s+to)\b", re.I)
TICKET_HINT_RE = re.compile(r"\b(?:wrestletix|tickets?\s+distributed|tickets?\s+sold|ticket\s+sales|attendance|sellout|current\s+setup)\b", re.I)


def is_blocked_gaming_item(title: str, summary: str, category: str) -> bool:
    if category != "Gaming":
        return False
    blob = f"{title} {summary}"
    return bool(GAMING_BLOCK_RE.search(blob) and not GAMING_RE.search(blob))


def reclassify_item(title: str, summary: str, default_cat: str) -> str:
    text = f"{title} {summary}"
    if NFL_JETS_RE.search(text):
        return "Jets"
    if NFL_GIANTS_RE.search(text):
        return "Giants"
    if MARVEL_RE.search(text):
        return "Marvel"
    gaming_hits = len(GAMING_RE.findall(text))
    wwe_hits = len(WWE_RE.findall(text))
    aew_hits = len(AEW_RE.findall(text))
    if gaming_hits > max(wwe_hits, aew_hits) and default_cat in ("YouTube", "Business", "Gaming"):
        return "Gaming"
    if wwe_hits > aew_hits:
        return "WWE"
    if aew_hits > wwe_hits:
        return "AEW"
    return default_cat


def build_event_ticket_feeds() -> list[dict]:
    feeds: list[dict] = []
    for ev in DEFAULT_TICKET_EVENTS:
        q = ev.get("query")
        if not q:
            continue
        encoded = urllib.parse.quote_plus(f"({q}) (tickets OR WrestleTix OR attendance OR distributed OR setup) when:30d")
        feeds.append({
            "source": f"Tix • {ev['label']}",
            "category": "Business",
            "type": "article",
            "event_id": ev["id"],
            "url": f"https://news.google.com/rss/search?q={encoded}&hl=en-US&gl=US&ceid=US:en",
        })
    return feeds


def fetch_article_text(url: str) -> str:
    if not url or "news.google.com" in url:
        return ""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read(250_000).decode("utf-8", errors="ignore")
        raw = SCRIPT_STYLE_RE.sub(" ", raw)
        return clean_text(raw)[:12_000]
    except Exception:
        return ""


def enrich_ticket_articles(items: list[dict], max_fetches: int = 12) -> None:
    fetched = 0
    for item in items:
        if fetched >= max_fetches:
            break
        link = item.get("link", "")
        if not link or "news.google.com" in link or item.get("type") != "article":
            continue
        preview = f"{item.get('title', '')} {item.get('summary', '')}"
        if not TICKET_HINT_RE.search(preview):
            continue
        body = fetch_article_text(link)
        if body:
            item["_full_text"] = body
            fetched += 1


def merge_default_tickets(prev_events: list[dict]) -> list[dict]:
    prev_by_id = {ev["id"]: ev for ev in prev_events if ev.get("id") in CANONICAL_IDS}
    merged: list[dict] = []
    for d in DEFAULT_TICKET_EVENTS:
        ev = copy.deepcopy(d)
        old = prev_by_id.get(d["id"])
        if old:
            old_dist_raw = str(old.get("distributed", "")).replace(",", "")
            floor = MIN_TRUSTED_COUNTS.get(d["id"])
            stale_old = floor is not None and old_dist_raw.isdigit() and int(old_dist_raw) < floor
            if not stale_old:
                for k in ("distributed", "setup", "available", "getIn", "delta", "status"):
                    val = old.get(k)
                    if val and val != "—":
                        ev[k] = val
        merged.append(ev)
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


def parse_count_token(num_str: str, suffix: str | None) -> int:
    val = float(num_str.replace(",", ""))
    if suffix and suffix.lower() == "k":
        val *= 1000
    return int(round(val))


def parse_ticket_updates(all_items: list[dict], events: list[dict]) -> list[dict]:
    dist_patterns = [
        re.compile(r"tickets?\s+distributed[:\s]+([\d,]+(?:\.\d+)?)\s*(k)?", re.I),
        re.compile(r"(?:tickets?\s+)?(?:distributed|sold|out|moved|moving|drawn)[:\s]+([\d,]+(?:\.\d+)?)\s*(k)?", re.I),
        re.compile(r"([\d,]+(?:\.\d+)?)\s*(k)?\s+(?:tickets?|seats?)\s+(?:distributed|sold|out|moved|have\s+been\s+distributed)", re.I),
        re.compile(r"(?:attendance|crowd)\s+(?:of|is|at|:)?\s*([\d,]+(?:\.\d+)?)\s*(k)?", re.I),
    ]
    ticket_context_re = re.compile(r"\b(?:wrestletix|tickets?|distributed|sold|gate|sellout|attendance|presale|setup|available)\b", re.I)
    setup_pat = re.compile(r"(?:current\s+)?setup[:\s]+([\d,]+(?:\.\d+)?)\s*(k)?", re.I)
    avail_pat = re.compile(r"available(?:\s+tickets)?[:\s]+([\d,]+(?:\.\d+)?)\s*(k)?", re.I)
    delta_pat = re.compile(r"([+-]\s*[\d,]+)\s+since\s+(?:the\s+)?last\s+update", re.I)
    getin_pat = re.compile(r"(?:cheapest|get[- ]in|standard\s+tickets?[^$]{0,20}|from)[^$]{0,20}(\$[\d,]+(?:\.\d{2})?)", re.I)
    by_id = {ev["id"]: ev for ev in events}

    for item in all_items:
        title = item.get("title", "")
        summary = item.get("summary", "")
        full_text = item.get("_full_text", "")
        blob = f"{title} {summary} {' '.join(item.get('content') or [])} {full_text}"
        if not ticket_context_re.search(blob):
            continue

        sentences = re.split(r"(?<=[.!?])\s+|\s+[|•–—-]\s+", blob)
        hit = None
        for sent in sentences:
            if not ticket_context_re.search(sent):
                continue
            for pat in dist_patterns:
                m = pat.search(sent)
                if m:
                    candidate = parse_count_token(m.group(1), m.group(2))
                    if 500 <= candidate <= 120000:
                        hit = (candidate, sent)
                        break
            if hit:
                break
        if not hit:
            continue

        new_dist, matched_sent = hit
        scoped_text = f"{title} {matched_sent}"
        matched_ids = [ev_id for ev_id, regex in KNOWN_EVENTS if re.search(regex, scoped_text, re.I) and ev_id in by_id]

        if not matched_ids and item.get("_ticket_event_id") in by_id:
            ev_id = item["_ticket_event_id"]
            ev_regex = KNOWN_EVENT_MAP.get(ev_id)
            if ev_regex and re.search(ev_regex, blob, re.I):
                matched_ids = [ev_id]

        if len(matched_ids) != 1:
            continue

        ev_id = matched_ids[0]
        matched_ev = by_id[ev_id]
        floor = MIN_TRUSTED_COUNTS.get(ev_id)
        if floor is not None and new_dist < floor and not CORRECTION_RE.search(matched_sent):
            continue

        old_dist_str = str(matched_ev.get("distributed", "")).replace(",", "")
        if old_dist_str.isdigit():
            old_dist = int(old_dist_str)
            if new_dist < old_dist and not CORRECTION_RE.search(matched_sent):
                continue
            if new_dist != old_dist:
                diff = new_dist - old_dist
                matched_ev["delta"] = f"+{diff:,}" if diff > 0 else f"{diff:,}"
        elif old_dist_str == "—":
            matched_ev["delta"] = "Live"

        matched_ev["distributed"] = f"{new_dist:,}"
        if m_delta := delta_pat.search(matched_sent):
            matched_ev["delta"] = m_delta.group(1).replace(" ", "")
        if m_setup := setup_pat.search(matched_sent):
            matched_ev["setup"] = f"{parse_count_token(m_setup.group(1), m_setup.group(2)):,}"
        if m_avail := avail_pat.search(matched_sent):
            matched_ev["available"] = f"{parse_count_token(m_avail.group(1), m_avail.group(2)):,}"
        if m_getin := getin_pat.search(matched_sent):
            matched_ev["getIn"] = m_getin.group(1)

    return events


def apply_ticket_overrides(events: list[dict]) -> list[dict]:
    if not OVERRIDE_FILE.exists():
        return events
    try:
        overrides = json.loads(OVERRIDE_FILE.read_text(encoding="utf-8"))
        if not isinstance(overrides, dict):
            return events
    except Exception as exc:
        print(f"[WARN] Could not read {OVERRIDE_FILE}: {exc}")
        return events
    by_id = {ev["id"]: ev for ev in events}
    for ev_id, patch in overrides.items():
        if ev_id in by_id and isinstance(patch, dict):
            for k in ("status", "distributed", "setup", "available", "getIn", "delta", "event", "date"):
                if k in patch and patch[k] not in (None, ""):
                    by_id[ev_id][k] = str(patch[k])
    return events


def sanitize_ticket_history(history: dict[str, list[dict]], events: list[dict]) -> dict[str, list[dict]]:
    cleaned: dict[str, list[dict]] = {}
    for ev in events:
        ev_id = ev["id"]
        series = history.get(ev_id) or []
        if (floor := MIN_TRUSTED_COUNTS.get(ev_id)) is not None:
            series = [pt for pt in series if isinstance(pt.get("v"), (int, float)) and pt["v"] >= floor]
        dist_raw = str(ev.get("distributed", "")).replace(",", "")
        if dist_raw.isdigit() and series:
            current_val = int(dist_raw)
            filtered = [pt for pt in series if not (len(series) <= 3 and isinstance(pt.get("v"), (int, float)) and pt["v"] < current_val * 0.65)]
            if filtered:
                cleaned[ev_id] = filtered[-48:]
        elif series:
            cleaned[ev_id] = series[-48:]
    return cleaned


def update_ticket_history(events: list[dict]) -> dict[str, list[dict]]:
    history: dict[str, list[dict]] = {}
    if HISTORY_FILE.exists():
        try:
            history = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        except Exception:
            history = {}
    history = sanitize_ticket_history(history, events)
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
    for ev_id, floor in MIN_TRUSTED_COUNTS.items():
        if ev_id in history:
            history[ev_id] = [pt for pt in history[ev_id] if isinstance(pt.get("v"), (int, float)) and pt["v"] >= floor]
    HISTORY_FILE.write_text(json.dumps(history, indent=2), encoding="utf-8")
    return history


def compute_trending(all_items: list[dict]) -> list[dict]:
    articles = [x for x in all_items if x["type"] == "article"]
    results = []
    for label, regex in TREND_KEYWORDS:
        pat = re.compile(regex, re.I)
        count = sum(1 for a in articles if pat.search(f"{a.get('title', '')} {a.get('summary', '')}"))
        if count >= 2:
            results.append({"label": label, "query": label.split("/")[0].strip(), "count": count})
    results.sort(key=lambda x: x["count"], reverse=True)
    return results[:7]


def clean_text(raw: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(TAG_RE.sub(" ", raw or ""))).strip()


def extract_paragraphs(raw_html: str, max_chars: int = 1500) -> list[str]:
    if not raw_html:
        return []
    spaced = re.sub(r"</?(?:p|div|br|li|h[1-6]|blockquote)[^>]*>", "\n", raw_html, flags=re.I)
    paras = [re.sub(r"\s+", " ", p).strip() for p in html.unescape(TAG_RE.sub(" ", spaced)).splitlines() if len(p.strip()) > 25]
    out, total = [], 0
    for p in paras:
        if total + len(p) > max_chars and out:
            if (rem := max_chars - total) > 80:
                out.append(p[:rem].rsplit(" ", 1)[0] + "…")
            break
        out.append(p)
        total += len(p) + 1
    return out


def fetch_xml(url: str) -> ET.Element:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return ET.fromstring(resp.read())


def local_name(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def extract_image(item: ET.Element, raw_html: str) -> str:
    for el in item.iter():
        if local_name(el.tag) in ("thumbnail", "content", "enclosure"):
            url = el.attrib.get("url", "")
            if url and not url.endswith(".mp3"):
                return url
    m = IMG_RE.search(raw_html or "")
    return m.group(1) if m else ""


def parse_feed(cfg: dict, limit: int = 12) -> list[dict]:
    items = []
    root = fetch_xml(cfg["url"])
    ev_id = cfg.get("event_id")
    if local_name(root.tag) == "feed":
        for entry in [el for el in root if local_name(el.tag) == "entry"][:limit]:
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
                cat = cfg["category"] if cfg["type"] == "video" else reclassify_item(title, summary, cfg["category"])
                if is_blocked_gaming_item(title, summary, cat):
                    continue
                row = {"title": title, "link": link, "source": cfg["source"], "category": cat, "pubDate": pub or dt.datetime.now(dt.timezone.utc).isoformat(), "summary": summary, "content": [summary] if summary else [], "image": image, "type": cfg["type"], "spoiler": False}
                if ev_id:
                    row["_ticket_event_id"] = ev_id
                items.append(row)
        return items

    for it in [el for el in root.iter() if local_name(el.tag) == "item"][:limit]:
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
        cat = cfg["category"] if cfg["type"] == "video" else reclassify_item(title, summary, cfg["category"])
        if is_blocked_gaming_item(title, summary, cat):
            continue
        row = {"title": title, "link": link, "source": cfg["source"], "category": cat, "pubDate": pub or dt.datetime.now(dt.timezone.utc).isoformat(), "summary": summary, "content": paras or ([summary] if summary else []), "image": extract_image(it, rich_html), "type": cfg["type"], "spoiler": False}
        if ev_id:
            row["_ticket_event_id"] = ev_id
        items.append(row)
    return items


def sort_key(item: dict) -> float:
    raw = item.get("pubDate", "") or item.get("time", "")
    try:
        return parsedate_to_datetime(raw).timestamp()
    except Exception:
        try:
            return dt.datetime.fromisoformat(raw.replace("Z", "+00:00")).timestamp()
        except Exception:
            return 0.0


def load_fallback_social() -> list[dict]:
    if not SOCIAL_FALLBACK_FILE.exists():
        return []
    try:
        data = json.loads(SOCIAL_FALLBACK_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def get_social_feeds() -> list[dict]:
    feeds = list(SOCIAL_FEEDS)
    if env_json := os.environ.get("GRZZER_SOCIAL_FEEDS_JSON", "").strip():
        try:
            parsed = json.loads(env_json)
            if isinstance(parsed, list):
                feeds.extend(parsed)
        except Exception as exc:
            print(f"[WARN] Invalid GRZZER_SOCIAL_FEEDS_JSON: {exc}")
    return feeds


def fetch_social_feeds(health_rows: list[str], limit_per_feed: int = 8, max_total: int = 30) -> list[dict]:
    social_items: list[dict] = []
    seen_links: set[str] = set()

    for s_cfg in get_social_feeds():
        url = (s_cfg.get("url") or "").strip()
        if not url:
            continue
        handle = (s_cfg.get("handle") or s_cfg.get("source") or "@Social").strip()
        if not handle.startswith("@"):
            handle = f"@{handle}"
        tag = (s_cfg.get("tag") or s_cfg.get("category") or "Social").strip()
        try:
            fetched = parse_feed({"source": handle, "category": tag, "type": "social", "url": url}, limit=limit_per_feed)
            health_rows.append(f"| {handle} | Social | OK | {len(fetched)} |")
            for row in fetched:
                link = row.get("link", "")
                text = clean_text(row.get("title") or row.get("summary") or "")
                if not text:
                    continue
                dedupe_key = link or f"{handle}:{text.lower()}"
                if dedupe_key in seen_links:
                    continue
                seen_links.add(dedupe_key)
                social_items.append({"handle": handle, "tag": tag, "text": text, "link": link, "time": row.get("pubDate") or dt.datetime.now(dt.timezone.utc).isoformat()})
        except Exception as exc:
            print(f"[WARN] Social feed {handle} failed: {exc}")
            health_rows.append(f"| {handle} | Social | WARN | 0 |")

    if not social_items:
        social_items = load_fallback_social()

    social_items.sort(key=sort_key, reverse=True)
    return social_items[:max_total]


def write_summary(health_rows: list[str], total: int, social_total: int, ticket_events: list[dict]) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_path:
        return
    tix_lines = [
        f"- **{ev['label']}**: {ev['distributed']} dist ({ev['delta']}) | Setup: {ev['setup']} | Avail: {ev['available']} | Get-in: {ev['getIn']}"
        for ev in ticket_events
        if str(ev.get("distributed", "")).replace(",", "").isdigit() or ev["id"] in ("rev2027", "wm43")
    ]
    lines = [
        "### Grzzer Wire v5.7 Hourly Feed & Ticket Sync",
        f"Total unique wire items written: **{total}** | Social items: **{social_total}**",
        "",
        "#### Active / Tracked Ticket Counts",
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
    ticket_items: list[dict] = []
    health_rows: list[str] = []

    for cfg in FEEDS:
        try:
            fetched = parse_feed(cfg, limit=12)
            health_rows.append(f"| {cfg['source']} | {cfg['category']} | OK | {len(fetched)} |")
            for item in fetched:
                key = item["title"].lower().strip()
                if key not in seen_titles:
                    seen_titles.add(key)
                    all_items.append(item)
        except Exception as exc:
            print(f"[WARN] {cfg['source']} failed: {exc}")
            health_rows.append(f"| {cfg['source']} | {cfg['category']} | WARN | 0 |")

    for t_cfg in build_event_ticket_feeds():
        try:
            fetched = parse_feed(t_cfg, limit=6)
            ticket_items.extend(fetched)
        except Exception as exc:
            print(f"[WARN] {t_cfg['source']} failed: {exc}")

    all_items.sort(key=sort_key, reverse=True)
    enrich_ticket_articles(all_items, max_fetches=12)

    social_items = fetch_social_feeds(health_rows, limit_per_feed=8, max_total=30)
    counts_by_cat = dict(Counter(x["category"] for x in all_items if x["type"] == "article"))

    ticket_events = parse_ticket_updates(ticket_items + all_items, load_previous_tickets())
    ticket_events = apply_ticket_overrides(ticket_events)
    ticket_history = update_ticket_history(ticket_events)

    clean_items = [{k: v for k, v in it.items() if not k.startswith("_")} for it in all_items]
    clean_events = [{k: v for k, v in ev.items() if k != "query"} for ev in ticket_events]

    output = {
        "updatedAt": dt.datetime.now(dt.timezone.utc).isoformat(),
        "countsByCategory": counts_by_cat,
        "trending": compute_trending(clean_items),
        "ticketBanner": clean_events[0],
        "ticketEvents": clean_events,
        "ticketHistory": ticket_history,
        "social": social_items,
        "ticker": [{"title": x["title"], "link": x["link"]} for x in clean_items if x["type"] == "article"][:16],
        "items": clean_items,
    }
    OUT_FILE.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")
    write_summary(health_rows, len(clean_items), len(social_items), clean_events)


if __name__ == "__main__":
    main()
