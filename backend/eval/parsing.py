"""Compare PDF text extractors on 20 awkward generated PDFs with known content.

Usage (from backend/): .venv/bin/python eval/parsing.py <output-dir>

A fact counts as recovered when its words appear together and in order, which is what
retrieval and the model need (a table row split into columns does not count).
"""
import csv
import re
import sys
import tempfile
import time
from pathlib import Path

import pdfplumber
from PIL import Image, ImageDraw
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfgen import canvas
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, Paragraph,
                                SimpleDocTemplate, Table, TableStyle)

W, H = A4
STYLE = getSampleStyleSheet()["BodyText"]
S1 = "Full-time employees receive 27 working days of annual leave."
S2 = "Expense claims must be submitted within 30 days of purchase."
S3 = "Supplier invoices are paid 45 days after receipt."
S4 = "Damaged goods are reported within 24 hours."
ROWS = [["Band", "Minimum", "Maximum"], ["Officer", "12,000", "17,000"],
        ["Senior", "17,500", "24,000"], ["Manager", "26,000", "38,000"]]
ROW_FACTS = [" ".join(r) for r in ROWS[1:]]


def lines(c, texts, x=60, y=H - 80, size=11, lead=18, font="Helvetica"):
    c.setFont(font, size)
    for i, t in enumerate(texts):
        c.drawString(x, y - i * lead, t)


def draw(fn):
    def make(path):
        c = canvas.Canvas(str(path), pagesize=A4)
        fn(c)
        c.save()
    return make


def flow(story, columns=1):
    def make(path):
        if columns == 1:
            SimpleDocTemplate(str(path), pagesize=A4).build(story)
            return
        width = (W - 120) / 2
        frames = [Frame(50 + i * (width + 20), 60, width, H - 120) for i in range(2)]
        doc = BaseDocTemplate(str(path), pagesize=A4)
        doc.addPageTemplates([PageTemplate(frames=frames)])
        doc.build(story)
    return make


def table(grid):
    style = [("GRID", (0, 0), (-1, -1), 0.5, colors.black)] if grid else []
    return flow([Table(ROWS, style=TableStyle(style), colWidths=[150, 150, 150])])


def two_column_manual(c):
    # Written row by row across both columns, as some exporters do.
    c.setFont("Helvetica", 9)
    left = ["Full-time employees receive", "27 working days of annual leave."]
    right = ["Expense claims must be submitted", "within 30 days of purchase."]
    for i, (a, b) in enumerate(zip(left, right)):
        c.drawString(40, H - 80 - i * 14, a)
        c.drawString(320, H - 80 - i * 14, b)


def header_footer(c):
    for page, text in enumerate([S1, S2, S3], 1):
        lines(c, ["ACME Trading - Internal"], y=H - 30, size=8)
        lines(c, [text])
        lines(c, [f"Page {page} of 3"], y=30, size=8)
        c.showPage()


def rotated(c):
    c.saveState()
    c.translate(100, 100)
    c.rotate(90)
    lines(c, [S1, S2], x=0, y=0)
    c.restoreState()


def sidebar(c):
    lines(c, [S1, S2, S3], x=200)
    lines(c, ["Contacts", "HR ext 100", "IT ext 200"], x=40)


def letter_spaced(c):
    t = c.beginText(60, H - 80)
    t.setFont("Helvetica", 11)
    t.setCharSpace(2.5)
    t.textLine(S1)
    t.textLine(S2)
    c.drawText(t)


def watermark(c):
    c.saveState()
    c.setFillGray(0.85)
    c.translate(W / 2, H / 2)
    c.rotate(45)
    c.setFont("Helvetica-Bold", 60)
    c.drawCentredString(0, 0, "CONFIDENTIAL")
    c.restoreState()
    lines(c, [S1, S2, S3, S4], y=H / 2 + 30)


def positioned_words(c):
    # Each word placed on its own, with no space characters in the file.
    c.setFont("Helvetica", 11)
    x = 60
    for word in S1.split():
        c.drawString(x, H - 80, word)
        x += c.stringWidth(word, "Helvetica", 11) + 4


def out_of_order(c):
    for y, text in [(H - 116, S3), (H - 80, S1), (H - 98, S2)]:
        lines(c, [text], y=y)


