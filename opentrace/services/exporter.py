import csv
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

def export_csv(records, path):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["Название", "Описание", "Источник", "URL", "Оценка"])
        for r in records:
            writer.writerow([r.name, r.description, r.source, r.source_url, r.score])

def export_pdf(records, path):
    font, bold = "Helvetica", "Helvetica-Bold"
    arial = Path("C:/Windows/Fonts/arial.ttf")  # кириллица
    if arial.exists():
        pdfmetrics.registerFont(TTFont("Arial", str(arial)))
        font = bold = "Arial"
    c = canvas.Canvas(str(path), pagesize=A4)
    width, height = A4
    y = height - 50
    c.setFont(bold, 16); c.drawString(40, y, "OPENTRACE — отчет")
    y -= 30
    c.setFont(font, 9)
    c.drawString(40, y, "Примечание: результаты требуют независимой проверки.")
    y -= 28
    for r in records:
        lines = [f"{r.name} | score: {r.score:.1f}", f"Source: {r.source}", r.source_url[:100], r.description[:140]]
        for line in lines:
            if y < 55:
                c.showPage(); y = height - 50; c.setFont(font, 9)
            c.drawString(40, y, line if font == "Arial" else line.encode("latin-1", "replace").decode("latin-1"))
            y -= 13
        y -= 8
    c.save()
