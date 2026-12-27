#!/usr/bin/env python3
"""Fetch web-wide RSS & YouTube feeds across all desks, extract multi-paragraph excerpts,
sort newest-first, track ticket history, and write feed.json for Grzzer Wire v4."""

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
USER_AGENT = "Mozilla/5.0 (compatible; GrzzerWireBot/4.3)"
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
        "url": "https://news.google.com/rss/search?q=(Marvel+OR+MCU+OR+%22Avengers:+Doomsday%22+OR+%22Secret+Wars%22)+when:3d&hl=en-US&gl=US&ceid=US:en",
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
