"""One-shot generator for sample documents under ./docs/.

Each file contains a distinct sentinel sentence so retrieval is easy to verify
end-to-end. Re-run with --force to overwrite existing samples.
"""

import argparse
from pathlib import Path

DOCS_DIR = Path(__file__).parent / "docs"

SAMPLES = {
    "sample.txt": (
        "Welcome to the doc-chat demo.\n"
        "The magic word is bumblebee.\n"
        "This text file is a sanity check for the .txt loader path.\n"
    ),
    "sample.docx": (
        "Welcome to the doc-chat demo (Word edition).\n"
        "The secret pass-phrase is artichoke.\n"
        "This document validates the .docx loader path.\n"
    ),
    "sample.pdf": (
        "Welcome to the doc-chat demo (PDF edition).\n"
        "Project Wilkinson's codename is snug.\n"
        "This document validates the .pdf loader path.\n"
    ),
}


def write_txt(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def write_docx(path: Path, text: str) -> None:
    from docx import Document

    doc = Document()
    for line in text.splitlines():
        doc.add_paragraph(line)
    doc.save(path)


def write_pdf(path: Path, text: str) -> None:
    from reportlab.lib.pagesizes import LETTER
    from reportlab.pdfgen import canvas

    c = canvas.Canvas(str(path), pagesize=LETTER)
    width, height = LETTER
    y = height - 72
    for line in text.splitlines():
        c.drawString(72, y, line)
        y -= 18
    c.showPage()
    c.save()


WRITERS = {".txt": write_txt, ".docx": write_docx, ".pdf": write_pdf}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="overwrite existing files")
    args = parser.parse_args()

    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    for name, text in SAMPLES.items():
        path = DOCS_DIR / name
        if path.exists() and not args.force:
            print(f"skip   {path} (exists; pass --force to overwrite)")
            continue
        WRITERS[path.suffix](path, text)
        print(f"wrote  {path}")


if __name__ == "__main__":
    main()
