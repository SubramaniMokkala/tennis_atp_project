import pandas as pd
import sqlite3
import warnings

warnings.filterwarnings('ignore')

DB_PATH = "tennis_atp.db"

def get_connection():
    return sqlite3.connect(DB_PATH)

def run_query(sql, params=None):
    conn = get_connection()
    df = pd.read_sql(sql, conn, params=params)
    conn.close()
    return df

def get_surface_winrate(min_matches=150, from_year=2015):
    sql = """
        SELECT 
            player,
            ROUND(SUM(CASE WHEN surface = 'Clay' AND result = 'W' THEN 1 ELSE 0 END) * 100.0 /
                NULLIF(SUM(CASE WHEN surface = 'Clay' THEN 1 ELSE 0 END), 0), 1) AS clay_win_pct,
            ROUND(SUM(CASE WHEN surface = 'Hard' AND result = 'W' THEN 1 ELSE 0 END) * 100.0 /
                NULLIF(SUM(CASE WHEN surface = 'Hard' THEN 1 ELSE 0 END), 0), 1) AS hard_win_pct,
            SUM(CASE WHEN result = 'W' THEN 1 ELSE 0 END) AS total_wins,
            COUNT(*) AS total_matches
        FROM (
            SELECT winner_name AS player, surface, tourney_date, 'W' AS result
            FROM matches WHERE CAST(strftime('%Y', tourney_date) AS INTEGER) >= ?
            UNION ALL
            SELECT loser_name, surface, tourney_date, 'L' AS result
            FROM matches WHERE CAST(strftime('%Y', tourney_date) AS INTEGER) >= ?
        ) AS all_matches
        GROUP BY player
        HAVING total_matches >= ?
        ORDER BY ABS(clay_win_pct - hard_win_pct) DESC
        LIMIT 15
    """
    return run_query(sql, params=(from_year, from_year, min_matches))

def get_form_index(from_year=2023):
    sql = """
        WITH player_matches AS (
            SELECT player, match_date, result,
                ROW_NUMBER() OVER (PARTITION BY player ORDER BY match_date DESC) AS match_num
            FROM (
                SELECT winner_name AS player, tourney_date AS match_date, 1 AS result
                FROM matches WHERE CAST(strftime('%Y', tourney_date) AS INTEGER) >= ?
                UNION ALL
                SELECT loser_name, tourney_date, 0
                FROM matches WHERE CAST(strftime('%Y', tourney_date) AS INTEGER) >= ?
            ) AS all_matches
        ),
        last_10 AS (
            SELECT player, SUM(result) AS wins, COUNT(*) AS total
            FROM player_matches
            WHERE match_num <= 10
            GROUP BY player
            HAVING total = 10
        )
        SELECT player, wins, total,
            ROUND(wins * 100.0 / total, 1) AS form_pct,
            RANK() OVER (ORDER BY wins DESC) AS form_rank
        FROM last_10
        ORDER BY wins DESC
        LIMIT 20
    """
    return run_query(sql, params=(from_year, from_year))

def get_giant_killers(from_year=2015):
    sql = """
        SELECT 
            winner_name AS giant_killer,
            COUNT(*) AS upsets,
            ROUND(AVG(loser_rank - winner_rank), 0) AS avg_rank_diff,
            MIN(loser_rank) AS highest_ranked_victim,
            MIN(winner_rank) AS best_rank_when_upset,
            MAX(winner_rank) AS worst_rank_when_upset,
            GROUP_CONCAT(DISTINCT CAST(strftime('%Y', tourney_date) AS INTEGER)) AS years_active
        FROM matches
        WHERE loser_rank <= 10
        AND winner_rank > 50
        AND winner_rank IS NOT NULL
        AND loser_rank IS NOT NULL
        AND CAST(strftime('%Y', tourney_date) AS INTEGER) >= ?
        GROUP BY winner_name
        HAVING upsets >= 2
        ORDER BY upsets DESC, avg_rank_diff DESC
        LIMIT 15
    """
    return run_query(sql, params=(from_year,))

def get_fatigue_analysis(from_year=2015):
    sql = """
        WITH match_lengths AS (
            SELECT 
                player, tourney_id, tourney_date, minutes, best_of, won,
                LAG(minutes) OVER (PARTITION BY player ORDER BY tourney_date) AS prev_match_minutes,
                LAG(tourney_id) OVER (PARTITION BY player ORDER BY tourney_date) AS prev_tourney_id
            FROM (
                SELECT winner_name AS player, tourney_id, tourney_date, minutes, best_of, 1 AS won
                FROM matches WHERE minutes IS NOT NULL
                UNION ALL
                SELECT loser_name, tourney_id, tourney_date, minutes, best_of, 0
                FROM matches WHERE minutes IS NOT NULL
            ) AS all_matches
        ),
        fatigue_analysis AS (
            SELECT
                player,
                CASE 
                    WHEN prev_match_minutes >= 180 THEN 'Long match (3h+)'
                    WHEN prev_match_minutes >= 120 THEN 'Medium match (2-3h)'
                    ELSE 'Short match (<2h)'
                END AS prev_match_length,
                won, prev_match_minutes
            FROM match_lengths
            WHERE prev_match_minutes IS NOT NULL
            AND prev_tourney_id = tourney_id
            AND CAST(strftime('%Y', tourney_date) AS INTEGER) >= ?
        )
        SELECT
            prev_match_length,
            COUNT(*) AS total_matches,
            SUM(won) AS wins,
            ROUND(SUM(won) * 100.0 / COUNT(*), 1) AS win_pct
        FROM fatigue_analysis
        GROUP BY prev_match_length
        ORDER BY MIN(prev_match_minutes) DESC
    """
    return run_query(sql, params=(from_year,))

