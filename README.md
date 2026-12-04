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

Players are drafted at the beginning of each season/year. ONE player can be switched after the French Open. Players who do not play for eight weeks or more may also be switched out. Owners can trade players during the season. Race points follow the current roster, but duel and bonus points only count for matches played *after* the team acquired the player.

![Summary tab](images/summary.png)
*The Summary tab: season totals, race points, and duel points for all five teams.*

---

## How It Works

```
live-tennis.eu ──► ATP Race points ─┐
                                    ├──► Python (pandas) ──► Google Sheets (gspread)
Tennis Abstract ──► match history ──┘
```

1. **Race points** — The live ATP Race table is scraped from live-tennis.eu with `requests` and `pandas.read_html`, then cleaned (status symbols removed, accents normalized).
2. **Rosters** — Team rosters are read from the Summary tab, and acquisition dates from a Players tab, so the sheet itself is the source of truth for who owns whom.
3. **Match history** — For each of the 30 players, the script pulls their match data from Tennis Abstract, which embeds it as a JavaScript array (`var matchmx`) in the page. The array is sliced out of the HTML and parsed as JSON, then filtered to the current season.
4. **Scoring** — Every win is checked against the other teams' rosters. Duel points land in a per-opponent column (`Duels_<Owner>`) whose position is read from the tab's header row, so the code adapts to each tab's layout.
5. **Output** — Each player's tab is updated in a single write, team race totals go to the Summary, and a "Last updated" timestamp is written at the end of a successful run.

![Player tab](images/player_tab.png)
*A player tab: season match results with duel and bonus points by opponent's team.*

---

## Automation

The script runs weekly (Monday mornings, after most tournaments finish) via **Windows Task Scheduler**, using a batch file that logs all output and errors to `log.txt`. The "Last updated" cell in the sheet only changes when a run completes, which makes failures easy to spot.

---

## Engineering Notes

A few problems worth calling out from building this:

- **Name matching across sources.** The same player can appear as "Félix Auger-Aliassime" in one source and "Felix Auger Aliassime" in another. All names are normalized (Unicode accent stripping, lowercasing) before any comparison.
- **Rate limiting.** Tennis Abstract sits behind Cloudflare and blocks rapid requests. The script spaces out player requests and fetches the race table only once per run.
- **Building lookups before the main loop.** An early version filled the player-to-owner lookup while iterating over teams, so early teams couldn't detect duels against later ones. The lookup is now built for all 30 players up front.
- **Writing to Sheets efficiently.** Each tab is written in one API call from a dataframe whose column order mirrors the sheet, rather than cell by cell.

---

## Tech Stack

Python · pandas · requests · gspread · Google Sheets API · Windows Task Scheduler

---

## Setup

1. Create a Google Cloud service account, download its JSON key, and share the spreadsheet with the service account's email.
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Create a `config.json` (not committed) with the path to your key file and your sheet ID.
4. Run the script manually once to check it works:
   ```
   python tennis_fantasy_league.py
   ```
5. Optionally, schedule `run.bat` in Windows Task Scheduler.

### Repository Structure

```
tennis_fantasy_league.py          # main script
run.bat             # entry point for Task Scheduler, logs to log.txt
requirements.txt
images/             # screenshots used in this README
.gitignore          # excludes config.json, the service account key, and log.txt
```

---

## Limitations

- Tennis Abstract dates matches by tournament start date, so a player acquired mid-tournament only earns duel points from the next tournament.
- Opponents are matched against current rosters, so a past match against a player who has since changed teams is attributed to the current owner.
- Both data sources are scraped, so changes to their page structure would require updating the parsing code.
"# Tennis-Fantasy-League" 
"# Tennis-Fantasy-League" 
"# Tennis-Fantasy-League" 
