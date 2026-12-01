"""Cleans the three raw files. Every rule is counted and written to out/cleaning_log.json.
Run: python clean.py   (needs pandas)"""
import re, json, datetime as dt
import pandas as pd
log=[]   # (file, issue, rows affected, what I did)
def note(f,issue,n,action): log.append(dict(file=f,issue=issue,rows=int(n),action=action))

# ================= orders =================
o=pd.read_csv("data/raw_orders.csv",dtype=str,keep_default_na=False)
raw_n=len(o); note("orders","raw rows loaded",raw_n,"starting point")

# 1. exact duplicate rows, then same order_id entered twice
d=o.duplicated().sum(); o=o.drop_duplicates(); note("orders","exact duplicate rows",d,"dropped")
d=o.duplicated("order_id").sum(); o=o.drop_duplicates("order_id",keep="first"); note("orders","same order_id entered twice",d,"kept the first, dropped the rest")

# 2. text columns: trim spaces, unify spelling with a lookup of known variants
def trim(s): return s.str.strip()
for c in o.columns: o[c]=trim(o[c])
def mapper(table):
    def f(v):
        k=v.lower().replace(".","")
        return table.get(k,"")
    return f
CITY={"cairo":"Cairo","cario":"Cairo","el cairo":"Cairo","alexandria":"Alexandria","alex":"Alexandria","alexandra":"Alexandria","giza":"Giza","el giza":"Giza",
 "mansoura":"Mansoura","mansura":"Mansoura","tanta":"Tanta","damanhour":"Damanhour","damnhour":"Damanhour","aswan":"Aswan","assuan":"Aswan","luxor":"Luxor","louxor":"Luxor"}
STATUS={"delivered":"Delivered","deliverd":"Delivered","cancelled":"Cancelled","canceled":"Cancelled","returned":"Returned","return":"Returned"}
CHANNEL={"online":"Online","web":"Online","store":"Store","in store":"Store","whatsapp":"WhatsApp","wa":"WhatsApp"}
PAY={"cash":"Cash","cod":"Cash","card":"Card","visa":"Card","wallet":"Wallet","e-wallet":"Wallet"}
for col,tab,name in [("city",CITY,"city spelling"),("status",STATUS,"status spelling"),("channel",CHANNEL,"channel spelling"),("payment_method",PAY,"payment method spelling")]:
    new=o[col].map(mapper(tab)); changed=((new!=o[col])&(o[col]!="")).sum(); o[col]=new
    note("orders",f"{name} variants",changed,"mapped to one standard value")
n=(o.city=="").sum(); note("orders","city blank",n,"filled from the customer table when the customer is known, else 'Unknown'")
n=(o.status=="").sum(); note("orders","status blank",n,"dropped, cannot tell if the sale happened"); o=o[o.status!=""]

# 3. ids
cid=o.customer_id.str.upper().str.replace(r"^C(\d)",r"C-\1",regex=True)
n=((cid!=o.customer_id)&(o.customer_id!="")).sum(); o["customer_id"]=cid
note("orders","customer_id typed differently (lowercase, no dash)",n,"standardised to C-0000")
n=(o.customer_id=="").sum(); note("orders","customer_id missing",n,"kept the sale, customer set to 'Unknown'"); o.loc[o.customer_id=="","customer_id"]="Unknown"
sk=o.sku.str.upper(); n=(sk!=o.sku).sum(); o["sku"]=sk; note("orders","sku in lowercase",n,"uppercased")

# 4. dates in five formats
def pdate(s):
    for f in ("%Y-%m-%d","%d/%m/%Y","%d %b %Y","%B %d, %Y","%d.%m.%y"):
        try: return dt.datetime.strptime(s,f).date()
        except ValueError: pass
    return None
o["order_date"]=o.order_date.map(pdate)
bad=o.order_date.isna(); note("orders","date missing or impossible (e.g. 31/02/2025)",bad.sum(),"dropped"); o=o[~bad]
fut=o.order_date.map(lambda x:x.year!=2025); note("orders","date outside 2025 (shop data covers 2025 only)",fut.sum(),"dropped"); o=o[~fut]
o["order_date"]=pd.to_datetime(o.order_date)

# 5. numbers typed as text
def num(s):
    s=re.sub(r"[^0-9.\-]","",s.replace(",",""))
    return float(s) if s not in ("","-",".") else float("nan")
q=o.quantity.map(num); n=(o.quantity.str.contains(r"[a-zA-Z]")).sum(); o["quantity"]=q
note("orders","quantity written with text (e.g. '2 pcs')",n,"kept the number")
p=o.unit_price.map(num); n=o.unit_price.str.contains(r"[a-zA-Z,]").sum(); o["unit_price"]=p
note("orders","unit_price written with 'EGP' or thousands commas",n,"converted to a plain number")
def disc(s):
    if s=="": return 0.0
    v=float(s.replace("%",""))
    return v/100 if ("%" in s or v>1) else v
