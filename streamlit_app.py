from sqlalchemy import inspect
import pandas as pd
from sqlalchemy import create_engine

"""
streamlit_app.py
Run:
    streamlit run streamlit_app.py
"""
import streamlit as st
import pandas as pd
from sqlalchemy import create_engine

DB_URL = "sqlite:///tennis.db"   # change if needed
engine = create_engine(DB_URL)

from sqlalchemy import inspect
inspector = inspect(engine)


@st.cache_data
def load_tables():
    cats = pd.read_sql_table("categories", engine) if inspector.has_table("categories") else pd.DataFrame()
    comps = pd.read_sql_table("competitions", engine) if inspector.has_table("competitions") else pd.DataFrame()
    complexes = pd.read_sql_table("complexes", engine) if inspector.has_table("complexes") else pd.DataFrame()
    venues = pd.read_sql_table("venues", engine) if inspector.has_table("venues") else pd.DataFrame()
    competitors = pd.read_sql_table("competitors", engine) if inspector.has_table("competitors") else pd.DataFrame()
    rankings = pd.read_sql_table("competitor_rankings", engine) if inspector.has_table("competitor_rankings") else pd.DataFrame()
    return cats, comps, complexes, venues, competitors, rankings

cats, comps, complexes, venues, competitors, rankings = load_tables()

st.set_page_config(page_title="Tennis Event Explorer", layout="wide")
st.title("Tennis Event Explorer — Competitions, Complexes & Doubles Rankings")

# Top-level KPIs
col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Total Competitions", int(len(comps)) if not comps.empty else 0)
with col2:
    st.metric("Total Competitors", int(len(competitors)) if not competitors.empty else 0)
with col3:
    max_points = rankings['points'].max() if not rankings.empty else 0
    st.metric("Highest Points", int(max_points) if pd.notna(max_points) else 0)

# Sidebar filters
st.sidebar.header("Filters")
category_options = sorted(cats['category_name'].dropna().unique().tolist()) if not cats.empty else []
sel_categories = st.sidebar.multiselect("Category", category_options, default=category_options)

type_options = sorted(comps['type'].dropna().unique().tolist()) if not comps.empty else []
sel_types = st.sidebar.multiselect("Competition Type", type_options, default=type_options)

gender_options = sorted(comps['gender'].dropna().unique().tolist()) if not comps.empty else []
sel_gender = st.sidebar.multiselect("Gender", gender_options, default=gender_options)

country_options = sorted(competitors['country'].dropna().unique().tolist()) if not competitors.empty else []
sel_country = st.sidebar.multiselect("Competitor Country", country_options, default=[])

# Filter competitions view
df_comp = comps.merge(cats, on="category_id", how="left") if not comps.empty and not cats.empty else comps
if sel_categories:
    df_comp = df_comp[df_comp['category_name'].isin(sel_categories)]
if sel_types:
    df_comp = df_comp[df_comp['type'].isin(sel_types)]
if sel_gender:
    df_comp = df_comp[df_comp['gender'].isin(sel_gender)]

st.subheader("Competitions")
st.dataframe(df_comp.reset_index(drop=True), use_container_width=True)

# Leaderboard
st.subheader("Doubles Leaderboard")
if not rankings.empty and not competitors.empty:
    board = rankings.merge(competitors, on="competitor_id", how="left")
    if sel_country:
        board = board[board['country'].isin(sel_country)]
    board_sorted = board.sort_values(by=["rank", "points"], na_position="last").head(20)
    st.dataframe(board_sorted[["rank", "competitor_id", "name", "country", "points", "movement", "competitions_played"]], use_container_width=True)
else:
    st.info("No ranking data available.")

# Venues by country chart
st.subheader("Venues by Country")
if not venues.empty:
    vgroup = venues.groupby("country_name").size().reset_index(name="count").sort_values("count", ascending=False).head(20) 
    st.bar_chart(data=vgroup.set_index("country_name") , horizontal=True)
else:
    st.info("No venues data available.")

# Venues by country chart
st.subheader("Venues by Country")
if not venues.empty:
    vgroup = venues.groupby("country_name").size().reset_index(name="count").sort_values("count", ascending=False).head(10)

    # Pie chart using plotly
    import plotly.express as px
    fig = px.pie(vgroup, values="count", names="country_name",
                 title="Top 10 Countries by Number of Venues")
    st.plotly_chart(fig, use_container_width=True)

    # Optional bar chart as well
    st.bar_chart(data=vgroup.set_index("country_name"))
else:
    st.info("No venues data available.")


# Competitions by Gender Visualization
st.subheader("Competitions by Gender")

if not comps.empty and "gender" in comps.columns:
    gender_group = comps.groupby("gender").size().reset_index(name="count")

    import plotly.express as px
    fig_gender = px.pie(
        gender_group,
        values="count",
        names="gender",
        title="Distribution of Competitions by Gender"
    )
    st.plotly_chart(fig_gender, use_container_width=True)

    # Optional: bar chart too
    st.bar_chart(gender_group.set_index("gender"))
else:
    st.info("No gender data available in competitions.")


# Competitor detail view
#st.subheader("Competitor Lookup")
#search_name = st.text_input("Search competitor name (partial)")
#if search_name:
 #   res = competitors[competitors['name'].str.contains(search_name, case=True, na=True)]
 #   if not res.empty:
 #       st.table(res.head(10))
 #   else:
 #      st.write("No results.")

#st.caption("Tip: Use the CSVs in flattened_csvs/ or open the sqlite DB with a viewer for manual inspection.")
