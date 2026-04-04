# 🎾 ATP Tennis Match Intelligence Dashboard

Advanced SQL-powered analytics dashboard built on 25 years of ATP tour match data (2000–2024).

🔗 **[Live Demo](https://atp-tennis-analytics.streamlit.app/)**

---

## Overview

This project demonstrates end-to-end data engineering and analytics skills — from relational database design and advanced SQL query development to interactive data visualization. The dataset spans 74,906 ATP matches across 25 years, stored in a MySQL database and surfaced through a Streamlit dashboard.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Database | MySQL 8.0 |
| Query Layer | Advanced SQL (CTEs, Window Functions, Gap-and-Islands) |
| Backend | Python, Pandas |
| Frontend | Streamlit, Plotly |
| Deployment | Streamlit Cloud, GitHub |

---

## Database Schema

**Source:** [Jeff Sackmann's Tennis Abstract](https://github.com/JeffSackmann/tennis_atp)

**Tables:**
- `matches` — 74,906 rows, match-level data including players, surface, round, score, duration, and rankings
- `rankings` — 3,292,229 rows, weekly ATP ranking snapshots (2000–2024)

---

## Advanced SQL Queries

All 7 analytical queries are written in pure SQL using advanced techniques:

### 1. Surface Win Rate Gap
Identifies players with the biggest performance difference between clay and hard courts using PIVOT-style conditional aggregation with `NULLIF` guards.

### 2. Player Form Index
Calculates current form from each player's last 10 matches using `ROW_NUMBER()` window function with dynamic partitioning.

### 3. Giant Killers
Finds players who most frequently upset top-10 opponents while ranked outside the top 50, using filtered aggregation and `GROUP_CONCAT`.

### 4. Fatigue Analysis
Measures whether playing a long match hurts next-match performance using `LAG()` window function to compare consecutive match durations within the same tournament.

### 5. Winning Streaks by Surface
Identifies the longest consecutive winning runs on each surface using the **gap-and-islands** technique — subtracting two `ROW_NUMBER()` partitions to detect streak boundaries.

### 6. Head-to-Head Breakdown
Full rivalry breakdown by surface using conditional aggregation with a self-normalising player ordering (`CASE WHEN winner_name < loser_name`) to avoid duplicate counting.

### 7. Grand Slam Performance Curve
Tracks round-by-round win rates at Grand Slams for elite players using multi-level CTEs and ordinal round mapping.

---

## Project Structure
```
tennis_atp_project/
├── app.py                  # Streamlit dashboard
├── queries.py              # Python query functions
├── load_data.py            # MySQL data loading script
├── migrate_to_sqlite.py    # One-time MySQL → SQLite migration (local only)
├── tennis_atp.db           # SQLite deployment database
├── requirements.txt        # Python dependencies
└── tennis_atp/             # Raw CSV source data (local only)
```
---

## Dashboard Features

- **7 interactive tabs** — each powered by a distinct advanced SQL query
- **Filterable by year** — sliders to adjust time range dynamically
- **Plotly visualizations** — grouped bar charts, line charts, color-scaled bars
- **Head-to-head lookup** — type any two player names for a live rivalry breakdown

---

## Local Setup
```bash
# 1. Clone the repo
git clone https://github.com/SubramaniMokkala/tennis_atp_project.git
cd tennis_atp_project

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set up MySQL database and load data
# Create a .env file with: DB_PASSWORD=your_password
python load_data.py

# 4. Run the app
python -m streamlit run app.py
```

---

## Key Insights Uncovered

- Rafael Nadal's clay win rate exceeds his hard court rate by over 15 percentage points — the largest gap among elite players
- The fatigue analysis shows players who played a 3h+ match win their next tournament match at a slightly lower rate than those coming off short matches
- Novak Djokovic maintains the highest win rate at the Final round of Grand Slams among all players since 2005

---

## Future Enhancements

- Live match data via Sofascore API scraping
- Serve statistics analysis (ace rate, break point conversion)
- Player ranking trajectory visualization
- Tournament draw difficulty adjustment
