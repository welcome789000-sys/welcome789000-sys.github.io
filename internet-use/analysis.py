"""Internet use in Egypt and four other countries, 2000-2023. World Bank data.
Indicator IT.NET.USER.ZS = individuals using the Internet (% of population).
Run: python3 analysis.py"""
import json, csv, urllib.request
C = {"EGY":"Egypt","MAR":"Morocco","TUR":"Turkiye","SAU":"Saudi Arabia","JOR":"Jordan"}
url = "https://api.worldbank.org/v2/country/" + ";".join(C) + "/indicator/IT.NET.USER.ZS?format=json&per_page=500&date=2000:2023"
data = json.load(urllib.request.urlopen(url))[1]
tab = {}
for d in data:
    tab.setdefault(int(d["date"]), {})[d["countryiso3code"]] = None if d["value"] is None else round(d["value"], 1)
with open("internet_use.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["year", *C.values()])
    for y in sorted(tab): w.writerow([y, *[tab[y].get(k) for k in C]])
for k, n in C.items():
    s = {y: tab[y][k] for y in tab if tab[y].get(k) is not None}
    first, last = min(s), max(s)
    print(n, "first", first, s[first], "last", last, s[last], "peak-year gain", max(((y, round(s[y]-s[y-1],1)) for y in s if y-1 in s), key=lambda t: t[1]))
