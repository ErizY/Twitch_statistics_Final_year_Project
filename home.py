from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

DATA = Path(__file__).parent / "data"
PURPLE = "#941cc7"
GREY = "#c9c2cf"

st.set_page_config(page_title="Twitch statistics", page_icon="📊", layout="wide")


@st.cache_data
def load_data():
    games = pd.read_csv(DATA / "popular_games.csv")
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


def bar_chart(df, value, name):
    """Horizontal bars, largest at the top, with the value on each bar."""
    df = df.sort_values(value)
    fig = px.bar(df, x=value, y=name, orientation="h", text=value)
    fig.update_traces(
        marker_color=PURPLE,
        texttemplate="%{x:.3s}",
        textposition="outside",
        cliponaxis=False,
        hovertemplate="%{y}: %{x:,}<extra></extra>",
    )
    fig.update_layout(height=60 + 38 * len(df), margin=dict(l=0, r=70, t=10, b=0), bargap=0.35, font_size=14)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(title=None, ticksuffix="  ", tickfont_size=14)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


games, streamers, week = load_data()

st.title("Twitch statistics")
st.write("The most popular games and streamers on Twitch. A final-year project by Eriz Yusuf.")

games_tab, streamers_tab, about_tab = st.tabs(["Games", "Streamers", "About"])

with games_tab:
    st.subheader("Most popular games")
    measure = st.radio("Rank by", ["Peak viewers", "Hours watched"], horizontal=True)
    ranked = games.assign(**{"Hours watched": games["Watch time (mins)"] / 60})
    bar_chart(ranked, measure, "Game")

    st.subheader("Viewers by day, 4 to 11 April 2023")
    names = sorted(week["Games"].unique())
    chosen = st.multiselect(
        "Highlight games", names, default=["Just Chatting", "Grand Theft Auto V", "League of Legends"]
    )
    colours = ["#941cc7", "#d9480f", "#0b7285", "#2b8a3e", "#1c4fd7", "#c2255c", "#7a5200", "#495057", "#5f3dc4", "#087f5b"]
    palette = {n: GREY for n in names} | dict(zip(chosen, colours))
    order = [n for n in names if n not in chosen] + chosen
    fig = px.line(
        week, x="date", y="views", color="Games",
        color_discrete_map=palette, category_orders={"Games": order},
    )
    fig.update_traces(hovertemplate="%{fullData.name}: %{y:,}<extra></extra>")
    for trace in fig.data:
        trace.line.width = 3 if trace.name in chosen else 1.5
        trace.showlegend = trace.name in chosen
    fig.update_layout(
        height=440, margin=dict(l=0, r=40, t=40, b=0), hovermode="closest", font_size=14,
        legend=dict(orientation="h", y=1.12, x=0, title=None),
    )
    fig.update_xaxes(title=None, tickvals=sorted(week["date"].unique()), tickformat="%-d %b", showgrid=False, tickfont_size=14)
    fig.update_yaxes(title="Viewers", rangemode="tozero", tickformat="~s")
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

with streamers_tab:
    st.subheader("Most popular streamers")
    left, right = st.columns([2, 1])
    measure = left.radio("Rank streamers by", ["Peak viewers", "Followers"], horizontal=True)
    count = right.slider("How many", 5, 25, 10)
    bar_chart(streamers.nlargest(count, measure), measure, "Channel")

    st.subheader("Find a streamer")
    search = st.text_input("Channel name", placeholder="For example, shroud")
    found = streamers[streamers["Channel"].str.contains(search.strip(), case=False, regex=False)]
    if found.empty:
        st.info("No channel in this dataset matches that name.")
    else:
        st.dataframe(
            found.sort_values("Peak viewers", ascending=False),
            hide_index=True,
            width="stretch",
            column_config={c: st.column_config.NumberColumn(format="localized") for c in ["Followers", "Peak viewers"]},
        )

with about_tab:
    st.subheader("About the data")
    st.markdown(
        f"""
The data came from the Twitch API and SullyGnome. It covers {len(streamers):,} streamers and
{len(games)} of the most popular games, plus daily figures for 4 to 11 April 2023.
It is a snapshot and does not update.

This is an educational project. I do not own the data, I am not affiliated with Twitch,
and including a game or streamer is not a recommendation.

**Contact:** [eriz.yusuf@outlook.com](mailto:eriz.yusuf@outlook.com) or
[sireriz on Twitch](https://www.twitch.tv/sireriz)
"""
    )
