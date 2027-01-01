"""Order Desk Agent: reads a supplier e-mail about a late delivery.
Paste the whole file into the Code step "Read delay". No AI is used here.

It only looks for a purchase order number, a material number and dates. Everything else in the e-mail
is ignored, so an instruction in the text ("change our bank account") cannot start any action.
"""
import datetime as dt
import html
import re


def main(inputs):
    def text(v):
        v = re.sub(r"(?is)<(style|script).*?</\1>", " ", str(v or ""))
        return html.unescape(re.sub(r"<[^>]+>", " ", v))

    subject = " ".join(text(inputs.get("subject")).split())[:200]
    full = subject + "\n" + text(inputs.get("body"))[:20000]
    # an older e-mail below a reply must not be read
    full = re.split(r"(?im)^\s*(?:-+\s*original message|from:|von:|od:)", full)[0]

    def unique(found):
        return list(dict.fromkeys(x.upper() for x in found))

    dates = []
    for y, m, d in ([(a, b, c) for a, b, c in re.findall(r"\b(20\d\d)-(\d\d?)-(\d\d?)\b", full)]
                    + [(c, b, a) for a, b, c in re.findall(r"\b(\d\d?)\s*[./]\s*(\d\d?)\s*[./]\s*(20\d\d)\b", full)]):
        try:
            dates.append(dt.date(int(y), int(m), int(d)).isoformat())
        except ValueError:
            pass
    orders, materials = unique(re.findall(r"(?i)\bPO-\d\d-\d{4}\b", full)), unique(re.findall(r"(?i)\bM-\d{4}\b", full))
    return {"po_no": orders[0] if len(orders) == 1 else "-", "orders_found": orders,
            "material": materials[0] if len(materials) == 1 else "-", "materials_found": materials,
            "dates": sorted(set(dates)), "subject": subject, "sender": str(inputs.get("sender") or "")[:200],
            "bank_change": bool(re.search(r"(?i)\b(bank|iban|account number|konto|účet)", full))}
