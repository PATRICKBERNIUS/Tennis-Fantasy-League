# Tennis Fantasy League 🎾

This is an automated fantasy league using Python and Google Sheets. It pulls live ATP race points and the season's match results, works out every team's score, and writes it back to a shared spreadsheet. Runs weekly on a schedule, extremely minimal manual entry.

> **Note:** This README was generated mostly using an LLM (Claude).

![Summary tab](images/summary.png)

---

## How the league works

Five owners each draft six ATP players and keep them for the season.

**The draft.** Pick an order. Each owner takes one player in turn. When you reach the end of the order the last owner picks again, and the order reverses back up the list. Six rounds of that and everyone has a team.

Jannik Sinner and Carlos Alcaraz aren't draftable — they win too much to make a fair pick. Instead, beating them earns bonus points for whoever owns the player who does it.

**Scoring.**

| | |
|---|---|
| **Race points** | Each of your players' points in the live ATP Race |
| **Duels** | **20 pts** when one of your players beats a player owned by another team |
| **Sinner/Alcaraz bonus** | **50 pts** when one of your players beats Sinner or Alcaraz |

Duel and bonus points only count at events that award ATP ranking points — so Davis Cup and Laver Cup don't count, but United Cup does. They also only count from the date you acquired the player, so you don't inherit someone else's wins in a trade.

**Changing your team.**

- **Trades** between owners can happen any time.
- **Swaps** for an undrafted player are allowed after the French Open — one player only.
- **A player who hasn't played for eight weeks**, injured or otherwise, can be swapped out regardless.
- **After a full year**, swap as many players as you like, as long as they're available.

---

## Setup

### 1. Copy the spreadsheet

