import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from queries import (get_surface_winrate, get_form_index, get_giant_killers,
                     get_fatigue_analysis, get_winning_streaks,
                     get_head_to_head, get_slam_performance)

st.set_page_config(page_title="ATP Tennis Intelligence", page_icon="🎾", layout="wide")

st.title("🎾 ATP Tennis Match Intelligence Dashboard")
st.markdown("*Advanced SQL-powered analytics across 25 years of ATP tour data (2000–2024)*")

tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "Surface Analysis", "Form Index", "Giant Killers",
    "Fatigue Analysis", "Winning Streaks", "Head to Head", "Grand Slam Curve"
])

# TAB 1 - Surface Win Rate
with tab1:
    st.header("Surface Win Rate Gap")
    st.markdown("Players with the biggest performance difference between clay and hard courts.")
    min_matches = st.slider("Minimum matches", 100, 300, 150, step=50)
    from_year = st.slider("From year", 2010, 2022, 2015)
    df = get_surface_winrate(min_matches, from_year)
    df["gap"] = (df["clay_win_pct"] - df["hard_win_pct"]).abs()
    fig = go.Figure()
    fig.add_trace(go.Bar(name="Clay", x=df["player"], y=df["clay_win_pct"], marker_color="#c17f24"))
    fig.add_trace(go.Bar(name="Hard", x=df["player"], y=df["hard_win_pct"], marker_color="#2196F3"))
    fig.update_layout(barmode="group", xaxis_tickangle=-45,
                      yaxis_title="Win %", height=450)
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(df, use_container_width=True)

# TAB 2 - Form Index
with tab2:
    st.header("Player Form Index")
    st.markdown("Current form based on last 10 matches among active players.")
    from_year2 = st.slider("Include matches from year", 2020, 2024, 2023)
    df2 = get_form_index(from_year2)
    fig2 = px.bar(df2.head(20), x="player", y="form_pct",
                  color="form_pct", color_continuous_scale="RdYlGn",
                  labels={"form_pct": "Win % (last 10)", "player": "Player"})
    fig2.update_layout(xaxis_tickangle=-45, height=450)
    st.plotly_chart(fig2, use_container_width=True)
    st.dataframe(df2, use_container_width=True)

# TAB 3 - Giant Killers
with tab3:
    st.header("Giant Killers")
    st.markdown("Players with the most wins against top-10 opponents while ranked outside top 50.")
    from_year3 = st.slider("From year ", 2010, 2022, 2015)
    df3 = get_giant_killers(from_year3)
    fig3 = px.bar(df3, x="giant_killer", y="upsets",
                  color="avg_rank_diff", color_continuous_scale="Reds",
                  labels={"upsets": "Upsets", "giant_killer": "Player"})
    fig3.update_layout(xaxis_tickangle=-45, height=450)
    st.plotly_chart(fig3, use_container_width=True)
    st.dataframe(df3, use_container_width=True)

# TAB 4 - Fatigue Analysis
with tab4:
    st.header("Fatigue Analysis")
    st.markdown("Does playing a long match hurt a player's performance in their next match?")
    from_year4 = st.slider("From year  ", 2010, 2022, 2015)
    df4 = get_fatigue_analysis(from_year4)
    fig4 = px.bar(df4, x="prev_match_length", y="win_pct",
                  color="win_pct", color_continuous_scale="RdYlGn",
                  labels={"win_pct": "Win % in next match", "prev_match_length": "Previous Match Length"},
                  text="win_pct")
    fig4.update_traces(texttemplate="%{text}%", textposition="outside")
    fig4.update_layout(height=400)
    st.plotly_chart(fig4, use_container_width=True)
    st.dataframe(df4, use_container_width=True)

# TAB 5 - Winning Streaks
with tab5:
    st.header("Longest Winning Streaks by Surface")
    st.markdown("Greatest consecutive winning runs on a single surface since 2000.")
    df5 = get_winning_streaks()
    fig5 = px.bar(df5, x="player", y="streak_length", color="surface",
                  color_discrete_map={"Hard": "#2196F3", "Clay": "#c17f24", "Grass": "#4CAF50"},
                  labels={"streak_length": "Streak Length", "player": "Player"},
                  hover_data=["streak_start", "streak_end"])
    fig5.update_layout(xaxis_tickangle=-45, height=450)
    st.plotly_chart(fig5, use_container_width=True)
    st.dataframe(df5, use_container_width=True)

# TAB 6 - Head to Head
with tab6:
    st.header("Head-to-Head Breakdown")
    st.markdown("Complete rivalry record broken down by surface.")
    
    col1, col2 = st.columns(2)
    with col1:
        p1 = st.text_input("Player 1", value="Novak Djokovic")
    with col2:
        p2 = st.text_input("Player 2", value="Rafael Nadal")
    
    if st.button("Get Head-to-Head"):
        df6 = get_head_to_head(p1, p2)
        if df6.empty:
            st.warning("No matches found. Check player names match exactly.")
        else:
            row = df6.iloc[0]
            col1, col2, col3 = st.columns(3)
            col1.metric("Total Matches", int(row["total_matches"]))
            col2.metric(f"{row['player1']} wins", int(row["player1_wins"]))
            col3.metric(f"{row['player2']} wins", int(row["player2_wins"]))
            
            surfaces = ["Hard", "Clay", "Grass"]
            p1_wins = [row["hard_p1_wins"], row["clay_p1_wins"], row["grass_p1_wins"]]
            p2_wins = [row["hard_total"] - row["hard_p1_wins"],
                       row["clay_total"] - row["clay_p1_wins"],
                       row["grass_total"] - row["grass_p1_wins"]]
            
            fig6 = go.Figure()
            fig6.add_trace(go.Bar(name=row["player1"], x=surfaces, y=p1_wins, marker_color="#2196F3"))
            fig6.add_trace(go.Bar(name=row["player2"], x=surfaces, y=p2_wins, marker_color="#c17f24"))
            fig6.update_layout(barmode="group", yaxis_title="Wins", height=400)
            st.plotly_chart(fig6, use_container_width=True)
            st.dataframe(df6, use_container_width=True)

# TAB 7 - Grand Slam Curve
with tab7:
    st.header("Grand Slam Performance Curve")
    st.markdown("How win rate changes round by round for the greatest players.")
    
    available_players = ["Novak Djokovic", "Rafael Nadal", "Roger Federer",
                         "Andy Murray", "Jannik Sinner", "Carlos Alcaraz"]
    selected = st.multiselect("Select players", available_players,
                               default=["Novak Djokovic", "Rafael Nadal", "Roger Federer"])
    
    if selected:
        df7 = get_slam_performance(selected)
        fig7 = px.line(df7, x="round_order", y="win_pct", color="player",
                       markers=True,
                       labels={"win_pct": "Win %", "round_order": "Round"},
                       hover_data=["round", "total_matches", "wins"])
        fig7.update_xaxes(tickvals=list(range(1, 8)),
                          ticktext=["R128", "R64", "R32", "R16", "QF", "SF", "F"])
        fig7.update_layout(height=450, yaxis_range=[50, 102])
        st.plotly_chart(fig7, use_container_width=True)
        st.dataframe(df7, use_container_width=True)