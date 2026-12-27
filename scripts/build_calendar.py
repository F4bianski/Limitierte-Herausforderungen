#!/usr/bin/env python3
"""Build an iCalendar feed of Apple Watch limited challenges.

Recurring candidates from the historical challenge archive are included as
PROVISIONAL until Apple confirms the specific year's edition/date. The feed
also scans Apple's German Newsroom RSS for additional explicit announcements.
"""
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET
import html
import re
import uuid

FEED_URL = "https://www.apple.com/de/newsroom/rss-feed.rss"
OUT = "apple-fitness-de.ics"
INCLUDE = re.compile(r"limitierte[nr]?\\s+(?:sonder)?auszeichnung|limited[- ]edition", re.I)
EXCLUDE = re.compile(r"veteran|thanksgiving|national fitness day|china|japan|russia", re.I)

SOURCES = {
    "Neujahrs-Herausforderung": "https://www.maclife.de/news/apple-watch-neujahrs-challenge-2027-angekuendigt-100128057.html",
    "Heart Month Challenge": "https://www.macworld.com/article/231140/how-to-get-all-of-the-apple-watch-activity-challenge-badges.html",
    "Earth Day Challenge": "https://www.macerkopf.de/2026/04/15/apple-kuendigt-zwei-apple-watch-challenges-fuer-diesen-monat-angekuendigt/",
    "Close Your Rings Day": "https://www.macwelt.de/article/975548/apple-watch-so-erhalten-sie-alle-aktivitaetsauszeichnungen.html",
    "International Dance Day": "https://www.macerkopf.de/2026/04/15/apple-kuendigt-zwei-apple-watch-challenges-fuer-diesen-monat-angekuendigt/",
    "Global Running Day": "https://www.macrumors.com/2026/05/26/apple-watch-activity-award-running-day/",
    "International Day of Yoga": "https://www.macrumors.com/2026/06/16/apple-watch-challenge-yoga-day-2026/",
    "National Parks Challenge": "https://www.macwelt.de/article/975548/apple-watch-so-erhalten-sie-alle-aktivitaetsauszeichnungen.html",
    "World Mental Health Day": "https://www.macwelt.de/article/975548/apple-watch-so-erhalten-sie-alle-aktivitaetsauszeichnungen.html",
    "World Meditation Day": "https://www.macworld.com/article/231140/how-to-get-all-of-the-apple-watch-activity-challenge-badges.html",
}

