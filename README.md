# Apple Fitness – limitierte Herausforderungen (Deutschland)

This repository publishes a conservative iCalendar subscription feed for limited-edition Apple Watch Activity awards announced by Apple's **German Newsroom**.

## Subscribe

Stable calendar URL:

https://raw.githubusercontent.com/F4bianski/Limitierte-Herausforderungen/main/apple-fitness-de.ics

## Update schedule

GitHub Actions checks Apple's German Newsroom RSS every Monday at 06:17 UTC (07:17/08:17 Europe/Berlin depending on daylight saving time), and can also be run manually from the Actions tab.

## Inclusion policy

- Only Apple German Newsroom RSS entries are considered.
- The announcement must explicitly mention a limited-edition award.
- Explicit global/international announcements are excluded.
- A month must be explicitly named in the announcement; entries are represented as all-day month-long calendar events because Apple announcements do not always publish an exact unlock date.
- If the script cannot verify a qualifying announcement, it leaves the calendar empty rather than guessing.

This is an automated discovery feed, not an official Apple calendar. Check the linked Apple announcement for the exact earning requirements.
