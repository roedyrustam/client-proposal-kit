#!/usr/bin/env python3
"""Kalkulator estimasi biaya proyek, paket 3-tier, dan termin pembayaran."""

from __future__ import annotations

import argparse
import json
import sys


def format_currency(amount: float, currency: str) -> str:
    rounded = round(amount)
    formatted = f"{rounded:,}".replace(",", ".")
    if currency.upper() == "IDR":
        return f"Rp{formatted}"
    return f"{currency.upper()} {formatted}"


def parse_item(raw: str) -> tuple[str, float]:
    if ":" not in raw:
        raise argparse.ArgumentTypeError(
            f"Format item tidak valid: '{raw}'. Gunakan 'Nama Tugas:Jam'."
        )
    name, hours_str = raw.rsplit(":", 1)
    name = name.strip()
    if not name:
        raise argparse.ArgumentTypeError(f"Nama tugas kosong pada '{raw}'.")
    try:
        hours = float(hours_str.strip())
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"Jam kerja harus angka pada '{raw}'."
        ) from exc
    if hours < 0:
        raise argparse.ArgumentTypeError(f"Jam kerja tidak boleh negatif: '{raw}'.")
    return name, hours


def parse_split(raw: str) -> list[float]:
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    if not parts:
        raise argparse.ArgumentTypeError("Skema termin (--split) tidak boleh kosong.")
    try:
        weights = [float(p) for p in parts]
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            "Format --split harus angka dipisah koma, mis. 50,50 atau 40,30,30."
        ) from exc
    if any(w <= 0 for w in weights):
        raise argparse.ArgumentTypeError("Setiap persentase termin harus > 0.")
    if abs(sum(weights) - 100.0) > 0.01:
        raise argparse.ArgumentTypeError(
            f"Total persentase termin harus 100%, saat ini {sum(weights):.2f}%."
        )
    return weights


def compute_milestones(grand_total: int, split: list[float]) -> list[dict]:
    milestones = []
    allocated = 0
    for idx, pct in enumerate(split, start=1):
        if idx == len(split):
            amount = grand_total - allocated
        else:
            amount = round(grand_total * (pct / 100.0))
            allocated += amount
        milestones.append({"termin": idx, "percent": pct, "amount": amount})
    return milestones


def round_price(amount: float, step: int) -> int:
    if step <= 1:
        return round(amount)
    return int(round(amount / step) * step)


def parse_tier_multipliers(raw: str) -> list[float]:
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    if len(parts) != 3:
        raise argparse.ArgumentTypeError(
            "Format --tier-multipliers harus tepat 3 angka dipisah koma, mis. 0.8,1.0,1.35."
        )
    try:
        vals = [float(p) for p in parts]
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            "Setiap pengali paket harus berupa angka positif."
        ) from exc
    if any(v <= 0 for v in vals):
        raise argparse.ArgumentTypeError("Setiap pengali paket harus > 0.")
    return vals


def build_invoice_payload(
    estimate: dict,
    termin_index: int = 1,
    invoice_number: str = "INV-2026-001",
    client_name: str = "[NAMA_KLIEN]",
    project_title: str = "[JUDUL_PROYEK]",
) -> dict:
    milestones = estimate.get("milestones", [])
    if not milestones:
        raise ValueError("Tidak ada skema termin untuk diekspor ke invoice.")
    idx = max(1, min(termin_index, len(milestones)))
    chosen = milestones[idx - 1]
    return {
        "invoice_number": invoice_number,
        "issue_date": "[YYYY-MM-DD]",
        "due_date": "[YYYY-MM-DD]",
        "status": "UNPAID",
        "currency": estimate.get("currency", "IDR"),
        "accent_color": "#1e40af",
        "from": {
            "name": "[NAMA_FREELANCER / STUDIO]",
            "email": "[EMAIL_ANDA]",
            "phone": "[NO_WA]",
            "address": "[KOTA, INDONESIA]",
        },
        "to": {
            "name": client_name,
            "email": "[EMAIL_KLIEN]",
            "address": "[ALAMAT_KLIEN]",
        },
        "items": [
            {
                "description": f"Termin {chosen['termin']} ({chosen['percent']:g}%) — {project_title}",
                "qty": 1,
                "unit_price": chosen["amount"],
            }
        ],
        "discount_percent": 0,
        "tax_percent": 0,
        "tax_label": "PPN",
        "withholding_tax_percent": 0,
        "withholding_tax_label": "PPh 23",
        "payment_info": {
            "bank": "[NAMA_BANK]",
            "account_number": "[NOMOR_REKENING]",
            "account_name": "[ATAS_NAMA]",
        },
        "notes": "Mohon sertakan nomor invoice pada berita transfer.",
    }