def clean(s):
    return re.sub(r"\\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()

def esc(s):
    return str(s).replace("\\\\", "\\\\\\\\").replace("\\n", "\\\\n").replace(",", "\\\\,").replace(";", "\\\\;")

def first_weekday(year, month, weekday):
    d = date(year, month, 1)
    return d + timedelta(days=(weekday - d.weekday()) % 7)

def fourth_sunday_august(year):
    first = first_weekday(year, 8, 6)
    return first + timedelta(days=21)

def recurring_candidates(year):
    items = []
    def add(name, start, end, requirement, source, provisional=True):
        label = ("VORLÄUFIG · " if provisional else "") + name + f" ({year})"
        note = requirement + (" Termin und Verfügbarkeit in Deutschland für dieses Jahr noch nicht offiziell bestätigt." if provisional else "")
        items.append((datetime.combine(start, datetime.min.time()),
                      datetime.combine(end, datetime.min.time()),
                      label, note + " Quelle/Archiv: " + source, source))
    # New Year award has a specifically reported 2027 edition; later years are projections.
    if year == 2027:
        add("Neujahrs-Herausforderung", date(year,1,1), date(year,2,1),
            "Im Januar sieben Tage in Folge alle drei Aktivitätsringe schließen.",
            SOURCES["Neujahrs-Herausforderung"], provisional=False)
    elif year > 2027:
        add("Neujahrs-Herausforderung", date(year,1,1), date(year,2,1),
            "Historisch jährlich wiederkehrend: im Januar sieben Tage in Folge alle drei Aktivitätsringe schließen.",
            SOURCES["Neujahrs-Herausforderung"])
    add("Heart Month Challenge", date(year,2,14), date(year,2,15),
        "Vermutete Aufgabe: am Valentinstag den Trainingsring schließen.",
        SOURCES["Heart Month Challenge"])
    add("Earth Day Challenge", date(year,4,22), date(year,4,23),
        "Vermutete Aufgabe: mindestens 30 Minuten Workout aufzeichnen.",
        SOURCES["Earth Day Challenge"])
    add("Close Your Rings Day", date(year,4,24), date(year,4,25),
        "Mögliche Sonderaktion zum Schließen der Aktivitätsringe; Datum aus dem Archiv übernommen.",
        SOURCES["Close Your Rings Day"])
    add("International Dance Day", date(year,4,29), date(year,4,30),
        "Vermutete Aufgabe: mindestens 20 Minuten Tanz-Workout aufzeichnen.",
        SOURCES["International Dance Day"])
    running = first_weekday(year, 6, 2)  # first Wednesday in June
    add("Global Running Day", running, running + timedelta(days=1),
        "Vermutete Aufgabe: mindestens 5 km Lauftraining aufzeichnen.",
        SOURCES["Global Running Day"])
    add("International Day of Yoga", date(year,6,21), date(year,6,22),
        "Vermutete Aufgabe: mindestens 10 Minuten Yoga-Workout aufzeichnen.",
        SOURCES["International Day of Yoga"])
    parks = fourth_sunday_august(year)
    add("National Parks Challenge", parks, parks + timedelta(days=1),
        "Vermutete Aufgabe: mindestens 20 Minuten Gehen, Laufen, Wandern oder Rollstuhltraining.",
        SOURCES["National Parks Challenge"])
    add("World Mental Health Day", date(year,10,10), date(year,10,11),
        "Vermutete Achtsamkeits-/Meditationsaufgabe; Dauer kann jährlich variieren.",
        SOURCES["World Mental Health Day"])
    add("World Meditation Day", date(year,12,21), date(year,12,22),
        "Vermutete Aufgabe: mindestens 5 Achtsamkeitsminuten aufzeichnen.",
        SOURCES["World Meditation Day"])
    return items

def fetch_announcements():
    req = Request(FEED_URL, headers={"User-Agent": "Mozilla/5.0 (compatible; AppleFitnessDECalendar/1.0)"})
    with urlopen(req, timeout=30) as r:
        return ET.fromstring(r.read())

def main():
    now = datetime.now(timezone.utc)
    events = []
    for year in range(now.year, now.year + 2):
        events.extend(recurring_candidates(year))

    # Additional explicit announcements in Apple's German Newsroom.
    try:
        root = fetch_announcements()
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
            months = {"januar":1,"februar":2,"märz":3,"april":4,"mai":5,"juni":6,"juli":7,"august":8,"september":9,"oktober":10,"november":11,"dezember":12}
            month = next((n for n in months if re.search(r"\\b" + re.escape(n) + r"\\b", text)), None)
            if month:
                y = published.year
                start = datetime(y, months[month], 1)
                end = datetime(y + (months[month] == 12), 1 if months[month] == 12 else months[month] + 1, 1)
                events.append((start, end, title, desc + " Quelle: " + link, link))
    except Exception as exc:
        print("Hinweis: Apple-Newsroom-RSS derzeit nicht abrufbar:", exc)

    # Deduplicate identical title/date pairs; omit events already fully in the past.
    unique = {}
    for event in events:
        start, end, title, desc, link = event
        if end.date() <= now.date():
            continue
        unique[(start.date(), title)] = event

    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Apple Fitness DE//Limited Challenges//DE",
             "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
             "X-WR-CALNAME:Apple Fitness – limitierte Herausforderungen (Deutschland)",
             "X-WR-TIMEZONE:Europe/Berlin"]
    for start, end, title, desc, link in sorted(unique.values()):
        uid = str(uuid.uuid5(uuid.NAMESPACE_URL, title + start.strftime("%Y%m%d")))
        lines += ["BEGIN:VEVENT", f"UID:{uid}", f"DTSTAMP:{now.strftime('%Y%m%dT%H%M%SZ')}",
                  f"DTSTART;VALUE=DATE:{start.strftime('%Y%m%d')}",
                  f"DTEND;VALUE=DATE:{end.strftime('%Y%m%d')}",
                  f"SUMMARY:{esc(title)}", f"DESCRIPTION:{esc(desc)}",
                  f"URL:{link}", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        f.write("\\r\\n".join(lines) + "\\r\\n")
    print(f"Written {len(unique)} event(s) to {OUT}")

if __name__ == "__main__":
    main()
