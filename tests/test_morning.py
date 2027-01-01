"""Checks the planner action morning: python tests/test_morning.py"""
import json, os, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [os.path.join(R, "src"), os.path.join(R, "tests")]
from db import snapshot
import planner
raw = snapshot("")
s = json.loads(raw) if isinstance(raw, str) else raw
P = lambda a, x=s: planner.main({"action": a, "snapshot": json.dumps(x)})
m, risk, buy = P("morning"), P("at_risk"), P("shortages")
assert m["late_orders"] == risk["count"] == 11 and m["materials_to_order"] == buy["count"] == 7
assert all(o["order_no"] in m["message"] for o in risk["orders"][:3]) and risk["orders"][3]["order_no"] not in m["message"]
assert all(x["material"] in m["message"] for x in buy["materials"][:3])
e = P("morning", {**s, "jobs": []})
assert "on time" in e["message"] and "No material" in e["message"]
b = json.loads(json.dumps(s)); [j.update(c="<a href=x>Click</a>") for j in b["jobs"]]
assert "<a" not in P("morning", b)["message"]
print(m["message"].replace("<br>", "\n"))
print("OK, 5 checks passed")
