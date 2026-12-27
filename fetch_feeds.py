def parse_ticket_updates(all_items: list[dict], events: list[dict]) -> list[dict]:
    dist_patterns = [
        re.compile(r"(?:tickets?\s+)?(?:distributed|sold|out)[:\s]+([\d,]+(?:\.\d+)?)\s*(k)?", re.I),
        re.compile(r"([\d,]+(?:\.\d+)?)\s*(k)?\s+tickets?\s+(?:distributed|sold|out)", re.I),
    ]
    ticket_context_re = re.compile(r"\b(?:wrestletix|tickets?\s+distributed|tickets?\s+sold|gate|sellout|attendance|presale)\b", re.I)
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
        if not ticket_context_re.search(blob):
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
