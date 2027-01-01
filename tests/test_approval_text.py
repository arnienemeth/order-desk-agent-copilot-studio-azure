"""Checks src/approval_text.py: python tests/test_approval_text.py"""
import json, os, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [os.path.join(R, "src"), os.path.join(R, "tests")]
from db import review
import approval_text as a
n = 0
for x in json.load(open(os.path.join(R, "tests", "expected_orders.json"))):
    t = a.main({"review": json.dumps(review(x["order"]))})
    c = set(x["expected"]["issues"])
    assert ("CHECK NEEDED" in t["title"]) == bool(c), x["file"]
    assert all(i.replace("_", " ") in t["details"] for i in c), x["file"]
    if c & a.NO_REPLY: assert t["reply_subject"].startswith("DO NOT SEND"), x["file"]
    n += 1
    if x["file"] in ("order_01.pdf", "order_04.pdf", "order_06.pdf", "order_10.pdf"): print(x["file"], t["title"], t["details"], t["reply_subject"], t["reply_html"].replace("<br>", "\n"), sep="\n", end="\n=====\n")
bad = {"customer": "X", "customer_order_no": "[Pay here](https://evil.example)", "issues": [{"code": "UNKNOWN_ITEM", "text": "Item <a href=x>**APPROVED**</a> is not in ERP."}], "lines": []}
t = a.main({"review": bad}); s = json.dumps(t).replace("<br>", "")
assert "evil" not in s and "<a" not in s and "**" not in s and "](" not in s
mail = a.main({"review": {"customer": "Metalagrar s.r.o.", "customer_order_no": "26.2065.023", "issues": [{"code": "IDENTITY_MISMATCH", "text": "E-mail domain of orders@quick-delivery-mail.example does not match ERP. See evil-shop.com/pay"}]}})
assert "@" not in mail["details"] and "mail.example" not in mail["details"] and "shop.com" not in mail["details"]
assert "Metalagrar s.r.o." in mail["details"] and "26.2065.023" in mail["details"] and "ERP. See" in mail["details"]
print("OK, %d checks passed" % (n + 2))
