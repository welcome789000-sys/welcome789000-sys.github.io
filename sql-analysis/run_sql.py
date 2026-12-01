"""Load countries.csv into SQLite and run queries.sql. Run: python3 run_sql.py"""
import csv, sqlite3
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE indicators (country TEXT, year INTEGER, gdp_per_capita_usd REAL, life_expectancy_years REAL, population INTEGER)")
db.executemany("INSERT INTO indicators VALUES (?,?,?,?,?)", [tuple(r.values()) for r in csv.DictReader(open("countries.csv"))])
for q in open("queries.sql").read().split(";"):
    q = q.strip()
    if not q: continue
    title = q.splitlines()[0]
    cur = db.execute(q)
    print(title); print(" | ".join(c[0] for c in cur.description))
    for row in cur: print(" | ".join(str(v) for v in row))
    print()
