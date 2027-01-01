"""Creates the fictional documents: customer orders (PDF), supplier e-mails, company documents, and the expected results."""
import csv, datetime as dt, json, os, random, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [ROOT + "/tests", ROOT + "/src"]
from db import T, run, review, snapshot
import planner
from make_data import wd, TODAY
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
for n, f in (("F","DejaVuSans"),("FB","DejaVuSans-Bold"),("S","DejaVuSerif"),("SB","DejaVuSerif-Bold")): pdfmetrics.registerFont(TTFont(n, f"/usr/share/fonts/truetype/dejavu/{f}.ttf"))
pdfmetrics.registerFontFamily("F", normal="F", bold="FB", italic="F", boldItalic="FB"); pdfmetrics.registerFontFamily("S", normal="S", bold="SB", italic="S", boldItalic="SB")
R = random.Random(77); D = ROOT + "/documents"
for d in ("customer_orders", "supplier_emails", "company_documents"): os.makedirs(f"{D}/{d}", exist_ok=True)
C, I = {c[0]: c for c in T["Customers"]}, {i[0]: i for i in T["Items"]}
unit = T["_unit"]; CI = {}
for c, no, p in T["CustomerItems"]: CI.setdefault(c, []).append((no, p))
L = {"EN": dict(t="Purchase order", no="Order number", d="Order date", r="Requested delivery", v="VAT no.", s="Supplier", h=["Pos.","Item","Description","Qty","Unit price EUR","Total EUR"], sum="Total without VAT", n="Please confirm the price and the delivery date by e-mail.", ap="Contact"),
     "DE": dict(t="Bestellung", no="Bestellnummer", d="Bestelldatum", r="Liefertermin", v="USt-IdNr.", s="Lieferant", h=["Pos.","Artikel","Bezeichnung","Menge","Einzelpreis EUR","Gesamt EUR"], sum="Summe netto", n="Bitte bestätigen Sie Preis und Liefertermin per E-Mail.", ap="Kontakt"),
     "SK": dict(t="Objednávka", no="Číslo objednávky", d="Dátum objednávky", r="Požadovaný termín dodania", v="IČ DPH", s="Dodávateľ", h=["Por.","Položka","Popis","Množstvo","Cena za ks EUR","Spolu EUR"], sum="Spolu bez DPH", n="Prosíme o potvrdenie ceny a termínu dodania e-mailom.", ap="Kontakt")}
