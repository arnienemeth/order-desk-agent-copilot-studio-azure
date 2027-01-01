"""Runs the SELECTs of the stored procedures on DuckDB (translated from T-SQL), so the logic can be tested without SQL Server."""
import datetime as dt, decimal, json, os, re, sys
import duckdb, sqlglot
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT + "/src")
import make_data
T = make_data.build(); SPEC = make_data.spec()
con = duckdb.connect(); con.execute("CREATE SCHEMA erp; CREATE SCHEMA intake")
sch = open(ROOT + "/database/schema.sql", encoding="utf-8").read()
for n in SPEC:
    con.execute(f"CREATE TABLE erp.{n} (" + ", ".join(f"{c} {t.replace('NVARCHAR','VARCHAR').replace('NCHAR','VARCHAR').replace('BIT','BOOLEAN')}" for c, t in SPEC[n]) + ")")
    con.executemany(f"INSERT INTO erp.{n} VALUES ({','.join('?'*len(SPEC[n]))})", T[n])
proc = lambda n: open(f"{ROOT}/database/procedures/{n}.sql", encoding="utf-8").read()
def run(sql):
    for t in sqlglot.transpile(sql, read="tsql", write="duckdb"): cur = con.execute(t)
    cols = [c[0] for c in cur.description]
    f = lambda v: float(v) if isinstance(v, decimal.Decimal) else v
    return [{c: f(v) for c, v in zip(cols, r) if v is not None} for r in cur.fetchall()]
def snapshot(items=""):
    src = proc("1_usp_planning_snapshot"); lst = ",".join(f"('{i.strip()}')" for i in items.split(",") if i.strip()) or "(NULL)"
    fix = lambda q: q.replace("STRING_SPLIT(@items, N',') x", f"(SELECT * FROM (VALUES {lst}) v(value)) x").replace("#p", "tmp_p").replace("#m", "tmp_m")
    con.execute("DROP TABLE IF EXISTS tmp_p; DROP TABLE IF EXISTS tmp_m; CREATE TEMP TABLE tmp_p(ItemId INT PRIMARY KEY); CREATE TEMP TABLE tmp_m(ItemId INT PRIMARY KEY)")
    for a, q in re.findall(r"INSERT INTO (#\w) \(ItemId\)\s+(SELECT.*?);", src, re.S):
        for t in sqlglot.transpile(fix(q), read="tsql", write="duckdb"): con.execute(f"INSERT INTO {a.replace('#','tmp_')} {t}")
    out = {"today": T["Settings"][0][1]}
    for v, q in re.findall(r"DECLARE @(\w+) NVARCHAR\(MAX\) = \(\s*(SELECT.*?) FOR JSON PATH\);", src, re.S): out["items" if v == "free" else v] = run(fix(q))
    return json.dumps(out, ensure_ascii=False)
def facts(order):
    q = lambda v: "'" + str(v or "").replace("'", "''") + "'"
    vat = str(order.get("customer_vat") or "").replace(" ", "")
    c = run(f"SELECT CustomerId AS id, CustomerNo AS no, Name AS name, VatNo AS vat, Email AS email, CreditLimit AS credit_limit, OpenBalance AS open_balance, IsBlocked AS blocked FROM erp.Customers WHERE VatNo = {q(vat)} OR Name = {q(order.get('customer_name'))} ORDER BY CASE WHEN VatNo = {q(vat)} THEN 0 ELSE 1 END")
    cid = c[0].pop("id") if c else None
    d = run(f"SELECT OrderNo FROM erp.SalesOrders WHERE CustomerId = {cid or 'NULL'} AND CustomerOrderNo = {q(order['customer_order_no'])}")
    src = re.search(r"INSERT INTO #l .*?\n(\s+SELECT.*?);", proc("3_usp_check_customer_order"), re.S).group(1)
    vals = ",".join(f"({n},{q(l.get('item_no'))})" for n, l in enumerate(order["lines"])) or "(-1,NULL)"
    src = src.replace("OPENJSON(@order_json, '$.lines') j", f"(SELECT * FROM (VALUES {vals}) v(k, itemno)) j").replace("j.[key]", "j.k").replace("JSON_VALUE(j.value, '$.item_no')", "j.itemno").replace("@cid", str(cid or "NULL")).replace("@today", "CAST('2027-01-04' AS DATE)")
    src = src.replace("AS INT) + 1,", "AS INT) + 1 AS line,", 1).replace("i.ItemNo,", "i.ItemNo AS item_no,", 1).replace("DECIMAL(10,2)))", "DECIMAL(10,2))) AS price", 1).replace("i.MinOrderQty", "i.MinOrderQty AS min_qty")
    rows = sorted(run(src), key=lambda r: r["line"])
    rows = [r for r in rows if r["line"] > 0]
    return {"customer": c[0] if c else None, "duplicate_of": d[0]["OrderNo"] if d else None, "lines": rows}, ",".join(r["item_no"] for r in rows if r.get("item_no"))
def review(order):
    f, items = facts(order)
    return __import__("planner").main({"action": "review_order", "snapshot": snapshot(items), "order_json": order, "facts": f})