[**Make a copy of the league template →**](https://docs.google.com/spreadsheets/d/1UvIqy-l46UrReYZYrZDkIZC1eNbGmUiFacCvkE52Y-Y/copy?usp=sharing)

Put your five owner names in `D2`, `H2`, `L2`, `P2`, `T2` on the **Summary** tab. Then put each owner's six players on the **Players** tab, matching the owner's colour. The rest of the Summary fills itself in.

Make the owner names distinct from each other — the duel column headers are built from them.

Spell players as they appear in ATP results. Accents don't matter — `Felix Auger-Aliassime` and `Félix Auger-Aliassime` both work — but word order and hyphens do.

The **Acquired** column is the date an owner got that player, as `YYYYMMDD`. Leave it blank at draft time and fill it in whenever someone trades or swaps, so the new owner doesn't get credit for wins from before.

There's also a tab called `Example_Player_Tab`. **Leave it alone** — the script copies it every time it needs to make a tab for a new player.

Once the players and owners are specified, the script does the rest.

### 2. Get the code

Click **Use this template → Create a new repository** at the top of this page. That gives you your own copy of the project, which you'll need if you want the weekly run to happen on GitHub rather than on your own computer.

Then clone your new repository:

```bash
git clone https://github.com/YOUR-USERNAME/YOUR-REPO.git
cd YOUR-REPO
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Needs Python 3.9 or newer. On macOS or Linux the activate line is `source .venv/bin/activate`; everything else is the same.

If you only ever plan to run it by hand on your own machine, you can skip the template step and clone this repository directly instead.

Your copy won't pick up later fixes to this project automatically — the data sources occasionally change and need patching — so it's worth clicking **Watch** on this repository if you'd like to hear about them.

### 3. Let the script into your spreadsheet

The script signs into Google as a "service account" — a robot user with its own email address. Setting one up is the fiddliest part of this, but you only do it once.

1. Go to the [Google Cloud Console](https://console.cloud.google.com/) and create a project.
2. In **APIs & Services**, enable the **Google Sheets API** and the **Google Drive API**.
3. Under **Credentials**, create a **Service Account**, then open it, go to **Keys**, and create a new **JSON** key. A file downloads.
4. Move that file into the folder you cloned above.
5. Open the file in a text editor and find the `client_email` line — it ends in `.iam.gserviceaccount.com`. Copy that address.
6. Open your copy of the spreadsheet, click **Share**, paste that address in, and give it **Editor** access.

Step 6 is easy to forget, and skipping it gives a confusing "not found" error rather than a permissions one.

### 4. Point the script at your sheet

Copy `.env.example` to a new file called `.env`, and fill in two things:

```
GOOGLE_KEY=project-your-key-file.json
SHEET_ID=1AbC...
```

`GOOGLE_KEY` is the *name* of the key file you downloaded, not its contents. `SHEET_ID` is the long string in your spreadsheet's web address, between `/d/` and `/edit`.

### 5. Run it

```bash
python tennis_fantasy_league.py
```

Takes about three minutes. The first run builds a tab for every player on your roster, so let it finish. It prints each player as it goes so you can watch progress.

![Player tab](images/player_tab.png)

After that you never touch the player tabs. Trade or swap someone, update the Players tab, and the script creates whatever it needs on the next run.

---

## Running it weekly

Monday mornings work well, since most tournaments finish on Sunday.

**Windows** — use Task Scheduler and point it at `run.bat`. That file handles the rest and saves everything it prints into `log.txt`.

**macOS / Linux** — a weekly `cron` entry that activates the virtual environment and runs the script does the same job.

The "Last updated" cell on the Summary tab only changes when a run finishes cleanly, so if it's showing an old date, something went wrong.

### Or run it on GitHub Actions

Optional, and only worth it if you'd rather not depend on your own computer being switched on. Your repository already includes a workflow at `.github/workflows/tennis_fantasy.yml` that runs every Monday — it just needs credentials.

Add two secrets under **Settings → Secrets and variables → Actions**:

**`GOOGLE_KEY_B64`** — your key file, base64-encoded so it survives being passed around as text. In PowerShell, from your project folder:

```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes("$PWD\your-key-file.json"))
```

On macOS or Linux: `base64 -i your-key-file.json`. Copy the output — it's one long line — and paste it in as the secret's value.

**`SHEET_ID`** — the same value as in your `.env`.

Then open the **Actions** tab and use **Run workflow** to test it before trusting the schedule.

Two things to know. If you *forked* this project instead of using the template, GitHub disables scheduled workflows by default and you'll need to turn the workflow on from the Actions tab — a repository created from the template doesn't have that problem. And GitHub disables scheduled workflows after 60 days without any activity in the repository; it emails you first, so don't ignore that message.

---

## Changing the rules

`config.json` holds the scoring settings, so you can change them without touching any code:

```json
{
  "duel_points": 20,
  "bonus_points": 50,
  "bonus_players": ["Jannik Sinner", "Carlos Alcaraz"],
  "excluded_tournaments": ["davis cup", "laver cup"]
}
```

Add a third name to `bonus_players` and beating them earns the bonus too. `excluded_tournaments` entries match on part of a tournament's name, in lowercase — `davis cup` catches `Davis Cup QLS R2: USA vs CZE`. Keep them specific; something like `open` would knock out half the calendar.

---

## If something goes wrong

**The "Last updated" date is stale.** The run stopped early. Open `log.txt` — the error is at the bottom, and the last player name printed tells you how far it got. Everything after that player still shows last week's numbers. Re-running usually fixes it.

**A player's tab is empty, or has no matches.** Almost always a spelling problem. Check their name on the Players tab against how it appears in ATP results — a missing hyphen or a reversed first and last name is enough to break the match.

**Nobody is scoring any duel points.** Same cause, bigger. If the names on your Players tab don't match the match data, nothing lines up. Check that a single player's tab has rows in it before assuming the scoring is broken.

**It can't find `Example_Player_Tab`.** That tab got deleted from the spreadsheet. Copy a fresh one from the template.

**It crashed with an error mentioning `nan`.** Something had a blank value where a number was expected. Re-run first; if it keeps happening, note which player it stopped on.

---

## Credits

Match results come from the [TennisMyLife database](https://stats.tennismylife.org/tennis-match-database), licensed [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Race and ranking points come from [live-tennis.eu](https://live-tennis.eu/).

The code here is MIT licensed — see [LICENSE](LICENSE).
