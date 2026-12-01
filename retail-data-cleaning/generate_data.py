"""Makes the SYNTHETIC raw data for the project. Nothing here is real company data.
Run: python generate_data.py   (fixed seed, so the files are always the same)"""
import csv, random, datetime as dt
random.seed(2025)

CATS = {
 "Kitchen":   [("Non-stick pan 28cm",350,210),("Pressure cooker 6L",1250,820),("Knife set",480,290),("Tea kettle",390,230),("Food storage set",260,150),("Blender 1.5L",980,640)],
 "Bedding":   [("Cotton sheet set",720,430),("Pillow pair",340,190),("Duvet 200x220",1450,900),("Blanket fleece",610,360),("Mattress cover",530,310)],
 "Bathroom":  [("Towel set 4pc",560,330),("Shower curtain",180,95),("Bath mat",150,80),("Soap dispenser",90,45)],
 "Cleaning":  [("Mop with bucket",420,250),("Detergent 5kg",310,220),("Vacuum cleaner",2100,1450),("Microfiber cloths x10",85,40),("Laundry basket",160,90)],
 "Decor":     [("Wall clock",270,150),("Table lamp",640,380),("Cushion cover x2",190,100),("Photo frame set",230,120),("Area rug 160x230",1850,1150)],
}
CITIES = [("Cairo",.34),("Alexandria",.22),("Giza",.16),("Mansoura",.08),("Tanta",.07),("Damanhour",.06),("Aswan",.04),("Luxor",.03)]
CHANNELS = [("Online",.55),("Store",.35),("WhatsApp",.10)]
PAY = [("Cash",.45),("Card",.35),("Wallet",.20)]
def pick(pairs): 
    r=random.random(); a=0
    for v,w in pairs:
        a+=w
        if r<=a: return v
    return pairs[-1][0]

products=[]; n=0
for c,items in CATS.items():
    for name,price,cost in items:
        n+=1; products.append(dict(sku=f"SKU{n:03d}",name=name,cat=c,price=price,cost=cost))

# ---- customers
custs=[]
first=["Ahmed","Mohamed","Mona","Sara","Omar","Nour","Hana","Youssef","Khaled","Dina","Ali","Heba","Mostafa","Laila","Tarek","Reem"]
last=["Hassan","Ibrahim","Salem","Fathy","Mansour","Nabil","Saad","Farouk","Adel","Kamel"]
for i in range(1,321):
    cid=f"C-{i:04d}"; nm=f"{random.choice(first)} {random.choice(last)}"
    city=pick(CITIES); em=nm.lower().replace(" ",".")+str(i)+"@example.com"
    signup=dt.date(2024,1,1)+dt.timedelta(days=random.randint(0,700))
    custs.append(dict(cid=cid,name=nm,city=city,email=em,phone="01"+random.choice("0125")+"".join(random.choice("0123456789") for _ in range(8)),signup=signup))

CITY_BAD={"Cairo":["cairo","CAIRO","Cario","Cairo ","El Cairo"],"Alexandria":["alex","Alex.","alexandria","Alexandria ","Alexandra"],"Giza":["giza","El Giza","GIZA"],
 "Mansoura":["mansoura","Mansura"],"Tanta":["tanta","TANTA"],"Damanhour":["damanhour","Damnhour"],"Aswan":["aswan","Assuan"],"Luxor":["luxor","Louxor"]}
def messy_city(c):
    r=random.random()
    if r<.06: return ""
    if r<.30: return random.choice(CITY_BAD[c])
    return c
def messy_phone(p):
    r=random.random()
    if r<.2: return "+2"+p
    if r<.35: return p[:4]+" "+p[4:7]+" "+p[7:]
    if r<.40: return ""
    return p
