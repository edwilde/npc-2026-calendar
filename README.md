# NPC 2026 Calendar

An iCalendar feed for the **2026 Bunnings NPC** season (the 50th) — all 70 fixtures
across 10 rounds, hosted on GitHub Pages so you can subscribe from any calendar app.

## Subscribe

```
https://edwilde.github.io/npc-2026-calendar/npc-2026.ics
```

Or open the [landing page](https://edwilde.github.io/npc-2026-calendar/) for one-click
subscribe buttons and per-app instructions.

## What's in it

- 70 events, one per match, 2-hour duration each.
- Kickoff times are **New Zealand local time**. The file embeds a `Pacific/Auckland`
  `VTIMEZONE`, so calendar apps convert correctly across the NZST→NZDT change on
  27 Sept 2026 (which affects the final round).
- Each event has the teams (`Home v Away`), the venue/city as the location, and the
  round in the description.

## Regenerating

The schedule is static and not expected to change. If you ever need to rebuild the feed:

```bash
python3 generate.py   # reads fixtures.csv, writes npc-2026.ics
```

`fixtures.csv` is the source of truth, transcribed from the schedule images NZ Rugby
published at nzrugby.co.nz. No dependencies beyond the Python standard library.
