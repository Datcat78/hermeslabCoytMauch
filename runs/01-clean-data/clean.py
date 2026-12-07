# INF601 - Advanced Programming in Python
# Coyt Mauch
# Hermes Lab

"""Clean the raw weather observations.

Rules:
  * The header row is kept as-is.
  * Exact duplicate rows are dropped, keeping the first occurrence.
  * Rows with an empty temp_f field are rejected.
  * Every remaining row is written to cleaned.csv.
  * The input is copied to observations.csv in the output folder.
  * The input file itself is never modified.
"""

import csv
import os
import shutil

INPUT = os.path.expanduser("~/hermeslab-work/input/observations.csv")
OUTDIR = os.path.expanduser("~/hermeslab-work/runs/01-clean-data")
OBSERVATIONS = os.path.join(OUTDIR, "observations.csv")
CLEANED = os.path.join(OUTDIR, "cleaned.csv")
REJECTED = os.path.join(OUTDIR, "rejected.csv")
VALIDATION = os.path.join(OUTDIR, "validation.md")

TEMP_FIELD = "temp_f"


def main():
    with open(INPUT, newline="", encoding="utf-8") as fh:
        raw_rows = list(csv.reader(fh))

    if not raw_rows:
        raise SystemExit(f"no header found in {INPUT}")

    header = raw_rows[0]
    if TEMP_FIELD not in header:
        raise SystemExit(f"missing {TEMP_FIELD} column in {INPUT}")
    temp_idx = header.index(TEMP_FIELD)

    data_rows = [r for r in raw_rows[1:] if any(cell.strip() for cell in r)]

    seen = set()
    duplicates = []
    rejected = []
    cleaned = []

    for row in data_rows:
        key = tuple(row)
        if key in seen:
            duplicates.append(row)
            continue
        seen.add(key)

        if len(row) <= temp_idx or row[temp_idx].strip() == "":
            rejected.append(row)
            continue

        cleaned.append(row)

    # Write the cleaned and rejected outputs (fresh, well-formed CSVs).
    with open(CLEANED, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(cleaned)

    with open(REJECTED, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rejected)

    # Copy the untouched input into the output folder.
    shutil.copyfile(INPUT, OBSERVATIONS)

    # Re-read what we actually wrote so the report reflects the files on disk.
    def count_data_rows(path):
        with open(path, newline="", encoding="utf-8") as fh:
            rows = list(csv.reader(fh))
        return len(rows) - 1 if rows else 0

    def describe(n):
        return f"{n} data row" + ("" if n == 1 else "s")

    lines = []
    lines.append("Validation Summary")
    lines.append("")
    lines.append("Rules applied")
    lines.append("- Keep the header row unchanged.")
    lines.append("- Drop exact duplicate rows, keeping the first occurrence.")
    lines.append("- Reject any row with an empty temp_f field.")
    lines.append("- Write all remaining rows to cleaned.csv and rejected row to rejected.csv.")
    lines.append("- Copy the input to observations.csv in this folder; the input is not modified.")
    lines.append("")
    lines.append("Removed duplicate row(s)")
    if duplicates:
        for row in duplicates:
            lines.append("- " + ",".join(row))
    else:
        lines.append("- None")
    lines.append("")
    lines.append("Rejected row(s)")
    if rejected:
        for row in rejected:
            lines.append("- " + ",".join(row))
    else:
        lines.append("- None")
    lines.append("")
    lines.append("Row counts")
    lines.append(f"- observations.csv: {describe(count_data_rows(OBSERVATIONS))}")
    lines.append(f"- cleaned.csv: {describe(count_data_rows(CLEANED))}")
    lines.append(f"- rejected.csv: {describe(count_data_rows(REJECTED))}")
    lines.append("")

    with open(VALIDATION, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))

    print(f"read: {INPUT}")
    print(f"cleaned: {len(cleaned)}  rejected: {len(rejected)}  duplicates: {len(duplicates)}")


if __name__ == "__main__":
    main()
