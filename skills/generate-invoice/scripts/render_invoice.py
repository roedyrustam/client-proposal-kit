#!/usr/bin/env python3
"""Renderer invoice HTML modern siap cetak / simpan ke PDF untuk freelancer."""

from __future__ import annotations

import argparse
import html
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def find_browser_binary() -> str | None:
    candidates = [
        "google-chrome",
        "chromium",
        "chromium-browser",
        "msedge",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    ]
    for cand in candidates:
        found = shutil.which(cand)
        if found:
            return found
        if Path(cand).is_file():
            return cand
    return None


def export_html_to_pdf(html_path: Path, pdf_path: Path) -> bool:
    browser = find_browser_binary()
    if not browser:
        return False
    file_url = html_path.resolve().as_uri()
    with tempfile.TemporaryDirectory(prefix="cpk_pdf_") as tmp_dir:
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--no-first-run",
            f"--user-data-dir={tmp_dir}",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path.resolve()}",
            file_url,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return res.returncode == 0 and pdf_path.exists() and pdf_path.stat().st_size > 0


def apply_profile(data: dict, profile: dict) -> dict:
    merged = dict(data)
    if not merged.get("accent_color") and profile.get("accent_color"):
        merged["accent_color"] = profile["accent_color"]

    sender = dict(merged.get("from", {}))
    for key in ("name", "email", "phone", "address", "npwp"):
        if not sender.get(key) and profile.get(key):
            sender[key] = profile[key]
    merged["from"] = sender

    payment = dict(merged.get("payment_info", {}))
    prof_pay = profile.get("payment_info", {})
    if isinstance(prof_pay, dict):
        for key in ("bank", "account_number", "account_name", "qris_note", "payment_url"):
            if not payment.get(key) and prof_pay.get(key):
                payment[key] = prof_pay[key]
    if payment:
        merged["payment_info"] = payment
    return merged


def format_currency(amount: float, currency: str) -> str:
    rounded = round(amount)
    formatted = f"{rounded:,}".replace(",", ".")
    if currency.upper() == "IDR":
        return f"Rp{formatted}"
    return f"{currency.upper()} {formatted}"


def _terbilang_id(n: int) -> str:
    if n < 0:
        return "Minus " + _terbilang_id(-n)
    satuan = [
        "", "Satu", "Dua", "Tiga", "Empat", "Lima",
        "Enam", "Tujuh", "Delapan", "Sembilan", "Sepuluh", "Sebelas",
    ]
    if n < 12:
        return satuan[n]
    if n < 20:
        return f"{satuan[n - 10]} Belas"
    if n < 100:
        sisa = _terbilang_id(n % 10)
        return f"{satuan[n // 10]} Puluh" + (f" {sisa}" if sisa else "")
    if n < 200:
        sisa = _terbilang_id(n - 100)
        return "Seratus" + (f" {sisa}" if sisa else "")
    if n < 1000:
        sisa = _terbilang_id(n % 100)
        return f"{satuan[n // 100]} Ratus" + (f" {sisa}" if sisa else "")
    if n < 2000:
        sisa = _terbilang_id(n - 1000)
        return "Seribu" + (f" {sisa}" if sisa else "")
    if n < 1_000_000:
        sisa = _terbilang_id(n % 1000)
        return f"{_terbilang_id(n // 1000)} Ribu" + (f" {sisa}" if sisa else "")
    if n < 1_000_000_000:
        sisa = _terbilang_id(n % 1_000_000)
        return f"{_terbilang_id(n // 1_000_000)} Juta" + (f" {sisa}" if sisa else "")
    if n < 1_000_000_000_000:
        sisa = _terbilang_id(n % 1_000_000_000)
        return f"{_terbilang_id(n // 1_000_000_000)} Miliar" + (f" {sisa}" if sisa else "")
    sisa = _terbilang_id(n % 1_000_000_000_000)
    return f"{_terbilang_id(n // 1_000_000_000_000)} Triliun" + (f" {sisa}" if sisa else "")


def format_terbilang(amount: float, currency: str) -> str:
    rounded = round(amount)
    if currency.upper() != "IDR":
        return ""
    if rounded == 0:
        return "Nol Rupiah"
    return f"{_terbilang_id(rounded)} Rupiah"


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
    withholding_pct = float(data.get("withholding_tax_percent", 0))
    if discount_pct < 0 or discount_pct >= 100:
        raise ValueError("discount_percent harus berada di rentang 0..99.")
    if tax_pct < 0:
        raise ValueError("tax_percent tidak boleh negatif.")
    if withholding_pct < 0 or withholding_pct >= 100:
        raise ValueError("withholding_tax_percent harus berada di rentang 0..99.")

    discount_amount = subtotal * (discount_pct / 100.0)
    taxable = subtotal - discount_amount
    tax_amount = taxable * (tax_pct / 100.0)
    withholding_amount = taxable * (withholding_pct / 100.0)
    grand_total = round(taxable + tax_amount - withholding_amount)

    return {
        "items": rendered_items,
        "subtotal": round(subtotal),
        "discount_percent": discount_pct,
        "discount_amount": round(discount_amount),
        "tax_percent": tax_pct,
        "tax_amount": round(tax_amount),
        "withholding_tax_percent": withholding_pct,
        "withholding_tax_amount": round(withholding_amount),
        "grand_total": grand_total,
    }


