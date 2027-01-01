"""Checks src/prepare_order.py: python tests/test_prepare_order.py"""
import json, os, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [os.path.join(R, "src"), os.path.join(R, "tests")]
from db import review
import prepare_order
n = 0
for x in json.load(open(os.path.join(R, "tests", "expected_orders.json"))):
    o = x["order"]
    for lines in (o["lines"], json.dumps(o["lines"])):
        r = review(prepare_order.main({**o, "lines": lines}))
        assert r["decision"] == x["expected"]["decision"] and sorted({i["code"] for i in r["issues"]}) == sorted(set(x["expected"]["issues"])), (x["file"], r["issues"])
        assert abs(r["total_eur"] - x["expected"]["total_eur"]) < 0.01, x["file"]
        n += 1
p = prepare_order.main({"customer_name": "A\u200bB\nC", "extra": "x", "lines": [{"item_no": "DV-420", "approve": True, "description": "z" * 900}]})
assert p["customer_name"] == "AB C" and "extra" not in p and "approve" not in p["lines"][0] and len(p["lines"][0]["description"]) == 200
assert prepare_order.main({"lines": "not json"})["lines"] == []
print("OK, %d checks passed" % (n + 2))
