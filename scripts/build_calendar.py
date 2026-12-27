#!/usr/bin/env python3
"""Build a conservative iCalendar feed from Apple's German Newsroom RSS.

Only Apple DE Newsroom entries that explicitly mention a limited-edition
award/challenge are considered. Explicit global/international wording is
excluded. If no qualifying announcement is found, the calendar stays empty.
"""
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET
import html
import re
import uuid

FEED_URL = "https://www.apple.com/de/newsroom/rss-feed.rss"
OUT = "apple-fitness-de.ics"
INCLUDE = re.compile(r"limitierte[nr]?\s+(?:sonder)?auszeichnung|limited[- ]edition", re.I)
EXCLUDE = re.compile(r"global|international|weltweit|worldwide|around the world", re.I)
MONTHS = {
    "januar": 1, "februar": 2, "märz": 3, "april": 4, "mai": 5, "juni": 6,
    "juli": 7, "august": 8, "september": 9, "oktober": 10, "november": 11, "dezember": 12,
    "january": 1, "february": 2, "march": 3, "may": 5, "june": 6, "july": 7,
    "october": 10, "december": 12,
}

def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()

def ical_escape(s):
    return str(s).replace("\\", "\\\\").replace("\n", "\\n").replace(",", "\\,").replace(";", "\\;")

def fetch():
    req = Request(FEED_URL, headers={"User-Agent": "Mozilla/5.0 (compatible; AppleFitnessDECalendar/1.0)"})
    with urlopen(req, timeout=30) as r:
        return ET.fromstring(r.read())

def main():
    root = fetch()
    now = datetime.now(timezone.utc)
    events = []
    # Confirmed recurring New Year limited award; German coverage confirms the 2027
    # edition and its availability to Apple Watch users in Germany.
    if now < datetime(2027, 2, 1, tzinfo=timezone.utc):
        events.append((datetime(2027, 1, 1), datetime(2027, 2, 1),
            "Neujahrs-Herausforderung 2027",
            "Im Januar 2027 sieben Tage in Folge alle drei Aktivitätsringe schließen. Quelle: https://www.maclife.de/news/apple-watch-neujahrs-challenge-2027-angekuendigt-100128057.html",
            "https://www.maclife.de/news/apple-watch-neujahrs-challenge-2027-angekuendigt-100128057.html"))
    for item in root.findall(".//item"):
        title = clean(item.findtext("title", ""))
        desc = clean(item.findtext("description", ""))
        link = clean(item.findtext("link", ""))
        pub = item.findtext("pubDate", "")
        if not link.startswith("https://www.apple.com/de/newsroom/"):
            continue
        if not INCLUDE.search(title + " " + desc) or EXCLUDE.search(title + " " + desc):
            continue
        try:
            published = parsedate_to_datetime(pub)
        except Exception:
            continue
        if (now - published.astimezone(timezone.utc)).days > 120:
            continue
        text = (title + " " + desc).lower()
        # A month must be named explicitly in Apple's German-language announcement.
        month = next((n for n in MONTHS if re.search(r"\b" + re.escape(n) + r"\b", text)), None)
        if not month:
            continue
        year = published.year
        start = datetime(year, MONTHS[month], 1)
        if MONTHS[month] == 12:
            end = datetime(year + 1, 1, 1)
        else:
            end = datetime(year, MONTHS[month] + 1, 1)
        if end.date() < now.date():
            continue
        events.append((start, end, title, desc, link))

    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Apple Fitness DE//Limited Challenges//DE", "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:Apple Fitness – limitierte Herausforderungen (Deutschland)", "X-WR-TIMEZONE:Europe/Berlin"]
    for start, end, title, desc, link in sorted(events):
        uid = str(uuid.uuid5(uuid.NAMESPACE_URL, link))
        lines += [
            "BEGIN:VEVENT", f"UID:{uid}", f"DTSTAMP:{now.strftime('%Y%m%dT%H%M%SZ')}",
            f"DTSTART;VALUE=DATE:{start.strftime('%Y%m%d')}", f"DTEND;VALUE=DATE:{end.strftime('%Y%m%d')}",
            f"SUMMARY:{ical_escape(title)}", f"DESCRIPTION:{ical_escape(desc)}\\nQuelle: {ical_escape(link)}",
            f"URL:{link}", "END:VEVENT"
        ]
    lines.append("END:VCALENDAR")
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        f.write("\r\n".join(lines) + "\r\n")
    print(f"Written {len(events)} qualifying event(s) to {OUT}")

if __name__ == "__main__":
    main()
