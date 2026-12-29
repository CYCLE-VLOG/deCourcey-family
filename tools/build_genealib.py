#!/usr/bin/env python3
"""Rebuild the Genealib exports the landing page links to.

  tools/out/family.ged  (from archive JSON, via export_gedcom.py)
      -> ../genealib-tree.html   single-file offline Genealib viewer (Advanced tree explorer)
      -> ../family-book.pdf      paginated book of biographies + alphabetical index (A4)
      -> ../family-wallchart.pdf A3 wall chart: direct line + descendants, kinship labels

Run after any change to explorer-data.json / FamilyArchive data:
    python3 tools/build_genealib.py
"""
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
LANDING = TOOLS.parent
GED = TOOLS / "out" / "family.ged"
TREE_HTML = LANDING / "genealib-tree.html"
BOOK_PDF = LANDING / "family-book.pdf"
WALLCHART_PDF = LANDING / "family-wallchart.pdf"
GEN = TOOLS / ".venv-genealib" / "bin" / "genealib"

# Center of the wall chart: the reference person (George Phillip de Courcey).
WALLCHART_FOCUS = "George Phillip de Courcey"


def run(args):
    subprocess.run(args, check=True)


def main():
    run([sys.executable, str(TOOLS / "export_gedcom.py"), "-o", str(GED)])
    run([str(GEN), "tree", str(GED), "-o", str(TREE_HTML)])
    if TREE_HTML.is_file():
        t_html = TREE_HTML.read_text(encoding="utf-8")
        inject = '<meta name="color-scheme" content="light">\n<meta name="robots" content="noindex, nofollow">\n<style>:root{color-scheme:only light}</style>\n'
        if 'name="robots"' not in t_html and "</head>" in t_html:
            TREE_HTML.write_text(t_html.replace("</head>", inject + "</head>", 1), encoding="utf-8")
    run([str(GEN), "tree", str(GED), "--print-mode", "book", "-o", str(BOOK_PDF)])
    run([
        str(GEN), "tree", str(GED),
        "--focus", WALLCHART_FOCUS, "--scope", "direct",
        "--print-mode", "diagram", "--paper", "a3", "--all-relationships",
        "-o", str(WALLCHART_PDF),
    ])
    for f in (TREE_HTML, BOOK_PDF, WALLCHART_PDF):
        if not f.is_file():
            raise SystemExit(f"genealib did not write {f}")
        print(f"export ready: {f} ({f.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
