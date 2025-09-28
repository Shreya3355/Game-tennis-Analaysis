"""
inspect_and_load_db.py
- Inspects saved JSON files
- Flattens into pandas DataFrames
- Creates SQL schema (SQLite by default via SQLAlchemy)
- Inserts data into DB
Usage:
    python inspect_and_load_db.py
"""

import json
import os
from pathlib import Path
import pandas as pd
from sqlalchemy import (create_engine, MetaData, Table, Column, String, Integer,
                        ForeignKey, DateTime, Text)
from sqlalchemy.exc import SQLAlchemyError

# ---------- CONFIG ----------
BASE_DIR = Path(__file__).parent
COMPETITIONS_JSON = BASE_DIR / "competitions.json"
COMPLEXES_JSON = BASE_DIR / "complexes.json"
DOUBLES_JSON = BASE_DIR / "doubles_rankings.json"

# Choose database URL here:
# For sqlite (default)
DB_URL = f"sqlite:///{BASE_DIR / 'tennis.db'}"
# For MySQL example:
# DB_URL = "mysql+pymysql://user:password@host:3306/dbname"
# For Postgres example:
# DB_URL = "postgresql+psycopg2://user:password@host:5432/dbname"

# ---------- Helpers ----------
def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data

def inspect_json(data, name, sample_items=2):
    print("="*40)
    print(f"INSPECT: {name}")
    if isinstance(data, dict):
        print("Top-level keys:", list(data.keys()))
    elif isinstance(data, list):
        print("Top-level: list of length", len(data))
    else:
        print("Top-level type:", type(data))
    # show a small sample
    if isinstance(data, dict):
        # try show first nested list sample
        for k, v in data.items():
            print(f"\nKey: {k} -> type: {type(v)}")
            if isinstance(v, list) and len(v) > 0:
                print(" example item:", json.dumps(v[0], indent=2)[:1000])
                break
    elif isinstance(data, list) and len(data) > 0:
        print(" example item:", json.dumps(data[0], indent=2)[:1000])
    print("="*40, "\n")

# ---------- PROCESS COMPETITIONS ----------
def process_competitions(json_data):
    """
    Returns categories_df, competitions_df
    Heuristics handle:
    - { "categories": [ { "id":..., "name":..., "competitions": [...]}, ... ] }
    - { "competitions": [ { ... , "category": {...} or "category_id": ... }, ... ] }
    """
    categories = []
    competitions = []

    # Case 1: categories present
    if isinstance(json_data, dict) and "categories" in json_data and isinstance(json_data["categories"], list):
        for cat in json_data["categories"]:
            cat_id = cat.get("id") or cat.get("category_id") or cat.get("categoryId")
            cat_name = cat.get("name") or cat.get("category_name")
            if not cat_id:
                continue
            categories.append({"category_id": cat_id, "category_name": cat_name})
            # competitions nested inside category
            for comp in cat.get("competitions", []):
                competitions.append({
                    "competition_id": comp.get("id") or comp.get("competition_id"),
                    "competition_name": comp.get("name"),
                    "parent_id": comp.get("parent_id") or comp.get("parentId"),
                    "type": comp.get("type"),
                    "gender": comp.get("gender"),
                    "category_id": cat_id
                })
    # Case 2: top-level competitions list
    elif isinstance(json_data, dict) and "competitions" in json_data and isinstance(json_data["competitions"], list):
        for comp in json_data["competitions"]:
            # category info may be embedded
            cat = comp.get("category") or comp.get("category_info") or {}
            cat_id = cat.get("id") or comp.get("category_id") or comp.get("categoryId")
            cat_name = cat.get("name") or comp.get("category_name")
            if cat_id:
                categories.append({"category_id": cat_id, "category_name": cat_name})
            competitions.append({
                "competition_id": comp.get("id") or comp.get("competition_id"),
                "competition_name": comp.get("name"),
                "parent_id": comp.get("parent_id") or comp.get("parentId"),
                "type": comp.get("type"),
                "gender": comp.get("gender"),
                "category_id": cat_id
            })
    else:
        # Fallback: attempt to find any list of dicts that look like competitions
        # e.g., if json_data itself is a list
        if isinstance(json_data, list):
            for comp in json_data:
                competitions.append({
                    "competition_id": comp.get("id") or comp.get("competition_id"),
                    "competition_name": comp.get("name"),
                    "parent_id": comp.get("parent_id"),
                    "type": comp.get("type"),
                    "gender": comp.get("gender"),
                    "category_id": comp.get("category_id") or (comp.get("category") or {}).get("id")
                })
    # Deduplicate categories
    categories_df = pd.DataFrame(categories).drop_duplicates(subset=["category_id"])
    competitions_df = pd.DataFrame(competitions).drop_duplicates(subset=["competition_id"])
    # normalize column names
    categories_df = categories_df.rename(columns={"category_id": "category_id", "category_name": "category_name"})
    competitions_df = competitions_df.rename(columns={
        "competition_id": "competition_id",
        "competition_name": "competition_name",
        "parent_id": "parent_id",
        "type": "type",
        "gender": "gender",
        "category_id": "category_id"
    })
    return categories_df, competitions_df

