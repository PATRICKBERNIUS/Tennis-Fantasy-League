# Tennis Fantasy League 🎾

An automated scoring pipeline for a fantasy tennis league run with friends in Google Sheets. Each week, a Python script scrapes live ATP data, calculates every team's score, and writes the results back to a shared spreadsheet — no manual data entry.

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

Davis Cup and Laver Cup matches are excluded from duel and bonus scoring.

![Summary tab](images/summary.png)
*The Summary tab: season totals, race points, and duel points for all five teams.*

---

## How It Works

```
live-tennis.eu ──► ATP Race points ─┐
                                    ├──► Python (pandas) ──► Google Sheets (gspread)
Tennis Abstract ──► match history ──┘
```

1. **Race points** — The live ATP Race table is scraped from live-tennis.eu with `requests` and `pandas.read_html`, then cleaned (status symbols removed, accents normalized). From mid-November the script switches to the live ATP ranking table instead, to handle the end-of-season points cutoff.
2. **Rosters** — Team rosters are read from the Summary tab, and acquisition dates from a Players tab, so the sheet itself is the source of truth for who owns whom.
3. **Match history** — For each of the 30 players, the script pulls match data from Tennis Abstract, which embeds it as a JavaScript array (`var matchmx`) in the page. The array is sliced out of the HTML and parsed as JSON, then filtered to the current season.
4. **Scoring** — Every win is checked against the other teams' rosters. Duel points land in a per-opponent column (`Duels_<Owner>`), and the script reads each tab's header row to learn which owner columns that tab has.
5. **Output** — Each player's tab is rewritten in a single API call, team race totals go to the Summary, and a "Last updated" timestamp is written at the end of a successful run.

![Player tab](images/player_tab.png)
*A player tab: season match results with duel and bonus points by opponent's team.*

A full run takes roughly 3–5 minutes, since requests to Tennis Abstract are deliberately spaced out.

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
2. Create a **service account**, then create and download a **JSON key** for it. Keep this file out of the repo — `.gitignore` excludes `project-*.json`.
3. Open your spreadsheet and share it with the service account's email address (it looks like `name@project-id.iam.gserviceaccount.com`) with **Editor** access.

### 3. Configure

Copy `.env.example` to `.env` and fill in both values:

```
GOOGLE_KEY=C:\path\to\your-service-account-key.json
SHEET_ID=the-long-id-from-your-sheet-url
```

`GOOGLE_KEY` is the **path to** the JSON key file, not the key's contents. `SHEET_ID` is the segment between `/d/` and `/edit` in the spreadsheet URL.

### 4. Run it

```bash
python tennis_fantasy_league.py
```

The script prints each player's name and match count as it goes, so you can watch its progress.

---

## Spreadsheet Structure

The script reads and writes fixed locations, so the spreadsheet has to match this layout.

**Summary tab**

| Cells | Contents |
|---|---|
| `D2`, `H2`, `L2`, `P2`, `T2` | Owner names (one per team) |
| `D3:D8` and the same rows under each owner | That team's six player names |
| `E13:E18`, `I13:I18`, `M13:M18`, `Q13:Q18`, `U13:U18` | Race points — **written by the script** |
| `E36` | "Last updated" timestamp — **written by the script** |

**Players tab** — column A holds a player's name, column B their acquisition date as `YYYYMMDD`. Players missing from this tab default to November 1st of the previous year.

**One tab per player**, named exactly as the player appears in the Summary tab. The header row must be, in this order:

```
result | date | tournament | surface | round | rank | opp_rank | opp_name | score | Duels_<Owner> ×4 | Sinner/Alcaraz
```

The four `Duels_` columns are the *other* four owners. The script matches them by name from the header row, so their order among themselves doesn't matter — but the nine match columns must come first, and everything from row 2 down is cleared and rewritten on every run.

---

## Automation

The script runs weekly on Monday mornings, after most tournaments finish, via **Windows Task Scheduler**. `run.bat` is the entry point and appends all output and errors to `log.txt`.

The "Last updated" cell only changes when a run completes, which makes a silent failure easy to spot: if the timestamp is stale, something broke.

---

## Repository Structure

```
tennis_fantasy_league.py   # main script
run.bat                    # entry point for Task Scheduler, logs to log.txt
requirements.txt
.env.example               # template for your local .env
images/                    # screenshots used in this README
.gitignore                 # excludes .env, the service account key, and log.txt
```

---

## Engineering Notes

A few problems worth calling out from building this:

- **Name matching across sources.** The same player can appear as "Félix Auger-Aliassime" in one source and "Felix Auger Aliassime" in another. All names are normalized (Unicode accent stripping, lowercasing) before any comparison.
- **Rate limiting.** Tennis Abstract sits behind Cloudflare and blocks rapid requests. The script spaces out player requests and fetches the race table only once per run.
- **Building lookups before the main loop.** An early version filled the player-to-owner lookup while iterating over teams, so early teams couldn't detect duels against later ones. The lookup is now built for all 30 players up front.
- **Writing to Sheets efficiently.** Each tab is written in one API call from a dataframe whose column order mirrors the sheet, rather than cell by cell.
- **End-of-season switchover.** The ATP Race table stops being the right source once the season's points cutoff passes, so from mid-November the script reads the live ranking table instead — which has its columns in different positions.

---

## Limitations

**Scoring**

- Tennis Abstract dates matches by tournament start date, so a player acquired mid-tournament only earns duel points from the next tournament.
- Opponents are matched against *current* rosters, so a past match against a player who has since changed teams is attributed to the current owner.

**Portability**

- The Summary tab's layout is hardcoded, which fixes the league at exactly five owners of six players each, in those specific columns.
- League rules — the 20 and 50 point values, the two bonus players, the excluded tournaments — live in the code rather than in configuration.
- Scheduling is Windows-only. `run.bat` needs its path edited to point at wherever you cloned the repo.

**Robustness**

- Both data sources are scraped, so changes to their page structure would require updating the parsing code.
- The script runs top to bottom with no error recovery, so a failure partway through leaves some player tabs updated and others stale. The missing timestamp is the signal that this happened.

---

## Roadmap

- Move league rules and sheet layout into a config file
- Publish a copyable template spreadsheet
- Replace Task Scheduler with a scheduled GitHub Actions workflow
- Rebuild as a web app backed by a real database

---

## Tech Stack

Python · pandas · requests · gspread · Google Sheets API · Windows Task Scheduler
