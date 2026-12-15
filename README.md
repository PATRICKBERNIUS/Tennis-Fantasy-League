# Tennis Fantasy League 🎾

An automated scoring pipeline for a fantasy tennis league run with friends in Google Sheets. Each week, a Python script pulls live ATP race points and match results, calculates every team's score, and writes the results back to a shared spreadsheet — no manual data entry.

> **Note:** This README was generated with AI assistance (Claude, by Anthropic) and reviewed by the project author.

---

## The League

Five team owners — **Shelepapi, Churak, Mertka, Berny, and Chino** — each draft six ATP players for the season. Teams score points in three ways:

| Category | Rule |
|---|---|
| **Race points** | Each player's points in the live ATP Race (the season-to-date ranking) |
| **Duels** | **20 points** when your player beats a player owned by another team |
| **Sinner/Alcaraz bonus** | **50 points** when your player beats Jannik Sinner or Carlos Alcaraz |

Players are drafted at the beginning of each season. ONE player can be switched after the French Open. Players who do not play for eight weeks or more may also be switched out. Owners can trade players during the season. Race points follow the current roster, but duel and bonus points only count for matches played *after* the team acquired the player.

**Only events that award ATP ranking points count for duels and bonuses.** That excludes Davis Cup and Laver Cup; United Cup does award points, so it counts.