# ---------- PROCESS COMPLEXES ----------
def process_complexes(json_data):
    """
    Expects structures like:
    { "complexes": [ { "id":..., "name":..., "venues": [ {...} ] }, ... ] }
    """
    complexes = []
    venues = []
    if isinstance(json_data, dict) and "complexes" in json_data:
        comps = json_data["complexes"]
    elif isinstance(json_data, list):
        comps = json_data
    else:
        # try other keys
        comps = json_data.get("data") if isinstance(json_data, dict) else []

    for comp in comps:
        comp_id = comp.get("id") or comp.get("complex_id")
        comp_name = comp.get("name") or comp.get("complex_name")
        if not comp_id:
            continue
        complexes.append({"complex_id": comp_id, "complex_name": comp_name})
        for v in comp.get("venues", []):
            venues.append({
                "venue_id": v.get("id") or v.get("venue_id"),
                "venue_name": v.get("name") or v.get("venue_name"),
                "city_name": (v.get("city") or {}).get("name") or v.get("city") or v.get("city_name"),
                "country_name": (v.get("country") or {}).get("name") or v.get("country") or v.get("country_name"),
                "country_code": (v.get("country") or {}).get("code") or v.get("country_code"),
                "timezone": v.get("timezone"),
                "complex_id": comp_id
            })
    complexes_df = pd.DataFrame(complexes).drop_duplicates(subset=["complex_id"])
    venues_df = pd.DataFrame(venues).drop_duplicates(subset=["venue_id"])
    return complexes_df, venues_df

# ---------- PROCESS DOUBLES RANKINGS ----------
def process_doubles_rankings(json_data):
    """
    Expected shape:
    { "rankings": [ { "rank":1, "movement":0, "points":..., "competitions_played":.., "competitor": { "id":..., "name":..., "country":{...} } }, ... ] }
    Output: competitors_df, competitor_rankings_df
    """
    rankings = []
    competitors = []

    # locate list
    candidates = None
    if isinstance(json_data, dict):
        for key in ["rankings", "ranking", "entries", "data"]:
            if key in json_data and isinstance(json_data[key], list):
                candidates = json_data[key]
                break
    if candidates is None and isinstance(json_data, list):
        candidates = json_data

    if not candidates:
        return pd.DataFrame(), pd.DataFrame()

    for entry in candidates:
        # allow either "competitor" or "competitor_info" or nested player/team
        comp = entry.get("competitor") or entry.get("competitor_info") or entry.get("player") or entry.get("team") or {}
        comp_id = comp.get("id") or comp.get("competitor_id")
        name = comp.get("name") or comp.get("full_name") or comp.get("abbreviation")
        country = (comp.get("country") or {}).get("name") or comp.get("country") or comp.get("country_name")
        country_code = (comp.get("country") or {}).get("code") or comp.get("country_code")
        if comp_id:
            competitors.append({
                "competitor_id": comp_id,
                "name": name,
                "country": country,
                "country_code": country_code,
                "abbreviation": comp.get("abbreviation")
            })
        rankings.append({
            "competitor_id": comp_id,
            "rank": entry.get("rank"),
            "movement": entry.get("movement"),
            "points": entry.get("points"),
            "competitions_played": entry.get("competitions_played") or entry.get("events_played"),
            "as_of": json_data.get("as_of") or json_data.get("date")
        })

    competitors_df = pd.DataFrame(competitors).drop_duplicates(subset=["competitor_id"])
    rankings_df = pd.DataFrame(rankings).drop_duplicates(subset=["competitor_id", "rank"])
    return competitors_df, rankings_df

