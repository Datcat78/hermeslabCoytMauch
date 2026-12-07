Validation Summary

Rules applied
- Keep the header row unchanged.
- Drop exact duplicate rows, keeping the first occurrence.
- Reject any row with an empty temp_f field.
- Write all remaining rows to cleaned.csv and rejected row to rejected.csv.
- Copy the input to observations.csv in this folder; the input is not modified.

Removed duplicate row(s)
- Hays,2026-11-20,12:00,52,14

Rejected row(s)
- Salina,2026-11-20,12:00,,10

Row counts
- observations.csv: 7 data rows
- cleaned.csv: 5 data rows
- rejected.csv: 1 data row
