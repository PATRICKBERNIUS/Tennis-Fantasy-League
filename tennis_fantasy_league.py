import gspread
from datetime import datetime
import requests
import pandas as pd
import unicodedata
import json
import time
from io import StringIO
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from dotenv import load_dotenv
import os


DRY_RUN = True





with open("config.json", "r", encoding="utf-8") as file:
    config_data = json.load(file)


dual_points = config_data["dual_points"]
bonus_points = config_data["bonus_points"]
bonus_players = config_data["bonus_players"]
excluded_tourneys = config_data["excluded_tournaments"]




# ----------Spreadsheet----------------
load_dotenv()
google_key = os.getenv("GOOGLE_KEY")

sheet_id = os.getenv("SHEET_ID")


gc = gspread.service_account(filename=google_key)
sh = gc.open_by_key(sheet_id)


summary = sh.worksheet(title="Summary")






# --------Retry Logic ----------------
session = requests.Session()
retries = Retry(
    total=3,
    backoff_factor=1,
    status_forcelist=[500, 502, 503, 504],
    allowed_methods=["GET", "POST"]
)
session.mount("https://", HTTPAdapter(max_retries=retries))
session.mount("http://", HTTPAdapter(max_retries=retries))






# ----------ATP Race----------------

year = datetime.now().year
today = datetime.now().strftime("%Y%m%d")

# logic for end of year points cutoff. 

if f"{year}1116" <= today <= f"{year}1231":
    live_race = session.get("https://live-tennis.eu/en/atp-live-ranking")

    live_race.encoding = "utf-8"

    t = pd.read_html(StringIO(live_race.text))

    table = t[9]

    table = table.iloc[:, [0,3,6]].copy()
else:
    live_race = session.get("https://live-tennis.eu/en/atp-race")


    live_race.encoding = "utf-8"

    t = pd.read_html(StringIO(live_race.text))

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














# ----------Tennis Abstract and Match Logic----------------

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
for i in players_loc:
    member = summary.get(f"{i}2")[0][0]
    for player in summary.get(f"{i}3:{i}8"):
        players_dict[strip_accents(player[0]).lower()] = member.lower()




print("Timestamp: ", datetime.now().strftime("%Y-%m-%d %H:%M"))

for i, j in ls:
    member = summary.get(f"{i}2")[0][0]
    players_points = []
    b = summary.get(f"{i}3:{i}8")
    for player in b:
        points = df.loc[df["player"].str.lower() == strip_accents(player[0]).lower(), "points"].iloc[0] if strip_accents(player[0]).lower() in df["player"].str.lower().values else 0
        players_points.append(int(points))
        


        play = player[0]
        

        play_for_link = strip_accents(play.title().replace(" ", "")).replace("-", "")

        link = f"https://www.tennisabstract.com/cgi-bin/player-classic.cgi?p={play_for_link}&f=A{year}qq"


        r = session.get(link).text

        s = "var matchmx = "

        start = r.find(s) + len(s)
        end = r.find("];", start)


        json_response = json.loads(r[start:end + 1]) 


        matches_df = pd.DataFrame(json_response)



        cols = {
            4: "result",
            0: "date",
            1: "tournament",
            2: "surface",
            8: "round",
            5: "rank",
            12: "opp_rank",
            11: "opp_name",
            9: "score",
            
        }


        player_sheet = sh.worksheet(title=play)

        headers = player_sheet.row_values(1)
        dual_headers = [d for d in headers if d.lower().startswith("duels_")]
        dual_headers_cleaned = [d.lower().replace("duels_", "") for d in dual_headers]

        




        matches = matches_df[list(cols.keys())].rename(columns=cols)
        matches = matches[matches["date"].str.startswith(str(year)) | (matches["date"].str.startswith(str(year - 1)) & matches["tournament"].str.lower().str.contains("stockholm"))]

        for owner in dual_headers_cleaned:
            matches[owner] = 0

        

        matches["Sinner/Alcaraz"] = 0


        for idx, m in matches.iterrows():

            if m["tournament"].lower() not in excluded_tourneys and not ("stockholm" in m["tournament"].lower() and m["date"].startswith(str(year))):

                opp_owner = players_dict.get(strip_accents(matches.loc[idx, "opp_name"]).lower())

                if opp_owner in dual_headers_cleaned and m["result"] == "W" and m["date"] >= dates.get(strip_accents(player[0]).lower(), f"{year-1}1101"):
                    matches.loc[idx, opp_owner] = dual_points

                if (matches.loc[idx, "opp_name"] in bonus_players) and m["result"] == "W" and m["date"] >= dates.get(strip_accents(player[0]).lower(), f"{year-1}1101"):
                    matches.loc[idx, "Sinner/Alcaraz"] = bonus_points

                


        


        test = matches.values.tolist()

        if DRY_RUN:
            print(play, "would write", len(matches), "rows")

        player_sheet.batch_clear(["A2:N"])
        player_sheet.update(values=test, range_name="A2")
        print(play, len(matches))

        time.sleep(5)

    column_values = [[point] for point in players_points]

    
    summary.update(values=column_values, range_name=f"{j}13:{j}18")

summary.update(values=[[datetime.now().strftime("%Y-%m-%d %H:%M")]], range_name="E36")

    


