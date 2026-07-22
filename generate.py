#!/usr/bin/env python3
"""Build the NPC 2026 calendar from fixtures.csv — the single source of truth.

Outputs:
  * npc-2026.ics  — iCalendar feed for subscription
  * index.html    — fixtures board injected between the <!--FIXTURES--> markers

All kickoff times are New Zealand local time. The .ics embeds a Pacific/Auckland
VTIMEZONE so calendar apps convert correctly across the NZST -> NZDT change on
27 Sept 2026 (which affects the final round). Matches get a 2-hour duration.

The schedule is static and not expected to change: run once, commit the output.
"""
import csv
import hashlib
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).parent
CSV_PATH = HERE / "fixtures.csv"
ICS_PATH = HERE / "npc-2026.ics"
HTML_PATH = HERE / "index.html"

MATCH_DURATION = timedelta(hours=2)
DTSTAMP = "20260723T000000Z"  # fixed — schedule is static

# Representative union colours, chosen to stay legible on the navy field and
# reasonably distinct from one another. Used only as the bar under each team.
TEAM_COLOURS = {
    "Auckland": "#3d7bd6",
    "Bay of Plenty": "#4aa6e0",
    "Canterbury": "#e23b3b",
    "Counties Manukau": "#b5123f",
    "Hawke's Bay": "#c9ccd6",
    "Manawatū": "#17b890",
    "North Harbour": "#d1466a",
    "Northland": "#7fc4ef",
    "Otago": "#f2b53b",
    "Southland": "#93415d",
    "Tasman": "#ef5a3c",
    "Taranaki": "#f5a623",
    "Waikato": "#e8402f",
    "Wellington": "#f4d03f",
}

ROUND_NAMES = {
    "1": "Round One", "2": "Round Two", "3": "Round Three", "4": "Round Four",
    "5": "Round Five", "6": "Round Six", "7": "Round Seven", "8": "Round Eight",
    "9": "Round Nine", "10": "Round Ten",
}

DAY_ABBR = {
    "Monday": "Mon", "Tuesday": "Tue", "Wednesday": "Wed", "Thursday": "Thu",
    "Friday": "Fri", "Saturday": "Sat", "Sunday": "Sun",
}


# ---------------------------------------------------------------- iCalendar ---
def esc(text):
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


def build_ics(rows):
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//edwilde//NPC 2026 Fixtures//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "NAME:NPC 2026",
        "X-WR-CALNAME:NPC 2026",
        "X-WR-TIMEZONE:Pacific/Auckland",
        "X-WR-CALDESC:2026 NPC fixtures — provincial rugby's 50th season",
        *VTIMEZONE.split("\n"),
    ]
    fmt = "%Y%m%dT%H%M%S"
    for row in rows:
        start = datetime.strptime(f"{row['Date']} {row['Time']}", "%Y-%m-%d %H:%M")
        end = start + MATCH_DURATION
        lines += [
            "BEGIN:VEVENT",
            f"UID:{uid(row)}",
            f"DTSTAMP:{DTSTAMP}",
            f"DTSTART;TZID=Pacific/Auckland:{start.strftime(fmt)}",
            f"DTEND;TZID=Pacific/Auckland:{end.strftime(fmt)}",
            f"SUMMARY:{esc(f'{row['Home']} v {row['Away']}')}",
            f"LOCATION:{esc(f'{row['Venue']}, {row['City']}')}",
            f"DESCRIPTION:{esc(f'NPC 2026 Round {row['Round']} — {row['Home']} v {row['Away']}')}",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(fold(line) for line in lines) + "\r\n"


# ---------------------------------------------------------------- fixtures ----
def day_label(row):
    d = datetime.strptime(row["Date"], "%Y-%m-%d")
    return f"{DAY_ABBR[row['Day']]} {d.day} {d.strftime('%b')}"


def date_range(rows):
    dates = [datetime.strptime(r["Date"], "%Y-%m-%d") for r in rows]
    lo, hi = min(dates), max(dates)
    return f"{lo.day} {lo.strftime('%b')} – {hi.day} {hi.strftime('%b')}"


def team_span(name, side):
    colour = TEAM_COLOURS.get(name, "")
    style = f' style="--c:{colour}"' if colour else ""
    return f'<span class="team {side}"{style}>{name}</span>'


def build_fixtures_html(rows):
    rounds = {}
    for row in rows:
        rounds.setdefault(row["Round"], []).append(row)

    out = []
    for rnd, matches in sorted(rounds.items(), key=lambda kv: int(kv[0])):
        out.append('    <div class="round">')
        out.append('      <div class="round-bar">')
        out.append(f'        <span class="round-no">R{rnd}</span>')
        out.append(f'        <span class="round-name">{ROUND_NAMES[rnd]}</span>')
        out.append(f'        <span class="round-dates">{date_range(matches)}</span>')
        out.append("      </div>")
        for m in matches:
            out.append('      <div class="fixture">')
            out.append(
                f'        <div class="when"><span class="d">{day_label(m)}</span>{m["Time"]}</div>'
            )
            out.append('        <div class="match">')
            out.append(f'          {team_span(m["Home"], "home")}')
            out.append('          <span class="vs">v</span>')
            out.append(f'          {team_span(m["Away"], "away")}')
            out.append("        </div>")
            out.append(
                f'        <div class="venue">{m["Venue"]}<br><span class="city">{m["City"]}</span></div>'
            )
            out.append("      </div>")
        out.append("    </div>")
    return "\n".join(out)


def inject_fixtures(html_fragment):
    html = HTML_PATH.read_text(encoding="utf-8")
    start, end = "<!--FIXTURES:START-->", "<!--FIXTURES:END-->"
    head, _, rest = html.partition(start)
    _, _, tail = rest.partition(end)
    new = f"{head}{start}\n{html_fragment}\n    {end}{tail}"
    HTML_PATH.write_text(new, encoding="utf-8")


def main():
    with CSV_PATH.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    ICS_PATH.write_text(build_ics(rows), encoding="utf-8")
    inject_fixtures(build_fixtures_html(rows))
    print(f"Wrote {ICS_PATH.name} ({len(rows)} events) and injected fixtures into {HTML_PATH.name}")


if __name__ == "__main__":
    main()
