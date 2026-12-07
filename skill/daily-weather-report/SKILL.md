---
name: daily-weather-report
description: Generate and verify a daily station weather report from a local observations CSV.
---

# Daily Station Weather Report

## Overview

Build a Markdown daily weather report for one station date from a local CSV, then
reopen the written report and check every number back against the source CSV. The
script is deterministic, reads the CSV read-only, and refuses to report unless
verification passes.

## When to Use

- An observations CSV contains station, date, time, temp_f, and wind_mph columns.
- You need a report for one date with per-station counts, min/max/average temperature,
  maximum wind speed, and an audit of rejected rows and removed duplicates.
- Do not use it for network or forecast data; the CSV is the only source.

## Workflow

1. Run the helper with the CSV, the report date, and the output folder:

   ```bash
   python3 /opt/data/.hermes/skills/daily-weather-report/scripts/daily_report.py \
     /path/to/observations.csv 2026-11-20 /path/to/output
   ```

2. Confirm the script printed `Report written:` plus one `Verified:` line per check.
   Any other exit code means the report was not written or did not verify; inspect
   the error before using it.

The script creates the output folder if missing and writes `report.md` there
atomically.

## Report Contract

- Columns must include `station`, `date`, `time`, `temp_f`, `wind_mph` (order is free,
  header names are matched case-insensitively after trimming).
- Filter to the requested date, comparing parsed calendar dates so `2026-11-20` and
  `2026/11/20` both match.
- Remove exact duplicate rows (same values in all five columns), keeping the first.
- Set aside rows with a blank `temp_f` as rejected, and list them with the CSV line
  number and the reason. Other unusable values are also rejected.
- Per station: reading count, min, max, and average temperature to one decimal
  (`min`, `max`, and `avg` all computed from the same accepted values), plus maximum
  `wind_mph`. Stations are listed alphabetically.
- Show a row for every station that had at least one accepted reading for the date.
- Handle a date with no matching rows: the station table says so, the counts still
  report the date's zero rows, and verification still passes.
- List rejected rows and removed duplicates in their own tables with line numbers.
  Empty lists show `None.`

## Verification Rules

- The helper re-opens `report.md`, re-parses both Markdown tables and the counts block,
  and recomputes everything independently from the CSV.
- Checks cover every count, every station's count/min/max/average/max wind, the exact
  rejected-line list and reasons, the exact duplicate-line list, and that the input
  file's hash is unchanged before and after.
- The script never trusts numbers from its own report; a mismatch exits non-zero with
  the first failing check and writes no success claim.
- Blank `wind_mph` is allowed; a station with readings but no wind values reports
  `n/a` for maximum wind. Blank or non-numeric `temp_f` is rejected, not skipped
  silently.

## Inputs and Outputs

- Input: any UTF-8 CSV with the five required columns. Extra columns are ignored.
  A UTF-8 BOM is accepted.
- Output: `<output_folder>/report.md`. The input CSV is opened read-only and is
  never modified.

## Common Pitfalls

- A header with a BOM or stray spaces is tolerated, but a missing required column
  aborts before any report is written.
- An unparseable or malformed date argument fails cleanly; a date that simply has no
  rows still produces a valid report.
- Do not hand-edit `report.md` and expect verification to pass; change the script or
  the source CSV.
- If the report exists but verification fails, fix the cause rather than deleting it.

## Verification Checklist

- [ ] `SKILL.md` starts with the required frontmatter and the script's three header lines are unchanged.
- A normal date produces a report with all five counts and correct station numbers.
- A duplicate row and a blank `temp_f` row are both listed in their own sections.
- [ ] A date with no rows produces a clear empty result and still verifies.
- [ ] A deliberate report edit makes the helper fail rather than print success.