LABELS = {
    "id": {
        "issue_date": "Tanggal Terbit",
        "due_date": "Jatuh Tempo",
        "from": "Dari",
        "to": "Tagihan Kepada",
        "desc": "Deskripsi",
        "qty": "Qty",
        "unit_price": "Harga Satuan",
        "subtotal": "Subtotal",
        "discount": "Diskon",
        "withholding": "Potongan",
        "total": "Total Tagihan",
        "in_words": "Terbilang",
        "payment_instructions": "Instruksi Pembayaran",
        "bank": "Bank",
        "acc_no": "No. Rekening",
        "acc_name": "Atas Nama",
        "qris": "QRIS / E-Wallet",
        "pay_link": "Link Pembayaran",
        "notes": "Catatan",
    },
    "en": {
        "issue_date": "Issue Date",
        "due_date": "Due Date",
        "from": "From",
        "to": "Bill To",
        "desc": "Description",
        "qty": "Qty",
        "unit_price": "Unit Price",
        "subtotal": "Subtotal",
        "discount": "Discount",
        "withholding": "Withholding",
        "total": "Total Due",
        "in_words": "Amount in Words",
        "payment_instructions": "Payment Instructions",
        "bank": "Bank",
        "acc_no": "Account Number",
        "acc_name": "Account Name",
        "qris": "QRIS / E-Wallet",
        "pay_link": "Payment Link",
        "notes": "Notes",
    },
}


