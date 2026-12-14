"""Fill the page numbers in the table of contents.

The ODT writer emits a static, clickable TOC; a static index cannot know its
own page numbers, so they are measured from a rendered PDF and cached in
``docs/figures/report/data/pages.json``.  Run this after any change that moves
content:

    python tools/build_report.py
    python tools/toc_pages.py
    python tools/build_report.py

``toc_pages.py`` does the last two steps itself.  Without ``pages.json`` the
report still builds: the TOC just has no page numbers, and the build prints a
count of the headings that are missing one.

Requires ``pypdf`` (pure Python) and LibreOffice for the PDF step.
"""

from __future__ import annotations

import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

from pypdf import PdfReader

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DOCS = os.path.join(ROOT, "docs")
DATA = os.path.join(DOCS, "figures", "report", "data")

LANG = (sys.argv[1] if len(sys.argv) > 1 else "en").lower()
if LANG not in ("en", "de"):
    raise SystemExit(f"unknown language {LANG!r}; use 'en' or 'de'")

if LANG == "de":
    ODT = os.path.join(DOCS, "PCB_EM_Implementierungsbericht.odt")
    HEADINGS = os.path.join(DATA, "headings_de.json")
    PAGES = os.path.join(DATA, "pages_de.json")
    BUILDER = "build_report_de"
else:
    ODT = os.path.join(DOCS, "PCB_EM_Implementation_Report.odt")
    HEADINGS = os.path.join(DATA, "headings.json")
    PAGES = os.path.join(DATA, "pages.json")
    BUILDER = "build_report"

SOFFICE = os.environ.get(
    "SOFFICE", r"C:\Program Files\LibreOffice\program\soffice.exe")


def _norm(text: str) -> str:
    """Letters and digits only, lower case: survives line breaks and ligatures."""
    return re.sub(r"[^0-9a-z]", "", text.lower())


def _pdf(odt: str, outdir: str) -> str:
    # A separate LibreOffice profile avoids connecting to (or locking) a
    # desktop instance the user already has open.
    profile = tempfile.mkdtemp(prefix="mom2d_lo_")
    uri = pathlib.Path(profile).resolve().as_uri()
    subprocess.run([SOFFICE, f"-env:UserInstallation={uri}", "--headless",
                    "--convert-to", "pdf", "--outdir", outdir, odt],
                   check=True, capture_output=True)
    return os.path.join(outdir, os.path.splitext(os.path.basename(odt))[0] + ".pdf")


def main() -> int:
    if not os.path.exists(HEADINGS):
        print(f"no {os.path.basename(HEADINGS)} — run tools/{BUILDER}.py first")
        return 1

    with open(HEADINGS, encoding="utf-8") as fh:
        labels = json.load(fh)

    tmp = tempfile.mkdtemp(prefix="tocpages")
    try:
        pdf = _pdf(ODT, tmp)
        reader = PdfReader(pdf)
        pages = [_norm(page.extract_text() or "") for page in reader.pages]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    needles = [_norm(label) for label in labels]

    # The TOC pages are the ones that carry a large share of the headings.
    toc = {i for i, text in enumerate(pages)
           if sum(1 for needle in needles if needle in text) >= 8}
    start = max(toc) + 1 if toc else 0

    found: dict[str, int] = {}
    cursor = start
    for label, needle in zip(labels, needles):
        for i in range(cursor, len(pages)):
            if needle in pages[i]:
                found[label] = i + 1
                cursor = i
                break

    # Headings that sit before the TOC (the document-control page).
    for label, needle in zip(labels, needles):
        if label in found:
            continue
        for i in range(0, start):
            if needle in pages[i]:
                found[label] = i + 1
                break

    missing = [label for label in labels if label not in found]
    with open(PAGES, "w", encoding="utf-8") as fh:
        json.dump(found, fh, indent=1, ensure_ascii=False)

    print(f"{len(reader.pages)} pages, {len(found)}/{len(labels)} headings located ({LANG})")
    for label in missing:
        print("  not found:", label)

    # Rebuild so the numbers land in the ODT; then confirm the pagination held.
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    builder = __import__(BUILDER)
    builder.main()

    tmp = tempfile.mkdtemp(prefix="tocpages2")
    try:
        reader2 = PdfReader(_pdf(ODT, tmp))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if len(reader2.pages) != len(reader.pages):
        print(f"warning: page count moved {len(reader.pages)} -> "
              f"{len(reader2.pages)}; run this script again")
        return 1
    print("page count stable:", len(reader2.pages))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
