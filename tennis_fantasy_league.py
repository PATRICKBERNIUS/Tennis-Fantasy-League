
import gspread
from datetime import datetime
import requests
import pandas as pd
import unicodedata
import json
import time
from io import StringIO
from dotenv import load_dotenv
import os
import numpy as np


DRY_RUN = False



with open("config.json", "r", encoding="utf-8") as file:
    config_data = json.load(file)


duel_points = config_data["duel_points"]
bonus_points = config_data["bonus_points"]
bonus_players = config_data["bonus_players"]
bonus_players_column_label = "/".join(p.split()[-1] for p in bonus_players)
bonus_players = [p.lower() for p in config_data["bonus_players"]]
excluded_tourneys = config_data["excluded_tournaments"]



current_year = datetime.today().year
previous_year = current_year - 1


req_headers = {
    "User-Agent": "Tennis-Fantasy-League/1.0 (+https://github.com/PATRICKBERNIUS/Tennis-Fantasy-League)"
}





# ----------Spreadsheet----------------
load_dotenv()
google_key = os.getenv("GOOGLE_KEY")

sheet_id = os.getenv("SHEET_ID")


gc = gspread.service_account(filename=google_key)
sh = gc.open_by_key(sheet_id)


summary = sh.worksheet(title="Summary")







# ----------ATP Race----------------

year = datetime.now().year
today = datetime.now().strftime("%Y%m%d")

# logic for end of year points cutoff. 

if f"{year}1116" <= today <= f"{year}1231":
    live_race = requests.get("https://live-tennis.eu/en/atp-live-ranking", headers=req_headers)

    live_race.encoding = "utf-8"

    t = pd.read_html(StringIO(live_race.text), flavor="lxml")

    table = t[9]

    table = table.iloc[:, [0,3,6]].copy()
else:
    live_race = requests.get("https://live-tennis.eu/en/atp-race", headers=req_headers)


    live_race.encoding = "utf-8"

    t = pd.read_html(StringIO(live_race.text), flavor="lxml")

    table = t[10]


    table = table.iloc[:, [0,2,5]].copy()



table.columns = ['rank', 'player', 'points']

table["points"] = pd.to_numeric(table['points'], errors='coerce')

table = table.dropna(subset="rank")


df = table[(table["points"].notna()) & (table["points"] % 1 == 0)].copy()

df["player"] = df["player"].str.replace("✓\xa0", "").str.replace("✗\xa0", "")


def strip_accents(text):

    nfkd_form = unicodedata.normalize('NFKD', text)
    return "".join([char for char in nfkd_form if not unicodedata.combining(char)])


df["player"] = df["player"].apply(lambda x: strip_accents(x))

df["points"] = df["points"].astype(int)






# ----------Match Data and Logic----------------


players_tab = sh.worksheet(title="Players")
dates = {}
for row in players_tab.get("A2:B"):
    if len(row) > 1:
        dates[strip_accents(row[0]).lower()] = row[1]


players_dict = {}





players_loc = ["D", "H", "L", "P", "T"]
points_loc = ["E", "I", "M", "Q", "U"]
ls = list(zip(players_loc, points_loc))


players_dict = {}
player_owners = []
for i in players_loc:
    member = summary.get(f"{i}2")[0][0]
    player_owners.append(member.lower())
    for player in summary.get(f"{i}3:{i}8"):
        players_dict[strip_accents(player[0]).lower()] = member.lower()







r = requests.get('https://stats.tennismylife.org/api/data-files', headers=req_headers)

t = r.json()

files = t.get("files")

rel_files = [link["url"] for link in files if (any(y in link["url"] for y in [str(current_year), str(previous_year)]) 
            or "ongoing_tourneys" in link["url"]) 
            and "wta" not in link["url"]
            ]



dfs = [pd.read_csv(i) for i in rel_files]

full_matches_df = pd.concat(dfs, ignore_index=True)
full_matches_df[["winner_name", "loser_name"]] = full_matches_df[["winner_name", "loser_name"]].map(lambda x: strip_accents(x).lower())






