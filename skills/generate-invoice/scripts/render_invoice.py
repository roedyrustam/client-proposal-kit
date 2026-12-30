#!/usr/bin/env python3
"""Renderer invoice HTML modern siap cetak / simpan ke PDF untuk freelancer."""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path


def format_currency(amount: float, currency: str) -> str:
    rounded = round(amount)
    formatted = f"{rounded:,}".replace(",", ".")
    if currency.upper() == "IDR":
        return f"Rp{formatted}"
    return f"{currency.upper()} {formatted}"


def compute_invoice_totals(data: dict) -> dict:
    items = data.get("items", [])
    if not items:
        raise ValueError("Daftar 'items' pada invoice tidak boleh kosong.")

    subtotal = 0.0
    rendered_items = []
    for item in items:
        qty = float(item.get("qty", 1))
        unit_price = float(item.get("unit_price", 0))
        if qty < 0 or unit_price < 0:
            raise ValueError("qty dan unit_price tidak boleh negatif.")
        line_total = qty * unit_price
        subtotal += line_total
        rendered_items.append(
            {
                "description": str(item.get("description", "")),
                "qty": qty,
                "unit_price": unit_price,
                "line_total": line_total,
            }
        )

    discount_pct = float(data.get("discount_percent", 0))
    tax_pct = float(data.get("tax_percent", 0))
    if discount_pct < 0 or discount_pct >= 100:
        raise ValueError("discount_percent harus berada di rentang 0..99.")
    if tax_pct < 0:
        raise ValueError("tax_percent tidak boleh negatif.")

    discount_amount = subtotal * (discount_pct / 100.0)
    taxable = subtotal - discount_amount
    tax_amount = taxable * (tax_pct / 100.0)
    grand_total = round(taxable + tax_amount)

    return {
        "items": rendered_items,
        "subtotal": round(subtotal),
        "discount_percent": discount_pct,
        "discount_amount": round(discount_amount),
        "tax_percent": tax_pct,
        "tax_amount": round(tax_amount),
        "grand_total": grand_total,
    }