def form(c):
    for i, (k, v) in enumerate([("Employee", "Sara Khan"), ("Department", "Finance"), ("Grade", "Senior")]):
        lines(c, [k + ":"], y=H - 80 - i * 20)
        lines(c, [v], x=300, y=H - 80 - i * 20)


def scanned(path):
    image = Image.new("RGB", (1240, 1754), "white")
    ImageDraw.Draw(image).text((100, 100), S1, fill="black")
    image.save(path, "PDF")


def hyphenated(c):
    lines(c, ["Full-time employees receive 27 working days of an-", "nual leave."])


LONG = " ".join([S1, S2, S3, S4])
CASES = {
    "plain": (draw(lambda c: lines(c, [S1, S2])), [S1, S2]),
    "wrapped_paragraph": (flow([Paragraph(LONG, STYLE)]), [S1, S2, S3, S4]),
    "two_columns_flow": (flow([Paragraph(LONG, STYLE) for _ in range(30)], columns=2), [S1, S4]),
    "two_columns_interleaved": (draw(two_column_manual), [S1, S2]),
    "table_grid": (table(True), ROW_FACTS),
    "table_borderless": (table(False), ROW_FACTS),
    "header_footer_multipage": (draw(header_footer), [S1, S2, S3]),
    "rotated_text": (draw(rotated), [S1, S2]),
    "small_font": (draw(lambda c: lines(c, [S1, S2], size=4, lead=6)), [S1, S2]),
    "serif_font": (draw(lambda c: lines(c, [S1, S2], font="Times-Italic")), [S1, S2]),
    "sidebar": (draw(sidebar), [S1, S2, S3]),
    "letter_spaced": (draw(letter_spaced), [S1, S2]),
    "watermark": (draw(watermark), [S1, S2, S3, S4]),
    "positioned_words": (draw(positioned_words), [S1]),
    "out_of_order": (draw(out_of_order), [f"{S1} {S2} {S3}"]),
    "form_fields": (draw(form), ["Employee: Sara Khan", "Department: Finance", "Grade: Senior"]),
    "bullets": (flow([Paragraph(t, STYLE, bulletText="•") for t in (S1, S2, S3)]), [S1, S2, S3]),
    "hyphenated_break": (draw(hyphenated), [S1]),
    "long_document": (flow([Paragraph(f"Section {i}. {LONG}", STYLE) for i in range(120)]), ["Section 119.", S4]),
    "scanned_image": (scanned, [S1]),
}


def pypdf_text(path):
    return "\n".join(p.extract_text() or "" for p in PdfReader(str(path)).pages)


def plumber_text(path):
    with pdfplumber.open(str(path)) as pdf:
        return "\n".join(p.extract_text() or "" for p in pdf.pages)


def norm(text):
    return re.sub(r"\s+", " ", text).strip()


def main(out):
    assert len(CASES) == 20
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    extractors = {"pypdf": pypdf_text, "pdfplumber": plumber_text}
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for case, (make, facts) in CASES.items():
            path = Path(tmp) / f"{case}.pdf"
            make(path)
            row = {"case": case, "facts": len(facts)}
            for name, extract in extractors.items():
                start = time.perf_counter()
                text = norm(extract(path))
                row[f"{name}_seconds"] = round(time.perf_counter() - start, 3)
                row[name] = sum(norm(f) in text for f in facts)
            rows.append(row)
    with open(out / "parsing.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    table_ = ["| Case | Facts | pypdf | pdfplumber |", "|---|---|---|---|"]
    table_ += [f"| {r['case']} | {r['facts']} | {r['pypdf']} | {r['pdfplumber']} |" for r in rows]
    total = sum(r["facts"] for r in rows)
    for name in extractors:
        table_.append(f"\n{name}: {sum(r[name] for r in rows)}/{total} facts, "
                      f"{sum(r[name] == r['facts'] for r in rows)}/20 files complete, "
                      f"{sum(r[name + '_seconds'] for r in rows):.2f} s")
    (out / "parsing.md").write_text("\n".join(table_) + "\n", encoding="utf-8")
    print("\n".join(table_))


if __name__ == "__main__":
    main(sys.argv[1])
