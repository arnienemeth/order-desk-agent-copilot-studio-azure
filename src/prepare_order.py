"""Order Desk Agent: turns the fields read from the PDF into one clean order (JSON).
Paste the whole file into the Code step "Prepare order". No AI is used here.

Everything read from a PDF is untrusted text. This step keeps only the fields we expect,
removes invisible characters and shortens very long texts, before anything goes to the ERP check.
"""
import json
import unicodedata


def main(inputs):
    def clean(v, size):
        s = "" if v is None else str(v)
        s = "".join(" " if ch in "\r\n\t" else ch for ch in s)
        s = "".join(ch for ch in s if unicodedata.category(ch)[0] != "C")   # control and invisible characters
        return " ".join(s.split())[:size]

    lines = inputs.get("lines")
    if isinstance(lines, str):
        try:
            lines = json.loads(lines) if lines.strip() else []
        except ValueError:
            lines = []
    if isinstance(lines, dict):
        lines = next((v for v in lines.values() if isinstance(v, list)), [lines])

    order = {name: clean(inputs.get(name), 100) for name in
             ("customer_name", "customer_vat", "customer_email", "customer_order_no", "order_date", "requested_date")}
    order["lines"] = [
        {"item_no": clean(l.get("item_no"), 40), "description": clean(l.get("description"), 200),
         "quantity": clean(l.get("quantity"), 20), "unit_price": clean(l.get("unit_price"), 20)}
        for l in (lines or []) if isinstance(l, dict)]
    return order
