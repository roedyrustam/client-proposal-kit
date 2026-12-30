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


class TestClientProposalKit(unittest.TestCase):
    def test_plugin_manifest_valid(self) -> None:
        manifest = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["name"], "client-proposal-kit")

    def test_all_skills_have_frontmatter(self) -> None:
        skills_dir = ROOT / "skills"
        skill_files = sorted(skills_dir.glob("*/SKILL.md"))
        self.assertGreaterEqual(len(skill_files), 5)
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
        }
        out_html = invoice_mod.render_invoice_html(data)
        self.assertNotIn("<script>alert(1)</script>", out_html)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", out_html)


if __name__ == "__main__":
    unittest.main()
