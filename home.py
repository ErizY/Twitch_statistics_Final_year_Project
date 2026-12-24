from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DATA = Path(__file__).parent / "data"
VIOLET, MUTED, INK, SOFT, GRID, PAPER = "#9b7bf0", "#544d69", "#f0eef5", "#aaa4b8", "#312d3d", "#16141d"
# Four line colours that stay apart for colour-blind viewers. Each also gets its own marker shape.
LINES = ["#9b7bf0", "#d9822b", "#2f9fc4", "#d6517d"]
SHAPES = dict(zip(LINES, ["circle", "square", "diamond", "triangle-up"]))
CONFIG = {"displayModeBar": False}

st.set_page_config(page_title="Twitch statistics", page_icon="🎮", layout="centered")
st.html("""<style>
.stMainBlockContainer{max-width:940px;padding-top:3.2rem}
h1{font-size:clamp(2.2rem,6vw,3.3rem)!important;letter-spacing:-.025em;line-height:1.05!important}
h2{font-size:clamp(1.45rem,4vw,1.95rem)!important;letter-spacing:-.015em}
[data-testid=stCaptionContainer]{color:#bdb7ca!important;opacity:1}
[data-testid=stCaptionContainer] *{color:inherit!important;opacity:1}
</style>""")


@st.cache_data
def load_data():
    games = pd.read_csv(DATA / "popular_games.csv")
    games["Hours watched"] = games["Watch time (mins)"] / 60
    streamers = pd.read_csv(DATA / "popular_streamers.csv")
    week = pd.read_csv(DATA / "Most popular games 7 day cycle - Sheet1.csv")
    week["date"] = pd.to_datetime(week["date"], format="%m/%d/%y")
    week["Games"] = week["Games"].replace(
        {
            "Counter strike: Global Offensive": "Counter-Strike: Global Offensive",
            "Dead by daylight": "Dead by Daylight",
            "Dota": "Dota 2",
            "Just chatting": "Just Chatting",
            "Valorant": "VALORANT",
        }
    )
    return games, streamers, week


def short(n):
    for size, unit in ((1e9, "bn"), (1e6, "m"), (1e3, "k")):
        if n >= size:
            return f"{n / size:.{0 if n / size >= 100 else 1}f}{unit}"
    return f"{n:.0f}"


def show(fig, height, **layout):
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=8, b=0), font=dict(size=14, color=SOFT),
                      plot_bgcolor=PAPER, paper_bgcolor=PAPER, dragmode=False,
                      hoverlabel=dict(bgcolor="#2c2838", font=dict(color=INK, size=14), bordercolor="#2c2838"))
    fig.update_layout(**layout)
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    st.plotly_chart(fig, width="stretch", config=CONFIG)


def bar_chart(df, value, name):
    """Names sit above their bars, so long ones are never cut off on a phone."""
    df = df.sort_values(value, ascending=False).reset_index(drop=True)
    fig = go.Figure(go.Bar(
        x=df[value], y=df.index, orientation="h", width=0.34, marker=dict(color=[VIOLET] + [MUTED] * (len(df) - 1), cornerradius=4),
        customdata=df[name], hovertemplate="%{customdata}: %{x:,.0f}<extra></extra>",
    ))
    for i, row in df.iterrows():
        fig.add_annotation(x=0, y=i, text=row[name], xanchor="left", yshift=19, showarrow=False, font=dict(color=INK, size=15))
        fig.add_annotation(x=1, xref="paper", y=i, text=short(row[value]), xanchor="right", yshift=19, showarrow=False, font=dict(color=INK, size=15))
    fig.update_xaxes(visible=False, range=[0, df[value].max()])
    fig.update_yaxes(visible=False, autorange=False, range=[len(df) - 0.6, -0.9])
    show(fig, 50 * len(df) + 24)


games, streamers, week = load_data()

st.title("What people watch on Twitch")
st.write("Ten of the biggest games and 1,000 streamers, from data collected in April 2023. My final-year university project.")

games_tab, streamers_tab, about_tab = st.tabs(["Games", "Streamers", "About"])

