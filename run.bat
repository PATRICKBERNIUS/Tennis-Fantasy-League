::allows script to run in current folder
cd /d "%~dp0"
python tennis_fantasy_league.py >> log.txt 2>&1