# ---------- DATABASE SCHEMA CREATION ----------
def create_tables(engine):
    metadata = MetaData()

    categories = Table("categories", metadata,
        Column("category_id", String(50), primary_key=True),
        Column("category_name", String(100), nullable=False)
    )

    competitions = Table("competitions", metadata,
        Column("competition_id", String(50), primary_key=True),
        Column("competition_name", String(100)),
        Column("parent_id", String(50), nullable=True),
        Column("type", String(20)),
        Column("gender", String(10)),
        Column("category_id", String(50), ForeignKey("categories.category_id"), nullable=True)
    )

    complexes = Table("complexes", metadata,
        Column("complex_id", String(50), primary_key=True),
        Column("complex_name", String(100))
    )

    venues = Table("venues", metadata,
        Column("venue_id", String(50), primary_key=True),
        Column("venue_name", String(100)),
        Column("city_name", String(100)),
        Column("country_name", String(100)),
        Column("country_code", String(5)),
        Column("timezone", String(100)),
        Column("complex_id", String(50), ForeignKey("complexes.complex_id"), nullable=True)
    )

    competitors = Table("competitors", metadata,
        Column("competitor_id", String(50), primary_key=True),
        Column("name", String(100)),
        Column("country", String(100)),
        Column("country_code", String(10)),
        Column("abbreviation", String(20))
    )

    competitor_rankings = Table("competitor_rankings", metadata,
        Column("rank_id", Integer, primary_key=True, autoincrement=True),
        Column("competitor_id", String(50), ForeignKey("competitors.competitor_id")),
        Column("rank", Integer),
        Column("movement", Integer),
        Column("points", Integer),
        Column("competitions_played", Integer),
        Column("as_of", String(50))
    )

    metadata.create_all(engine)
    print("Created/ensured tables in DB.")

# ---------- WRITE TO DB ----------
def write_df_to_db(df, table_name, engine):
    if df is None or df.empty:
        print(f"No data for {table_name}, skipping.")
        return
    # sanitize column names
    df = df.copy()
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    try:
        df.to_sql(table_name, engine, if_exists="append", index=False)
        print(f"Wrote {len(df)} rows to {table_name}")
    except SQLAlchemyError as e:
        print(f"Error writing {table_name}: {e}")

# ---------- MAIN ----------
def main():
    # load jsons (inspect)
    if COMPETITIONS_JSON.exists():
        comp_raw = load_json(COMPETITIONS_JSON)
        inspect_json(comp_raw, "competitions.json")
        categories_df, competitions_df = process_competitions(comp_raw)
    else:
        categories_df = pd.DataFrame()
        competitions_df = pd.DataFrame()
        print("competitions.json not found.")

    if COMPLEXES_JSON.exists():
        complexes_raw = load_json(COMPLEXES_JSON)
        inspect_json(complexes_raw, "complexes.json")
        complexes_df, venues_df = process_complexes(complexes_raw)
    else:
        complexes_df = pd.DataFrame()
        venues_df = pd.DataFrame()
        print("complexes.json not found.")

    if DOUBLES_JSON.exists():
        doubles_raw = load_json(DOUBLES_JSON)
        inspect_json(doubles_raw, "doubles_rankings.json")
        competitors_df, rankings_df = process_doubles_rankings(doubles_raw)
    else:
        competitors_df = pd.DataFrame()
        rankings_df = pd.DataFrame()
        print("doubles_rankings.json not found.")

    # Save CSV outputs for quick view
    out_dir = BASE_DIR / "flattened_csvs"
    out_dir.mkdir(exist_ok=True)
    if not categories_df.empty:
        categories_df.to_csv(out_dir / "categories.csv", index=False)
    if not competitions_df.empty:
        competitions_df.to_csv(out_dir / "competitions.csv", index=False)
    if not complexes_df.empty:
        complexes_df.to_csv(out_dir / "complexes.csv", index=False)
    if not venues_df.empty:
        venues_df.to_csv(out_dir / "venues.csv", index=False)
    if not competitors_df.empty:
        competitors_df.to_csv(out_dir / "competitors.csv", index=False)
    if not rankings_df.empty:
        rankings_df.to_csv(out_dir / "competitor_rankings.csv", index=False)
    print("Saved flattened CSVs to", out_dir)

    # Create DB & tables and insert
    engine = create_engine(DB_URL, echo=False)
    create_tables(engine)

    # Insert data using pandas.to_sql (append)
    write_df_to_db(categories_df, "categories", engine)
    write_df_to_db(competitions_df, "competitions", engine)
    write_df_to_db(complexes_df, "complexes", engine)
    write_df_to_db(venues_df, "venues", engine)
    write_df_to_db(competitors_df, "competitors", engine)
    write_df_to_db(rankings_df, "competitor_rankings", engine)

    print("All done. DB is at:", DB_URL)

if __name__ == "__main__":
    main()




