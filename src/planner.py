"""Order Desk planner. Runs in the Code node of a Copilot Studio workflow (plain Python, no libraries, no network).

All dates and quantities are calculated here. The agent only explains the result.

inputs: action    promise | at_risk | shortages | supplier_delay | review_order | supplier_email | morning
        snapshot  JSON text from agent.usp_planning_snapshot
        item_no, quantity, due_date      promise
        po_no, material, new_date        supplier_delay
        order_json, facts                review_order (order read from the PDF, facts from agent.usp_check_customer_order)
        mail                             supplier_email (result of the step Read delay)
"""
import datetime as dt
import json
import math


def main(inputs):
    # the workflow needs a value in every field, so "-" means empty
    inputs = {k: "" if isinstance(v, str) and v.strip().lower() in ("-", "none", "null", "n/a") else v for k, v in inputs.items()}

    def load(v):
        return json.loads(v) if isinstance(v, str) and v.strip() else (v or {})

    def day(v):
        s = str(v or "").strip()
        for part, fmt in ((s[:10], "%Y-%m-%d"), (s.replace(" ", ""), "%d.%m.%Y")):
            try:
                return dt.datetime.strptime(part, fmt).date()
            except ValueError:
                pass
        return None

    def num(v):
        try:
            return float(str(v).replace(" ", "").replace(",", "."))
        except ValueError:
            return 0.0

    s = load(inputs.get("snapshot"))
    action = str(inputs.get("action") or "").strip().lower()
    if not s.get("today"):
        return {"ok": False, "message": "The planning snapshot is empty. Run usp_planning_snapshot first."}
    today = day(s["today"])
    off = {h["d"] for h in s.get("holidays", [])}
    cal, d = [], today
    while len(cal) < 500:
        if d.weekday() < 5 and d.isoformat() not in off:
            cal.append(d)
        d += dt.timedelta(days=1)

    def pos(d):
        """Number of working days from today to the start of day d"""
        return sum(1 for x in cal if x < d) if d and d > today else 0

    def date_at(t):
        return cal[min(max(math.ceil(t - 1e-9) - 1, 0), len(cal) - 1)]

    hours = {w["c"]: w["h"] for w in s["centres"]}
    ops, bom = {}, {}
    for r in sorted(s["routing"], key=lambda r: r["s"]):
        ops.setdefault(r["i"], []).append(r)
    for b in s["bom"]:
        bom.setdefault(b["i"], []).append(b)
    mats = {m["m"]: m for m in s["materials"]}

    def plan(new=(), delay=None):
        """Plans open production orders by promised date, then new demand behind them."""
        stock = {m: v["q"] for m, v in mats.items()}
        inc = {}
        for p in s["incoming"]:
            due = p["d"]
            if delay and p["p"] == delay[0] and delay[1] in (None, p["m"]):
                due = delay[2]
            inc.setdefault(p["m"], []).append([pos(day(due)) + 1, p["q"], p["p"]])
        for v in inc.values():
            v.sort()
        busy, out, buy = {}, [], {}
        jobs = sorted(s["jobs"], key=lambda j: (j["d"], j["n"])) + list(new)
        for j in jobs:
            ready, wait = 0, None
            for b in bom.get(j["i"], []):
                need, m = b["q"] * j["q"], b["m"]
                take = min(stock[m], need)
                stock[m] -= take
                need -= take
                t, src = 0, None
                for lot in inc.get(m, []):
                    if need <= 1e-6:
                        break
                    take = min(lot[1], need)
                    if take > 0:
                        lot[1] -= take
                        need -= take
                        t, src = lot[0], lot[2]
                if need > 1e-6:
                    x = buy.setdefault(m, {"q": 0, "jobs": []})
                    x["q"] += need
                    x["jobs"].append(j["n"])
                    t, src = pos(today + dt.timedelta(days=mats[m]["l"])) + 1, "not ordered yet"
                if t > ready:
                    ready, wait = t, {"material": m, "name": mats[m]["n"], "supplier": mats[m]["s"], "source": src}
            t, slow = ready, ("", 0)
            for o in ops.get(j["i"], []):
                dur = (o["u"] + o["r"] * j["q"]) / hours[o["c"]]
                lane, start = busy.setdefault(o["c"], []), t
                for a, b in lane:
                    if start + dur <= a:
                        break
                    start = max(start, b)
                if start - t > slow[1]:
                    slow = (o["c"], start - t)
                lane.append((start, start + dur))
                lane.sort()
                t = start + dur
            ship = date_at(t + 1)
            out.append({"job": j, "ship": ship, "wait": wait if ready > slow[1] else None, "centre": slow[0]})
        return out, buy

    def promise(item, qty, due, info):
        free = max(int(info.get("free", 0)), 0)
        make = max(qty - free, 0)

        def ship(n):
            if n <= 0:
                return cal[1], None
            r = plan([{"n": "NEW", "i": item, "q": n, "d": "9999"}])[0][-1]
            return r["ship"], r
        when, r = ship(make)
        res = {"item_no": item, "item_name": info.get("name", ""), "quantity": qty, "from_stock": min(qty, free),
               "to_produce": make, "earliest_ship_date": ("after " if when == cal[-1] else "") + when.isoformat()}
        if due:
            res["requested_date"] = due.isoformat()
            res["possible"] = when <= due
            if when > due:
                lo, hi = 0, make
                if ship(0)[0] > due:
                    res["quantity_possible_by_requested_date"] = 0
                else:
                    while lo < hi:
                        mid = (lo + hi + 1) // 2
                        lo, hi = (mid, hi) if ship(mid)[0] <= due else (lo, mid - 1)
                    res["quantity_possible_by_requested_date"] = min(qty, free + lo)
        if r:
            if r["wait"]:
                res["limited_by"] = "material %(material)s %(name)s, %(supplier)s, %(source)s" % r["wait"]
            else:
                res["limited_by"] = "capacity of work centre " + (r["centre"] or ops[item][0]["c"])
        return res

    def late(rows):
        """Late customer orders, the worst line of each order"""
        res = [{"order_no": r["job"]["o"], "customer": r["job"]["c"], "item_no": r["job"]["i"], "quantity": r["job"]["q"],
                 "promised_date": r["job"]["d"], "expected_ship_date": r["ship"].isoformat(),
                 "days_late": (r["ship"] - day(r["job"]["d"])).days,
                 "reason": ("material %(material)s %(name)s, %(supplier)s, %(source)s" % r["wait"]) if r["wait"]
                 else "capacity of work centre " + r["centre"]}
                for r in rows if r["ship"] > day(r["job"]["d"])]
        worst = {}
        for r in sorted(res, key=lambda r: r["days_late"]):
            worst[r["order_no"]] = r
        return list(worst.values())

    base = {"ok": True, "as_of": today.isoformat()}
    items = {i["i"]: i for i in s.get("items", [])}

    if action == "promise":
        item, qty = str(inputs.get("item_no") or "").strip().upper(), int(num(inputs.get("quantity")))
        if item not in items or item not in ops:
            return {"ok": False, "message": "Product %s was not found in ERP." % (item or "(empty)")}
        if qty <= 0:
            return {"ok": False, "message": "Quantity must be greater than zero."}
        due = day(inputs.get("due_date"))
        if inputs.get("due_date") and not due:
            return {"ok": False, "message": "The date must be YYYY-MM-DD."}
        return {**base, **promise(item, qty, due, items[item])}

    if action == "at_risk":
        rows = sorted(late(plan()[0]), key=lambda r: (-r["days_late"], r["order_no"]))
        return {**base, "open_customer_orders_in_production": len({j["o"] for j in s["jobs"]}), "count": len(rows), "orders": rows[:int(inputs.get("limit") or 15)]}

    def shortages():
        rows, buy = plan()
        due = {r["job"]["n"]: r["job"] for r in rows}
        res = []
        for m, x in buy.items():
            i = mats[m]
            q = max(math.ceil(x["q"] + i["f"]), i["o"])
            first = min((due[n] for n in x["jobs"]), key=lambda j: j["d"])
            res.append({"material": m, "name": i["n"], "missing": math.ceil(x["q"]), "suggested_purchase": q, "supplier": i["s"],
                        "lead_time_days": i["l"], "first_order_affected": first["o"], "promised_date": first["d"], "orders_affected": len({due[n]["o"] for n in x["jobs"]})})
        res.sort(key=lambda r: (r["promised_date"], r["material"]))
        return {**base, "count": len(res), "materials": res}

    if action == "shortages":
        return shortages()

    if action == "morning":
        def esc(v):
            return str(v).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        top = 3
        rows = sorted(late(plan()[0]), key=lambda r: (-r["days_late"], r["order_no"]))
        need, total = shortages()["materials"], len({j["o"] for j in s["jobs"]})
        text = ["<b>Good morning. Plan of %d %s</b>" % (today.day, today.strftime("%B %Y")), ""]
        if rows:
            text.append("<b>%d of %d open orders will be late.</b> The worst:" % (len(rows), total))
            text += ["- %s %s: %d days late, %s" % tuple(esc(r[k]) if k != "days_late" else r[k] for k in ("order_no", "customer", "days_late", "reason")) for r in rows[:top]]
        else:
            text.append("<b>All %d open orders are on time.</b>" % total)
        text.append("")
        if need:
            text.append("<b>%d materials must be ordered.</b> First:" % len(need))
            text += ["- %s %s: %d pcs, %s, needed for %s" % (esc(m["material"]), esc(m["name"]), m["suggested_purchase"], esc(m["supplier"]), esc(m["first_order_affected"])) for m in need[:top]]
        else:
            text.append("<b>No material must be ordered today.</b>")
        text += ["", "Ask the Order Desk Agent for details, for example: <i>Which orders are at risk?</i>"]
        return {**base, "late_orders": len(rows), "materials_to_order": len(need), "message": "<br>".join(text)}

    def supplier_delay(po, m, new):
        lines = [p for p in s["incoming"] if p["p"] == po and (not m or p["m"] == m)]
        if not lines or not day(new):
            return {"ok": False, "message": "No open purchase order line matches %s %s, or the date is not valid." % (po, m)}
        before = {r["job"]["n"]: r["ship"] for r in plan()[0]}
        hit = [r for r in plan(delay=(po, m or None, day(new).isoformat()))[0] if r["ship"] > before[r["job"]["n"]]]
        bad = late(hit)
        old = {o["order_no"] for o in late(plan()[0])}
        for b in bad:
            b["late_before"] = b["order_no"] in old
        return {**base, "po_no": po, "new_date": day(new).isoformat(),
                "lines": [{"material": p["m"], "name": mats[p["m"]]["n"], "open_quantity": p["q"], "old_date": p["d"]} for p in lines],
                "production_orders_moved": len(hit), "customer_orders_late": len(bad), "newly_late": sum(not b["late_before"] for b in bad),
                "orders": sorted(bad, key=lambda r: r["promised_date"])[:15]}

    if action == "supplier_delay":
        return supplier_delay(*(str(inputs.get(k) or "").strip().upper() for k in ("po_no", "material", "new_date")))

    if action == "supplier_email":
        mail = load(inputs.get("mail"))
        po, m = mail.get("po_no", "-"), "" if mail.get("material", "-") == "-" else mail["material"]

        def safe(v):
            v = "".join(c for c in str(v or "-") if c not in "[]<>*`#|_~\\")
            return v.replace("@", " (at) ").replace("://", " ").replace(".", " (dot) ")[:200]
        lines = [p for p in s["incoming"] if p["p"] == po and (not m or p["m"] == m)]
        # the new date is the only date in the e-mail that is later than the date in ERP
        later = [d for d in mail.get("dates", []) if lines and d > max(p["d"] for p in lines)]
        problem = None
        if len(mail.get("orders_found", [])) != 1:
            problem = "The e-mail must name exactly one purchase order."
        elif len(mail.get("materials_found", [])) > 1:
            problem = "The e-mail names more than one material."
        elif not lines:
            problem = "%s %s is not an open purchase order line in ERP." % (po, m)
        elif len(later) != 1:
            problem = "The new date is not clear. It must be one date later than the ERP date %s." % max(p["d"] for p in lines)
        text = ["Supplier e-mail from: %s" % safe(mail.get("sender")), ""]
        if mail.get("bank_change"):
            text += ["WARNING: the e-mail also mentions a bank account. It was ignored. Never change bank details from an e-mail, call the supplier on the number in ERP.", ""]
        if problem:
            text += ["NOT PROCESSED: " + problem, "", "Reject this request and process the e-mail by hand."]
            return {**base, "ok": False, "message": problem, "po_no": "", "material": "", "new_date": "", "reason": "",
                    "title": "Supplier delay: CHECK BY HAND", "details": "\n".join(text)}
        res = supplier_delay(po, m, later[0])
        l = res["lines"]
        text += ["Purchase order: %s" % po] + ["Material: %s %s, %g pcs, from %s to %s" % (x["material"], x["name"], x["open_quantity"], x["old_date"], res["new_date"]) for x in l] + [""]
        text.append("Customer orders that become late because of this: %d" % res["newly_late"])
        text += ["- %s %s: %d days late, promised %s, now %s" % (o["order_no"], o["customer"], o["days_late"], o["promised_date"], o["expected_ship_date"])
                 for o in res["orders"] if not o["late_before"]]
        if len(res["orders"]) > res["newly_late"]:
            text += ["", "Already late before, now later: %d" % (len(res["orders"]) - res["newly_late"])]
        text += ["", "Approve = save the new date for ERP. Reject = nothing is saved."]
        return {**res, "material": m, "reason": "Supplier e-mail",
                "title": "Supplier delay %s: %d customer orders become late" % (po, res["newly_late"]), "details": "\n".join(text)}

    if action == "review_order":
        order, facts = load(inputs.get("order_json")), load(inputs.get("facts"))
        issues, lines, total = [], [], 0.0

        def issue(code, text, line=None):
            issues.append({"code": code, "line": line, "text": text})
        c = facts.get("customer") or {}
        if not c:
            issue("UNKNOWN_CUSTOMER", "The customer is not in ERP. Create the customer first.")
        else:
            if c.get("blocked"):
                issue("CUSTOMER_BLOCKED", "The customer is blocked in ERP.")
            # a real customer name with other identity data can be a fake order
            vat = "".join(str(order.get("customer_vat") or "").split()).upper()
            if c.get("vat") and vat != c["vat"].upper():
                issue("IDENTITY_MISMATCH", "VAT number %s does not match ERP. Call the customer on the number stored in ERP." % (vat or "(missing)"))
            mail = str(order.get("customer_email") or "").lower()
            if "@" in mail and "@" in str(c.get("email")) and mail.split("@")[-1].strip() != c["email"].lower().split("@")[-1]:
                issue("IDENTITY_MISMATCH", "E-mail domain of %s does not match ERP. Do not reply to this address." % mail)
        if not str(order.get("customer_order_no") or "").strip():
            issue("ORDER_NUMBER_MISSING", "The customer order number is missing.")
        if not order.get("lines"):
            issue("NO_LINES", "No order lines were found in the document.")
        if facts.get("duplicate_of"):
            issue("DUPLICATE_ORDER", "Customer order number %s is already in %s." % (order.get("customer_order_no"), facts["duplicate_of"]))
        known = {int(f["line"]): f for f in facts.get("lines", [])}
        for n, l in enumerate(order.get("lines", []), 1):
            f, qty, price = known.get(n) or {}, int(num(l.get("quantity"))), num(l.get("unit_price"))
            if not f.get("item_no"):
                issue("UNKNOWN_ITEM", "Item %s is not in ERP." % (l.get("item_no") or l.get("description")), n)
                continue
            if qty <= 0:
                issue("QUANTITY_MISSING", "The quantity is missing or not readable.", n)
                continue
            due = day(l.get("requested_date") or order.get("requested_date"))
            if not due:
                issue("DATE_MISSING", "The requested delivery date is missing or not readable.", n)
            row = promise(f["item_no"], qty, due, items[f["item_no"]])
            row.update(line=n, unit_price=price, erp_price=f.get("price"))
            total += qty * price
            if qty < f.get("min_qty", 1):
                issue("MINIMUM_QUANTITY", "%s: minimum order quantity is %d." % (f["item_no"], f["min_qty"]), n)
            if f.get("price") and abs(price - f["price"]) > 0.005 * f["price"]:
                issue("PRICE_DIFFERENCE", "%s: order says %.2f EUR, ERP price is %.2f EUR." % (f["item_no"], price, f["price"]), n)
            if row.get("possible") is False:
                issue("DATE_NOT_POSSIBLE", "%s: %d of %d pcs by %s, full quantity: %s." % (f["item_no"], row["quantity_possible_by_requested_date"], qty, row["requested_date"], row["earliest_ship_date"]), n)
            lines.append(row)
        if c and c.get("credit_limit") and c.get("open_balance", 0) + total > c["credit_limit"]:
            issue("CREDIT_LIMIT", "Open balance %.2f EUR plus this order is over the credit limit of %.2f EUR." % (c["open_balance"], c["credit_limit"]))
        return {**base, "decision": "needs_review" if issues else "ready_for_approval", "customer": c.get("name") or order.get("customer_name"),
                "customer_no": c.get("no"), "customer_order_no": order.get("customer_order_no"), "total_eur": round(total, 2), "issues": issues, "lines": lines}

    return {"ok": False, "message": "Unknown action: " + action}
