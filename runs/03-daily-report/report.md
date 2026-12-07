# Daily Station Weather Report

Source CSV: `/opt/data/hermeslab-work/input/observations.csv`
Report date: `2026-11-20`

| Metric | Value |
|---|---:|
| Data rows read | 7 |
| Rows for report date | 7 |
| Exact duplicates removed | 1 |
| Rows rejected | 1 |
| Rows used | 5 |

## Station Summary

| Station | Readings | Min °F | Max °F | Average °F | Max Wind mph |
|---|---:|---:|---:|---:|---:|
| Hays | 3 | 38.0 | 52.0 | 46.0 | 14.0 |
| Salina | 2 | 41.0 | 54.0 | 47.5 | 11.0 |

## Rejected Rows

| Line | Station | Date | Time | Temp °F | Wind mph | Reason |
|---:|---|---|---|---:|---:|---|
| 7 | Salina | 2026-11-20 | 12:00 |  | 10 | blank temp_f |

## Removed Duplicates

| Line | Station | Date | Time | Temp °F | Wind mph |
|---:|---|---|---|---:|---:|
| 4 | Hays | 2026-11-20 | 12:00 | 52 | 14 |
