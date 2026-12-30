#!/usr/bin/env python3
"""Konverter proposal Markdown menjadi HTML siap cetak/simpan ke PDF."""

from __future__ import annotations

import argparse
import html
import json
import re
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


INLINE_RE = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)")


def render_inline(text: str) -> str:
    escaped = html.escape(text)

    def _replace(match: re.Match[str]) -> str:
        token = match.group(0)
        if token.startswith("**") and token.endswith("**"):
            return f"<strong>{token[2:-2]}</strong>"
        if token.startswith("`") and token.endswith("`"):
            return f"<code>{token[1:-1]}</code>"
        if token.startswith("*") and token.endswith("*"):
            return f"<em>{token[1:-1]}</em>"
        return token

    return INLINE_RE.sub(_replace, escaped)


def is_table_separator(line: str) -> bool:
    stripped = line.strip()
    if not stripped.startswith("|"):
        return False
    cells = [c.strip() for c in stripped.strip("|").split("|")]
    return all(bool(re.fullmatch(r":?-{3,}:?", c)) for c in cells)


def parse_table_row(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def markdown_to_html_body(md: str) -> tuple[str, str]:
    lines = md.splitlines()
    out: list[str] = []
    title = "Proposal Proyek"
    i = 0
    in_ul = False
    in_ol = False

    def close_lists() -> None:
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            close_lists()
            i += 1
            continue

        if re.fullmatch(r"-{3,}|\*{3,}", stripped):
            close_lists()
            out.append("<hr />")
            i += 1
            continue

        heading_match = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if heading_match:
            close_lists()
            level = len(heading_match.group(1))
            text = heading_match.group(2).strip()
            if level == 1 and title == "Proposal Proyek":
                title = text
            out.append(f"<h{level}>{render_inline(text)}</h{level}>")
            i += 1
            continue

        # Table block
        if stripped.startswith("|") and i + 1 < len(lines) and is_table_separator(lines[i + 1]):
            close_lists()
            headers = parse_table_row(stripped)
            alignments = []
            for cell in parse_table_row(lines[i + 1]):
                if cell.startswith(":") and cell.endswith(":"):
                    alignments.append("center")
                elif cell.endswith(":"):
                    alignments.append("right")
                else:
                    alignments.append("left")
            out.append("<table><thead><tr>")
            for idx, h in enumerate(headers):
                align = alignments[idx] if idx < len(alignments) else "left"
                out.append(f'<th style="text-align:{align}">{render_inline(h)}</th>')
            out.append("</tr></thead><tbody>")
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                row = parse_table_row(lines[i])
                out.append("<tr>")
                for idx, cell in enumerate(row):
                    align = alignments[idx] if idx < len(alignments) else "left"
                    out.append(f'<td style="text-align:{align}">{render_inline(cell)}</td>')
                out.append("</tr>")
                i += 1
            out.append("</tbody></table>")
            continue

        # Unordered list & task checklist (- [ ] / - [x])
        ul_match = re.match(r"^[-*]\s+(.+)$", stripped)
        if ul_match:
            if in_ol:
                out.append("</ol>")
                in_ol = False
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            item_text = ul_match.group(1)
            cb_match = re.match(r"^\[([ xX])\]\s+(.+)$", item_text)
            if cb_match:
                checked = " checked" if cb_match.group(1).lower() == "x" else ""
                out.append(
                    f'<li class="task-item"><input type="checkbox" disabled{checked} /> '
                    f'{render_inline(cb_match.group(2))}</li>'
                )
            else:
                out.append(f"<li>{render_inline(item_text)}</li>")
            i += 1
            continue

        # Ordered list
        ol_match = re.match(r"^\d+\.\s+(.+)$", stripped)
        if ol_match:
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if not in_ol:
                out.append("<ol>")
                in_ol = True
            out.append(f"<li>{render_inline(ol_match.group(1))}</li>")
            i += 1
            continue

        # Blockquote
        if stripped.startswith(">"):
            close_lists()
            quote_text = stripped.lstrip(">").strip()
            out.append(f"<blockquote><p>{render_inline(quote_text)}</p></blockquote>")
            i += 1
            continue

        close_lists()
        out.append(f"<p>{render_inline(stripped)}</p>")
        i += 1

    close_lists()
    return title, "\n".join(out)


def render_document(
    title: str,
    body_html: str,
    accent: str = "#1e40af",
    subtitle: str = "",
) -> str:
    safe_title = html.escape(title)
    safe_accent = html.escape(accent, quote=True)
    subtitle_html = f'<div class="doc-subtitle">{html.escape(subtitle)}</div>' if subtitle else ""
    return f"""<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{safe_title}</title>
  <style>
    :root {{
      --accent: {safe_accent};
      --text: #1f2937;
      --muted: #6b7280;
      --border: #e5e7eb;
      --surface: #f9fafb;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      color: var(--text);
      background: #f3f4f6;
      margin: 0;
      padding: 32px 16px;
      line-height: 1.6;
    }}
    .page {{
      max-width: 820px;
      margin: 0 auto;
      background: #ffffff;
      padding: 48px 56px;
      border-radius: 12px;
      box-shadow: 0 10px 30px rgba(15, 23, 42, 0.08);
      border-top: 6px solid var(--accent);
    }}
    h1 {{
      font-size: 28px;
      margin: 0 0 20px;
      color: #0f172a;
      letter-spacing: -0.02em;
    }}
    h2 {{
      font-size: 19px;
      margin: 28px 0 12px;
      color: var(--accent);
      border-bottom: 1px solid var(--border);
      padding-bottom: 6px;
    }}
    h3 {{
      font-size: 15px;
      margin: 20px 0 8px;
      color: #111827;
    }}
    p {{ margin: 8px 0 12px; }}
    ul, ol {{ margin: 8px 0 16px; padding-left: 22px; }}
    li {{ margin-bottom: 6px; }}
    li.task-item {{
      list-style: none;
      margin-left: -20px;
      display: flex;
      align-items: flex-start;
      gap: 8px;
    }}
    li.task-item input[type="checkbox"] {{
      margin-top: 4px;
      accent-color: var(--accent);
    }}
    .doc-subtitle {{
      font-size: 13px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--accent);
      margin-bottom: 10px;
    }}
    hr {{
      border: 0;
      border-top: 1px solid var(--border);
      margin: 24px 0;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 14px 0 20px;
      font-size: 14px;
    }}
    th, td {{
      padding: 10px 12px;
      border: 1px solid var(--border);
    }}
    th {{
      background: var(--surface);
      font-weight: 600;
      color: #111827;
    }}
    code {{
      background: #f1f5f9;
      padding: 2px 6px;
      border-radius: 4px;
      font-size: 13px;
    }}
    blockquote {{
      margin: 14px 0;
      padding: 10px 16px;
      background: var(--surface);
      border-left: 4px solid var(--accent);
      color: var(--muted);
    }}
    @media print {{
      body {{ background: #fff; padding: 0; }}
      .page {{ box-shadow: none; border-radius: 0; padding: 24px 32px; max-width: none; }}
    }}
  </style>
</head>
<body>
  <main class="page">
    {subtitle_html}
    {body_html}
  </main>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Render proposal Markdown ke HTML siap cetak/PDF.")
    parser.add_argument("input", type=Path, help="Path file proposal Markdown (.md).")
    parser.add_argument("-o", "--output", type=Path, help="Path file HTML output.")
    parser.add_argument("--accent", type=str, default="", help="Warna aksen hex (default: #1e40af).")
    parser.add_argument("--subtitle", type=str, default="", help="Label header opsional di atas judul dokumen.")
    parser.add_argument("--profile", type=Path, help="Path profile.json untuk warna aksen default.")
    parser.add_argument("--pdf", action="store_true", help="Ekspor otomatis ke PDF menggunakan Chrome/Edge lokal.")
    args = parser.parse_args()

    if not args.input.exists():
        print(f"Error: File tidak ditemukan: {args.input}", file=sys.stderr)
        return 1

    accent = args.accent
    if not accent and args.profile:
        if not args.profile.exists():
            print(f"Error: File profile tidak ditemukan: {args.profile}", file=sys.stderr)
            return 1
        try:
            profile = json.loads(args.profile.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        accent = str(profile.get("accent_color", ""))
    accent = accent or "#1e40af"

    md_text = args.input.read_text(encoding="utf-8")
    title, body_html = markdown_to_html_body(md_text)
    full_html = render_document(title, body_html, accent=accent, subtitle=args.subtitle)

    output_path = args.output or args.input.with_suffix(".html")
    output_path.write_text(full_html, encoding="utf-8")
    print(f"Proposal HTML berhasil dibuat: {output_path}")

    if args.pdf:
        pdf_path = output_path.with_suffix(".pdf")
        if export_html_to_pdf(output_path, pdf_path):
            print(f"Proposal PDF berhasil dibuat: {pdf_path}")
        else:
            print(
                "Peringatan: Chrome/Edge tidak ditemukan atau gagal mengekspor PDF. "
                "Buka file HTML lalu gunakan Ctrl/Cmd + P -> Save as PDF.",
                file=sys.stderr,
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
