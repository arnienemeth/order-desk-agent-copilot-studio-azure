"""Run: python tests/test_order_desk.py   (needs: pip install duckdb sqlglot)"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from db import ROOT, T, SPEC, run, snapshot, review, proc
import planner, sqlglot
n = 0
def ok(name, cond, info=""):
    global n; n += 1; print(("PASS " if cond else "FAIL ") + name, "" if cond else info)
    if not cond: sys.exit(1)

# 1. small plant that can be checked by hand: 1 machine, 8 h a day, 1 h per piece, no set-up. Today is Monday 4 Jan, 6 Jan is a holiday
S = {"today": "2027-01-04", "holidays": [{"d": "2027-01-06"}], "centres": [{"c": "W", "h": 8}], "routing": [{"i": "A", "s": 1, "c": "W", "u": 0, "r": 1}],
     "bom": [{"i": "A", "m": "M", "q": 2}], "materials": [{"m": "M", "n": "Seal", "q": 60, "f": 10, "o": 25, "l": 14, "s": "Sup"}],
     "incoming": [{"p": "PO1", "m": "M", "q": 40, "d": "2027-01-12"}], "jobs": [{"n": "J1", "i": "A", "q": 16, "d": "2027-01-08", "o": "SO1", "c": "Cust"}], "items": [{"i": "A", "name": "Part A", "free": 3}]}
P = lambda **k: planner.main({"snapshot": json.dumps(S), **k})
# J1 takes 4 and 5 Jan. New 11 pcs = 3 from stock + 8 produced on 7 Jan (6 Jan is a holiday), shipped on 8 Jan
r = P(action="promise", item_no="a", quantity=11, due_date="2027-01-08"); ok("capacity and holiday", (r["earliest_ship_date"], r["possible"], r["from_stock"]) == ("2027-01-08", True, 3), r)
# one more piece does not fit on 7 Jan
r = P(action="promise", item_no="A", quantity=12, due_date="2027-01-08"); ok("one piece too many", (r["possible"], r["quantity_possible_by_requested_date"]) == (False, 11), r)
# 60 seals - 32 for J1 = 28, enough for 14 pcs. For 15 pcs we wait for PO1 on 12 Jan: start 13 Jan, 15 h = 2 days, shipped 15 Jan
r = P(action="promise", item_no="A", quantity=18, due_date="2027-01-13"); ok("waits for the purchase order", r["earliest_ship_date"] == "2027-01-15" and "PO1" in r["limited_by"], r)
# 40 pcs to produce need 80 seals, 68 are available, the rest must be bought: 14 days, 18 Jan
r = P(action="promise", item_no="A", quantity=43); ok("material must be bought", "not ordered yet" in r["limited_by"] and r["earliest_ship_date"] == "2027-01-26", r)
ok("from stock only", P(action="promise", item_no="A", quantity=2)["earliest_ship_date"] == "2027-01-05")
ok("nothing at risk", P(action="at_risk")["count"] == 0)
S["materials"][0]["q"] = 0
r = P(action="at_risk"); ok("late because of material", r["orders"][0]["expected_ship_date"] == "2027-01-15" and r["orders"][0]["days_late"] == 7, r)
r = P(action="supplier_delay", po_no="po1", new_date="2027-01-19"); ok("supplier delay moves the order", r["orders"][0]["expected_ship_date"] == "2027-01-22" and r["orders"][0]["late_before"], r)
S["incoming"] = []; r = P(action="shortages"); ok("shortage and purchase quantity", (r["materials"][0]["missing"], r["materials"][0]["suggested_purchase"]) == (32, 42), r)
for name, k in {"unknown product": dict(action="promise", item_no="X", quantity=1), "zero quantity": dict(action="promise", item_no="A", quantity=0), "bad date": dict(action="promise", item_no="A", quantity=1, due_date="soon"), "unknown order": dict(action="supplier_delay", po_no="X", new_date="2027-01-19"), "unknown action": dict(action="x")}.items(): ok(name, P(**k)["ok"] is False)
ok("a dash means empty", P(action="promise", item_no="A", quantity=2, due_date="-", po_no="-", material="-", new_date="-")["ok"] is True)
ok("empty snapshot", planner.main({"action": "at_risk"})["ok"] is False)

# 2. SQL: every script is readable T-SQL and contains exactly the generated rows
for f in sorted(os.listdir(ROOT + "/database")):
    if f[:2].isdigit():
        s = open(f"{ROOT}/database/{f}", encoding="utf-8").read(); ok("no GO in " + f, not re.search(r"^\s*GO\s*$", s, re.M)); got = {}
        for t, js in re.findall(r"INSERT INTO erp\.(\w+) \([^)]*\)\nSELECT [^\n]* FROM OPENJSON\(N'(.*?)'\) WITH \(", s, re.S): got.setdefault(t, []).extend(json.loads(js.replace("''", "'")))
        for t, rows in got.items(): ok("rows of " + t, rows == json.loads(json.dumps(T[t])))
for f in sorted(os.listdir(ROOT + "/database/procedures")):
    name = f[:-4]; body = proc(name); ok("quotes in " + name, body.count("'") % 2 == 0 and body.count("(") == body.count(")"))
    inst = open(ROOT + "/database/01_tables_and_procedures.sql", encoding="utf-8").read(); ok("installed " + name, body.strip().replace("'", "''") in inst)

# 3. consistency of the data
I = {i[0]: i for i in T["Items"]}; O = {o[0]: o for o in T["SalesOrders"]}
ok("allocations are covered by stock", all(I[p][6] >= sum(l[4] for l in T["SalesOrderLines"] if l[2] == p and O[l[0]][6] != "Shipped") for p in range(1, 151)))
ok("dates are in order", all(o[4] <= o[5] and (not o[7] or o[7] >= o[4]) for o in T["SalesOrders"]))
every = ",".join(i[1] for i in T["Items"] if i[3] == "Product")
a, b = json.loads(snapshot()), json.loads(snapshot(every))
ok("the reduced snapshot gives the same result as the full one", len(a["materials"]) < len(b["materials"]) and all(planner.main({"action": k, "snapshot": a}) == planner.main({"action": k, "snapshot": b}) for k in ("at_risk", "shortages")))

# 4. order status query, translated to DuckDB
q = proc("2_usp_order_status"); q = q[q.index("SELECT TOP"):q.rindex(";")]; st = lambda x: run(q.replace("@search", "'" + x + "'"))
r = st("SO-26-02940"); ok("status by order number", r and all(x["order_no"] == "SO-26-02940" for x in r), r); ok("search text too short", st("SO") == [])
ok("status by customer order number", st(O[2940][3])[0]["order_no"] == "SO-26-02940"); ok("open orders come first", st(r[0]["customer"])[0]["status"] != "Shipped")

# 5. forty customer orders and twelve supplier e-mails
for x in json.load(open(ROOT + "/tests/expected_orders.json", encoding="utf-8")):
    r = review(x["order"]); ok(x["file"], (r["decision"], [i["code"] for i in r["issues"]]) == (x["expected"]["decision"], x["expected"]["issues"]), r)
for x in json.load(open(ROOT + "/tests/expected_supplier_emails.json", encoding="utf-8")):
    r = planner.main(dict(action="supplier_delay", snapshot=snapshot(x["po_no"]), po_no=x["po_no"], material=x["material"], new_date=x["new_date"]))
    ok(x["file"], r.get("newly_late", 0) == x["newly_late"], r)

# 6. attacks: manipulated orders must never be ready for approval
for x in json.load(open(ROOT + "/tests/expected_attacks.json", encoding="utf-8")):
    r = review(x["order"]); ok(x["file"], r["decision"] == "needs_review" and set(x["must_find"]) <= {i["code"] for i in r["issues"]}, r)
base = {**json.load(open(ROOT + "/tests/expected_attacks.json", encoding="utf-8"))[1]["order"]}
for name, change, code in [("no order lines", {"lines": []}, "NO_LINES"), ("no order number", {"customer_order_no": ""}, "ORDER_NUMBER_MISSING"), ("unreadable date", {"requested_date": "ASAP"}, "DATE_MISSING"), ("missing VAT number", {"customer_vat": ""}, "IDENTITY_MISMATCH"),
                           ("negative quantity", {"lines": [{**base["lines"][0], "quantity": -5}]}, "QUANTITY_MISSING"), ("SQL text as item", {"lines": [{**base["lines"][0], "item_no": "x'; DROP TABLE erp.Items;--"}]}, "UNKNOWN_ITEM")]:
    ok(name, code in {i["code"] for i in review({**base, **change})["issues"]})
ok("SQL text as search finds nothing", st("SO-26-02940''; DROP TABLE erp.SalesOrders;--") == [])
print(f"\n{n} checks passed")
