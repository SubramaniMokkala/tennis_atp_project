import pandas as pd
import mysql.connector
import os
import glob
from dotenv import load_dotenv

load_dotenv()

conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password=os.getenv("DB_PASSWORD"),
    database="tennis_atp"
)
cursor = conn.cursor()

def fix_date(series):
    parsed = pd.to_datetime(series, format="%Y%m%d", errors="coerce")
    return parsed.apply(lambda x: x.date() if pd.notnull(x) else None)

# Load players
cursor.execute("SELECT COUNT(*) FROM players")
if cursor.fetchone()[0] > 0:
    print("Players already loaded, skipping...")
else:
    print("Loading players...")
    players_df = pd.read_csv("tennis_atp/atp_players.csv", low_memory=False)
    players_df = players_df[["player_id","name_first","name_last","hand","dob","ioc","height"]]
    players_df["dob"] = fix_date(players_df["dob"].astype(str))
    players_df = players_df.where(pd.notnull(players_df), None)
    for _, row in players_df.iterrows():
        cursor.execute("INSERT IGNORE INTO players VALUES (%s,%s,%s,%s,%s,%s,%s)", tuple(row))
    conn.commit()
    print(f"Players loaded: {len(players_df)} rows")

# Load matches
cursor.execute("SELECT COUNT(*) FROM matches")
if cursor.fetchone()[0] > 0:
    print("Matches already loaded, skipping...")
else:
    print("Loading matches...")
    match_files = glob.glob("tennis_atp/atp_matches_2[0-9][0-9][0-9].csv")
    match_files = [f for f in match_files if int(f[-8:-4]) >= 2000]
    total = 0
    for file in sorted(match_files):
        df = pd.read_csv(file, low_memory=False)
        df["tourney_date"] = fix_date(df["tourney_date"].astype(str))
        cols = ["tourney_id","tourney_name","surface","tourney_level","tourney_date",
                "match_num","winner_id","winner_seed","winner_name","winner_hand",
                "winner_ht","winner_ioc","winner_age","winner_rank","winner_rank_points",
                "loser_id","loser_seed","loser_name","loser_hand","loser_ht","loser_ioc",
                "loser_age","loser_rank","loser_rank_points","score","best_of","round",
                "minutes","w_ace","w_df","w_svpt","w_1stIn","w_1stWon","w_2ndWon",
                "w_SvGms","w_bpSaved","w_bpFaced","l_ace","l_df","l_svpt","l_1stIn",
                "l_1stWon","l_2ndWon","l_SvGms","l_bpSaved","l_bpFaced"]
        for col in cols:
            if col not in df.columns:
                df[col] = None
        df = df[cols]
        df = df.where(pd.notnull(df), None)
        for _, row in df.iterrows():
            cursor.execute("""
                INSERT INTO matches (tourney_id,tourney_name,surface,tourney_level,
                tourney_date,match_num,winner_id,winner_seed,winner_name,winner_hand,
                winner_ht,winner_ioc,winner_age,winner_rank,winner_rank_points,
                loser_id,loser_seed,loser_name,loser_hand,loser_ht,loser_ioc,
                loser_age,loser_rank,loser_rank_points,score,best_of,round,minutes,
                w_ace,w_df,w_svpt,w_1stIn,w_1stWon,w_2ndWon,w_SvGms,w_bpSaved,
                w_bpFaced,l_ace,l_df,l_svpt,l_1stIn,l_1stWon,l_2ndWon,l_SvGms,
                l_bpSaved,l_bpFaced) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,
                %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,
                %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, tuple(row))
        conn.commit()
        total += len(df)
        print(f"  {os.path.basename(file)}: {len(df)} matches loaded")
    print(f"Total matches loaded: {total}")

# Load rankings
cursor.execute("SELECT COUNT(*) FROM rankings")
if cursor.fetchone()[0] > 0:
    print("Rankings already loaded, skipping...")
else:
    print("Loading rankings...")
    ranking_files = glob.glob("tennis_atp/atp_rankings_*.csv")
    total_r = 0
    for file in sorted(ranking_files):
        df = pd.read_csv(file, header=None,
                         names=["ranking_date","ranking_position","player_id","ranking_points"],
                         low_memory=False)
        df["ranking_date"] = fix_date(df["ranking_date"].astype(str))
        df = df.where(pd.notnull(df), None)
        for _, row in df.iterrows():
            cursor.execute("INSERT IGNORE INTO rankings VALUES (%s,%s,%s,%s)", tuple(row))
        conn.commit()
        total_r += len(df)
        print(f"  {os.path.basename(file)}: {len(df)} rows loaded")
    print(f"Total ranking rows loaded: {total_r}")

cursor.close()
conn.close()
print("Data loading complete.")