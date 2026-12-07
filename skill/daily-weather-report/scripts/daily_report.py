# INF601 - Advanced Programming in Python
# Coyt Mauch
# Hermes Lab

"""Generate and verify a daily station weather report from a local observations CSV.

Usage:
    python3 daily_report.py CSV_PATH REPORT_DATE OUTPUT_FOLDER

The input CSV is opened read-only and is never modified. The report is written to
OUTPUT_FOLDER/report.md, then re-read from disk and checked against the source CSV
before the script exits successfully.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import math
import os
import re
import statistics
import sys
import tempfile
from collections import OrderedDict
from datetime import date, datetime
from pathlib import Path

REQUIRED_COLUMNS = ("station", "date", "time", "temp_f", "wind_mph")
DATE_FORMATS = ("%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y", "%m/%d/%y")
REPORT_FILENAME = "report.md"
TABLE_SEPARATOR = re.compile(r"^\|[\s:|-]+\|$")
COUNT_ROW = re.compile(r"^\|\s*([^|]+?)\s*\|\s*(\d+)\s*\|\s*$")


class ReportError(Exception):
    """Raised when the inputs cannot produce a report."""


def parse_date(value: str) -> date | None:
    """Return a date for common input formats, or None when unparseable."""
    text = value.strip()
    if not text:
        return None
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def finite_float(value: str) -> float | None:
    """Parse a finite float, or return None for blank/non-numeric/non-finite input."""
    if value == "":
        return None
    try:
        number = float(value)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def read_rows(csv_path: Path) -> list[dict[str, object]]:
    """Read the CSV and return data rows with the five required fields plus line number."""
    try:
        handle = csv_path.open(newline="", encoding="utf-8-sig")
    except OSError as exc:
        raise ReportError(f"cannot open {csv_path}: {exc}") from exc

    with handle:
        reader = csv.reader(handle)
        try:
            raw_header = next(reader)
        except StopIteration as exc:
            raise ReportError(f"{csv_path} is empty; expected a header row.") from exc

        header = [name.strip() for name in raw_header]
        missing = [name for name in REQUIRED_COLUMNS if name not in header]
        if missing:
            # Match required column names case-insensitively, but fail clearly on ambiguity.
            canonical = header[:]
            normalized: dict[str, list[int]] = {}
            for index, name in enumerate(canonical):
                normalized.setdefault(name.casefold(), []).append(index)
            unresolved = [name for name in missing if len(normalized.get(name.casefold(), [])) != 1]
            if unresolved:
                found = ", ".join(header) if header else "(none)"
                raise ReportError(
                    f"{csv_path} is missing required column(s): {', '.join(unresolved)}. "
                    f"Columns found: {found}."
                )
            for position in missing:
                canonical[normalized[position.casefold()][0]] = position
            header = canonical

        positions = {name: header.index(name) for name in REQUIRED_COLUMNS}
        rows: list[dict[str, object]] = []
        for line_number, values in enumerate(reader, start=2):
            if not values or all(not value.strip() for value in values):
                continue
            padded = values + [""] * max(0, len(header) - len(values))
            rows.append(
                {
                    "line": line_number,
                    **{
                        name: padded[positions[name]].strip()
                        for name in REQUIRED_COLUMNS
                    },
                }
            )
    return rows


def analyze(rows: list[dict[str, object]], report_date: str) -> dict[str, object]:
    """Filter to the report date, drop duplicates, reject unusable rows, and summarize."""
    target = parse_date(report_date)
    if target is None:
        raise ReportError(
            f"cannot parse report date {report_date!r}; use YYYY-MM-DD or M/D/YYYY"
        )

    selected = [row for row in rows if parse_date(str(row["date"])) == target]

    seen: set[tuple[str, ...]] = set()
    duplicates: list[dict[str, object]] = []
    kept: list[dict[str, object]] = []
    for row in selected:
        key = tuple(str(row[name]) for name in REQUIRED_COLUMNS)
        if key in seen:
            duplicates.append(row)
            continue
        seen.add(key)
        kept.append(row)

    rejected: list[tuple[dict[str, object], str]] = []
    valid: list[dict[str, object]] = []
    for row in kept:
        if str(row["station"]) == "":
            rejected.append((row, "blank station"))
            continue
        if str(row["temp_f"]) == "":
            rejected.append((row, "blank temp_f"))
            continue
        if finite_float(str(row["temp_f"])) is None:
            rejected.append((row, "non-numeric temp_f"))
            continue
        if str(row["wind_mph"]) != "" and finite_float(str(row["wind_mph"])) is None:
            rejected.append((row, "non-numeric wind_mph"))
            continue
        valid.append(row)

    grouped: "OrderedDict[str, dict[str, object]]" = OrderedDict()
    for row in valid:
        station = str(row["station"])
        entry = grouped.setdefault(station, {"count": 0, "temps": [], "winds": []})
        entry["count"] += 1  # type: ignore[operator]
        entry["temps"].append(float(str(row["temp_f"])))  # type: ignore[union-attr]
        if str(row["wind_mph"]) != "":
            entry["winds"].append(float(str(row["wind_mph"])))  # type: ignore[union-attr]

    stations: list[dict[str, object]] = []
    for station in sorted(grouped):
        entry = grouped[station]
        temps = entry["temps"]
        winds = entry["winds"]
        stations.append(
            {
                "station": station,
                "count": len(temps),
                "min": min(temps),
                "max": max(temps),
                "avg": statistics.mean(temps),
                "max_wind": max(winds) if winds else None,
            }
        )

    return {
        "date": target.isoformat(),
        "total_rows": len(rows),
        "selected_rows": len(selected),
        "duplicates": duplicates,
        "rejected": rejected,
        "valid": valid,
        "stations": stations,
    }


def _wind_text(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.1f}"


def render_report(analysis: dict[str, object], csv_path: Path, report_date_text: str) -> str:
    """Build the Markdown report text."""
    lines = [
        "# Daily Station Weather Report",
        "",
        f"Source CSV: `{csv_path}`",
        f"Report date: `{report_date_text}`",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Data rows read | {analysis['total_rows']} |",
        f"| Rows for report date | {analysis['selected_rows']} |",
        f"| Exact duplicates removed | {len(analysis['duplicates'])} |",
        f"| Rows rejected | {len(analysis['rejected'])} |",
        f"| Rows used | {len(analysis['valid'])} |",
        "",
        "## Station Summary",
        "",
    ]

    if analysis["stations"]:
        lines.extend(
            [
                "| Station | Readings | Min °F | Max °F | Average °F | Max Wind mph |",
                "|---|---:|---:|---:|---:|---:|",
            ]
        )
        for station in analysis["stations"]:
            lines.append(
                f"| {station['station']} | {station['count']} | {station['min']:.1f} | "
                f"{station['max']:.1f} | {station['avg']:.1f} | "
                f"{_wind_text(station['max_wind'])} |"
            )
    else:
        lines.append("No station observations were available for this date.")

    lines.extend(["", "## Rejected Rows", ""])

    if analysis["rejected"]:
        lines.extend(
            [
                "| Line | Station | Date | Time | Temp °F | Wind mph | Reason |",
                "|---:|---|---|---|---:|---:|---|",
            ]
        )
        for row, reason in analysis["rejected"]:
            lines.append(
                f"| {row['line']} | {row['station']} | {row['date']} | {row['time']} | "
                f"{row['temp_f'] or ''} | {row['wind_mph'] or ''} | {reason} |"
            )
    else:
        lines.append("None.")

    lines.extend(["", "## Removed Duplicates", ""])

    if analysis["duplicates"]:
        lines.extend(
            [
                "| Line | Station | Date | Time | Temp °F | Wind mph |",
                "|---:|---|---|---|---:|---:|",
            ]
        )
        for row in analysis["duplicates"]:
            lines.append(
                f"| {row['line']} | {row['station']} | {row['date']} | {row['time']} | "
                f"{row['temp_f'] or ''} | {row['wind_mph'] or ''} |"
            )
    else:
        lines.append("None.")

    lines.append("")
    return "\n".join(lines)


def _read_tables(lines: list[str]) -> list[tuple[list[str], list[list[str]]]]:
    """Return all pipe tables in the file as (header, rows)."""
    tables: list[tuple[list[str], list[list[str]]]] = []
    index = 0
    while index < len(lines):
        if (
            lines[index].lstrip().startswith("|")
            and index + 1 < len(lines)
            and TABLE_SEPARATOR.match(lines[index + 1].strip())
        ):
            header = [cell.strip() for cell in lines[index].strip().strip("|").split("|")]
            index += 2
            body: list[list[str]] = []
            while index < len(lines) and lines[index].lstrip().startswith("|"):
                body.append(
                    [cell.strip() for cell in lines[index].strip().strip("|").split("|")]
                )
                index += 1
            tables.append((header, body))
        else:
            index += 1
    return tables


def _expected(csv_path: Path, report_date: str) -> dict[str, object]:
    """Independently recompute the expected counts, lists, and station numbers."""
    target = parse_date(report_date)
    if target is None:
        raise ReportError(
            f"cannot parse report date {report_date!r}; use YYYY-MM-DD or M/D/YYYY"
        )

    rows = read_rows(csv_path)
    selected = [row for row in rows if parse_date(str(row["date"])) == target]

    duplicates: list[int] = []
    kept: list[dict[str, object]] = []
    seen: set[tuple[str, ...]] = set()
    for row in selected:
        key = tuple(str(row[name]) for name in REQUIRED_COLUMNS)
        if key in seen:
            duplicates.append(int(row["line"]))
        else:
            seen.add(key)
            kept.append(row)

    rejected: dict[int, str] = {}
    station_temps: "OrderedDict[str, list[float]]" = OrderedDict()
    station_winds: "OrderedDict[str, list[float]]" = OrderedDict()
    for row in kept:
        if str(row["station"]) == "":
            rejected[int(row["line"])] = "blank station"
            continue
        if str(row["temp_f"]) == "":
            rejected[int(row["line"])] = "blank temp_f"
            continue
        if finite_float(str(row["temp_f"])) is None:
            rejected[int(row["line"])] = "non-numeric temp_f"
            continue
        if str(row["wind_mph"]) != "" and finite_float(str(row["wind_mph"])) is None:
            rejected[int(row["line"])] = "non-numeric wind_mph"
            continue
        station = str(row["station"])
        station_temps.setdefault(station, []).append(float(str(row["temp_f"])))
        if str(row["wind_mph"]) != "":
            station_winds.setdefault(station, []).append(float(str(row["wind_mph"])))

    stations: dict[str, dict[str, object]] = {}
    for station, temps in station_temps.items():
        winds = station_winds.get(station, [])
        stations[station] = {
            "count": len(temps),
            "min": f"{min(temps):.1f}",
            "max": f"{max(temps):.1f}",
            "avg": f"{statistics.mean(temps):.1f}",
            "max_wind": "n/a" if not winds else f"{max(winds):.1f}",
        }

    return {
        "total_rows": len(rows),
        "selected_rows": len(selected),
        "duplicate_lines": duplicates,
        "rejected": rejected,
        "stations": stations,
    }


def _parse_report(report_path: Path) -> dict[str, object]:
    try:
        text = report_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ReportError(f"cannot re-open report {report_path}: {exc}") from exc

    lines = text.splitlines()
    tables = _read_tables(lines)

    counts: dict[str, int] = {}
    station_table: tuple[list[str], list[list[str]]] | None = None
    rejected_table: tuple[list[str], list[list[str]]] | None = None
    duplicate_table: tuple[list[str], list[list[str]]] | None = None

    for header, body in tables:
        if "Metric" in header and "Value" in header:
            for row in body:
                if len(row) != 2:
                    continue
                match = COUNT_ROW.match(f"| {row[0]} | {row[1]} |")
                if match:
                    counts[match.group(1).strip()] = int(match.group(2))
        elif "Readings" in header and "Average °F" in header:
            station_table = (header, body)
        elif "Reason" in header:
            rejected_table = (header, body)
        elif "Temp °F" in header and "Reason" not in header:
            duplicate_table = (header, body)

    if station_table is None:
        if counts.get("Rows for report date") == 0:
            start = text.find("## Station Summary")
            end = text.find("## Rejected Rows")
            section = text[start:end].strip() if start != -1 and end != -1 else ""
            rejected_start = text.find("## Rejected Rows")
            duplicates_start = text.find("## Removed Duplicates")
            rejected_section = (
                text[rejected_start:duplicates_start].strip()
                if rejected_start != -1 and duplicates_start != -1
                else ""
            )
            duplicates_section = text[duplicates_start:].strip()
            if (
                section == "## Station Summary\n\nNo station observations were available for this date."
                and rejected_section == "## Rejected Rows\n\nNone."
                and duplicates_section == "## Removed Duplicates\n\nNone."
            ):
                return {
                    "counts": counts,
                    "stations": [],
                    "rejected": [],
                    "duplicates": [],
                    "has_station_table": False,
                    "station_section": section,
                }
        raise ReportError("report has no station summary table")
    if not any("Rows used" in key for key in counts):
        raise ReportError("report is missing the counts block")

    return {
        "counts": counts,
        "stations": station_table[1] if station_table else [],
        "rejected": rejected_table[1] if rejected_table else [],
        "duplicates": duplicate_table[1] if duplicate_table else [],
        "has_station_table": True,
    }


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_report(report_path: Path, csv_path: Path, report_date: str) -> list[str]:
    """Reopen the report and check every number against the source CSV."""
    expected = _expected(csv_path, report_date)
    parsed = _parse_report(report_path)
    rows_by_line: dict[int, dict[str, object]] = {}
    for row in read_rows(csv_path):
        rows_by_line[int(row["line"])] = row
    counts = parsed["counts"]
    if not isinstance(counts, dict):
        raise ReportError("could not read counts from the report")

    expected_counts = {
        "Data rows read": expected["total_rows"],
        "Rows for report date": expected["selected_rows"],
        "Exact duplicates removed": len(expected["duplicate_lines"]),
        "Rows rejected": len(expected["rejected"]),
        "Rows used": len(expected["stations"]) and sum(
            int(station["count"]) for station in expected["stations"].values()
        ),
    }

    problems: list[str] = []
    for label, wanted in expected_counts.items():
        if counts.get(label) != wanted:
            problems.append(f"{label}: report says {counts.get(label)!r}, CSV implies {wanted}")

    if parsed["has_station_table"]:
        parsed_stations = {}
        for row in parsed["stations"]:
            if len(row) != 6:
                problems.append(f"station row has {len(row)} cells: {row}")
                continue
            parsed_stations[row[0]] = {
                "count": row[1],
                "min": row[2],
                "max": row[3],
                "avg": row[4],
                "max_wind": row[5],
            }
    else:
        parsed_stations = {}

    expected_stations = expected["stations"]
    if not isinstance(expected_stations, dict):
        raise ReportError("internal error: expected station data is not a mapping")
    if parsed["has_station_table"] and not parsed["stations"]:
        problems.append("station table has no data rows")
    if not parsed["has_station_table"] and parsed.get("station_section") != (
        "## Station Summary\n\nNo station observations were available for this date."
    ):
        problems.append("station summary section is not the empty-date notice")

    if set(parsed_stations) != set(expected_stations):
        problems.append(
            "station list differs: "
            f"report={sorted(parsed_stations)} csv={sorted(expected_stations)}"
        )
    for station, values in expected_stations.items():
        if station not in parsed_stations:
            continue
        for field in ("count", "min", "max", "avg", "max_wind"):
            if parsed_stations[station][field] != str(values[field]):
                problems.append(
                    f"{station} {field}: report says "
                    f"{parsed_stations[station][field]!r}, CSV implies {values[field]!r}"
                )

    for label, table in (
        ("rejected", parsed["rejected"]),
        ("duplicates", parsed["duplicates"]),
        ("station", parsed["stations"]),
    ):
        for index, row in enumerate(table, start=1):
            if not row or not any(cell.strip() for cell in row):
                problems.append(f"{label} table has an empty row #{index}")
            elif label != "rejected" and any(not cell for cell in row):
                problems.append(f"{label} table row #{index} has an empty cell: {row}")

    rejected_lines: list[int] = []
    for row in parsed["rejected"]:
        if not row or not row[0].strip().isdigit():
            problems.append(f"rejected table has a non-numeric line cell: {row}")
            continue
        rejected_lines.append(int(row[0]))
    if rejected_lines != list(expected["rejected"]):
        problems.append(
            f"rejected rows: report lists lines {rejected_lines}, CSV implies "
            f"{list(expected['rejected'])}"
        )
    for row in parsed["rejected"]:
        if len(row) != 7:
            problems.append(f"rejected row has {len(row)} cells: {row}")
            continue
        line_number = int(row[0])
        reason = expected["rejected"].get(line_number)
        if reason is not None and row[6] != reason:
            problems.append(f"rejected line {line_number}: report says {row[6]!r}, CSV implies {reason!r}")
        if reason is not None:
            line = rows_by_line.get(line_number, {})
            if row[1] != str(line.get("station", row[1])):
                problems.append(f"rejected line {line_number}: station does not match CSV")
            if row[2] != str(line.get("date", row[2])):
                problems.append(f"rejected line {line_number}: date does not match CSV")
            if row[3] != str(line.get("time", row[3])):
                problems.append(f"rejected line {line_number}: time does not match CSV")

    duplicate_lines: list[int] = []
    for row in parsed["duplicates"]:
        if not row or not row[0].strip().isdigit():
            problems.append(f"duplicates table has a non-numeric line cell: {row}")
            continue
        duplicate_lines.append(int(row[0]))
    if duplicate_lines != expected["duplicate_lines"]:
        problems.append(
            f"duplicates: report lists lines {duplicate_lines}, CSV implies "
            f"{expected['duplicate_lines']}"
        )
    for row in parsed["duplicates"]:
        if not row or not row[0].strip().isdigit():
            problems.append(f"duplicates table has a non-numeric line cell: {row}")
            continue
        if len(row) != 6:
            problems.append(f"duplicate row has {len(row)} cells: {row}")
            continue
        line_number = int(row[0])
        line = rows_by_line.get(line_number, {})
        for position, field in enumerate(("station", "date", "time", "temp_f", "wind_mph"), start=1):
            if row[position] != str(line.get(field, row[position])):
                problems.append(f"duplicate line {line_number}: {field} does not match CSV")

    if problems:
        raise ReportError("verification failed:\n- " + "\n- ".join(problems))
    return [
        f"counts match ({expected['total_rows']} rows read, {len(expected['rejected'])} rejected, "
        f"{len(expected['duplicate_lines'])} duplicates removed)",
        f"station statistics match ({len(expected_stations)} stations)",
        "rejected-row and duplicate listings match",
    ]


def write_report(report_path: Path, text: str) -> None:
    """Write the report atomically so a partial file is never left behind."""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{report_path.name}.", suffix=".tmp", dir=report_path.parent
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        os.replace(temporary_name, report_path)
    except BaseException:
        if os.path.exists(temporary_name):
            os.unlink(temporary_name)
        raise


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Generate report.md for one date from a station observations CSV and "
            "verify every number against the source file."
        )
    )
    parser.add_argument("csv_path", help="path to the observations CSV (read-only)")
    parser.add_argument("report_date", help="date to report, e.g. 2026-11-20")
    parser.add_argument("output_folder", help="folder for report.md (created if needed)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    csv_path = Path(args.csv_path).expanduser().resolve()
    output_folder = Path(args.output_folder).expanduser().resolve()
    report_path = output_folder / REPORT_FILENAME

    if not csv_path.is_file():
        print(f"error: CSV not found: {csv_path}", file=sys.stderr)
        return 2
    if report_path == csv_path:
        print("error: refusing to overwrite the input CSV with report.md", file=sys.stderr)
        return 2

    try:
        input_hash = sha256(csv_path)
        rows = read_rows(csv_path)
        analysis = analyze(rows, args.report_date)
        report_text = render_report(analysis, csv_path, args.report_date)
        write_report(report_path, report_text)
        checks = verify_report(report_path, csv_path, args.report_date)
        if sha256(csv_path) != input_hash:
            raise ReportError("input CSV changed while the report was being written")
    except ReportError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(f"Report written: {report_path}")
    print(
        f"Rows: {analysis['total_rows']} read, {analysis['selected_rows']} for "
        f"{analysis['date']}, {len(analysis['duplicates'])} duplicate(s) removed, "
        f"{len(analysis['rejected'])} rejected, {len(analysis['valid'])} used"
    )
    print(
        "Stations: "
        + (", ".join(f"{s['station']} ({s['count']})" for s in analysis["stations"]) or "none")
    )
    for check in checks:
        print(f"Verified: {check}")
    return 0


if __name__ == "__main__":
    sys.exit(main())