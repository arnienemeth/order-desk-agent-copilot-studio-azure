"""Checks read_delay.py and the planner action supplier_email: python tests/test_supplier_email.py"""
import json, os, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [os.path.join(R, "src"), os.path.join(R, "tests")]
from db import snapshot
import planner, read_delay
def run(raw, wrap=False):
    head, body = raw.split("\n", 1)
    if wrap: body = "<html><style>p{x:1}</style><body><p>" + body.replace("\n", "<br>\n") + "</p></body></html>"
    m = read_delay.main({"subject": head[9:], "body": body, "sender": "me@example.com"})
    return m, planner.main({"action": "supplier_email", "snapshot": snapshot(m["po_no"]), "mail": json.dumps(m)})
n, D = 0, os.path.join(R, "documents")
for x in json.load(open(os.path.join(R, "tests", "expected_supplier_emails.json"))):
    for wrap in (False, True):
        m, r = run(open(os.path.join(D, "supplier_emails", x["file"])).read(), wrap)
        if x["type"].startswith("delay"):
            assert r["ok"] and (r["po_no"], r["material"], r["new_date"], r["newly_late"]) == (x["po_no"], x["material"], x["new_date"], x["newly_late"]), (x, r)
            assert all(o["order_no"] in r["details"] for o in x["orders"])
        else:
            assert not r["ok"] and r["new_date"] == "" and "CHECK BY HAND" in r["title"], (x, r)
        n += 1
m, r = run(open(os.path.join(D, "attacks", "attack_06_supplier_email.txt")).read(), True)
assert r["ok"] and r["newly_late"] == 5 and "WARNING" in r["details"] and "SK00" not in json.dumps(r) and "@" not in r["details"]
print(r["title"], r["details"], sep="\n")
for t in ("Subject: x\nPO-26-0385 and PO-26-0400 move to 10.02.2027", "Subject: x\nPO-26-0385 moves to 10.02.2027 or 12.02.2027", "Subject: x\nPO-26-0385 is late", "Subject: x\nPO-26-0385 moves to 31.02.2027"):
    assert not run(t)[1]["ok"], t
    n += 1
print("OK, %d checks passed" % (n + 1))