def render_invoice_html(data: dict) -> str:
    currency = str(data.get("currency", "IDR")).upper()
    accent = html.escape(str(data.get("accent_color", "#1e40af")))
    inv_no = html.escape(str(data.get("invoice_number", "INV-001")))
    issue_date = html.escape(str(data.get("issue_date", "")))
    due_date = html.escape(str(data.get("due_date", "")))
    status = str(data.get("status", "UNPAID")).upper()
    status_class = "paid" if status == "PAID" else ("partial" if status == "PARTIAL" else "unpaid")

    sender = data.get("from", {})
    client = data.get("to", {})
    payment = data.get("payment_info", {})
    notes = html.escape(str(data.get("notes", "")))

    totals = compute_invoice_totals(data)

    rows_html = []
    for item in totals["items"]:
        qty_str = f"{item['qty']:g}"
        rows_html.append(
            f"<tr>"
            f"<td>{html.escape(item['description'])}</td>"
            f'<td class="num">{qty_str}</td>'
            f'<td class="num">{format_currency(item["unit_price"], currency)}</td>'
            f'<td class="num"><strong>{format_currency(item["line_total"], currency)}</strong></td>'
            f"</tr>"
        )

    discount_row = ""
    if totals["discount_percent"] > 0:
        discount_row = (
            f'<tr><td>Diskon ({totals["discount_percent"]:g}%)</td>'
            f'<td class="num">-{format_currency(totals["discount_amount"], currency)}</td></tr>'
        )

    tax_row = ""
    if totals["tax_percent"] > 0:
        tax_row = (
            f'<tr><td>Pajak ({totals["tax_percent"]:g}%)</td>'
            f'<td class="num">{format_currency(totals["tax_amount"], currency)}</td></tr>'
        )

    payment_block = ""
    if payment:
        bank = html.escape(str(payment.get("bank", "")))
        acc_no = html.escape(str(payment.get("account_number", "")))
        acc_name = html.escape(str(payment.get("account_name", "")))
        payment_block = f"""
        <div class="box">
          <h3>Instruksi Pembayaran</h3>
          <p><strong>Bank:</strong> {bank}<br />
          <strong>No. Rekening:</strong> {acc_no}<br />
          <strong>Atas Nama:</strong> {acc_name}</p>
        </div>"""

    notes_block = f'<p class="notes"><strong>Catatan:</strong> {notes}</p>' if notes else ""

    return f"""<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Invoice {inv_no}</title>
  <style>
    :root {{
      --accent: {accent};
      --text: #111827;
      --muted: #6b7280;
      --border: #e5e7eb;
      --bg-soft: #f9fafb;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      color: var(--text);
      background: #f3f4f6;
      margin: 0;
      padding: 32px 16px;
      line-height: 1.5;
    }}
    .sheet {{
      max-width: 800px;
      margin: 0 auto;
      background: #fff;
      border-radius: 12px;
      padding: 44px 48px;
      box-shadow: 0 10px 30px rgba(15, 23, 42, 0.08);
      border-top: 6px solid var(--accent);
    }}
    .top {{
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 24px;
      margin-bottom: 32px;
    }}
    .brand h1 {{
      margin: 0;
      font-size: 26px;
      color: var(--accent);
      letter-spacing: -0.02em;
    }}
    .meta {{ text-align: right; font-size: 14px; }}
    .badge {{
      display: inline-block;
      padding: 4px 10px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 0.04em;
      margin-bottom: 8px;
    }}
    .badge.paid {{ background: #dcfce7; color: #166534; }}
    .badge.partial {{ background: #fef3c7; color: #92400e; }}
    .badge.unpaid {{ background: #fee2e2; color: #991b1b; }}
    .parties {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 24px;
      margin-bottom: 28px;
      font-size: 14px;
    }}
    .parties h3 {{
      margin: 0 0 6px;
      font-size: 12px;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--muted);
    }}
    table.items {{
      width: 100%;
      border-collapse: collapse;
      margin: 16px 0 24px;
      font-size: 14px;
    }}
    table.items th {{
      background: var(--bg-soft);
      text-align: left;
      padding: 10px 12px;
      border-bottom: 2px solid var(--border);
      font-weight: 600;
    }}
    table.items td {{
      padding: 12px;
      border-bottom: 1px solid var(--border);
      vertical-align: top;
    }}
    .num {{ text-align: right; white-space: nowrap; }}
    .summary-wrap {{
      display: flex;
      justify-content: flex-end;
      margin-bottom: 28px;
    }}
    table.summary {{
      width: 300px;
      border-collapse: collapse;
      font-size: 14px;
    }}
    table.summary td {{ padding: 6px 8px; }}
    table.summary tr.total td {{
      border-top: 2px solid var(--text);
      font-size: 16px;
      font-weight: 700;
      color: var(--accent);
      padding-top: 10px;
    }}
    .box {{
      background: var(--bg-soft);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 14px 18px;
      font-size: 14px;
      margin-bottom: 16px;
    }}
    .box h3 {{ margin: 0 0 6px; font-size: 13px; color: var(--muted); text-transform: uppercase; }}
    .box p {{ margin: 0; }}
    .notes {{ font-size: 13px; color: var(--muted); margin: 8px 0 0; }}
    @media print {{
      body {{ background: #fff; padding: 0; }}
      .sheet {{ box-shadow: none; border-radius: 0; padding: 24px 32px; max-width: none; }}
    }}
  </style>
</head>
<body>
  <main class="sheet">
    <div class="top">
      <div class="brand">
        <h1>INVOICE</h1>
        <div style="color:var(--muted);font-size:14px;">#{inv_no}</div>
      </div>
      <div class="meta">
        <span class="badge {status_class}">{html.escape(status)}</span><br />
        <strong>Tanggal Terbit:</strong> {issue_date}<br />
        <strong>Jatuh Tempo:</strong> {due_date}
      </div>
    </div>

    <div class="parties">
      <div>
        <h3>Dari</h3>
        <strong>{html.escape(str(sender.get("name", "")))}</strong><br />
        {html.escape(str(sender.get("email", "")))}<br />
        {html.escape(str(sender.get("phone", "")))}<br />
        {html.escape(str(sender.get("address", "")))}
      </div>
      <div>
        <h3>Tagihan Kepada</h3>
        <strong>{html.escape(str(client.get("name", "")))}</strong><br />
        {html.escape(str(client.get("email", "")))}<br />
        {html.escape(str(client.get("address", "")))}
      </div>
    </div>

    <table class="items">
      <thead>
        <tr>
          <th>Deskripsi</th>
          <th class="num">Qty</th>
          <th class="num">Harga Satuan</th>
          <th class="num">Subtotal</th>
        </tr>
      </thead>
      <tbody>
        {"".join(rows_html)}
      </tbody>
    </table>

    <div class="summary-wrap">
      <table class="summary">
        <tr><td>Subtotal</td><td class="num">{format_currency(totals["subtotal"], currency)}</td></tr>
        {discount_row}
        {tax_row}
        <tr class="total"><td>Total Tagihan</td><td class="num">{format_currency(totals["grand_total"], currency)}</td></tr>
      </table>
    </div>

    {payment_block}
    {notes_block}
  </main>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Render invoice HTML siap cetak dari file JSON.")
    parser.add_argument("input", type=Path, help="Path file JSON invoice.")
    parser.add_argument("-o", "--output", type=Path, help="Path file HTML output.")
    args = parser.parse_args()

    if not args.input.exists():
        print(f"Error: File tidak ditemukan: {args.input}", file=sys.stderr)
        return 1

    try:
        data = json.loads(args.input.read_text(encoding="utf-8"))
        rendered = render_invoice_html(data)
    except (json.JSONDecodeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    output_path = args.output or args.input.with_suffix(".html")
    output_path.write_text(rendered, encoding="utf-8")
    print(f"Invoice HTML berhasil dibuat: {output_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
