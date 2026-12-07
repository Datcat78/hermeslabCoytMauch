# INF601 Hermes Lab

Coyt Mauch. In this lab I used the Hermes agent on the course server to run
three small weather-data automations, then taught it a reusable skill. All the
evidence is in this repo: the prompts I sent, Hermes's replies, the output
files, and the checks I ran on them.

## Agent Setup

- **Hermes** runs on the course server as the user `hermes`, whose home folder
  is `/opt/data`. I reached it two ways:
  - **Telegram bot.** I used this first, for automations 1 and 2.
  - **Command line over SSH,** with `/opt/hermes/bin/hermes chat`. I switched
    to this after the Telegram session gave contradictory row counts and then
    stopped with "Context length exceeded." Every later step ran in a fresh
    SSH session.
- **Working files** are in `~/hermeslab-work/` on the server: `input/`,
  `inbox/` and `runs/`.
- **Approvals.** The command-line version asks me to approve risky commands,
  and it denies a command automatically if I don't answer within about 60
  seconds.
- **Claude Code** ran in VS Code on my laptop, in this repo. I pasted Hermes's
  replies to it. It reviewed them, suggested follow-up prompts, checked the
  files I copied down with `scp`, and made the commits.
- **Privacy.** The server address, SSH port and any `.env` or credentials are
  kept out of the repo. `.gitignore` excludes `.env` files.

## Three Automations

Each run folder has the transcript of the prompts and Hermes's replies,
exactly as pasted except that long box-drawing border lines are shortened. It
also has the files Hermes produced, copied from the server, and a short
"Local verification" or "Review notes" section with my independent checks.

| Run | Task | Verified result |
|---|---|---|
| [`runs/01-clean-data`](runs/01-clean-data) | Clean `observations.csv`: drop exact duplicates, reject rows with a blank `temp_f`, keep the input unchanged. Hermes wrote `clean.py` to do it. | 7 data rows became 5 in `cleaned.csv` and 1 in `rejected.csv` (Salina 12:00, blank `temp_f`). 1 duplicate was removed (Hays 12:00). The copy of the input matches the original exactly (md5 `67b98718…`). |
| [`runs/02-organize-files`](runs/02-organize-files) | Copy each `inbox/` export into `archived/<station>/<date>.csv`, using the station and date inside the file. Propose the mapping and wait for my review first. | 3 files were copied, not moved, with 0 flagged and 0 collisions. Every archived file's md5 matches its inbox original and `mapping.csv`. |
| [`runs/03-daily-report`](runs/03-daily-report) | In a fresh session, use the `daily-weather-report` skill to report on 2026-11-20. | `report.md`: 7 rows read, 1 duplicate, 1 rejected, 5 used. Hays: 3 readings, min 38.0 / max 52.0 / avg 46.0 °F, max wind 14.0 mph. Salina: 2 readings, 41.0 / 54.0 / 47.5 °F, max wind 11.0 mph. The md5 matches a value computed locally before the run. |

## Reusable Skill

[`skill/daily-weather-report/`](skill/daily-weather-report) holds `SKILL.md`
and `scripts/daily_report.py`. On the server they live in
`/opt/data/.hermes/skills/daily-weather-report/`.

```bash
python3 daily_report.py CSV_PATH REPORT_DATE OUTPUT_FOLDER
```

**What the script does:**
1. Filters the CSV to one date.
2. Removes exact duplicate rows.
3. Rejects rows whose `temp_f` is blank or not a number.
4. Computes per-station count, min, max and average temperature, plus maximum
   wind.
5. Writes `report.md`.
6. Reopens the report and checks every number against the CSV. It also checks
   that the input file's hash didn't change.
7. Exits with an error if any check fails.

**History.** Each version is a separate commit:

1. **`b82236f`: v1,** written by Hermes in a session dedicated to creating the
   skill.
2. **`b0ed4ac`: bug fix.** My local tests found that a date where every row is
   rejected wrote `report.md` and then failed its own verification. Hermes
   fixed it, and I re-ran the tests.
3. **`7a51b97`: moved.** In the first run 3 attempt, Hermes's `skill_view`
   reported the skill as "not found". The skill had been installed in
   `/opt/data/skills`, which Hermes doesn't search. Hermes found the cause,
   then moved the skill into `/opt/data/.hermes/skills` and updated the
   script path in `SKILL.md`.

**Known limitations:**
- The verification recomputes the numbers with the same logic that produced
  them, so it would miss a logic error shared by both. That's why I also
  checked the numbers independently.
- It doesn't notice edits outside the tables. For example, it misses a changed
  `None.` line or a stray row appended to the end of an all-rejected report.
- In `SKILL.md`, line 58 says "both Markdown tables" when the report has four,
  and two checklist items lost their `[ ]` boxes.

## How I Directed Hermes

**What worked:**
- **Ask for raw evidence.** I asked for `cat -A`, `od -c`,
  `tail -n +2 | wc -l`, `md5sum` and `cmp` output, and told Hermes to "report
  only counts that appear in that output."
- **Plan, review, approve.** "Don't copy or move anything yet. Wait for my
  review." Then a separate approval prompt.
- **Check Hermes's numbers against each other.** In run 2, `ls` said 39 bytes,
  which contradicted Hermes's own claim about the file.
- **Use fresh SSH sessions** instead of one long Telegram chat.
- **Predict the result before Hermes runs.** I computed the md5 of `report.md`
  locally first, so Hermes's displayed output couldn't mislead me.