def get_winning_streaks():
    sql = """
        WITH all_matches AS (
            SELECT player, tourney_date, surface, result,
                ROW_NUMBER() OVER (PARTITION BY player ORDER BY tourney_date, result DESC) AS match_row
            FROM (
                SELECT winner_name AS player, tourney_date, surface, 1 AS result
                FROM matches WHERE CAST(strftime('%Y', tourney_date) AS INTEGER) >= 2000
                UNION ALL
                SELECT loser_name, tourney_date, surface, 0 AS result
                FROM matches WHERE CAST(strftime('%Y', tourney_date) AS INTEGER) >= 2000
            ) AS combined
        ),
        streak_groups AS (
            SELECT player, tourney_date, surface, result, match_row,
                match_row - ROW_NUMBER() OVER (PARTITION BY player, result ORDER BY match_row) AS streak_group
            FROM all_matches
        ),
        streaks AS (
            SELECT player, surface, result, streak_group,
                COUNT(*) AS streak_length,
                MIN(tourney_date) AS streak_start,
                MAX(tourney_date) AS streak_end
            FROM streak_groups
            WHERE result = 1
            GROUP BY player, surface, result, streak_group
        ),
        best_streaks AS (
            SELECT player, surface, streak_length, streak_start, streak_end,
                RANK() OVER (PARTITION BY player ORDER BY streak_length DESC) AS streak_rank
            FROM streaks
        )
        SELECT player, surface, streak_length, streak_start, streak_end
        FROM best_streaks
        WHERE streak_rank = 1 AND streak_length >= 15
        ORDER BY streak_length DESC
        LIMIT 15
    """
    return run_query(sql)

def get_head_to_head(player1, player2):
    sql = """
        WITH h2h AS (
            SELECT
                CASE WHEN winner_name < loser_name THEN winner_name ELSE loser_name END AS p1,
                CASE WHEN winner_name < loser_name THEN loser_name ELSE winner_name END AS p2,
                surface,
                CASE WHEN winner_name < loser_name THEN 1 ELSE 0 END AS p1_won
            FROM matches
            WHERE winner_name IN (?, ?)
            AND loser_name IN (?, ?)
        )
        SELECT p1 AS player1, p2 AS player2,
            COUNT(*) AS total_matches,
            SUM(p1_won) AS player1_wins,
            SUM(1 - p1_won) AS player2_wins,
            SUM(CASE WHEN surface = 'Hard' THEN 1 ELSE 0 END) AS hard_total,
            SUM(CASE WHEN surface = 'Hard' AND p1_won = 1 THEN 1 ELSE 0 END) AS hard_p1_wins,
            SUM(CASE WHEN surface = 'Clay' THEN 1 ELSE 0 END) AS clay_total,
            SUM(CASE WHEN surface = 'Clay' AND p1_won = 1 THEN 1 ELSE 0 END) AS clay_p1_wins,
            SUM(CASE WHEN surface = 'Grass' THEN 1 ELSE 0 END) AS grass_total,
            SUM(CASE WHEN surface = 'Grass' AND p1_won = 1 THEN 1 ELSE 0 END) AS grass_p1_wins
        FROM h2h
        GROUP BY p1, p2
    """
    return run_query(sql, params=(player1, player2, player1, player2))

def get_slam_performance(players=None):
    if players is None:
        players = ['Novak Djokovic', 'Rafael Nadal', 'Roger Federer']
    placeholders = ','.join(['?'] * len(players))
    sql = f"""
        WITH slam_matches AS (
            SELECT player, round, result,
                CASE round
                    WHEN 'R128' THEN 1 WHEN 'R64' THEN 2 WHEN 'R32' THEN 3
                    WHEN 'R16' THEN 4 WHEN 'QF' THEN 5 WHEN 'SF' THEN 6 WHEN 'F' THEN 7
                END AS round_order
            FROM (
                SELECT winner_name AS player, tourney_name, tourney_date, round, 1 AS result
                FROM matches WHERE tourney_level = 'G'
                UNION ALL
                SELECT loser_name, tourney_name, tourney_date, round, 0 AS result
                FROM matches WHERE tourney_level = 'G'
            ) AS slam_all
            WHERE player IN ({placeholders})
            AND CAST(strftime('%Y', tourney_date) AS INTEGER) >= 2005
        )
        SELECT player, round, round_order,
            COUNT(*) AS total_matches,
            SUM(result) AS wins,
            ROUND(SUM(result) * 100.0 / COUNT(*), 1) AS win_pct
        FROM slam_matches
        WHERE round_order IS NOT NULL
        GROUP BY player, round, round_order
        ORDER BY player, round_order
    """
    return run_query(sql, params=tuple(players))