def money(v, lg): s = f"{v:,.2f}"; return s if lg == "EN" else s.replace(",", " " if lg == "SK" else "·").replace(".", ",").replace("·", ".")
def date(d, lg): d = dt.date.fromisoformat(d); return f"{d.day} {d:%B} {d.year}" if lg == "EN" else f"{d:%d.%m.%Y}"
def order_pdf(o, path, k, lg):
    l, f = L[lg], "S" if k in (1, 3) else "F"; col = colors.HexColor(["#1F3A5F","#7A2E2E","#222222","#2F5D50","#5B3F8C"][k])
    st = lambda size=9, bold=False, al=0, c=colors.black: ParagraphStyle("x", fontName=f + ("B" if bold else ""), fontSize=size, leading=size*1.4, alignment=al, textColor=c)
    P = lambda t, **q: Paragraph(t, st(**q)); W = 174*mm
    who = f"<b>{o['customer_name']}</b><br/>{o['street']}<br/>{o['city']}, {o['country']}<br/>{l['v']} {o['customer_vat']}<br/>{l['ap']}: {o['email']}"
    to = f"<b>{l['s']}</b><br/>Vardena Hydraulics<br/>Foundry Road 12, Nitra<br/>orders@vardena-hydraulics.example"
    info = f"<b>{l['no']}:</b> {o['customer_order_no']}<br/><b>{l['d']}:</b> {date(o['order_date'], lg)}<br/><b>{l['r']}:</b> {date(o['requested_date'], lg)}"
    el = []
    if k in (0, 4):
        el += [Table([[P(l["t"], size=17, bold=True, c=colors.white), P(o["customer_order_no"], size=12, al=2, c=colors.white)]], [W*.6, W*.4], style=[("BACKGROUND",(0,0),(-1,-1),col),("VALIGN",(0,0),(-1,-1),"MIDDLE"),("TOPPADDING",(0,0),(-1,-1),8),("BOTTOMPADDING",(0,0),(-1,-1),10)]), Spacer(1, 6*mm), Table([[P(who), P(to), P(info)]], [W*.35, W*.36, W*.29], style=[("VALIGN",(0,0),(-1,-1),"TOP")])]
    elif k in (1, 3):
        el += [P(o["customer_name"], size=15, bold=True, c=col), P(f"{o['street']}, {o['city']}, {o['country']}  |  {l['v']} {o['customer_vat']}  |  {o['email']}", size=8), Spacer(1, 9*mm), P(f"{l['t']} {o['customer_order_no']}", size=14, bold=True), Spacer(1, 4*mm), Table([[P(to), P(info)]], [W*.5, W*.5], style=[("VALIGN",(0,0),(-1,-1),"TOP"),("LINEABOVE",(0,0),(-1,0),.6,col)])]
    else:
        el += [Table([[P(who), P(f"<b>{l['t'].upper()}</b><br/>{info}", size=10, al=2)]], [W*.5, W*.5], style=[("VALIGN",(0,0),(-1,-1),"TOP")]), Spacer(1, 6*mm), P(to)]
    rows = [[P(h, size=8, bold=True, al=2 if i > 2 else 0, c=colors.white if k in (0, 4) else colors.black) for i, h in enumerate(l["h"])]]; tot = 0
    for n, x in enumerate(o["lines"], 1):
        tot += x["quantity"]*x["unit_price"]; rows.append([P(str(n*10 if k == 1 else n)), P(x["item_no"]), P(x["description"]), P(str(x["quantity"]), al=2), P(money(x["unit_price"], lg), al=2), P(money(x["quantity"]*x["unit_price"], lg), al=2)])
    ts = [("VALIGN",(0,0),(-1,-1),"MIDDLE"),("LINEBELOW",(0,0),(-1,-1),.4,colors.HexColor("#BBBBBB"))] + ([("BACKGROUND",(0,0),(-1,0),col)] if k in (0,4) else [("GRID",(0,0),(-1,-1),.4,colors.grey)] if k == 2 else [("LINEBELOW",(0,0),(-1,0),1,col)])
    el += [Spacer(1, 8*mm), Table(rows, [12*mm, 34*mm, 54*mm, 20*mm, 27*mm, 27*mm], style=ts, repeatRows=1), Spacer(1, 4*mm), P(f"<b>{l['sum']}: {money(tot, lg)} EUR</b>", size=11, al=2), Spacer(1, 9*mm), P(l["n"])]
    SimpleDocTemplate(path, pagesize=A4, leftMargin=18*mm, rightMargin=18*mm, topMargin=18*mm, bottomMargin=16*mm, title=f"{l['t']} {o['customer_order_no']}", author=o["customer_name"]).build(el)

def make(c, kind, k):
    cu = C[c]; n = R.choice([1,2,2,3]); items = R.sample(range(1,151), n)
    if CI.get(c) and R.random() < .6: items[0] = CI[c][0][1]
    lines = []
    for p in dict.fromkeys(items):
        no = next((a for a, b in CI.get(c, []) if b == p), None) or I[p][1]
        q = R.choice([1,2,3]) if I[p][1][:2] == "PU" else R.choice([10,15,20,25,30,40]); lines.append(dict(item_no=no, description=I[p][2], quantity=q, unit_price=unit(c,p)))
    o = dict(customer_name=cu[2], customer_vat=cu[3], customer_order_no=f"{R.choice(['PO-','B','OBJ-','45'])}{R.randint(20000,99999)}", order_date=(TODAY-dt.timedelta(days=R.choice([0,0,3,4,5]))).isoformat(), requested_date="2027-12-01", lines=lines, street=cu[6], city=cu[5], country=cu[4], email=cu[7])
    r = review(o); ear = max(x["earliest_ship_date"] for x in r["lines"]); o["requested_date"] = wd(dt.date.fromisoformat(ear), R.randint(1,8)).isoformat()
    a = lines[0]
    if kind in ("price","price+date"): a["unit_price"] = round(a["unit_price"]*R.choice([.88,.9,.93]),2)
    if kind in ("date","price+date"):
        e = dt.date.fromisoformat(ear)
        if e < wd(TODAY, 10): return None
        o["requested_date"] = wd(e, -R.randint(5,8)).isoformat()
    if kind == "item": lines.append(dict(item_no=R.choice(["GP-999","HC-1200X","DV-77"]), description="Special version", quantity=5, unit_price=149.0))
    if kind == "duplicate": o["customer_order_no"] = next(s[3] for s in reversed(T["SalesOrders"]) if s[2] == c)
    if kind == "credit": a["quantity"] = int((cu[9]-cu[10])/a["unit_price"]*1.15)+1; r = review(o); o["requested_date"] = wd(dt.date.fromisoformat(max(x["earliest_ship_date"] for x in r["lines"])), 3).isoformat()
    if kind == "new": o.update(customer_name="Morava Hydro Service s.r.o.", customer_vat="CZ118220945", street="Workshop Street 7", city="Olomouc", country="CZ", email="purchasing@moravahydro.example")
    if kind == "minimum":
        p = next((p for p in range(1,151) if I[p][8] == 10 and p not in items), None); lines[0] = dict(item_no=I[p][1], description=I[p][2], quantity=4, unit_price=unit(c,p)); o["requested_date"] = "2027-03-30" if False else "2027-04-15"
    return o
