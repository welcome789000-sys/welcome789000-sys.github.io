"""Clean the UCI Online Retail dataset and write a counted log + dashboard data.
Source: https://archive.ics.uci.edu/dataset/352/online+retail  (CC BY 4.0, Daqing Chen, 2015)
Usage: put "Online Retail.xlsx" next to this file, then: python clean.py
Needs: pandas, openpyxl.  Writes everything to ./out/
"""
import json, re
import pandas as pd

SRC = "Online Retail.xlsx"
df = pd.read_excel(SRC, dtype={"InvoiceNo": str, "StockCode": str})
df["row_id"] = range(2, len(df) + 2)          # row number in the original Excel sheet
df["value"] = df.Quantity * df.UnitPrice
log = []

def step(name, rule, action, rows, value=None):
    log.append({"step": name, "rule": rule, "action": action, "rows": int(rows),
                "value_gbp": None if value is None else round(float(value), 2)})

step("0 raw", "rows in the file as downloaded", "starting point", len(df), df.value.sum())
cols = ["InvoiceNo", "StockCode", "Description", "Quantity", "InvoiceDate", "UnitPrice", "CustomerID", "Country"]

# 1 exact duplicates
dup = df.duplicated(subset=cols, keep="first")
step("1 duplicates", "every column identical to an earlier row", "dropped (kept the first copy)", dup.sum(), df[dup].value.sum())
dd = df[dup][["row_id", "InvoiceNo", "StockCode"]]
h = len(dd) // 2
dd.iloc[:h].to_csv("out/removed_duplicates_1.csv", index=False); dd.iloc[h:].to_csv("out/removed_duplicates_2.csv", index=False)  # compact: all other columns are identical to the kept copy
df = df[~dup].copy()

# 2 invoice numbers starting with A (bad debt adjustments)
a = df.InvoiceNo.str.startswith("A")
step("2 adjustments", "invoice number starts with A (accounting 'Adjust bad debt')", "excluded, not a sale", a.sum(), df[a].value.sum())
df[a].to_csv("out/removed_adjustments.csv", index=False)
df = df[~a].copy()

# 3 non-merchandise codes
NONPROD = re.compile(r"^(POST|DOT|M|C2|D|S|BANK CHARGES|AMAZONFEE|CRUK|B|PADS|ADJUST\d*|TEST\d*|gift_\d{4}_\d+)$", re.I)
np_ = df.StockCode.str.match(NONPROD)
step("3 non-merchandise", "stock code is postage, manual entry, fees, discount line, samples or gift voucher (list in clean.py)",
     "excluded from product sales", np_.sum(), df[np_].value.sum())
df[np_][["row_id", "InvoiceNo", "StockCode", "Quantity", "UnitPrice", "CustomerID"]].to_csv("out/removed_non_merchandise.csv", index=False)
df = df[~np_].copy()

# 4 cancellations are split off, not deleted
canc = df.InvoiceNo.str.startswith("C")
ret = df[canc].copy()
step("4 cancellations", "invoice number starts with C (credit note)", "moved to the returns table, kept for return analysis", canc.sum(), ret.value.sum())
df = df[~canc].copy()

# 5 sale lines that are not real sales
bad = (df.Quantity <= 0) | (df.UnitPrice <= 0)
step("5 zero or negative", "sale invoice but quantity <= 0 or unit price <= 0 (stock write-offs, free items, no customer)",
     "excluded", bad.sum(), df[bad].value.sum())
df[bad].to_csv("out/removed_zero_or_negative.csv", index=False)
df = df[~bad].copy()

# 6 sold and fully cancelled within one day (same customer, product, quantity)
df["InvoiceDate"] = pd.to_datetime(df.InvoiceDate)
ret["InvoiceDate"] = pd.to_datetime(ret.InvoiceDate)
rk = ret.dropna(subset=["CustomerID"]).copy()
rk["q"] = -rk.Quantity
m = df.dropna(subset=["CustomerID"]).reset_index().merge(
    rk[["CustomerID", "StockCode", "q", "InvoiceDate", "row_id"]].rename(columns={"InvoiceDate": "ret_date", "row_id": "ret_row"}),
    left_on=["CustomerID", "StockCode", "Quantity"], right_on=["CustomerID", "StockCode", "q"])
