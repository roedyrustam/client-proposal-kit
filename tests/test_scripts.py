#!/usr/bin/env python3
"""Unit test untuk seluruh skrip utilitas di client-proposal-kit."""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_module(name: str, rel_path: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel_path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


calc_mod = load_module("calc_estimate", "skills/estimate-pricing/scripts/calc_estimate.py")
proposal_mod = load_module("render_proposal_html", "skills/generate-proposal/scripts/render_proposal_html.py")
invoice_mod = load_module("render_invoice", "skills/generate-invoice/scripts/render_invoice.py")
tracker_mod = load_module("tracker", "scripts/tracker.py")


class TestClientProposalKit(unittest.TestCase):
    def test_plugin_manifest_valid(self) -> None:
        manifest = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["name"], "client-proposal-kit")

    def test_all_skills_have_frontmatter(self) -> None:
        skills_dir = ROOT / "skills"
        skill_files = sorted(skills_dir.glob("*/SKILL.md"))
        self.assertGreaterEqual(len(skill_files), 7)
        for sf in skill_files:
            content = sf.read_text(encoding="utf-8")
            self.assertTrue(content.startswith("---\n"), f"{sf} missing YAML frontmatter")
            self.assertIn("name:", content)
            self.assertIn("description:", content)

    def test_calc_estimate_basic_and_tiers(self) -> None:
        res = calc_mod.calculate_estimate(
            rate=150000,
            items=[("Riset", 8), ("Desain", 20), ("Dev", 24)],
            buffer_pct=20,
            rush_pct=0,
            discount_pct=0,
            tax_pct=0,
            split=[40, 30, 30],
            include_tiers=True,
        )
        self.assertEqual(res["total_hours"], 52)
        self.assertEqual(res["subtotal"], 7800000)
        self.assertEqual(res["buffer_amount"], 1560000)
        self.assertEqual(res["grand_total"], 9360000)
        self.assertEqual(sum(m["amount"] for m in res["milestones"]), res["grand_total"])
        self.assertEqual(len(res["tiers"]), 3)
        self.assertLess(res["tiers"][0]["total"], res["tiers"][1]["total"])
        self.assertLess(res["tiers"][1]["total"], res["tiers"][2]["total"])

    def test_calc_estimate_discount_rush_tax_rounding(self) -> None:
        res = calc_mod.calculate_estimate(
            rate=100000,
            items=[("Task", 10)],
            buffer_pct=10,
            rush_pct=20,
            discount_pct=10,
            tax_pct=11,
            split=[50, 50],
            round_step=50000,
        )
        self.assertEqual(res["grand_total"] % 50000, 0)
        self.assertEqual(sum(m["amount"] for m in res["milestones"]), res["grand_total"])

    def test_calc_estimate_rejects_bad_split(self) -> None:
        with self.assertRaises(Exception):
            calc_mod.parse_split("50,40")

    def test_render_proposal_html(self) -> None:
        template_path = ROOT / "skills/generate-proposal/resources/proposal-template.md"
        md = template_path.read_text(encoding="utf-8")
        title, body = proposal_mod.markdown_to_html_body(md)
        doc = proposal_mod.render_document(title, body)
        self.assertIn("<table>", doc)
        self.assertIn("<h1>", doc)
        self.assertIn("Proposal Proyek", doc)
        self.assertNotIn("<script>", doc)

    def test_render_invoice_html_from_example(self) -> None:
        example_path = ROOT / "skills/generate-invoice/resources/invoice-example.json"
        data = json.loads(example_path.read_text(encoding="utf-8"))
        out_html = invoice_mod.render_invoice_html(data)
        self.assertIn("INV-2026-001", out_html)
        self.assertIn("Rp4.680.000", out_html)
        self.assertIn("UNPAID", out_html)

    def test_render_invoice_escapes_html(self) -> None:
        data = {
            "invoice_number": "INV-<XSS>",
            "items": [{"description": "<b>Test</b>", "qty": 1, "unit_price": 100000}],
            "notes": "<script>alert(1)</script>",
            "payment_info": {"payment_url": "javascript:alert(1)"},
        }
        out_html = invoice_mod.render_invoice_html(data)
        self.assertNotIn("<script>alert(1)</script>", out_html)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", out_html)
        self.assertNotIn('href="javascript:', out_html)

    def test_render_invoice_pph23_terbilang_and_overdue(self) -> None:
        data = {
            "invoice_number": "INV-2026-002",
            "status": "OVERDUE",
            "currency": "IDR",
            "items": [{"description": "Jasa Konsultasi", "qty": 1, "unit_price": 1000000}],
            "tax_percent": 11,
            "withholding_tax_percent": 2,
            "payment_info": {
                "bank": "BCA",
                "qris_note": "Scan QRIS di lampiran",
                "payment_url": "https://pay.example.com/inv-002",
            },
        }
        out_html = invoice_mod.render_invoice_html(data)
        self.assertIn("OVERDUE", out_html)
        self.assertIn("PPN (11%)", out_html)
        self.assertIn("Potongan PPh 23 (2%)", out_html)
        self.assertIn("Rp1.090.000", out_html)
        self.assertIn("Satu Juta Sembilan Puluh Ribu Rupiah", out_html)
        self.assertIn("https://pay.example.com/inv-002", out_html)
        self.assertIn("Scan QRIS di lampiran", out_html)

    def test_calc_estimate_pph23_custom_tiers_and_invoice_payload(self) -> None:
        res = calc_mod.calculate_estimate(
            rate=100000,
            items=[("Dev", 10)],
            buffer_pct=0,
            tax_pct=11,
            pph23_pct=2,
            split=[50, 50],
            include_tiers=True,
            tier_multipliers=[0.75, 1.0, 1.5],
        )
        self.assertEqual(res["tax_amount"], 110000)
        self.assertEqual(res["pph23_amount"], 20000)
        self.assertEqual(res["grand_total"], 1090000)
        self.assertEqual(res["tiers"][0]["total"], 817500)
        self.assertEqual(res["tiers"][2]["total"], 1635000)
        payload = calc_mod.build_invoice_payload(res, termin_index=1, client_name="PT Uji", project_title="API")
        self.assertEqual(payload["to"]["name"], "PT Uji")
        self.assertEqual(payload["items"][0]["unit_price"], 545000)

    def test_render_proposal_checklist_and_subtitle(self) -> None:
        cr_path = ROOT / "skills/change-request/resources/change-request-template.md"
        md = cr_path.read_text(encoding="utf-8")
        title, body = proposal_mod.markdown_to_html_body(md)
        doc = proposal_mod.render_document(title, body, subtitle="Dokumen Adendum")
        self.assertIn('class="task-item"', doc)
        self.assertIn('type="checkbox"', doc)
        self.assertIn("Dokumen Adendum", doc)

    def test_apply_profile_and_bast_template(self) -> None:
        profile = json.loads((ROOT / "profile.example.json").read_text(encoding="utf-8"))
        profile["name"] = "Studio Uji"
        profile["npwp"] = "01.234.567.8-901.000"
        profile["payment_info"]["account_number"] = "9876543210"

        merged = invoice_mod.apply_profile(
            {
                "invoice_number": "INV-2026-003",
                "items": [{"description": "Retainer", "qty": 1, "unit_price": 2500000}],
            },
            profile,
        )
        out_html = invoice_mod.render_invoice_html(merged)
        self.assertIn("Studio Uji", out_html)
        self.assertIn("01.234.567.8-901.000", out_html)
        self.assertIn("9876543210", out_html)

        bast_md = (ROOT / "skills/project-handover/resources/bast-template.md").read_text(encoding="utf-8")
        title, body = proposal_mod.markdown_to_html_body(bast_md)
        bast_html = proposal_mod.render_document(title, body, subtitle="Berita Acara Serah Terima")
        self.assertIn("checked", bast_html)
        self.assertIn("Berita Acara Serah Terima", bast_html)

    def test_invoice_english_mode_and_tracker(self) -> None:
        data_en = {
            "invoice_number": "INV-EN-001",
            "status": "PAID",
            "currency": "USD",
            "issue_date": "2026-12-30",
            "due_date": "2027-01-13",
            "to": {"name": "Acme Corp"},
            "items": [{"description": "UI Audit", "qty": 1, "unit_price": 1200}],
        }
        out_en = invoice_mod.render_invoice_html(data_en, lang="en")
        self.assertIn("Bill To", out_en)
        self.assertIn("Total Due", out_en)
        self.assertIn("USD 1.200", out_en)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            (tmp_path / "inv1.json").write_text(json.dumps(data_en), encoding="utf-8")
            (tmp_path / "inv2.json").write_text(
                json.dumps({
                    "invoice_number": "INV-ID-002",
                    "status": "OVERDUE",
                    "currency": "IDR",
                    "to": {"name": "PT Maju"},
                    "items": [{"description": "Web", "qty": 1, "unit_price": 3000000}],
                }),
                encoding="utf-8",
            )
            summary = tracker_mod.summarize_invoices(tmp_path)
            self.assertEqual(summary["count"], 2)
            self.assertEqual(summary["totals_by_currency"]["USD"]["PAID"], 1200)
            self.assertEqual(summary["totals_by_currency"]["IDR"]["OVERDUE"], 3000000)
            html_out = tracker_mod.render_tracker_html(summary)
            self.assertIn("Acme Corp", html_out)
            self.assertIn("PT Maju", html_out)
            self.assertIn("Rp3.000.000", html_out)


if __name__ == "__main__":
    unittest.main()
