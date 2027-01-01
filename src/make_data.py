"""Creates the fictional ERP data (fixed seed, always the same result) and the SQL install scripts."""
import datetime as dt, json, os, random, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
R = random.Random(2027)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = dt.date(2027, 1, 4)
HOL = [("2027-01-01","New Year"),("2027-01-06","Epiphany"),("2027-03-26","Good Friday"),("2027-03-29","Easter Monday"),("2027-05-01","Labour Day"),("2027-05-08","Victory Day"),("2027-07-05","Cyril and Methodius Day"),("2027-08-29","National Uprising Day"),("2027-11-01","All Saints Day"),("2027-12-24","Christmas Eve"),("2027-12-25","Christmas Day"),("2027-12-26","St Stephen's Day")]
OFF = {h[0] for h in HOL}
iso = lambda d: d.isoformat() if d else None
def wd(d, n):
    step = 1 if n >= 0 else -1
    while n or d.weekday() > 4 or iso(d) in OFF:
        d += dt.timedelta(days=step)
        if d.weekday() < 5 and iso(d) not in OFF and n: n -= step
    return d

def build():
    T = {"Settings": [["DemoDate", iso(TODAY)], ["CompanyName", "Vardena Hydraulics"]], "Holidays": [list(h) for h in HOL]}
    # customers
    a = ["Agro","Baltis","Carpat","Dunav","Elba","Ferro","Granit","Hron","Inter","Jura","Kovo","Lorem","Metal","Nordic","Orava","Pannon","Quadra","Rhein","Slavia","Tatra"]
    b = ["mach","tek","press","lift","stroj","agrar"]
    forms = {"SK":"s.r.o.","CZ":"s.r.o.","AT":"GmbH","DE":"GmbH","PL":"Sp. z o.o.","HU":"Kft."}
    cities = {"SK":["Nitra","Martin","Trenčín","Prešov"],"CZ":["Brno","Zlín","Kolín"],"AT":["Linz","Graz","Wels"],"DE":["Ulm","Kassel","Regensburg"],"PL":["Katowice","Rzeszów"],"HU":["Győr","Miskolc"]}
    names = [x+y for x in a for y in b]; R.shuffle(names)
    T["Customers"] = []
    for i in range(1, 61):
        co = R.choices(list(forms), [22,12,8,10,5,3])[0]; n = names[i-1]
        lim = R.choice([20,40,60,80,120,200])*1000
        T["Customers"].append([i, f"C{1000+i}", f"{n} {forms[co]}", f"{co}{R.randint(10**8, 10**9-1)}", co, R.choice(cities[co]), f"{R.choice(['Industrial','Factory','Station','Workshop'])} Street {R.randint(1,90)}", f"purchasing@{n.lower()}.example", R.choice([14,30,30,45,60]), float(lim), round(lim*R.uniform(.05,.6),2), float(R.choice([0,0,3,5,8,10])), 1 if i == 47 else 0])
    sup = ["Alfaseal","Bohemia Castings","Cronitec Motors","Danube Bearings","Electra Drives","Forgeline","Gasketa","Helio Coatings","Ironwell","Jantar Steel","Kelmo Fasteners","Lumat Sensors","Mirava Valves","Nexa Hoses","Orbis Bearings","Plasto Parts","Quento Tools","Rotera Shafts","Stellan Steel","Tornado Fittings","Uniflow","Vectra Electronics","Westra Alloys","Xentra Filters","Yarrow Springs","Zenit Packaging","Aluform","Brasseo","Ceramix","Duroplate","Elastor","Ferrum Trade","Gripwell","Hydroline","Inoxa"]
    T["Suppliers"] = [[i+1, f"S{200+i+1}", n, R.choice(["SK","CZ","DE","AT","PL","IT"]), f"orders@{n.lower().replace(' ','')}.example"] for i, n in enumerate(sup)]
    # items
    fam = [("GP","Gear pump","cm3",[10,14,19,25,32,40,50,63]),("HC","Hydraulic cylinder","mm",[32,40,50,63,80,100,125]),("DV","Directional valve","NG",[6,10,16,25]),("MB","Manifold block","port",[2,4,6,8]),("PU","Power unit","kW",[2,4,5,7,11,15]),("FB","Return filter","l/min",[60,110,160,250])]
    price = {"GP":(90,320),"HC":(120,520),"DV":(60,260),"MB":(80,340),"PU":(650,2100),"FB":(35,120)}
    T["Items"], pid = [], 0
    for k in range(25):
        for code, nm, unit, sizes in fam:
            pid += 1; sz = sizes[k % len(sizes)]
            T["Items"].append([pid, f"{code}-{200+10*k}", f"{nm} {sz} {unit}, type {'ABCDEF'[k % 6]}", "Product", "pcs", round(R.uniform(*price[code]),2), 0, 0, R.choice([1,1,5,10]) if code != "PU" else 1, None, 0])
    cat = [("Seal kit",[1,7,31],(3,18),(14,28)),("Steel bar",[10,19,33],(8,40),(10,21)),("Casting",[2,6,23],(15,70),(28,49)),("Bearing",[4,15],(4,30),(10,28)),("Shaft",[18],(12,55),(14,28)),("Fastener set",[11],(1,5),(5,10)),("Electric motor",[3,5],(90,420),(28,56)),("Hose assembly",[14,34],(6,28),(7,14)),("Fitting",[20,21],(2,12),(7,14)),("Control card",[22],(40,160),(28,56)),("Filter element",[24],(5,25),(10,21)),("Spring",[25],(1,6),(10,21)),("Sensor",[12],(15,70),(14,35)),("Packaging",[26],(1,6),(5,7)),("Aluminium block",[27],(18,80),(14,28)),("Coating",[8],(2,9),(7,14))]
    mats = {}
    for m in range(1, 501):
        nm, ss, pr, lt = cat[(m-1) % 16]; i = 150+m
        T["Items"].append([i, f"M-{1000+m}", f"{nm} {R.choice('KLMNPRST')}{R.randint(10,99)}", "Material", "pcs", round(R.uniform(*pr),2), 0, 0, R.choice([10,20,25,50,100]) if pr[1] < 100 else R.choice([5,10]), R.choice(ss), R.randint(*lt)])
        mats.setdefault(nm, []).append(i)
    base = {"GP":["Seal kit","Casting","Bearing","Shaft","Fastener set","Coating","Packaging","Fitting","Spring"],"HC":["Seal kit","Steel bar","Shaft","Fitting","Fastener set","Coating","Packaging","Casting","Bearing","Sensor"],"DV":["Seal kit","Casting","Spring","Fastener set","Control card","Coating","Packaging","Sensor","Steel bar"],"MB":["Aluminium block","Seal kit","Fitting","Fastener set","Coating","Packaging","Spring","Sensor","Hose assembly"],"PU":["Electric motor","Hose assembly","Fitting","Filter element","Control card","Sensor","Seal kit","Fastener set","Aluminium block","Packaging","Bearing","Coating"],"FB":["Filter element","Casting","Seal kit","Fastener set","Fitting","Coating","Packaging","Spring","Steel bar"]}
    T["BomLines"] = []
    for p in range(1, 151):
        kinds = base[T["Items"][p-1][1][:2]]
        use = [R.choice(mats[k]) for k in kinds] + [R.choice(mats[kinds[0]])]
        for m in sorted(set(use)): T["BomLines"].append([p, m, float(R.choice([1,1,1,2,2,4]))])
    wc = [("SAW","Cutting",15),("CNC-1","CNC turning",28),("CNC-2","CNC milling",18),("GRIND","Grinding",22.5),("HONE","Honing",15),("WELD","Welding",18),("WASH","Washing",18),("COAT","Surface coating",15),("ASM-1","Pump assembly",15),("ASM-2","Cylinder assembly",15),("ASM-3","Valve and unit assembly",22.5),("TEST","Pressure testing",38)]
    T["WorkCenters"] = [[i+1, c, n, float(h)] for i, (c, n, h) in enumerate(wc)]
    ix = {c: i+1 for i, (c, _, _) in enumerate(wc)}
    route = {"GP":["CNC-1","GRIND","ASM-1","TEST"],"HC":["SAW","CNC-1","HONE","WELD","ASM-2","TEST"],"DV":["CNC-2","GRIND","ASM-3","TEST"],"MB":["CNC-2","WASH","COAT"],"PU":["WELD","COAT","ASM-3","TEST"],"FB":["CNC-1","WASH","ASM-3"]}
    T["Routings"] = [[p, s, ix[c], R.choice([.5,1,1.5,2]), round(R.uniform(.04,.13)*(3 if T["Items"][p-1][1][:2]=="PU" else 1),4)] for p in range(1,151) for s, c in enumerate(route[T["Items"][p-1][1][:2]], 1)]
    # prices and customer item numbers
    T["CustomerPrices"], T["CustomerItems"], seen = [], [], set()
    while len(T["CustomerPrices"]) < 220:
        c, p = R.randint(1,60), R.randint(1,150)
        if (c,p) in seen: continue
        seen.add((c,p)); T["CustomerPrices"].append([c, p, round(T["Items"][p-1][5]*R.uniform(.8,.95),2), "2027-12-31" if R.random() > .1 else "2026-12-31"])
        if len(T["CustomerItems"]) < 140: T["CustomerItems"].append([c, f"{R.randint(10,99)}.{R.randint(1000,9999)}.{len(T['CustomerItems']):03d}", p])
    cp = {(c,p): (v, t) for c, p, v, t in T["CustomerPrices"]}
    def unit(c, p):
        if (c,p) in cp and cp[c,p][1] >= iso(TODAY): return cp[c,p][0]
        return round(T["Items"][p-1][5]*(1-T["Customers"][c-1][11]/100)+1e-9, 2)
    T["_unit"] = unit
    qty = lambda p: R.randint(1,8) if T["Items"][p-1][1][:2]=="PU" else R.choice([5,10,10,20,20,30,40,50,60,80,100])
    active = [c for c in range(1,61) if c != 47]
    # closed orders of the last two years
    T["SalesOrders"], T["SalesOrderLines"], T["ProductionOrders"] = [], [], []
    dates = sorted(wd(dt.date(2025,1,7)+dt.timedelta(days=R.randint(0,690)), 0) for _ in range(2820))
    oid = 0
    def head(c, od, pd, st, sh):
        nonlocal oid; oid += 1
        T["SalesOrders"].append([oid, f"SO-{od.year%100}-{oid:05d}", c, f"{R.choice(['PO','B','OBJ','4500'])}{R.randint(10000,99999)}{oid%10}", iso(od), iso(pd), st, iso(sh), f"VH{R.randint(10**8,10**9-1)}" if sh else None])
    for d in dates:
        pd = wd(d, R.randint(8,30)); sh = wd(pd, R.choice([1,2,3,5,8]) if R.random() < .09 else -R.randint(0,3)); sh = min(max(sh, d), dt.date(2026,12,23))
        c = R.choice(active); head(c, d, pd, "Shipped", sh)
        for ln, p in enumerate(R.sample(range(1,151), R.choice([1,1,2,2,3])), 1): T["SalesOrderLines"].append([oid, ln, p, qty(p), 0, unit(c,p)])
    # open orders
    alloc, mo = {}, 0
    for d in sorted(wd(dt.date(2026,11,20)+dt.timedelta(days=R.randint(0,33)), 0) for _ in range(180)):
        c = R.choice(active); pd = wd(TODAY, R.randint(2,6) if R.random() < .2 else R.randint(5,42)); head(c, d, pd, "Confirmed", None); made = False
        for ln, p in enumerate(R.sample(range(1,151), R.choice([1,1,2,2,3])), 1):
            q = qty(p)
            if R.random() < .32: T["SalesOrderLines"].append([oid, ln, p, q, q, unit(c,p)]); alloc[p] = alloc.get(p,0)+q
            else:
                mo += 1; made = True; T["SalesOrderLines"].append([oid, ln, p, q, 0, unit(c,p)])
                f = R.choice([0,0,0,q//4,q//2]); T["ProductionOrders"].append([mo, f"MO-26-{4000+mo}", oid, ln, p, q, f, "In progress" if f else R.choice(["Planned","Released"])])
        if made and R.random() < .7: T["SalesOrders"][-1][6] = "In production"
    for p in range(1,151):
        T["Items"][p-1][6] = alloc.get(p,0) + (R.choice([5,10,15,20,40,60]) if R.random() < .55 else 0)
    # materials: demand of open production decides the stock level
    need, bom = {}, {}
    for p, m, q in T["BomLines"]: bom.setdefault(p, []).append((m,q))
    for x in T["ProductionOrders"]:
        for m, q in bom[x[4]]: need[m] = need.get(m,0) + q*(x[5]-x[6])
    used = sorted(need); R.shuffle(used); buy, late, tight = set(used[:7]), set(used[7:24]), set(used[24:80])
    T["PurchaseOrders"], T["PurchaseOrderLines"], lines = [], [], []
    for i in range(151, 651):
        it, n = T["Items"][i-1], need.get(i,0); it[7] = R.choice([10,20,30,50]) if it[5] < 90 else R.choice([2,4,5])
        it[6] = round(n*R.uniform(.35,.75)) if i in buy|late else round(n*R.uniform(.6,.95)) if i in tight else round(n*R.uniform(1.15,2) + it[7]*R.uniform(1.5,4))
        if i in late: lines.append((i, max(it[8], round((n-it[6])*R.uniform(1.1,1.5))+it[7]), wd(TODAY, R.randint(8,18))))
        elif i in tight: lines.append((i, max(it[8], round((n-it[6])*1.3)+it[7]*2), wd(TODAY, R.randint(1,6))))
        elif i not in buy and R.random() < .09: lines.append((i, it[8]*R.randint(1,5), wd(TODAY, R.randint(2,30))))
    group = {}
    for i, q, d in lines: group.setdefault((T["Items"][i-1][9], d), []).append((i,q))
    n = 0
    for _ in range(320):
        n += 1; s = R.randint(1,35); od = dt.date(2025,1,8)+dt.timedelta(days=R.randint(0,640)); its = [i for i in range(151,651) if T["Items"][i-1][9]==s]
        T["PurchaseOrders"].append([n, f"PO-{od.year%100}-{n:04d}", s, iso(wd(od,0)), "Received"])
        for ln, i in enumerate(R.sample(its, min(len(its), R.randint(1,3))), 1): q = float(T["Items"][i-1][8]*R.randint(1,6)); T["PurchaseOrderLines"].append([n, ln, i, q, q, iso(wd(od,15))])
    for (s, d), ls in sorted(group.items(), key=lambda x: (x[0][1], x[0][0])):
        n += 1; T["PurchaseOrders"].append([n, f"PO-26-{n:04d}", s, iso(wd(dt.date(2026,12,1)+dt.timedelta(days=R.randint(0,20)),0)), "Open"])
        for ln, (i, q) in enumerate(ls, 1): T["PurchaseOrderLines"].append([n, ln, i, float(q), 0.0, iso(d)])
    # a realistic order book: most promises are kept, twelve are at risk
    import planner
    I = {r[0]: r for r in T["Items"]}; C = {r[0]: r[2] for r in T["Customers"]}; O = {r[0]: r for r in T["SalesOrders"]}; W = {r[0]: r[1] for r in T["WorkCenters"]}; H = {r[0]: r[1] for r in T["PurchaseOrders"] if r[4] == "Open"}
    keep = None
    for _ in range(12):
        snap = {"today": iso(TODAY), "holidays": [{"d": h[0]} for h in HOL], "centres": [{"c": r[1], "h": r[3]} for r in T["WorkCenters"]],
            "routing": [{"i": I[r[0]][1], "s": r[1], "c": W[r[2]], "u": r[3], "r": r[4]} for r in T["Routings"]], "bom": [{"i": I[r[0]][1], "m": I[r[1]][1], "q": r[2]} for r in T["BomLines"]],
            "materials": [{"m": r[1], "n": r[2], "q": r[6], "f": r[7], "o": r[8], "l": r[10], "s": T["Suppliers"][r[9]-1][2]} for r in T["Items"] if r[3] == "Material"],
            "incoming": [{"p": H[r[0]], "m": I[r[2]][1], "q": r[3], "d": r[5]} for r in T["PurchaseOrderLines"] if r[0] in H],
            "jobs": [{"n": r[1], "i": I[r[4]][1], "q": r[5]-r[6], "d": O[r[2]][5], "o": O[r[2]][1], "c": C[O[r[2]][2]]} for r in T["ProductionOrders"]]}
        rows = planner.main({"action": "at_risk", "snapshot": snap, "limit": 999})["orders"]
        if keep is None:
            cap = [r["order_no"] for r in rows if r["reason"].startswith("capacity")][:4]; keep = set(cap + [r["order_no"] for r in rows if r["reason"].startswith("material")][:8])
        fix = {r["order_no"]: r for r in rows if r["order_no"] not in keep}
        if not fix: break
        for o in T["SalesOrders"]:
            if o[1] in fix: o[5] = iso(wd(dt.date.fromisoformat(fix[o[1]]["expected_ship_date"]), R.randint(1,4)))
    T["StockMovements"] = [[k, *(lambda i, t: (i, iso(wd(dt.date(2026,12,1)+dt.timedelta(days=R.randint(0,22)),0)), t, float(R.randint(1,60)*(1 if t=="Receipt" else -1))))(R.randint(151,650), R.choice(["Receipt","Issue","Issue"]))] for k in range(1, 801)]
    return T

SPEC = {}
def spec():
    s = open(f"{ROOT}/database/schema.sql", encoding="utf-8").read()
    for name, body in re.findall(r"CREATE TABLE erp\.(\w+) \((.*)\);", s):
        SPEC[name] = [(m[0], m[1]) for m in re.findall(r"(?:^|, )([A-Z]\w+) ((?:NVARCHAR|NCHAR|DECIMAL|INT|BIT|DATE)(?:\([\d,]+\))?)", body)]
    return SPEC

def load_sql(T, name, chunk=1500):
    cols, out = SPEC[name], []
    rows = T[name]; assert all(len(r) == len(cols) for r in rows), name
    for k in range(0, len(rows), chunk):
        js = json.dumps(rows[k:k+chunk], ensure_ascii=False, separators=(",", ":")).replace("'", "''").replace("],[", "],\n[")
        w = ", ".join(f"{c} {t} '$[{i}]'" for i, (c, t) in enumerate(cols))
        out.append(f"INSERT INTO erp.{name} ({', '.join(c for c, _ in cols)})\nSELECT {', '.join(c for c, _ in cols)} FROM OPENJSON(N'{js}') WITH ({w});\n")
    return "\n".join(out)

def main():
    T = build(); spec(); d = f"{ROOT}/database"
    schema = open(f"{d}/schema.sql", encoding="utf-8").read()
    procs = [open(f"{d}/procedures/{f}", encoding="utf-8").read().strip() for f in sorted(os.listdir(f"{d}/procedures"))]
    note = "-- Run this whole script once in the Query editor (Azure portal) or in SSMS / VS Code.\n"
    with open(f"{d}/01_tables_and_procedures.sql", "w", encoding="utf-8") as f:
        f.write(note + schema + "\n" + "\n\n".join("EXEC(N'" + p.replace("'", "''") + "');" for p in procs) + "\n\nSELECT (SELECT COUNT(*) FROM sys.tables) AS tables_created, (SELECT COUNT(*) FROM sys.procedures) AS procedures_created;\n")
    parts = {"02_master_data": ["Settings","Holidays","Customers","Suppliers","Items","BomLines","WorkCenters","Routings","CustomerPrices","CustomerItems"], "03_orders": ["SalesOrders","SalesOrderLines"], "04_production_and_purchasing": ["ProductionOrders","PurchaseOrders","PurchaseOrderLines","StockMovements"]}
    for fn, ts in parts.items():
        chk = " UNION ALL ".join(f"SELECT N'{t}' AS table_name, COUNT(*) AS row_count, {len(T[t])} AS expected FROM erp.{t}" for t in ts)
        with open(f"{d}/{fn}.sql", "w", encoding="utf-8") as f: f.write(note + "SET NOCOUNT ON;\n" + "\n".join(load_sql(T, t) for t in ts) + "\n" + chk + ";\n")
    return T
if __name__ == "__main__":
    T = main(); print({k: len(v) for k, v in T.items() if k[0] != "_"})
