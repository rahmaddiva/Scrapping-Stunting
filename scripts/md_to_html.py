"""
Convert a Markdown report to a styled, print-ready HTML file (A4) so it can be
rendered to PDF by a headless Chromium (browser tool -> tab.pdf()).

Usage:  python scripts/md_to_html.py reports/LAPORAN.md [reports/LAPORAN.html]
"""
import sys
from pathlib import Path

import markdown

CSS = """
@page { size: A4; margin: 16mm 14mm 18mm 14mm;
  @bottom-center { content: "Halaman " counter(page) " / " counter(pages); font-size: 9px; color:#888; } }
* { box-sizing: border-box; }
body { font-family: "Segoe UI", Arial, sans-serif; font-size: 10.5px; color: #1f2733;
  line-height: 1.5; margin: 0; }
h1 { font-size: 21px; color: #123a63; border-bottom: 3px solid #2a6bb3; padding-bottom: 6px; margin: 0 0 4px; }
h2 { font-size: 14px; color: #123a63; margin: 18px 0 8px; padding: 5px 8px; background: #eef4fb;
  border-left: 4px solid #2a6bb3; page-break-after: avoid; }
h3 { font-size: 12px; color: #1b4f86; margin: 12px 0 6px; }
p, li { margin: 4px 0; }
strong { color: #0d2a4a; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 14px; font-size: 9px;
  page-break-inside: auto; }
th { background: #2a6bb3; color: #fff; padding: 5px 6px; text-align: left; border: 1px solid #21568f;
  font-weight: 600; }
th code { background: rgba(255,255,255,0.22); color: #ffffff; }
td { padding: 4px 6px; border: 1px solid #cfdae6; vertical-align: top; }
tr:nth-child(even) td { background: #f4f8fc; }
tr { page-break-inside: avoid; }
table tr:last-child td { font-weight: 600; }
code { background: #eef1f4; padding: 1px 4px; border-radius: 3px; font-family: Consolas, monospace;
  font-size: 9px; }
pre { background: #f6f8fa; border: 1px solid #dde3ea; border-radius: 6px; padding: 10px 12px;
  font-family: Consolas, monospace; font-size: 8.6px; line-height: 1.35; white-space: pre;
  overflow-x: auto; page-break-inside: avoid; }
pre code { background: none; padding: 0; font-size: 8.6px; }
blockquote { margin: 8px 0; padding: 6px 12px; border-left: 3px solid #f0b429; background: #fffaf0;
  color: #5a4a1a; font-size: 9.5px; }
hr { border: 0; border-top: 1px solid #dde3ea; margin: 14px 0; }
ul, ol { padding-left: 20px; }
img { max-width: 100%; height: auto; border: 1px solid #dde3ea; border-radius: 6px; margin: 6px 0;
  page-break-inside: avoid; }
p.sumber { font-size: 8.5px; color: #6b7785; font-style: italic; margin: 2px 0 10px;
  border-bottom: 1px solid #e4eaf1; padding-bottom: 8px; }
"""


def convert(md_path: Path, html_path: Path):
    text = md_path.read_text(encoding="utf-8")
    body = markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists", "toc"])
    title = md_path.stem
    # try to use first H1 as <title>
    for line in text.splitlines():
        if line.startswith("# "):
            title = line[2:].strip()
            break
    html = f"""<!doctype html>
<html lang="id"><head><meta charset="utf-8"><title>{title}</title>
<style>{CSS}</style></head>
<body>{body}</body></html>"""
    html_path.write_text(html, encoding="utf-8")
    print(f"Wrote {html_path}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: python scripts/md_to_html.py <input.md> [output.html]")
        raise SystemExit(2)
    src = Path(sys.argv[1]).resolve()
    dst = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else src.with_suffix(".html")
    convert(src, dst)