with open("data/raw_customers.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["customer_id","name","city","email","phone","signup_date"])
    rows=[]
    for c in custs:
        sd=c["signup"]; fmt=random.choice(["%Y-%m-%d","%d/%m/%Y","%d-%b-%Y"])
        em=c["email"].upper() if random.random()<.08 else c["email"]
        rows.append([c["cid"],c["name"] if random.random()>.05 else "  "+c["name"].upper(),messy_city(c["city"]),em if random.random()>.04 else "",messy_phone(c["phone"]),sd.strftime(fmt)])
    for r in random.sample(rows,9): rows.append(list(r))   # duplicate customer rows
    random.shuffle(rows); w.writerows(rows)

# ---- inventory
with open("data/raw_inventory.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["sku","product","category","stock_on_hand","reorder_level","unit_cost","list_price"])
    for p in products:
        stock=random.choice([random.randint(0,12),random.randint(15,140),random.randint(15,140)])
        if random.random()<.06: stock=-random.randint(1,5)
        rl=random.choice([15,20,25,30])
        sk=p["sku"] if random.random()>.1 else p["sku"].lower()
        cat=p["cat"] if random.random()>.12 else p["cat"].upper()
        sv=str(stock) if random.random()>.1 else f"{stock} pcs"
        uc=str(p["cost"]) if random.random()>.15 else f"EGP {p['cost']}"
        lp=str(p["price"]) if random.random()>.2 else f"{p['price']:,}.00"
        w.writerow([sk,p["name"],cat,sv,rl,uc,'"'+lp+'"' if False else lp])

# ---- orders
START=dt.date(2025,1,1); END=dt.date(2025,12,31)
seasonal={1:.8,2:.8,3:1.1,4:.9,5:.9,6:.85,7:.85,8:1.0,9:1.05,10:1.1,11:1.6,12:1.3}   # Nov = sale month
days=[START+dt.timedelta(d) for d in range((END-START).days+1)]
wts=[seasonal[d.month]*(1.25 if d.weekday() in (4,5) else 1) for d in days]
orders=[]
for i in range(1,2601):
    d=random.choices(days,wts)[0]; p=random.choice(products); c=random.choice(custs)
    # popularity: cheap items sell in bigger quantities
    q=random.choice([1,1,1,2,2,3]) if p["price"]<500 else random.choice([1,1,1,2])
    price=p["price"]*random.choice([1,1,1,1.05,.95]) if random.random()<.1 else p["price"]
    disc=random.choice([0,0,0,0,.05,.10,.15]) if d.month!=11 else random.choice([.10,.20,.20,.30])
    st=random.choices(["Delivered","Cancelled","Returned"],[.89,.07,.04])[0]
    orders.append(dict(oid=f"ORD-{i:05d}",date=d,cid=c["cid"],sku=p["sku"],qty=q,price=round(price,2),disc=disc,city=c["city"],ch=pick(CHANNELS),pay=pick(PAY),st=st))
def mdate(d):
    r=random.random()
    if r<.45: return d.strftime("%Y-%m-%d")
    if r<.70: return d.strftime("%d/%m/%Y")
    if r<.85: return d.strftime("%d %b %Y")
    if r<.95: return d.strftime("%B %d, %Y")
    return d.strftime("%d.%m.%y")
ST_BAD={"Delivered":["delivered","DELIVERED","Deliverd","Delivered "],"Cancelled":["canceled","CANCELLED","cancelled","Canceled"],"Returned":["returned","RETURNED","Return"]}
CH_BAD={"Online":["online","ONLINE","web"],"Store":["store","In store","STORE"],"WhatsApp":["whatsapp","Whatsapp","WA"]}
PAY_BAD={"Cash":["cash","CASH","COD"],"Card":["card","Visa","CARD"],"Wallet":["wallet","e-wallet","Wallet "]}
rows=[]
for o in orders:
    qty=str(o["qty"]); price=f'{o["price"]:g}'; disc=o["disc"]
    r=random.random()
    if r<.02: qty=""
    elif r<.03: qty=str(-o["qty"])
    elif r<.04: qty=str(random.choice([99,250,999]))
    elif r<.07: qty=f"{o['qty']} pcs"
    r=random.random()
    if r<.03: price=""
    elif r<.15: price=f"EGP {o['price']:,.2f}"
    elif r<.20: price=f"{o['price']:g}".replace(".",",")+" LE" if False else f"{o['price']:,.0f}"
    r=random.random()
    ds=f"{int(disc*100)}%" if r<.3 else (f"{disc:g}" if r<.8 else (str(int(disc*100)) if disc else ""))
    cid=o["cid"]; r=random.random()
    if r<.05: cid=cid.lower()
    elif r<.08: cid=" "+cid+" "
    elif r<.10: cid=cid.replace("-","")
    elif r<.11: cid=""
    sku=o["sku"] if random.random()>.06 else o["sku"].lower()
    city=messy_city(o["city"]); st=o["st"]; ch=o["ch"]; pay=o["pay"]
    if random.random()<.12: st=random.choice(ST_BAD[st])
    if random.random()<.15: ch=random.choice(CH_BAD[ch])
    if random.random()<.15: pay=random.choice(PAY_BAD[pay])
    if random.random()<.01: st=""
    dstr=mdate(o["date"])
    if random.random()<.004: dstr="31/02/2025"
    if random.random()<.004: dstr="2026-03-15"
    if random.random()<.006: dstr=""
    rows.append([o["oid"],dstr,cid,sku,qty,price,ds,city,ch,pay,st])
for r in random.sample(rows,70): rows.append(list(r))                     # exact duplicate rows
for r in random.sample(rows,25):                                           # same order id re-entered, other date format
    x=list(r); x[1]=x[1].replace("-","/") if "-" in x[1] and x[1][:4].isdigit()==False else x[1]; rows.append(x)
random.shuffle(rows)
with open("data/raw_orders.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["order_id","order_date","customer_id","sku","quantity","unit_price","discount","city","channel","payment_method","status"]); w.writerows(rows)
print(len(rows),"raw order rows")