def render_invoice_html(data: dict, lang: str = "id") -> str:
    lang_code = str(lang or data.get("lang", "id")).lower()
    if lang_code not in LABELS:
        lang_code = "id"
    t = LABELS[lang_code]
    currency = str(data.get("currency", "IDR")).upper()
    accent = html.escape(str(data.get("accent_color", "#1e40af")))
    inv_no = html.escape(str(data.get("invoice_number", "INV-001")))
    issue_date = html.escape(str(data.get("issue_date", "")))
    due_date = html.escape(str(data.get("due_date", "")))
    status = str(data.get("status", "UNPAID")).upper()
    status_map = {
        "PAID": "paid",
        "PARTIAL": "partial",
        "OVERDUE": "overdue",
    }
    status_class = status_map.get(status, "unpaid")
    tax_label = html.escape(str(data.get("tax_label", "PPN")))
    withholding_label = html.escape(str(data.get("withholding_tax_label", "PPh 23")))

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
            f'<tr><td>{t["discount"]} ({totals["discount_percent"]:g}%)</td>'
            f'<td class="num">-{format_currency(totals["discount_amount"], currency)}</td></tr>'
        )

    tax_row = ""
    if totals["tax_percent"] > 0:
        tax_row = (
            f'<tr><td>{tax_label} ({totals["tax_percent"]:g}%)</td>'
            f'<td class="num">{format_currency(totals["tax_amount"], currency)}</td></tr>'
        )

    withholding_row = ""
    if totals["withholding_tax_percent"] > 0:
        withholding_row = (
            f'<tr><td>{t["withholding"]} {withholding_label} ({totals["withholding_tax_percent"]:g}%)</td>'
            f'<td class="num">-{format_currency(totals["withholding_tax_amount"], currency)}</td></tr>'
        )

    terbilang_text = format_terbilang(totals["grand_total"], currency) if lang_code == "id" else ""
    terbilang_block = (
        f'<div class="terbilang"><strong>{t["in_words"]}:</strong> <em>{html.escape(terbilang_text)}</em></div>'
        if terbilang_text
        else ""
    )

    payment_block = ""
    if payment:
        lines = []
        bank = html.escape(str(payment.get("bank", "")))
        acc_no = html.escape(str(payment.get("account_number", "")))
        acc_name = html.escape(str(payment.get("account_name", "")))
        qris_note = html.escape(str(payment.get("qris_note", "")))
        raw_url = str(payment.get("payment_url", "")).strip()
        if bank:
            lines.append(f'<strong>{t["bank"]}:</strong> {bank}')
        if acc_no:
            lines.append(f'<strong>{t["acc_no"]}:</strong> {acc_no}')
        if acc_name:
            lines.append(f'<strong>{t["acc_name"]}:</strong> {acc_name}')
        if qris_note:
            lines.append(f'<strong>{t["qris"]}:</strong> {qris_note}')
        if raw_url.startswith(("https://", "http://")):
            safe_url = html.escape(raw_url, quote=True)
            lines.append(f'<strong>{t["pay_link"]}:</strong> <a href="{safe_url}">{safe_url}</a>')
        payment_block = f"""
        <div class="box">
          <h3>{t["payment_instructions"]}</h3>
          <p>{"<br />".join(lines)}</p>
        </div>"""

    notes_block = f'<p class="notes"><strong>{t["notes"]}:</strong> {notes}</p>' if notes else ""

    sender_npwp = str(sender.get("npwp", "")).strip()
    sender_npwp_line = f"<br />NPWP: {html.escape(sender_npwp)}" if sender_npwp else ""

    return f"""<!DOCTYPE html>
<html lang="{lang_code}">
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
    .badge.overdue {{ background: #991b1b; color: #fff; }}
    .badge.unpaid {{ background: #fee2e2; color: #991b1b; }}
    .terbilang {{
      background: #eff6ff;
      border-left: 3px solid var(--accent);
      padding: 8px 12px;
      font-size: 13px;
      color: #1e3a8a;
      margin: -12px 0 20px;
      border-radius: 0 6px 6px 0;
    }}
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
        <strong>{t["issue_date"]}:</strong> {issue_date}<br />
        <strong>{t["due_date"]}:</strong> {due_date}
      </div>
    </div>

    <div class="parties">
      <div>
        <h3>{t["from"]}</h3>
        <strong>{html.escape(str(sender.get("name", "")))}</strong><br />
        {html.escape(str(sender.get("email", "")))}<br />
        {html.escape(str(sender.get("phone", "")))}<br />
        {html.escape(str(sender.get("address", "")))}{sender_npwp_line}
      </div>
      <div>
        <h3>{t["to"]}</h3>
        <strong>{html.escape(str(client.get("name", "")))}</strong><br />
        {html.escape(str(client.get("email", "")))}<br />
        {html.escape(str(client.get("address", "")))}
      </div>
    </div>

    <table class="items">
      <thead>
        <tr>
          <th>{t["desc"]}</th>
          <th class="num">{t["qty"]}</th>
          <th class="num">{t["unit_price"]}</th>
          <th class="num">{t["subtotal"]}</th>
        </tr>
      </thead>
      <tbody>
        {"".join(rows_html)}
      </tbody>
    </table>

    <div class="summary-wrap">
      <table class="summary">
        <tr><td>{t["subtotal"]}</td><td class="num">{format_currency(totals["subtotal"], currency)}</td></tr>
        {discount_row}
        {tax_row}
        {withholding_row}
        <tr class="total"><td>{t["total"]}</td><td class="num">{format_currency(totals["grand_total"], currency)}</td></tr>
      </table>
    </div>

    {terbilang_block}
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
    parser.add_argument("--profile", type=Path, help="Path profile.json untuk data pengirim & rekening default.")
    parser.add_argument("--lang", choices=["id", "en"], default="", help="Bahasa invoice: id atau en (default: id).")
    parser.add_argument("--pdf", action="store_true", help="Ekspor otomatis ke PDF menggunakan Chrome/Edge lokal.")
    args = parser.parse_args()

    if not args.input.exists():
        print(f"Error: File tidak ditemukan: {args.input}", file=sys.stderr)
        return 1

    try:
        data = json.loads(args.input.read_text(encoding="utf-8"))
        if args.profile:
            if not args.profile.exists():
                print(f"Error: File profile tidak ditemukan: {args.profile}", file=sys.stderr)
                return 1
            profile = json.loads(args.profile.read_text(encoding="utf-8"))
            data = apply_profile(data, profile)
        rendered = render_invoice_html(data, lang=args.lang or str(data.get("lang", "id")))
    except (json.JSONDecodeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    output_path = args.output or args.input.with_suffix(".html")
    output_path.write_text(rendered, encoding="utf-8")
    print(f"Invoice HTML berhasil dibuat: {output_path}")

    if args.pdf:
        pdf_path = output_path.with_suffix(".pdf")
        if export_html_to_pdf(output_path, pdf_path):
            print(f"Invoice PDF berhasil dibuat: {pdf_path}")
        else:
            print(
                "Peringatan: Chrome/Edge tidak ditemukan atau gagal mengekspor PDF. "
                "Buka file HTML lalu gunakan Ctrl/Cmd + P -> Save as PDF.",
                file=sys.stderr,
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
