#!/usr/bin/env python3
"""Ringkasan & dashboard HTML lokal untuk memantau invoice JSON freelancer."""

from __future__ import annotations

import argparse
import html
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_invoice_module():
    spec = importlib.util.spec_from_file_location(
        "render_invoice",
        ROOT / "skills" / "generate-invoice" / "scripts" / "render_invoice.py",
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def summarize_invoices(folder: Path) -> dict:
    inv_mod = _load_invoice_module()
    records = []
    totals_by_currency: dict[str, dict[str, int]] = {}

    for path in sorted(folder.glob("*.json")):
        if path.name in {"plugin.json", "profile.json", "profile.example.json", "mcp_config.json", "mcp_config.example.json"}:
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if "items" not in data or "invoice_number" not in data:
                continue
            calc = inv_mod.compute_invoice_totals(data)
        except (json.JSONDecodeError, ValueError):
            continue

        currency = str(data.get("currency", "IDR")).upper()
        status = str(data.get("status", "UNPAID")).upper()
        amount = int(calc["grand_total"])

        bucket = totals_by_currency.setdefault(
            currency, {"PAID": 0, "UNPAID": 0, "PARTIAL": 0, "OVERDUE": 0, "ALL": 0}
        )
        bucket["ALL"] += amount
        if status in bucket:
            bucket[status] += amount
        else:
            bucket["UNPAID"] += amount

        records.append(
            {
                "file": path.name,
                "invoice_number": str(data.get("invoice_number", "")),
                "client": str(data.get("to", {}).get("name", "-")),
                "issue_date": str(data.get("issue_date", "")),
                "due_date": str(data.get("due_date", "")),
                "status": status,
                "currency": currency,
                "total": amount,
                "formatted_total": inv_mod.format_currency(amount, currency),
            }
        )

    return {
        "count": len(records),
        "totals_by_currency": totals_by_currency,
        "records": records,
    }


def render_tracker_html(summary: dict, accent: str = "#1e40af") -> str:
    inv_mod = _load_invoice_module()
    safe_accent = html.escape(accent, quote=True)

    cards_html = []
    for cur, bucket in summary["totals_by_currency"].items():
        pending = bucket["UNPAID"] + bucket["PARTIAL"] + bucket["OVERDUE"]
        cards_html.append(
            f"""
            <section class="group">
              <h2>Ringkasan ({html.escape(cur)})</h2>
              <div class="cards">
                <div class="card paid">
                  <div class="label">Sudah Dibayar (PAID)</div>
                  <div class="value">{inv_mod.format_currency(bucket["PAID"], cur)}</div>
                </div>
                <div class="card pending">
                  <div class="label">Menunggu Pembayaran</div>
                  <div class="value">{inv_mod.format_currency(pending, cur)}</div>
                </div>
                <div class="card overdue">
                  <div class="label">Jatuh Tempo (OVERDUE)</div>
                  <div class="value">{inv_mod.format_currency(bucket["OVERDUE"], cur)}</div>
                </div>
                <div class="card total">
                  <div class="label">Total Keseluruhan</div>
                  <div class="value">{inv_mod.format_currency(bucket["ALL"], cur)}</div>
                </div>
              </div>
            </section>
            """
        )

    rows_html = []
    for rec in summary["records"]:
        st = rec["status"].lower()
        cls = st if st in {"paid", "partial", "overdue"} else "unpaid"
        rows_html.append(
            "<tr>"
            f"<td><strong>{html.escape(rec['invoice_number'])}</strong></td>"
            f"<td>{html.escape(rec['client'])}</td>"
            f"<td>{html.escape(rec['issue_date'])}</td>"
            f"<td>{html.escape(rec['due_date'])}</td>"
            f'<td><span class="badge {cls}">{html.escape(rec["status"])}</span></td>'
            f'<td class="num"><strong>{html.escape(rec["formatted_total"])}</strong></td>'
            "</tr>"
        )

    empty_row = '<tr><td colspan="6" style="text-align:center;color:#64748b;">Belum ada file invoice JSON ditemukan.</td></tr>'
    table_body = "".join(rows_html) if rows_html else empty_row

    return f"""<!doctype html>
<html lang="id">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Invoice Tracker — Client Proposal Kit</title>
  <style>
    :root {{ --accent: {safe_accent}; }}
    * {{ box-sizing: border-box; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: #f8fafc;
      color: #0f172a;
      margin: 0;
      padding: 32px 16px;
    }}
    .wrap {{ max-width: 980px; margin: 0 auto; }}
    h1 {{ margin: 0 0 6px; font-size: 26px; letter-spacing: -0.02em; }}
    .sub {{ color: #64748b; font-size: 14px; margin-bottom: 24px; }}
    h2 {{ font-size: 14px; text-transform: uppercase; letter-spacing: 0.06em; color: #475569; margin: 20px 0 10px; }}
    .cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; margin-bottom: 20px; }}
    .card {{
      background: #fff;
      border: 1px solid #e2e8f0;
      border-radius: 10px;
      padding: 16px;
      border-top: 4px solid var(--accent);
    }}
    .card.paid {{ border-top-color: #10b981; }}
    .card.pending {{ border-top-color: #f59e0b; }}
    .card.overdue {{ border-top-color: #dc2626; }}
    .label {{ font-size: 12px; color: #64748b; margin-bottom: 6px; }}
    .value {{ font-size: 20px; font-weight: 800; font-variant-numeric: tabular-nums; }}
    table {{
      width: 100%;
      border-collapse: collapse;
      background: #fff;
      border: 1px solid #e2e8f0;
      border-radius: 10px;
      overflow: hidden;
      font-size: 14px;
    }}
    th, td {{ padding: 12px 14px; border-bottom: 1px solid #f1f5f9; text-align: left; }}
    th {{ background: #f1f5f9; font-size: 12px; text-transform: uppercase; letter-spacing: 0.05em; color: #475569; }}
    .num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
    .badge {{ display: inline-block; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; }}
    .badge.paid {{ background: #dcfce7; color: #166534; }}
    .badge.partial {{ background: #fef3c7; color: #92400e; }}
    .badge.overdue {{ background: #991b1b; color: #fff; }}
    .badge.unpaid {{ background: #fee2e2; color: #991b1b; }}
  </style>
</head>
<body>
  <main class="wrap">
    <h1>Invoice Tracker</h1>
    <div class="sub">Total dokumen terdeteksi: <strong>{summary["count"]}</strong> invoice.</div>
    {"".join(cards_html)}
    <h2>Daftar Invoice</h2>
    <table>
      <thead>
        <tr>
          <th>No. Invoice</th>
          <th>Klien</th>
          <th>Terbit</th>
          <th>Jatuh Tempo</th>
          <th>Status</th>
          <th class="num">Total</th>
        </tr>
      </thead>
      <tbody>{table_body}</tbody>
    </table>
  </main>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Buat dashboard HTML ringkasan invoice dari folder JSON.")
    parser.add_argument("folder", type=Path, help="Folder berisi file JSON invoice.")
    parser.add_argument("-o", "--output", type=Path, default=Path("tracker.html"), help="Path file HTML output.")
    parser.add_argument("--json", action="store_true", help="Tampilkan ringkasan JSON ke stdout.")
    args = parser.parse_args()

    if not args.folder.is_dir():
        print(f"Error: Folder tidak ditemukan: {args.folder}", file=sys.stderr)
        return 1

    summary = summarize_invoices(args.folder)
    if args.json:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        return 0

    args.output.write_text(render_tracker_html(summary), encoding="utf-8")
    print(f"Tracker HTML berhasil dibuat ({summary['count']} invoice): {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
