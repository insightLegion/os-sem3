"""Render an assignment Markdown file to an A4 PDF in the same academic look as the decks.

Usage from a unit script:  from doc import render; render("assignments/unit2.md")
Markdown extras: tables, fenced code, `<div class="ans">` blocks for solutions, LaTeX-free maths in plain text.
"""
import sys
from pathlib import Path
import markdown

CREDIT = "Course instructor: Prof. Sayani Manna &nbsp;|&nbsp; Prepared by Trideep Sasmal (InsightLegion)"
CSS = """
@page { size: A4; margin: 18mm 16mm 18mm 16mm; }
body { font-family: Arial, 'Liberation Sans', sans-serif; font-size: 10.5pt; line-height: 1.45; color: #111; }
h1 { font-size: 22pt; margin: 0 0 2mm; }
h1 + p { color: #888; margin-top: 0; }
h2 { font-size: 14pt; margin: 7mm 0 2mm; border-bottom: 1px solid #ddd; padding-bottom: 1mm; }
h3 { font-size: 11.5pt; margin: 5mm 0 1.5mm; }
strong { color: #000; }
em { color: #F06E6E; font-style: normal; font-weight: bold; }
code, pre { font-family: 'Courier New', 'Liberation Mono', monospace; font-size: 9.5pt; }
pre { background: #F6F6F6; padding: 3mm 4mm; border: 1px solid #e3e3e3; white-space: pre-wrap; }
table { border-collapse: collapse; margin: 2mm 0 3mm; font-size: 9.5pt; }
th { background: #000; color: #fff; padding: 1.2mm 2.5mm; }
td { border: 1px solid #bbb; padding: 1mm 2.5mm; text-align: center; }
.ans { background: #FDF3F3; border-left: 0; padding: 2mm 4mm; margin: 1mm 0 4mm; border-radius: 2mm; }
.lvl { display: inline-block; font-size: 8pt; font-weight: bold; padding: 0 2mm; border-radius: 1.5mm; background: #D9D9D9; }
.lvl.m { background: #DDE8F4; } .lvl.h { background: #F06E6E; color: #fff; }
h2, h3 { break-after: avoid; } table, .lvl { break-inside: avoid; } pre { break-inside: auto; }
"""


def render(md_path):
    md_path = Path(md_path)
    body = markdown.markdown(md_path.read_text(), extensions=["tables", "fenced_code", "md_in_html"])
    html = f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>"
    from playwright.sync_api import sync_playwright
    out = Path(__file__).resolve().parent.parent / "docs" / "assignments" / (md_path.stem + ".pdf")
    out.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.set_content(html)
        pg.pdf(path=str(out), format="A4", print_background=True, display_header_footer=True,
               header_template="<span></span>",
               footer_template=f"<div style='font-size:7pt;color:#888;width:100%;text-align:center'>{CREDIT}"
                               " &nbsp;|&nbsp; page <span class='pageNumber'></span> of <span class='totalPages'></span></div>",
               margin={"top": "18mm", "bottom": "18mm", "left": "16mm", "right": "16mm"})
        b.close()
    print(f"{out.name} written")
    return out


if __name__ == "__main__":
    render(sys.argv[1])