with games_tab:
    measure = st.segmented_control("Rank games by", ["Peak viewers", "Hours watched"], default="Peak viewers") or "Peak viewers"
    if measure == "Peak viewers":
        st.header("League of Legends drew the biggest crowd")
        st.write("Its 3.1 million peak is almost twice Minecraft’s, in second place.")
    else:
        st.header("Just Chatting is watched the longest")
        st.write("It isn’t a game at all: it’s streamers talking to their viewers. People watched twice as much of it as League of Legends.")
    bar_chart(games, measure, "Game")

    st.header("A week on Twitch")
    names = sorted(week["Games"].unique())
    slots = st.session_state.setdefault("slots", {})
    chosen = st.multiselect("Compare up to four games, 4 to 11 April 2023", names, max_selections=len(LINES),
                            default=["Just Chatting", "Grand Theft Auto V", "League of Legends"], placeholder="Choose a game")
    # A game keeps its colour when others are added or removed.
    for gone in set(slots) - set(chosen):
        del slots[gone]
    for name in chosen:
        if name not in slots:
            slots[name] = next(c for c in LINES if c not in slots.values())
    fig = go.Figure()
    for name in [n for n in names if n not in chosen] + chosen:
        d = week[week["Games"] == name].sort_values("date")
        on = name in chosen
        fig.add_scatter(x=d["date"], y=d["views"], name=name, mode="lines+markers" if on else "lines", showlegend=on,
                        marker=dict(symbol=SHAPES[slots[name]], size=9) if on else None,
                        line=dict(color=slots[name] if on else "#3d384b", width=3 if on else 1.5),
                        hovertemplate="%{y:,.0f}" if on else None, hoverinfo=None if on else "skip")
    fig.update_xaxes(tickvals=pd.date_range("2023-04-04", periods=4, freq="2D"), tickformat="%-d %b", showgrid=False, showspikes=False)
    fig.update_yaxes(range=[0, 430000], tickvals=[0, 100000, 200000, 300000, 400000], ticktext=["0", "100k", "200k", "300k", "400k"], gridcolor=GRID, zeroline=False)
    show(fig, 430, hovermode="x unified", legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, title=None, font=dict(color=INK, size=15)))
    st.caption("Viewers per day. From 7 April, Apex Legends, Counter-Strike, Dead by Daylight and Dota 2 all change suddenly. "
               "That looks like a mix-up when the figures were collected, so don’t read much into those four.")

with streamers_tab:
    st.header("More followers doesn’t always mean more viewers")
    both = len(set(streamers.nlargest(100, "Followers")["Channel"]) & set(streamers.nlargest(100, "Peak viewers")["Channel"]))
    st.write(f"Only {both} of the 100 most-followed channels also make the top 100 for peak viewers.")
    options = streamers.sort_values("Peak viewers", ascending=False)["Channel"]
    find = st.selectbox("Find a streamer", options, index=None, placeholder="Type a name, for example shroud")
    fig = go.Figure(go.Scatter(
        x=streamers["Followers"], y=streamers["Peak viewers"], mode="markers", customdata=streamers["Channel"],
        marker=dict(size=8, color=MUTED if find else VIOLET, opacity=0.6, line=dict(color=PAPER, width=1)),
        hovertemplate="<b>%{customdata}</b><br>%{x:,} followers<br>%{y:,} peak viewers<extra></extra>",
    ))
    if find:
        one = streamers[streamers["Channel"] == find].iloc[0]
        fig.add_scatter(x=[one["Followers"]], y=[one["Peak viewers"]], mode="markers", hoverinfo="skip",
                        marker=dict(size=17, color=LINES[1], line=dict(color=INK, width=2)))
        rank = {c: int(streamers[c].rank(ascending=False, method="min")[one.name]) for c in ("Followers", "Peak viewers")}
        st.markdown(f"**{find}** has {one['Followers']:,} followers (number {rank['Followers']} of 1,000) "
                    f"and peaked at {one['Peak viewers']:,} viewers (number {rank['Peak viewers']}).")
    fig.update_xaxes(type="log", title="Followers", tickvals=[1e4, 1e5, 1e6, 1e7], ticktext=["10k", "100k", "1m", "10m"], gridcolor=GRID)
    fig.update_yaxes(type="log", title="Peak viewers", tickvals=[1e3, 1e4, 1e5], ticktext=["1k", "10k", "100k"], gridcolor=GRID)
    show(fig, 460, showlegend=False)
    st.caption("Each dot is a channel. Each step on either side of the chart is ten times the last.")

    st.header("The top channels")
    measure = st.segmented_control("Rank streamers by", ["Peak viewers", "Followers"], default="Peak viewers") or "Peak viewers"
    more = st.toggle("Show the top 25")
    bar_chart(streamers.nlargest(25 if more else 10, measure), measure, "Channel")
    with st.expander("See all 1,000 channels as a table"):
        st.dataframe(streamers.sort_values(measure, ascending=False), hide_index=True, width="stretch",
                     column_config={c: st.column_config.NumberColumn(format="localized") for c in ["Followers", "Peak viewers"]})

with about_tab:
    st.header("About this project")
    st.markdown(f"""
I’m Eriz Yusuf, and this was my final-year project for BSc Computing at the University of Greenwich.
I cleaned the data with Pandas and built the charts with Plotly and Streamlit.

The data came from the Twitch API and SullyGnome. It covers {len(streamers):,} streamers, {len(games)} of the most
popular games and daily figures for 4 to 11 April 2023. It’s a snapshot, so it doesn’t update.

This is an educational project. I don’t own the data, I’m not affiliated with Twitch, and including a
game or streamer isn’t a recommendation.

[My portfolio](https://erizy.github.io) | [The code](https://github.com/ErizY/Twitch_statistics_Final_year_Project) | [eriz.yusuf@outlook.com](mailto:eriz.yusuf@outlook.com)
""")
