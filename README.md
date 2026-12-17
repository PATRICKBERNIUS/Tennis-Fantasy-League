# Tennis Fantasy League 🎾

This is an automated fantasy league using Python and Google Sheets. It pulls live ATP race points and the season's match results, works out every team's score, and writes it back to a shared spreadsheet. Runs weekly on a schedule, extremely minimal manual entry.

> **Note:** This README was generated mostly using an LLM (Claude).

Five owners each draft six ATP players. Teams score three ways:

| Category | Rule |
|---|---|
| Race points | Each player's points in the live ATP Race |
| Duels | **20 pts** when your player beats a player owned by another team |
| Sinner/Alcaraz bonus | **50 pts** when your player beats Jannik Sinner or Carlos Alcaraz |

Duel and bonus points only count for matches played after a team acquired the player, and only at events that award ATP ranking points — so Davis Cup and Laver Cup don't count, but United Cup does.

![Summary tab](images/summary.png)

---

## Setup

**1. Copy the spreadsheet**

[**Make a copy of the league template →**](https://docs.google.com/spreadsheets/d/1UvIqy-l46UrReYZYrZDkIZC1eNbGmUiFacCvkE52Y-Y/copy?usp=sharing)

It has the Summary tab, the Players tab, and an `Example_Player_Tab` the script copies whenever it needs to create a new player's tab. **Don't delete that tab** — tab creation depends on it.

Put your five owner names in `D2`, `H2`, `L2`, `P2`, `T2`, in the Summary tab. Put each owner's six players in the Players tab, and make sure they match the owner's respective color. Make the owner names distinct from each other; the `Duels_` column headers are built from them.

Spell players as they appear in ATP results. Names are accent-stripped and lowercased before matching, so `Felix Auger-Aliassime` and `Félix Auger-Aliassime` both work, but word order and hyphens matter.

Once the players and owners are specified, the script should do the rest. 

**2. Install**

```bash
git clone https://github.com/PATRICKBERNIUS/Tennis-Fantasy-League.git
cd Tennis-Fantasy-League
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

Python 3.9+.

**3. Google Sheets access**

In the [Google Cloud Console](https://console.cloud.google.com/), create a project, enable the **Sheets API** and **Drive API**, then create a **service account** and download a **JSON key**. Put the key file in this folder — `.gitignore` excludes `project-*.json`.

Then share your copy of the spreadsheet with the service account's email address — the `client_email` value in the key file, ending `.iam.gserviceaccount.com` — as an **Editor**. Copies don't inherit sharing, so this has to be done on your copy specifically. If you skip it, you'll get a "not found" error rather than a permissions one.

**4. Credentials**

Copy `.env.example` to `.env`:

```
GOOGLE_KEY=project-your-key-file.json
SHEET_ID=the-id-between /d/ and /edit in your sheet's URL
```

`GOOGLE_KEY` is the key file's *name*, not its contents. Keep it in this folder and use a bare filename — `run.bat` switches to this folder before running, so the relative name resolves. If you use a full Windows path instead, don't quote it; quoted values are parsed for backslash escapes and `\t` becomes a tab.

**5. Run**

```bash
python tennis_fantasy_league.py
```

Takes about 3 minutes. The first run creates a tab for every player on the roster, so give it time. It prints each player and their match count as it goes.

Player tabs are created on demand, so you don't need to do anything when a player is traded or swapped mid-season — update the roster in the Summary tab and the script builds the rest on the next run.

---

## Spreadsheet layout

The template already matches this. It's here as reference if you need to repair something.

**Summary tab** — five team blocks, four columns apart. Owner names in `D2`, `H2`, `L2`, `P2`, `T2`; their six players in rows `3:8` below each. The script writes race points to rows `13:18` of `E`, `I`, `M`, `Q`, `U`, and a timestamp to `E36`. Everything else on this tab is formulas aggregating the player tabs.

**Players tab** — column A a player's name, column B their acquisition date as `YYYYMMDD`. Leave a player out and they default to 1 November of the previous year.

**Player tabs** — one per player, named exactly as in the Summary tab. Columns `A:N`:

```
result | date | tournament | surface | round | rank | opp_rank | opp_name | score | Duels_<Owner> ×4 | Sinner/Alcaraz
```

The first nine are written by position, so their headers don't matter. The four `Duels_` columns are matched by name against the other owners. `A2:N` is cleared and rewritten every run; anything from column `O` rightward is left alone, which is where per-tab notes can live.

![Player tab](images/player_tab.png)

---

## Configuration

`config.json` holds the scoring rules:

```json
{
  "duel_points": 20,
  "bonus_points": 50,
  "bonus_players": ["Jannik Sinner", "Carlos Alcaraz"],
  "excluded_tournaments": ["davis cup", "laver cup"]
}
```

`excluded_tournaments` entries are matched as lowercase *fragments*, not whole names — real tournament strings carry suffixes like `Davis Cup QLS R2: USA vs CZE`. Keep them specific; something like `open` would exclude half the calendar.

The bonus column's header is built from `bonus_players`, so changing those renames the column on any newly created tab.

## Scheduling

On Windows, `run.bat` is the entry point for Task Scheduler. It switches to its own folder first, so it works wherever you cloned the repo, and appends all output to `log.txt`. A weekly Monday morning trigger suits the tour calendar, since most tournaments finish on Sunday.

On macOS or Linux, a weekly `cron` entry that activates the virtualenv and runs the script does the same job.

The `E36` timestamp only updates on a completed run, so a stale timestamp means something broke.

---

## Troubleshooting

**Stale `E36` timestamp.** The run died partway. The bottom of `log.txt` has the traceback, and the last player printed shows how far it got — tabs after that still hold last week's data.

**Every duel column is zero.** A name-matching problem, not a scoring one. Rosters come from the sheet and matches from the CSVs, joined on accent-stripped lowercase names. If a name is misspelled in the Summary tab, that player's lookups silently return nothing. Check row counts per player look sane first.

**A player has no rows at all.** Their name doesn't match the data source. Check spelling and word order against ATP results.

**`WorksheetNotFound: Example_Player_Tab`.** The template tab was deleted from the spreadsheet. The script needs it to create new player tabs.

**`Out of range float values are not JSON compliant: nan`.** A blank numeric cell — usually an unranked player's rank — became `NaN`, which JSON can't encode. The frame is `fillna`'d before writing; if you add columns, make sure they're covered.

**A player tab is empty.** The clear succeeded and the write failed. Re-run.

**`KeyError` on startup.** A key in the script isn't in `config.json`.

There's a `DRY_RUN` flag at the top of the script that runs everything and writes nothing, useful when changing the scoring logic.

---

## Data sources

Match results from the [TennisMyLife database](https://stats.tennismylife.org/tennis-match-database), licensed [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Race and ranking points from [live-tennis.eu](https://live-tennis.eu/).

Code is MIT licensed — see [LICENSE](LICENSE). The match data carries its own licence, above.

<sub>README drafted with AI assistance and reviewed by the author.</sub>