m = m[(m.ret_date >= m.InvoiceDate) & (m.ret_date - m.InvoiceDate <= pd.Timedelta(days=1))]
m = m.sort_values("ret_date").drop_duplicates("row_id")
m = m.drop_duplicates("ret_row")
pair_sale = set(m.row_id); pair_ret = set(m.ret_row)
s6 = df.row_id.isin(pair_sale)
step("6 sold and cancelled same day", "same customer, product and quantity cancelled within 24 hours of the sale (includes the 74,215 and 80,995 unit lines)",
     "both the sale and its cancellation excluded", s6.sum(), df[s6].value.sum())
df[s6].to_csv("out/removed_sold_and_cancelled.csv", index=False)
df = df[~s6].copy()
ret = ret[~ret.row_id.isin(pair_ret)].copy()

# 7 missing customer id: kept
miss = df.CustomerID.isna()
step("7 missing CustomerID (sales)", "CustomerID blank on a sale line", "KEPT in revenue, excluded from customer-level numbers", miss.sum(), df[miss].value.sum())

# 8 one description per stock code (most common one)
desc = df.groupby("StockCode").Description.agg(lambda s: s.dropna().mode().iloc[0] if s.notna().any() else None)
changed = (df.Description != df.StockCode.map(desc)).sum()
step("8 descriptions", "stock code with several spellings of the description", "set to the most common description for that code", changed)
df["Description"] = df.StockCode.map(desc)
ret["Description"] = ret.StockCode.map(desc).fillna(ret.Description)

step("9 clean sales", "lines used for analysis", "final", len(df), df.value.sum())
step("9 returns kept", "cancellation lines used for return analysis", "final", len(ret), ret.value.sum())

# --- return timing: match a return to the latest earlier sale of the same product by the same customer
rk = ret.dropna(subset=["CustomerID"]).copy().sort_values("InvoiceDate")
sk = df.dropna(subset=["CustomerID"])[["CustomerID", "StockCode", "InvoiceDate"]].rename(columns={"InvoiceDate": "sale_date"}).sort_values("sale_date")
rk["CustomerID"] = rk.CustomerID.astype(float); sk["CustomerID"] = sk.CustomerID.astype(float)
mm = pd.merge_asof(rk, sk, left_on="InvoiceDate", right_on="sale_date", by=["CustomerID", "StockCode"], direction="backward")
mm["lag"] = (mm.InvoiceDate - mm.sale_date).dt.days
matched = mm.lag.notna()
ret_info = {
    "return_lines": int(len(ret)), "return_lines_with_customer": int(len(rk)),
    "matched_to_an_earlier_sale": int(matched.sum()),
    "median_days_after_sale": float(mm.lag.median()),
    "share_over_30_days": round(float((mm.lag[matched] > 30).mean()), 4),
    "share_over_90_days": round(float((mm.lag[matched] > 90).mean()), 4),
    "value_gbp": round(float(ret.value.sum()), 2),
    "note": "Approximate. The file has no link between a credit note and the original invoice, so a return is matched to the latest earlier sale of the same product to the same customer.",
}

# --- headline numbers and what each decision moves
raw_total = log[0]["value_gbp"]
sales = df.value.sum(); rets = ret.value.sum()
df["month"] = df.InvoiceDate.dt.strftime("%Y-%m"); ret["month"] = ret.InvoiceDate.dt.strftime("%Y-%m")
known = df.dropna(subset=["CustomerID"])
cust = known.groupby("CustomerID").value.sum().sort_values(ascending=False)
inv_per_cust = known.groupby("CustomerID").InvoiceNo.nunique()
top = cust.head(max(1, int(len(cust) * 0.10))).sum() / cust.sum()
headline = {
    "raw_quantity_x_price_all_rows_gbp": round(raw_total, 2),
    "clean_gross_sales_gbp": round(sales, 2), "returns_gbp": round(-rets, 2), "net_sales_gbp": round(sales + rets, 2),
    "invoices": int(df.InvoiceNo.nunique()), "customers_known": int(known.CustomerID.nunique()),
    "share_of_sales_value_without_customer_id": round(float(df[df.CustomerID.isna()].value.sum() / sales), 4),
    "share_of_sales_lines_without_customer_id": round(float(miss.mean()), 4),
    "top10pct_customers_share_of_known_sales": round(float(top), 4),
    "customers_with_2plus_invoices": round(float((inv_per_cust >= 2).mean()), 4),
    "uk_share_of_sales": round(float(df[df.Country == "United Kingdom"].value.sum() / sales), 4),
    "date_from": str(df.InvoiceDate.min()), "date_to": str(df.InvoiceDate.max()),
}
monthly = df.groupby("month").value.sum().round(0).to_dict()
headline["monthly_sales_gbp"] = monthly
wd = df.assign(wd=df.InvoiceDate.dt.day_name()).groupby("wd").value.sum().round(0).to_dict()
headline["sales_by_weekday_gbp"] = wd