- **Keep fix prompts small and scoped** ("change only the script path on line
  27"), then confirm with checksums.
- **Answer approval prompts quickly,** choosing "allow once".

**Iteration: what went wrong and how I corrected it:**

- **Run 1 (Telegram):**
  - Hermes wrote the CSVs with `echo -e` strings. Each file ended up as a
    single quoted line, with a literal `n` where each newline should be.
  - Hermes's reply claimed 1 cleaned row and 8 input rows. Its
    `validation.md` claimed 0 cleaned rows and that every row was rejected.
  - It also left behind an empty stray file named `validation.mdn##`.
  - **Fix:** I redid the run in a fresh SSH session. Hermes wrote a script
    (`clean.py`) and showed the raw counts. It also found and fixed two bugs
    of its own: CRLF line endings and the wording "1 data rows". Then it
    removed the stray file, only after I approved.
- **Run 2:**
  - The Telegram attempt ran out of context.
  - Over SSH, Hermes said `export_c.csv` had no trailing newline. `ls` showed
    39 bytes, which is only possible with one. When I asked for `od -c`,
    Hermes admitted its claim was wrong.
  - During checks that were supposed to be read-only, it ran `mkdir -p ~/tmp`.
    It also ran a broken `cp` loop that dropped three stray copies into
    `archived/`. I had it account for both, compare md5s, and remove exactly
    those files.
  - When an approval prompt timed out, Hermes treated it as me denying the
    command, then ran `cmp` a different way.
- **Skill creation and fix:**
  - My prompt said to leave the first real run for a fresh session, but Hermes
    ran the script on the real observations anyway.
  - It said it would handle rows with extra fields and duplicate column names,
    but neither change made it into the code.
  - In the bug-fix session, the diff Hermes showed left out the main change.
    It had saved its "before" copy after it had already started editing.
  - It also changed a test instead of closing a gap, while reporting that the
    gap was caught.
- **Run 3:**
  - In the first attempt, `skill_view` couldn't find the skill. The run only
    worked because my prompt included the skill's path.
  - **Fix:** a diagnosis prompt, then a move. The second attempt, in a fresh
    session, found the skill on its own.
  - Hermes's displayed `cat` output dropped the Markdown headings. Its
    `ls -la` output didn't match the server when I checked over plain SSH. The
    md5 hashes proved the actual files were correct.

## Hermes vs. Claude Code

| | Hermes | Claude Code |
|---|---|---|
| Where it runs | On the server, next to the data. I reach it through Telegram or SSH. | On my laptop, inside the git repo. |
| Strengths | Runs commands on the server directly. Skills persist and can be reused in new sessions. Diagnosed its own skill lookup problem by reading its own source code. Approval prompts catch risky commands. | Every change is a git diff that I can review or undo. Good for independent checks, local tests (including edited-report tests) and writing up evidence. |
| Weaknesses I saw | Output labeled "raw" was sometimes reformatted or wrong. Made confident false claims about counts and bytes. Had side effects during read-only checks. Its self-improvement feature can rewrite skills unprompted (it patched `data-export-audit`). The Telegram chat ran out of context. | Couldn't reach the server itself, so I relayed every prompt and ran `scp`. Also made mistakes: it never tested whether Hermes could find the skill, and it made two transcription errors, which it caught before committing. |

Overall: Hermes is good at doing work on the server. Claude Code is good at
checking that work and keeping a reviewable record of it.

## Final Project Decision

This lab feeds directly into my **Week 13 final-project outline** for the
weather dashboard. For that project I will use **both tools, with separate
roles**:

- **Claude Code** will build the dashboard code in my repo, where I can test
  it, review the diffs and keep the git history.
- **Hermes** will run the server-side jobs. For example, it can run the
  `daily-weather-report` skill each day to produce the data the dashboard
  shows, and send a summary over Telegram.

The Agent Skill confirms my original Week 13 outline: in a fresh session,
Hermes found the installed `daily-weather-report` skill by name and generated
a report that I could verify against the CSV.

**What I'll carry over from this lab:**
- Install skills in `/opt/data/.hermes/skills` and confirm them with
  `skill_view`.
- Record each skill's md5 and watch for self-improvement patches.
- Ask Hermes for raw output.
- Check its results by hash or by recomputing them, not by trusting what it
  displays.

## AI Usage

- **Hermes Agent** (on the course server) did the three automations. It wrote
  `clean.py` and the `daily-weather-report` skill, including
  `daily_report.py`, and produced every output file in `runs/`.
- **Claude Code** (Claude Opus 5.5, in VS Code):
  - drafted most of the prompts I sent to Hermes
  - reviewed Hermes's replies
  - ran independent local checks: row counts, md5s, recomputed statistics,
    and tests of the skill script
  - wrote the transcript files from the text I pasted, unchanged except for
    shortened border lines
  - drafted this README
  - made the git commits, each marked as co-authored
- **ChatGPT** helped me troubleshoot the initial setup of my Hermes Telegram
  bot.
- **I** sent every prompt to Hermes and approved its commands. I copied files
  with `scp` and `ssh`, and made the decisions: redoing run 1, approving the
  copies in run 2, fixing and moving the skill, and choosing the final-project
  tooling.
- **Script headers.** Both submitted scripts start with the required INF601 /
  Coyt Mauch / Hermes Lab header.