The point values, the bonus players, and the excluded events all live in `config.json` — see [Configuration](#configuration).

![Summary tab](images/summary.png)
*The Summary tab: season totals, race points, and duel points for all five teams.*

---

## How It Works

```
live-tennis.eu ──────► ATP race points ─┐
                                        ├──► Python (pandas) ──► Google Sheets (gspread)
TennisMyLife CSVs ───► match results ───┘
```

1. **Race points** — The live ATP Race table is scraped from live-tennis.eu with `requests` and `pandas.read_html`, then cleaned (status symbols removed, accents normalized). From mid-November the script switches to the live ATP ranking table instead, to handle the end-of-season points cutoff.
2. **Match data** — TennisMyLife publishes the full ATP match database as CSVs. The script reads their file index at `stats.tennismylife.org/api/data-files`, picks the files covering the current season — the year files, the Challenger and qualifying files, and `ongoing_tourneys.csv` for tournaments still in progress — and concatenates them into one dataframe. Player names are accent-stripped and lowercased once, up front.
3. **Rosters** — Team rosters are read from the Summary tab, and acquisition dates from a Players tab, so the sheet itself is the source of truth for who owns whom.
4. **Per-player reshape** — The CSVs are match-centric: every row has a winner and a loser. The sheet is player-centric. For each player the script selects the rows they appear in, works out which side they were on, and flips result, rank, opponent rank and opponent name to that perspective.
5. **Scoring** — Every win is checked against the other teams' rosters. Duel points land in a per-opponent column (`Duels_<Owner>`), and the script reads each tab's header row to learn which owner columns that tab has.
6. **Output** — Each player's tab is rewritten in a single API call, team race totals go to the Summary, and a "Last updated" timestamp is written at the end of a successful run.

![Player tab](images/player_tab.png)
*A player tab: season match results with duel and bonus points by opponent's team.*

A full run takes roughly 3 minutes — see the note on pacing under [Engineering Notes](#engineering-notes).

---

## Setup

### 1. Get the code

```bash
git clone https://github.com/PATRICKBERNIUS/Tennis-Fantasy-League.git
cd Tennis-Fantasy-League
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS / Linux
pip install -r requirements.txt
```

Requires Python 3.9 or newer.

### 2. Set up Google Sheets access

1. In the [Google Cloud Console](https://console.cloud.google.com/), create a project and enable both the **Google Sheets API** and the **Google Drive API**.
2. Create a **service account**, then create and download a **JSON key** for it.
3. Put the key file in this folder. `.gitignore` excludes `project-*.json`, so a key named that way will not be committed. Never commit a key, and never paste its contents anywhere.
4. Open your spreadsheet and share it with the service account's email address (it looks like `name@project-id.iam.gserviceaccount.com`) with **Editor** access.

### 3. Configure your credentials

Copy `.env.example` to `.env` and fill in both values:

```
GOOGLE_KEY=project-your-key-file.json
SHEET_ID=the-long-id-from-your-sheet-url
```

`GOOGLE_KEY` is the **filename of** the JSON key, not the key's contents. Keeping the key in this folder and using a bare filename is the simplest setup — `run.bat` switches to this folder before running, so the relative name always resolves.

If you do use a full path on Windows, **don't wrap it in quotes**. Quoted values are parsed for backslash escapes, so `"C:\Users\me\tennis_fantasy\key.json"` turns the `\t` into a tab character and the path breaks. Unquoted paths are left alone.

`SHEET_ID` is the segment between `/d/` and `/edit` in the spreadsheet URL.

### 4. Run it

```bash
python tennis_fantasy_league.py
```

The script prints each player's name and match count as it goes, so you can watch its progress.

Set `DRY_RUN = True` at the top of the script for a run that fetches and scores everything but writes nothing — see [Dry runs](#dry-runs).

---

## Configuration

`config.json` holds the league's scoring rules, so they can be changed without editing Python:

```json
{
  "duel_points": 20,
  "bonus_points": 50,
  "bonus_players": ["Jannik Sinner", "Carlos Alcaraz"],
  "excluded_tournaments": ["davis cup", "laver cup"]
}
```

| Key | Meaning |
|---|---|
| `duel_points` | Awarded when your player beats a player owned by another team |
| `bonus_points` | Awarded when your player beats anyone in `bonus_players` |
| `bonus_players` | Matched against the opponent's full name as the data source spells it |
| `excluded_tournaments` | Events that earn no duel or bonus points |

**`excluded_tournaments` entries are matched as fragments, not whole names, and must be written lowercase.** Tournament names carry suffixes — Davis Cup ties are named for the round and the countries involved — so the list holds the distinctive part of the name and any tournament containing it is excluded. Keep entries specific: a fragment like `open` would knock out most of the calendar.

The list exists to encode one rule: events that don't award ATP ranking points don't count. If the tour adds or drops such an event, this is the only thing that needs editing.

Two rules are **not** configurable yet and are still written into the code: the season boundary (the Stockholm handling, which marks where one season ends and the next begins) and the default acquisition date for players absent from the Players tab. The list of season files to download is also year-hardcoded.

### Dry runs

`DRY_RUN` at the top of the script controls whether anything is written to the spreadsheet. With it on, the full pipeline runs — download, reshape, score — and each player prints the number of rows it would have written, plus the race-point values destined for each owner's column, but no cell is touched.

Use it after any change to the scoring logic: run it, compare the printed output against what's currently in the sheet, and only then turn it off. Because each player tab is cleared before it's rewritten, an untested change that fails midway leaves tabs blank.

The committed default is `False`. If you leave it on by accident, the "Last updated" cell won't change, which is the same signal as a failed run.

---

## Spreadsheet Structure

The script reads and writes fixed locations, so the spreadsheet has to match this layout.

### Summary tab

Five team blocks sit side by side, each four columns wide:

| Owner | Roster column | Race points column |
|---|---|---|
| 1st | `D` | `E` |
| 2nd | `H` | `I` |
| 3rd | `L` | `M` |
| 4th | `P` | `Q` |
| 5th | `T` | `U` |

| Cells | Contents |
|---|---|
| `D2`, `H2`, `L2`, `P2`, `T2` | Owner names |
| Rows `3:8` of each roster column | That team's six player names |
| Rows `13:18` of each race-points column | Race points — **written by the script** |
| `E36` | "Last updated" timestamp — **written by the script** |

Those two ranges are the only things the script writes to this tab. The season totals and duel-point blocks elsewhere on the sheet are maintained by spreadsheet formulas that aggregate the race rows and the individual player tabs.

### Players tab

Column A holds a player's name, column B their acquisition date as `YYYYMMDD`. Duel and bonus points only count for matches on or after that date. Players missing from this tab default to November 1st of the previous year.

### Player tabs

**One tab per player**, named exactly as the player appears in the Summary tab.

The script writes columns `A` through `N`, in this order:

| Column | Contents |
|---|---|
| `A` | Result (W/L) |
| `B` | Date (`YYYYMMDD`) |
| `C` | Tournament |
| `D` | Surface |
| `E` | Round |
| `F` | Player's rank |
| `G` | Opponent's rank |
| `H` | Opponent's name |
| `I` | Score |
| `J`–`M` | `Duels_<Owner>`, one per *other* owner |
| `N` | `Sinner/Alcaraz` |

The first nine columns are written by position, so their header text doesn't matter and can be left blank. The four `Duels_` columns are found by name in the header row, so their order among themselves is free — but they must sit immediately after the nine match columns, and the bonus column must come last.

Everything from row 2 down in `A:N` is cleared and rewritten on every run. Columns from `O` rightward are never touched, which is where per-tab notes such as the owner's name and acquisition date can live.

---

## Automation

The script runs weekly on Monday mornings, after most tournaments finish, via **Windows Task Scheduler**. `run.bat` is the entry point: it switches to its own folder, so the task works wherever the repo is cloned, and appends all output and errors to `log.txt`.

The "Last updated" cell only changes when a run completes, which makes a silent failure easy to spot: if the timestamp is stale, something broke.

---

## Troubleshooting

**The timestamp in `E36` is stale.** The run didn't reach the end. Check `log.txt` — the traceback will be at the bottom, and the last player name printed tells you how far it got. Everything after that player is still showing last week's numbers.

**Every duel column is zero.** Almost always a name-matching problem rather than a scoring one. Rosters come from the spreadsheet and matches come from the CSVs, and the two are joined on accent-stripped lowercase names. If a source changes how it spells a player, the lookup returns nothing and scores zero without raising anything. Check that the per-player row counts look sane before suspecting the scoring logic.

**A player has far fewer rows than expected.** Probably a missing source file. The script selects files from TennisMyLife's index by filename prefix, so a file stored under a subfolder — qualifying draws, for example — can be skipped silently. Print the selected file list and confirm it holds everything the season needs.

**`KeyError` on startup.** A key named in the script isn't in `config.json`. The two must agree exactly.

**Row counts don't match the sheet after a source change.** Expected, and worth investigating rather than assuming the new numbers are wrong. See the note on duplicate matches under Engineering Notes.

---

## Repository Structure

```
tennis_fantasy_league.py   # main script
config.json                # league scoring rules
run.bat                    # entry point for Task Scheduler, logs to log.txt
requirements.txt
.env.example               # template for your local .env
images/                    # screenshots used in this README
.gitignore                 # excludes .env, the service account key, and log.txt
LICENSE                    # MIT
```

---

## Engineering Notes

A few problems worth calling out from building this:

- **Name matching across sources.** The same player can appear as "Félix Auger-Aliassime" in one source and "Felix Auger Aliassime" in another. All names are normalized (Unicode accent stripping, lowercasing) before any comparison, and the normalization happens once on the combined dataframe rather than per row.
- **Match-centric data, player-centric sheet.** The CSVs give one row per match with winner and loser columns; the sheet wants one row per match *from a player's point of view*. The reshape turns on a single boolean — was this player the winner — which then selects result, rank, opponent rank and opponent name. Getting that boolean wrong silently inverts a player's whole season.
- **Tournament names aren't clean labels.** Events arrive with suffixes and qualifiers attached, so exclusions match on fragments rather than exact names.
- **Dates are tournament start dates, not match dates.** Every match in a tournament shares the tournament's start date. This is a property of the source data and it means a player acquired mid-tournament only earns duel points from the next tournament onward.
- **Duplicate matches exist in the wild.** The previous data source listed United Cup ties twice, which silently doubled duel points for those matches all season. It was only caught by comparing per-player row counts across two sources. Row counts are a cheap and surprisingly effective integrity check — worth running after any source change.
- **File selection by prefix is fragile.** The TennisMyLife index returns paths as well as filenames, so a naive prefix match on the year quietly drops anything in a subfolder. The symptom is a handful of players short by a few matches, which is easy to mistake for a data discrepancy.
- **Pacing is load-bearing, but not for the reason it used to be.** The sleep in the player loop originally existed to avoid rate limits on the match-data source. That source is now a single download, so the sleep no longer serves that purpose — but it still spaces out the Google Sheets writes, which run two calls per player tab against a per-minute write quota. Removing it would compress sixty-odd writes into a few seconds. It stays until the writes are batched.
- **Building lookups before the main loop.** An early version filled the player-to-owner lookup while iterating over teams, so early teams couldn't detect duels against later ones. The lookup is now built for all 30 players up front.
- **Writing to Sheets efficiently.** Each tab is written in one API call from a dataframe whose column order mirrors the sheet, rather than cell by cell.
- **End-of-season switchover.** The ATP Race table stops being the right source once the season's points cutoff passes, so from mid-November the script reads the live ranking table instead — which has its columns in different positions.

---

## Limitations

**Scoring**

- Matches are dated by tournament start, so a player acquired mid-tournament only earns duel points from the next tournament.
- Opponents are matched against *current* rosters, so a past match against a player who has since changed teams is attributed to the current owner.

**Portability**

- The Summary tab's layout is hardcoded, which fixes the league at exactly five owners of six players each, in those specific columns.
- The season boundary, the default acquisition date, and the list of season files to download are all still in the code rather than in `config.json`.
- Scheduling is Windows-only.

**Robustness**

- Race points are still scraped from an HTML page, and the table is selected by its position among the tables on that page, which would break if the page gained or lost one.
- Match data depends on a single provider, which has relocated its distribution once already. The file index is read at runtime rather than hardcoding URLs, which helps, but a change in their naming or hosting would still require code changes.
- The script runs top to bottom with no error recovery. One failed player aborts the whole run, leaving earlier tabs updated and later ones stale.

---

## Roadmap

- Retry or skip a failed player instead of aborting the run
- Batch the Sheets writes so the loop no longer needs to be paced
- Move the season boundary, default acquisition date, and season file list into `config.json`
- Move the sheet layout out of the code
- Publish a copyable template spreadsheet
- Replace Task Scheduler with a scheduled GitHub Actions workflow
- Rebuild as a web app backed by a real database

---

## Data Sources

Match data comes from the [TennisMyLife match database](https://stats.tennismylife.org/tennis-match-database), licensed under [Creative Commons Attribution-NonCommercial-ShareAlike 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Race and ranking points come from [live-tennis.eu](https://live-tennis.eu/).

---

## Tech Stack

Python · pandas · NumPy · requests · gspread · Google Sheets API · Windows Task Scheduler

---

## License

MIT — see [LICENSE](LICENSE). This covers the code in this repository; the match data carries its own license, noted above.