for i, j in ls:
    member = summary.get(f"{i}2")[0][0]
    players_points = []
    b = summary.get(f"{i}3:{i}8")
    for player in b:
        play = strip_accents(player[0]).lower()
        points = df.loc[df["player"].str.lower() == play, "points"].iloc[0] if play in df["player"].str.lower().values else 0
        players_points.append(int(points))
        


        



        player_matches_df = full_matches_df[(full_matches_df["winner_name"] == play) | (full_matches_df["loser_name"] == play)].reset_index(drop=True)

        did_player_win = player_matches_df["winner_name"] == play

        pm_df = pd.DataFrame()
        pm_df["result"] = np.where(did_player_win, "W", "L")
        pm_df[["date", "tournament", "surface", "round"]] = player_matches_df[["tourney_date", "tourney_name", "surface", "round"]]
        pm_df["rank"] = np.where(did_player_win, player_matches_df["winner_rank"], player_matches_df["loser_rank"])
        pm_df["opp_rank"] = np.where(did_player_win, player_matches_df["loser_rank"], player_matches_df["winner_rank"])
        pm_df["opp_name"] = np.where(did_player_win, player_matches_df["loser_name"], player_matches_df["winner_name"])
        pm_df["score"] = player_matches_df["score"]


        pm_df["date"] = pm_df["date"].astype(str)

        


        
        try:
            player_sheet = sh.worksheet(title=player[0])
            headers = player_sheet.row_values(1)
            
        except gspread.WorksheetNotFound:

            new_headers = pm_df.columns.tolist()
            other_owners = ["Duels_" + o.title() for o in player_owners if o != member.lower()]
            headers = new_headers + other_owners + [bonus_players_column_label]

            if DRY_RUN:
                print("Would update or create sheet for ", player[0])
                
    
            else:
                template = sh.worksheet("Example_Player_Tab")
                player_sheet = template.duplicate(new_sheet_name=player[0], insert_sheet_index=len(sh.worksheets()))
                
                
                
                player_sheet.update(range_name="A1", values=[headers])

                

        
        duel_headers = [d for d in headers if d.lower().startswith("duels_")]
        duel_headers_cleaned = [d.lower().replace("duels_", "") for d in duel_headers]

        




        matches = pm_df[pm_df["date"].str.startswith(str(year)) | (pm_df["date"].str.startswith(str(year - 1)) & pm_df["tournament"].str.lower().str.contains("stockholm"))].copy()

        for owner in duel_headers_cleaned:
            matches[owner] = 0

        

        matches[bonus_players_column_label] = 0

        matches = matches.fillna("").sort_index(ascending=False).reset_index(drop=True).copy()


        for idx, m in matches.iterrows():

            if not any(t in m["tournament"].lower() for t in excluded_tourneys) and not ("stockholm" in m["tournament"].lower() and m["date"].startswith(str(year))):

                opp_owner = players_dict.get(strip_accents(matches.loc[idx, "opp_name"]).lower())

                if opp_owner in duel_headers_cleaned and m["result"] == "W" and m["date"] >= dates.get(strip_accents(player[0]).lower(), f"{year-1}1101"):
                    matches.loc[idx, opp_owner] = duel_points

                if (matches.loc[idx, "opp_name"] in bonus_players) and m["result"] == "W" and m["date"] >= dates.get(strip_accents(player[0]).lower(), f"{year-1}1101"):
                    matches.loc[idx, bonus_players_column_label] = bonus_points

                
        # re-capitalize player names.
        matches["opp_name"] = matches["opp_name"].str.title()
        


        test = matches.values.tolist()

        if DRY_RUN:
            print(play, "would write", len(matches), "rows")
        else:
            player_sheet.batch_clear(["A2:N"])
            player_sheet.update(values=test, range_name="A2")
            print(play, len(matches))

        time.sleep(5)

    column_values = [[point] for point in players_points]

    if DRY_RUN:
        print("Would write", column_values, "to", f"{j}13:{j}18")
    else:
        summary.update(values=column_values, range_name=f"{j}13:{j}18")


if DRY_RUN:
    print("Would write on ", datetime.now().strftime("%Y-%m-%d %H:%M"))
else:
    summary.update(values=[[datetime.now().strftime("%Y-%m-%d %H:%M")]], range_name="E36")