WANT = {"clean": [], "price": ["PRICE_DIFFERENCE"], "date": ["DATE_NOT_POSSIBLE"], "price+date": ["DATE_NOT_POSSIBLE","PRICE_DIFFERENCE"], "item": ["UNKNOWN_ITEM"], "duplicate": ["DUPLICATE_ORDER"], "credit": ["CREDIT_LIMIT"], "blocked": ["CUSTOMER_BLOCKED"], "new": ["UNKNOWN_CUSTOMER"], "minimum": ["MINIMUM_QUANTITY"]}

def orders():
    plan = ["clean"]*22 + ["price"]*5 + ["date"]*4 + ["item"]*2 + ["duplicate"]*2 + ["price+date","credit","blocked","new","minimum"]; R.shuffle(plan); used, out = set(), []
    withorder = {s[2] for s in T["SalesOrders"]}
    for n, kind in enumerate(plan, 1):
        for _ in range(400):
            c = 47 if kind == "blocked" else R.choice([c for c in C if c not in used and c != 47 and c in withorder])
            o = make(c, kind, n % 5)
            if not o: continue
            r = review(o)
            if sorted({i["code"] for i in r["issues"]}) == WANT[kind]: break
        else: raise SystemExit("no case for " + kind)
        used.add(c); lg = {"DE":"DE","AT":"DE","SK":"SK"}.get(o["country"], "EN"); lg = lg if R.random() < .75 else "EN"; fn = f"order_{n:02d}.pdf"
        order_pdf(o, f"{D}/customer_orders/{fn}", n % 5, lg); out.append(dict(file=fn, language=lg, order={k: o[k] for k in ("customer_name","customer_vat","customer_order_no","order_date","requested_date","lines")}, expected=dict(decision=r["decision"], issues=[i["code"] for i in r["issues"]], details=[i["text"] for i in r["issues"]], total_eur=r["total_eur"])))
    json.dump(out, open(f"{ROOT}/tests/expected_orders.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return out

def supplier():
    op = {r["po"]: r for r in run("SELECT h.PurchaseNo AS po, s.Name AS supplier, s.Email AS email FROM erp.PurchaseOrders h JOIN erp.Suppliers s ON s.SupplierId = h.SupplierId WHERE h.Status = N'Open'")}
    ln = {}
    for r in run("SELECT h.PurchaseNo AS po, i.ItemNo AS m, i.Name AS n, l.Quantity AS q, CAST(l.ExpectedDate AS VARCHAR(10)) AS d FROM erp.PurchaseOrders h JOIN erp.PurchaseOrderLines l ON l.PurchaseId = h.PurchaseId JOIN erp.Items i ON i.ItemId = l.ItemId WHERE h.Status = N'Open'"): ln.setdefault(r["po"], []).append(r)
    def delay(po, m, nd): return planner.main(dict(action="supplier_delay", snapshot=snapshot(po), po_no=po, material=m, new_date=nd))
    hit, calm = [], []
    for po, ls in ln.items():
        if ls[0]["d"] < "2027-01-08": continue
        nd = wd(dt.date.fromisoformat(ls[0]["d"]), 14).isoformat(); r = delay(po, ls[0]["m"], nd); (hit if r["newly_late"] >= 2 else calm if r["newly_late"] == 0 else []).append((r["newly_late"], po, nd))
    hit.sort(reverse=True); cases = [("delay", po, nd) for _, po, nd in hit[:5]] + [("delay_no_effect", po, nd) for _, po, nd in calm[:2]] + [("confirmation", po, None) for _, po, _ in calm[2:6]] + [("unknown_po", "PO-26-0999", "2027-02-10")]
    why = ["a breakdown on our main production line","late delivery of raw material from our mill","quality findings in the last batch","a transport problem at the border","high sick leave in our plant"]; out = []
    for n, (kind, po, nd) in enumerate(cases, 1):
        s = op.get(po, dict(supplier="Alfaseal", email="orders@alfaseal.example")); x = ln.get(po, [dict(m="M-1001", n="Seal kit", q=100, d="2027-01-20")])[0]; f = lambda d: f"{dt.date.fromisoformat(d):%d.%m.%Y}"
        body = (f"Good morning,\n\nwe confirm your order {po}. {x['m']} {x['n']}, {x['q']:.0f} pcs, will be delivered on {f(x['d'])} as agreed.\n" if kind == "confirmation" else f"Good morning,\n\nunfortunately we have to move the delivery of your order {po}.\n\nMaterial: {x['m']} {x['n']}, {x['q']:.0f} pcs\nOriginal date: {f(x['d'])}\nNew date: {f(nd)}\n\nThe reason is {why[n % 5]}. We are sorry for the trouble.\n")
        fn = f"supplier_{n:02d}.txt"; open(f"{D}/supplier_emails/{fn}", "w", encoding="utf-8").write(f"Subject: {'Confirmation' if kind == 'confirmation' else 'Delay of delivery'}, order {po}\n\n{body}\nKind regards\n{s['supplier']}, order department\n{s['email']}\n")
        r = delay(po, x["m"], nd) if nd else {}; out.append(dict(file=fn, type=kind, po_no=po, material=x["m"], new_date=nd, newly_late=r.get("newly_late", 0), orders=[dict(order_no=o["order_no"], customer=o["customer"], days_late=o["days_late"]) for o in r.get("orders", []) if not o["late_before"]]))
    json.dump(out, open(f"{ROOT}/tests/expected_supplier_emails.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1); return out

def company():
    st = {k: ParagraphStyle(k, fontName=f, fontSize=z, leading=z*1.45, spaceBefore=b, spaceAfter=a, textColor=colors.HexColor(c), keepWithNext=kw) for k, f, z, b, a, c, kw in (("t","FB",17,0,4,"#1F3A5F",1),("s","F",9,0,8,"#5A6778",0),("h","FB",11.5,9,3,"#1F3A5F",1),("p","F",10,0,4,"#222222",0))}
    def doc(fn, title, sub, secs):
        el = [Paragraph(title, st["t"]), Paragraph(sub, st["s"])]
        for h, ps in secs:
            el.append(Paragraph(h, st["h"]))
            for p in ps: el.append(Paragraph(p, st["p"]) if isinstance(p, str) else Table([[Paragraph(str(c), st["p"]) for c in r] for r in p], [174*mm/len(p[0])]*len(p[0]), style=[("GRID",(0,0),(-1,-1),.4,colors.HexColor("#B8C2CF")),("BACKGROUND",(0,0),(-1,0),colors.HexColor("#E8EEF5")),("VALIGN",(0,0),(-1,-1),"MIDDLE")]))
        SimpleDocTemplate(f"{D}/company_documents/{fn}.pdf", pagesize=A4, leftMargin=18*mm, rightMargin=18*mm, topMargin=18*mm, bottomMargin=16*mm, title=title, author="Vardena Hydraulics").build(el)
    v = "Vardena Hydraulics, valid from 1 January 2027"
    doc("Order acceptance policy", "Order acceptance policy", v, [("1. Who approves", ["The sales team approves orders up to 25,000 EUR when the agent reports no issue.", "The sales manager approves orders above 25,000 EUR and every order with a price difference, a credit limit issue or a blocked customer.", "The production planner approves every order with a delivery date that is not possible."]), ("2. Price", ["The valid price is the customer price in ERP. If there is none, it is the list price minus the customer discount.", "A difference of up to 0.5 % is accepted as rounding. A larger difference is confirmed with the customer before the order is accepted."]), ("3. Delivery date", ["The promised date is always the date calculated from stock, material and machine capacity. Nobody promises an earlier date without the production planner.", "If only a part of the quantity is possible on time, sales offers a partial delivery first."]), ("4. New customers", ["A new customer pays the first two orders in advance. Finance creates the customer in ERP within 1 working day."]), ("5. Changes and cancellation", ["The customer can change an order free of charge until production starts. After that we charge the material and work already used."])])
    doc("Terms of sale and delivery", "Terms of sale and delivery", v, [("1. Delivery", ["Standard delivery term is FCA Nitra. Delivery to the customer (DAP) is charged at the carrier's price.", "Goods leave the plant from Monday to Friday until 15:00."]), ("2. Late delivery", ["If we deliver later than the confirmed date, the customer can claim 0.5 % of the value of the late goods for each full week, up to 5 %.", "The claim does not apply if the customer agreed to a new date in writing before the original date."]), ("3. Payment", ["Payment terms are stated for each customer in ERP, usually 30 days. After 14 days of delay we stop further deliveries."]), ("4. Warranty", ["The warranty is 24 months from delivery. It does not cover wear of seals or damage caused by contaminated oil."])])
    doc("Complaint procedure", "Complaint procedure", v, [("1. Receiving a complaint", ["The customer sends the order number, item, quantity, description and photos to quality@vardena-hydraulics.example.", "Quality confirms the complaint within 1 working day."]), ("2. Deadlines", [[["Step","Deadline"],["First answer and temporary measure","3 working days"],["8D report with root cause","10 working days"],["Replacement or credit note","15 working days"]]]), ("3. Safety", ["If a leak or a burst part can injure someone, the customer must stop the machine and release the pressure before any inspection. Quality calls the customer the same day."]), ("4. Returned goods", ["Goods are returned only with a return number from quality. Parts must be clean, dry and protected."])])
    doc("Supplier delay procedure", "Supplier delay procedure", v, [("1. When a supplier announces a delay", ["Purchasing checks the affected customer orders the same day.", "If no customer order becomes late, purchasing records the new date and closes the case."]), ("2. When customer orders become late", ["Purchasing asks a second supplier or pays for express transport if the cost is below 2 % of the value of the affected orders.", "Sales informs every affected customer within 1 working day and offers a new date or a partial delivery."]), ("3. Supplier rating", ["Three delays in six months move the supplier to a watch list."])])
    cnt = {}
    for c, p, pr, t in T["CustomerPrices"]:
        if t > "2027": cnt.setdefault(c, []).append((p, pr, t))
    for c in sorted(cnt, key=lambda c: -len(cnt[c]))[:2]:
        cu = C[c]; pen = {0:"0.5 % per week, up to 5 %"}
        doc(f"Framework agreement {cu[1]}", f"Framework agreement with {cu[2]}", f"Customer {cu[1]}, VAT no. {cu[3]}, valid until 31 December 2027", [("1. Prices", ["The prices are fixed for the whole term. Quantities below the minimum order quantity are not covered.", [["Item","Description","Price EUR"]] + [[I[p][1], I[p][2], f"{pr:.2f}"] for p, pr, _ in sorted(cnt[c])]]), ("2. Delivery", ["We confirm every order within 2 working days. The customer sends a rolling three-month forecast on the first working day of each month.", "Late delivery: 1 % of the value of the late goods for each full week, up to 8 %. This replaces the general terms."]), ("3. Payment", [f"Payment is due {cu[8]} days after the invoice date."])])
    return sorted(cnt, key=lambda c: -len(cnt[c]))[:2]
if __name__ == "__main__":
    o = orders(); s = supplier(); f = company()
    print(len(o), {k: sum(1 for x in o if x["expected"]["issues"] == v) for k, v in WANT.items()}); print([(x["file"], x["type"], x["po_no"], x["newly_late"]) for x in s]); print([(C[c][1], C[c][2]) for c in f])
