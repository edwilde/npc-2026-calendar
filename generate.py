#!/usr/bin/env python3
"""Generate an iCalendar (.ics) file for the 2026 NPC season from fixtures.csv.

All kickoff times are New Zealand local time. The calendar embeds a
Pacific/Auckland VTIMEZONE so calendar apps convert correctly across the
NZST -> NZDT change (last Sunday of September 2026), which affects the final
round. Matches are given a 2-hour duration.

No live data: run once, commit the resulting npc-2026.ics.
"""
import csv
import hashlib
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).parent
CSV_PATH = HERE / "fixtures.csv"
ICS_PATH = HERE / "npc-2026.ics"

MATCH_DURATION = timedelta(hours=2)
# Fixed stamp — the schedule is static and not expected to change.
DTSTAMP = "20260723T000000Z"

VTIMEZONE = """BEGIN:VTIMEZONE
TZID:Pacific/Auckland
BEGIN:STANDARD
DTSTART:19700405T030000
RRULE:FREQ=YEARLY;BYMONTH=4;BYDAY=1SU
TZOFFSETFROM:+1300
TZOFFSETTO:+1200
TZNAME:NZST
END:STANDARD
BEGIN:DAYLIGHT
DTSTART:19700927T020000
RRULE:FREQ=YEARLY;BYMONTH=9;BYDAY=-1SU
TZOFFSETFROM:+1200
TZOFFSETTO:+1300
TZNAME:NZDT
END:DAYLIGHT
END:VTIMEZONE"""


def esc(text):
    """Escape a value for an iCalendar text field (RFC 5545)."""
    return (
        text.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
    )


def fold(line):
    """Fold lines longer than 75 octets per RFC 5545."""
    out = []
    while len(line.encode("utf-8")) > 75:
        # Find a cut point <= 75 bytes without splitting a multibyte char.
        cut = 75
        while len(line[:cut].encode("utf-8")) > 75:
            cut -= 1
        out.append(line[:cut])
        line = " " + line[cut:]
    out.append(line)
    return "\r\n".join(out)


def uid(row):
    slug = f"{row['Round']}-{row['Home']}-{row['Away']}".lower()
    slug = "".join(c if c.isalnum() else "-" for c in slug)
    digest = hashlib.sha1(slug.encode()).hexdigest()[:8]
    return f"npc2026-r{row['Round']}-{digest}@edwilde.github.io"


def build_events(rows):
    lines = []
    for row in rows:
        start = datetime.strptime(f"{row['Date']} {row['Time']}", "%Y-%m-%d %H:%M")
        end = start + MATCH_DURATION
        fmt = "%Y%m%dT%H%M%S"
        summary = f"{row['Home']} v {row['Away']}"
        location = f"{row['Venue']}, {row['City']}"
        desc = f"NPC 2026 Round {row['Round']} — {row['Home']} v {row['Away']}"
        ev = [
            "BEGIN:VEVENT",
            f"UID:{uid(row)}",
            f"DTSTAMP:{DTSTAMP}",
            f"DTSTART;TZID=Pacific/Auckland:{start.strftime(fmt)}",
            f"DTEND;TZID=Pacific/Auckland:{end.strftime(fmt)}",
            f"SUMMARY:{esc(summary)}",
            f"LOCATION:{esc(location)}",
            f"DESCRIPTION:{esc(desc)}",
            "END:VEVENT",
        ]
        lines.extend(ev)
    return lines


def main():
    with CSV_PATH.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//edwilde//NPC 2026 Fixtures//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "NAME:NPC 2026",
        "X-WR-CALNAME:NPC 2026",
        "X-WR-TIMEZONE:Pacific/Auckland",
        "X-WR-CALDESC:2026 Bunnings NPC fixtures (50th season)",
        *VTIMEZONE.split("\n"),
        *build_events(rows),
        "END:VCALENDAR",
    ]

    body = "\r\n".join(fold(line) for line in lines) + "\r\n"
    ICS_PATH.write_text(body, encoding="utf-8")
    print(f"Wrote {ICS_PATH} with {len(rows)} events")


if __name__ == "__main__":
    main()