o["discount"]=o.discount.map(disc); note("orders","discount in 3 styles (10%, 0.1, 10) or blank",len(o),"all converted to a 0 to 1 fraction, blank = 0")

# 6. impossible / missing values
n=(o.quantity.isna()).sum(); note("orders","quantity missing",n,"dropped, cannot compute revenue"); o=o[o.quantity.notna()]
n=(o.quantity<=0).sum(); note("orders","negative quantity",n,"dropped, looks like a keying error"); o=o[o.quantity>0]
n=(o.quantity>50).sum(); note("orders","quantity above 50 (99, 250, 999), no order has more than 3 normally",n,"dropped as outliers, listed in out/removed_outliers.csv"); o[o.quantity>50].to_csv("out/removed_outliers.csv",index=False); o=o[o.quantity<=50]

# 7. join with inventory to get product, category, list price, cost
inv=pd.read_csv("data/raw_inventory.csv",dtype=str,keep_default_na=False)
inv["sku"]=inv.sku.str.strip().str.upper(); inv["category"]=inv.category.str.strip().str.title()
n=inv.category.ne(pd.read_csv("data/raw_inventory.csv",dtype=str).category.str.strip()).sum(); note("inventory","category in UPPERCASE",n,"title-cased")
n=inv.stock_on_hand.str.contains(r"[a-zA-Z]").sum(); inv["stock_on_hand"]=inv.stock_on_hand.map(num); note("inventory","stock written as '12 pcs'",n,"kept the number")
inv["unit_cost"]=inv.unit_cost.map(num); inv["list_price"]=inv.list_price.map(num); inv["reorder_level"]=inv.reorder_level.map(num)
n=(inv.stock_on_hand<0).sum(); note("inventory","negative stock",n,"kept, flagged in the stock_flag column, shown as 0 in the dashboard"); inv["stock_flag"]=inv.stock_on_hand<0; inv.loc[inv.stock_on_hand<0,"stock_on_hand"]=0
n=(~o.sku.isin(inv.sku)).sum(); note("orders","sku not in inventory",n,"dropped"); o=o[o.sku.isin(inv.sku)]
o=o.merge(inv[["sku","product","category","list_price","unit_cost"]],on="sku",how="left")
n=o.unit_price.isna().sum(); note("orders","unit_price missing",n,"filled with that product's list price (an assumption, flagged in price_imputed)")
o["price_imputed"]=o.unit_price.isna(); o["unit_price"]=o.unit_price.fillna(o.list_price)

# 8. customers
c=pd.read_csv("data/raw_customers.csv",dtype=str,keep_default_na=False); note("customers","raw rows loaded",len(c),"starting point")
c["customer_id"]=c.customer_id.str.strip().str.upper()
n=c.duplicated().sum(); c=c.drop_duplicates(); note("customers","duplicate rows",n,"dropped")
c["name"]=c.name.str.strip().str.title(); c["email"]=c.email.str.strip().str.lower()
c["city"]=c.city.str.strip().map(mapper(CITY))
n=(c.city=="").sum(); note("customers","city blank",n,"set to 'Unknown'"); c.loc[c.city=="","city"]="Unknown"
c["phone"]=c.phone.str.replace(r"[^0-9]","",regex=True).str.replace(r"^2(?=01)","",regex=True)
n=(c.phone=="").sum(); note("customers","phone missing",n,"left empty")
o=o.merge(c[["customer_id","city"]].rename(columns={"city":"cust_city"}),on="customer_id",how="left")
fill=(o.city=="")
o.loc[fill,"city"]=o.loc[fill,"cust_city"].fillna("Unknown"); o=o.drop(columns="cust_city")
log[[i for i,x in enumerate(log) if x["issue"]=="city blank" and x["file"]=="orders"][0]]["rows"]=int(fill.sum())

# 9. final measures
o["revenue"]=(o.quantity*o.unit_price*(1-o.discount)).round(2)
o["month"]=o.order_date.dt.strftime("%Y-%m"); o["order_date"]=o.order_date.dt.strftime("%Y-%m-%d")
o=o.sort_values("order_id")
note("orders","clean rows kept",len(o),f"{len(o)} of {raw_n} raw rows ({len(o)/raw_n:.1%})")
# the saved file leaves out columns you can rebuild: product/unit_cost via sku + clean_inventory.csv, month from order_date
o.drop(columns=["list_price","unit_cost","month","product"]).to_csv("out/clean_orders.csv",index=False); inv.to_csv("out/clean_inventory.csv",index=False); c.to_csv("out/clean_customers.csv",index=False)
json.dump(log,open("out/cleaning_log.json","w"),indent=1)
for l in log: print(f'{l["file"]:10}{l["rows"]:6}  {l["issue"]}')