# --- dashboard data (aggregates only, no customer ids)
TOPC = list(df.groupby("Country").value.sum().sort_values(ascending=False).head(8).index)
grp = lambda c: c if c in TOPC else "Other countries"
for t in (df, ret): t["cg"] = t.Country.map(grp)
months = sorted(df.month.unique()); cgs = TOPC + ["Other countries"]
mc = df.groupby(["month", "cg"]).agg(rev=("value", "sum"), inv=("InvoiceNo", "nunique"), units=("Quantity", "sum")).reset_index()
rc = ret.groupby(["month", "cg"]).value.sum().reset_index()
top_prod = df.groupby("StockCode").value.sum().sort_values(ascending=False).head(400).index
pp = df[df.StockCode.isin(top_prod)].groupby(["month", "cg", "StockCode"]).agg(rev=("value", "sum"), units=("Quantity", "sum")).reset_index()
names = {k: desc[k] for k in top_prod}
hw = df.assign(wd=df.InvoiceDate.dt.dayofweek, hr=df.InvoiceDate.dt.hour).groupby(["wd", "hr"]).value.sum().round(0).reset_index()
main = {
    "months": months, "countries": cgs,
    "mc": [[months.index(r.month), cgs.index(r.cg), round(r.rev, 2), int(r.inv), int(r.units)] for r in mc.itertuples()],
    "ret": [[months.index(r.month), cgs.index(r.cg), round(-r.value, 2)] for r in rc.itertuples()],
    "names": names, "heat": [[int(r.wd), int(r.hr), int(r.value)] for r in hw.itertuples()],
}
prod = [[months.index(r.month), cgs.index(r.cg), r.StockCode, int(round(r.rev)), int(r.units)] for r in pp.itertuples()]
json.dump(main, open("out/dashboard_data_main.json", "w"), separators=(",", ":"))
# products are split in two files so each stays small (the dashboard loads both)
half = len(prod) // 2
json.dump(prod[:half], open("out/dashboard_data_products_1.json", "w"), separators=(",", ":"))
json.dump(prod[half:], open("out/dashboard_data_products_2.json", "w"), separators=(",", ":"))
json.dump({"steps": log, "returns": ret_info, "headline": headline}, open("out/cleaning_log.json", "w"), indent=1)

# pivot-style tables (pandas pivot_table), saved as CSV
pv = df.pivot_table(index="month", columns="cg", values="value", aggfunc="sum", fill_value=0).round(0)
pv["Total"] = pv.sum(axis=1); pv.to_csv("out/pivot_month_by_country.csv")
df.pivot_table(index=df.InvoiceDate.dt.day_name().rename("weekday"), columns=df.InvoiceDate.dt.hour.rename("hour"), values="value", aggfunc="sum", fill_value=0).round(0).to_csv("out/pivot_weekday_by_hour.csv")
top_tbl = df.groupby(["StockCode"]).agg(description=("Description", "first"), revenue=("value", "sum"), units=("Quantity", "sum"), invoices=("InvoiceNo", "nunique")).sort_values("revenue", ascending=False).head(50).round(2)
top_tbl.to_csv("out/top50_products.csv")
for s in log: print(f'{s["step"]:34s} {s["rows"]:>8,d}  {s["value_gbp"] if s["value_gbp"] is not None else "":>14}')
print(json.dumps(ret_info, indent=1)); print(json.dumps({k: v for k, v in headline.items() if k not in ("monthly_sales_gbp",)}, indent=1))