def calculate_estimate(
    rate: float,
    items: list[tuple[str, float]],
    buffer_pct: float = 20.0,
    rush_pct: float = 0.0,
    tax_pct: float = 0.0,
    discount_pct: float = 0.0,
    pph23_pct: float = 0.0,
    split: list[float] | None = None,
    currency: str = "IDR",
    include_tiers: bool = False,
    tier_multipliers: list[float] | None = None,
    round_step: int = 1,
) -> dict:
    if rate < 0:
        raise ValueError("Tarif per jam tidak boleh negatif.")
    if buffer_pct < 0 or rush_pct < 0 or tax_pct < 0 or discount_pct < 0 or pph23_pct < 0:
        raise ValueError("Persentase buffer/rush/tax/discount/pph23 tidak boleh negatif.")
    if discount_pct >= 100 or pph23_pct >= 100:
        raise ValueError("Diskon dan PPh 23 harus kurang dari 100%.")

    split = split or [50.0, 50.0]

    items_detail = []
    total_hours = 0.0
    subtotal = 0.0
    for name, hours in items:
        cost = hours * rate
        total_hours += hours
        subtotal += cost
        items_detail.append({"name": name, "hours": hours, "cost": round(cost)})

    buffer_amount = subtotal * (buffer_pct / 100.0)
    rush_amount = (subtotal + buffer_amount) * (rush_pct / 100.0)
    base_before_discount = subtotal + buffer_amount + rush_amount
    discount_amount = base_before_discount * (discount_pct / 100.0)
    pre_tax_total = base_before_discount - discount_amount
    tax_amount = pre_tax_total * (tax_pct / 100.0)
    pph23_amount = pre_tax_total * (pph23_pct / 100.0)
    grand_total = round_price(pre_tax_total + tax_amount - pph23_amount, round_step)

    result = {
        "currency": currency.upper(),
        "rate_per_hour": round(rate),
        "total_hours": total_hours,
        "items": items_detail,
        "subtotal": round(subtotal),
        "buffer_percent": buffer_pct,
        "buffer_amount": round(buffer_amount),
        "rush_percent": rush_pct,
        "rush_amount": round(rush_amount),
        "discount_percent": discount_pct,
        "discount_amount": round(discount_amount),
        "tax_percent": tax_pct,
        "tax_amount": round(tax_amount),
        "pph23_percent": pph23_pct,
        "pph23_amount": round(pph23_amount),
        "grand_total": grand_total,
        "milestones": compute_milestones(grand_total, split),
    }

    if include_tiers:
        mults = tier_multipliers or [0.80, 1.00, 1.35]
        tier_defs = [
            ("Starter (Essential)", mults[0], "Scope inti paling ramping untuk kebutuhan dasar."),
            ("Pro (Recommended)", mults[1], "Solusi lengkap sesuai brief utama & target bisnis."),
            ("Premium (Growth)", mults[2], "Solusi lengkap + optimasi lanjutan & dukungan prioritas."),
        ]
        result["tiers"] = [
            {
                "name": label,
                "multiplier": mult,
                "total": round_price(grand_total * mult, round_step),
                "description": desc,
            }
            for label, mult, desc in tier_defs
        ]

    return result


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Hitung estimasi biaya proyek freelancer, buffer risiko, paket 3-tier, dan termin."
    )
    parser.add_argument("--rate", type=float, required=True, help="Tarif per jam.")
    parser.add_argument(
        "--item",
        action="append",
        required=True,
        type=parse_item,
        help="Daftar tugas dengan format 'Nama Tugas:Jam' (bisa diulang).",
    )
    parser.add_argument("--buffer", type=float, default=20.0, help="Buffer risiko dalam persen (default: 20).")
    parser.add_argument("--rush", type=float, default=0.0, help="Biaya mendesak/rush fee dalam persen (default: 0).")
    parser.add_argument("--discount", type=float, default=0.0, help="Diskon dalam persen (default: 0).")
    parser.add_argument("--tax", type=float, default=0.0, help="Pajak tambahan/PPN dalam persen (default: 0).")
    parser.add_argument("--pph23", type=float, default=0.0, help="Potongan PPh 23 dalam persen (default: 0).")
    parser.add_argument("--split", type=parse_split, default=[50.0, 50.0], help="Persentase termin dipisah koma (default: 50,50).")
    parser.add_argument("--currency", type=str, default="IDR", help="Kode mata uang (default: IDR).")
    parser.add_argument("--tiers", action="store_true", help="Tampilkan rekomendasi paket 3-tier (Starter/Pro/Premium).")
    parser.add_argument(
        "--tier-multipliers",
        type=parse_tier_multipliers,
        default=[0.80, 1.00, 1.35],
        help="Pengali 3-tier kustom dipisah koma (default: 0.8,1.0,1.35).",
    )
    parser.add_argument("--round-to", type=int, default=1, help="Bulatkan total ke kelipatan tertentu (mis. 50000).")
    parser.add_argument("--save-invoice", type=str, default="", help="Simpan draft JSON invoice Termin 1 ke path file.")
    parser.add_argument("--json", action="store_true", help="Tampilkan output dalam format JSON.")

    args = parser.parse_args()

    try:
        result = calculate_estimate(
            rate=args.rate,
            items=args.item,
            buffer_pct=args.buffer,
            rush_pct=args.rush,
            tax_pct=args.tax,
            discount_pct=args.discount,
            pph23_pct=args.pph23,
            split=args.split,
            currency=args.currency,
            include_tiers=args.tiers,
            tier_multipliers=args.tier_multipliers,
            round_step=args.round_to,
        )
        if args.save_invoice:
            from pathlib import Path
            payload = build_invoice_payload(result, termin_index=1)
            Path(args.save_invoice).write_text(
                json.dumps(payload, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    cur = result["currency"]
    print("=== Ringkasan Estimasi Proyek ===")
    print(f"Tarif dasar : {format_currency(result['rate_per_hour'], cur)} / jam")
    print(f"Total jam   : {result['total_hours']:g} jam\n")
    print("Rincian Item:")
    for item in result["items"]:
        print(f"- {item['name']} ({item['hours']:g} jam): {format_currency(item['cost'], cur)}")

    print("\nKalkulasi:")
    print(f"- Subtotal                 : {format_currency(result['subtotal'], cur)}")
    print(f"- Buffer risiko ({result['buffer_percent']:g}%)     : {format_currency(result['buffer_amount'], cur)}")
    if result["rush_percent"]:
        print(f"- Rush fee ({result['rush_percent']:g}%)          : {format_currency(result['rush_amount'], cur)}")
    if result["discount_percent"]:
        print(f"- Diskon ({result['discount_percent']:g}%)            : -{format_currency(result['discount_amount'], cur)}")
    if result["tax_percent"]:
        print(f"- Pajak / PPN ({result['tax_percent']:g}%)      : {format_currency(result['tax_amount'], cur)}")
    if result["pph23_percent"]:
        print(f"- Potongan PPh 23 ({result['pph23_percent']:g}%)  : -{format_currency(result['pph23_amount'], cur)}")
    print(f"- TOTAL INVESTASI          : {format_currency(result['grand_total'], cur)}")
    if args.save_invoice:
        print(f"\nDraft invoice Termin 1 disimpan ke: {args.save_invoice}")

    print("\nSkema Termin:")
    for m in result["milestones"]:
        print(f"- Termin {m['termin']} ({m['percent']:g}%): {format_currency(m['amount'], cur)}")

    if "tiers" in result:
        print("\nOpsi Paket (3-Tier):")
        for tier in result["tiers"]:
            print(f"- {tier['name']}: {format_currency(tier['total'], cur)} — {tier['description']}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
