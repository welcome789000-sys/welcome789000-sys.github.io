"""Egypt economy 2000-2024, World Bank data. Run: python3 analysis.py"""
import json, csv, urllib.request
IND = {"FP.CPI.TOTL.ZG":"inflation_pct","NY.GDP.MKTP.KD.ZG":"gdp_growth_pct","SL.UEM.TOTL.ZS":"unemployment_pct"}
rows = {}
for code, name in IND.items():
    url = f"https://api.worldbank.org/v2/country/EGY/indicator/{code}?format=json&per_page=100&date=2000:2024"
    data = json.load(urllib.request.urlopen(url))[1]
    for d in data:
        rows.setdefault(int(d["date"]), {})[name] = None if d["value"] is None else round(d["value"], 2)
with open("egypt_indicators.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["year", *IND.values()])
    for y in sorted(rows): w.writerow([y, *[rows[y].get(n) for n in IND.values()]])

# ---- summary numbers used on the page ----
import statistics as st
ys = sorted(rows)
def col(n): return [rows[y][n] for y in ys]
inf, gdp, une = col("inflation_pct"), col("gdp_growth_pct"), col("unemployment_pct")
def avg(n, a, b): return round(st.mean(rows[y][n] for y in ys if a <= y <= b), 1)
print("avg inflation 2000-2010", avg("inflation_pct",2000,2010), "2011-2016", avg("inflation_pct",2011,2016), "2017-2024", avg("inflation_pct",2017,2024))
print("avg gdp 2000-2010", avg("gdp_growth_pct",2000,2010), "2011-2016", avg("gdp_growth_pct",2011,2016), "2017-2024", avg("gdp_growth_pct",2017,2024))
print("peak inflation", max(ys, key=lambda y: rows[y]["inflation_pct"]), max(inf))
print("peak unemployment", max(ys, key=lambda y: rows[y]["unemployment_pct"]), max(une), "latest", une[-1], "min", min(une), ys[une.index(min(une))])
print("lowest gdp", ys[gdp.index(min(gdp))], min(gdp))
print("years inflation>=20:", [y for y in ys if rows[y]["inflation_pct"]>=20])
print("corr infl-gdp", round(st.correlation(inf,gdp),2), "infl-unemp", round(st.correlation(inf,une),2))
