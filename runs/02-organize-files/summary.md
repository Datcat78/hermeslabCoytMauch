# Organization Results

## Rule

Each CSV in `~/hermeslab-work/inbox/` has one data row. The station and date are read from the file's
contents, not its filename, and the file is copied (never moved) to
`archived/<station>/<date>.csv`, creating directories as needed.

Files with a missing station/date, a value containing path-breaking or hidden characters, or a
destination that collides with another file's would be flagged and not copied.

## Results

| source | station | date | destination | md5 |
| --- | --- | --- | --- | --- |
| export_a.csv | Hays | 2026-11-20 | archived/Hays/2026-11-20.csv | 850dac23877418538d749ceb0dc28193 |
| export_b.csv | Salina | 2026-11-20 | archived/Salina/2026-11-20.csv | ac92afc353026c0b5693cc58904d9958 |
| export_c.csv | Hays | 2026-11-21 | archived/Hays/2026-11-21.csv | db49c4dea216b65d449fe63dc540a111 |

Files copied: 3. Files flagged: 0. Collisions: 0.
