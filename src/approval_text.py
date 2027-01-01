"""Order Desk Agent: writes the text for the approver and the reply to the customer.
Paste the whole file into the Code step "Approval text". No AI is used here.

Some values come from the PDF, so they are untrusted. Links and formatting characters are removed,
so a fake order cannot show a link or a false heading to the person who approves it.
"""
import json
import re

NO_REPLY = {"UNKNOWN_CUSTOMER", "IDENTITY_MISMATCH", "CUSTOMER_BLOCKED", "DUPLICATE_ORDER"}


def main(inputs):
    r = inputs.get("review")
    r = json.loads(r) if isinstance(r, str) else (r or {})

    def safe(v):
        s = re.sub(r"(?i)(https?:|www\.)\S*", "(link removed)", str(v if v is not None else "-"))
        s = re.sub(r"[\[\]<>*`#|_~\\]", "", s)
        # Teams and Outlook turn plain addresses into links, so write them in a form that cannot be clicked
        s = re.sub(r"(?i)[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}\b", lambda m: m.group().replace(".", " (dot) "), s.replace("@", " (at) "))
        return s[:300]

    def eur(v):
        return "{:,.2f} EUR".format(float(v or 0))

    issues, lines = r.get("issues") or [], r.get("lines") or []
    codes = {i["code"] for i in issues}
    who, po = safe(r.get("customer")), safe(r.get("customer_order_no"))

    out = ["Customer: %s (%s)" % (who, safe(r.get("customer_no"))), "Customer order: %s" % po, "Total: %s" % eur(r.get("total_eur")), ""]
    if issues:
        out.append("CHECK BEFORE YOU APPROVE (%d):" % len(issues))
        out += ["- %s: %s" % (i["code"].replace("_", " "), safe(i["text"])) for i in issues]
    else:
        out.append("No problems found. Prices, dates, customer and credit limit are OK.")
    out += ["", "Lines:"]
    out += ["- %s, %d pcs, %s each, wanted %s, can ship %s" % (l["item_no"], l["quantity"], eur(l["unit_price"]), l.get("requested_date") or "-", l["earliest_ship_date"]) for l in lines]
    out += ["", "Approve = save the order draft for ERP. Reject = nothing is saved."]

    if codes & NO_REPLY or not lines:
        subject = "DO NOT SEND - order %s" % po
        body = ["Internal note. Do not reply to the sender of this order yet.", "", "Reason:"] + ["- " + safe(i["text"]) for i in issues]
    else:
        subject = "Your purchase order %s" % po
        body = ["Hello,", "", "thank you for your purchase order %s. This is what we can deliver:" % po, ""]
        for l in lines:
            ok = l.get("possible") is not False
            when = "on your requested date %s" % l["requested_date"] if ok and l.get("requested_date") else "from %s" % l["earliest_ship_date"]
            price = l.get("erp_price") or l["unit_price"]
            note = " (your order says %s, please confirm our price)" % eur(l["unit_price"]) if any(i["code"] == "PRICE_DIFFERENCE" and i.get("line") == l["line"] for i in issues) else ""
            body.append("- %s %s: %d pcs, ready to ship %s, unit price %s%s" % (l["item_no"], safe(l.get("item_name")), l["quantity"], when, eur(price), note))
        if any(l.get("possible") is False for l in lines):
            body += ["", "We cannot meet every requested date. Please confirm if the dates above work for you."]
        if codes & {"UNKNOWN_ITEM", "QUANTITY_MISSING", "DATE_MISSING", "MINIMUM_QUANTITY", "ORDER_NUMBER_MISSING"}:
            body += ["", "Some details of the order are not clear yet. We will contact you about them."]
        body += ["", "Kind regards", "Vardena Hydraulics, Sales"]
    return {"title": "Order %s from %s: %s" % (po, who, "CHECK NEEDED" if issues else "ready"),
            "details": "\n".join(out), "reply_subject": subject, "reply_html": "<br>".join(body)}
