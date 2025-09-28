import pandas as pd
from sqlalchemy import create_engine
engine = create_engine("sqlite:///tennis.db")

# 1) List all competitions with category name
sql = """
SELECT c.competition_id, c.competition_name, c.type, c.gender, cat.category_name
FROM competitions c
LEFT JOIN categories cat ON c.category_id = cat.category_id
"""
df = pd.read_sql_query(sql, engine)
print(df.head())

# 2) Count number of competitions in each category
sql = """
SELECT cat.category_name, COUNT(*) AS competition_count
FROM competitions c
LEFT JOIN categories cat ON c.category_id = cat.category_id
GROUP BY cat.category_name
ORDER BY competition_count DESC
"""
print(pd.read_sql_query(sql, engine))

# 3) Find all competitions of type 'doubles'
print(pd.read_sql_query("SELECT * FROM competitions WHERE type='doubles' OR lower(type) LIKE '%double%'", engine))

# 4) Competitions with no parent (top-level)
print(pd.read_sql_query("SELECT * FROM competitions WHERE parent_id IS NULL OR parent_id=''", engine))

# Venues per complex
print(pd.read_sql_query("""
SELECT comp.complex_name, COUNT(v.venue_id) as venue_count
FROM complexes comp
LEFT JOIN venues v ON v.complex_id = comp.complex_id
GROUP BY comp.complex_id
ORDER BY venue_count DESC
""", engine))

# Top 5 doubles players by points (competitor_rankings join)
print(pd.read_sql_query("""
SELECT r.rank, r.points, c.competitor_id, c.name, c.country
FROM competitor_rankings r
JOIN competitors c ON c.competitor_id = r.competitor_id
ORDER BY r.rank ASC NULLS LAST, r.points DESC
LIMIT 5
""", engine))