"""Export the evidence ledger to a readable draft PDF."""

from html import escape
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "REPORT.md"
DEST = ROOT / "outputs" / "DevOps-final-report-draft.pdf"


def plain(value: str) -> str:
    return escape(value.replace("`", "").replace("**", ""))


def main() -> None:
    DEST.parent.mkdir(exist_ok=True)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="ReportTitle", parent=styles["Title"], fontSize=18, leading=22, spaceAfter=12))
    styles.add(ParagraphStyle(name="ReportBody", parent=styles["BodyText"], fontSize=9, leading=13, spaceAfter=6))
    styles.add(ParagraphStyle(name="ReportCell", parent=styles["BodyText"], fontSize=7, leading=10))
    styles.add(ParagraphStyle(name="ReportFooter", parent=styles["Normal"], alignment=TA_CENTER, fontSize=8))
    flow = []
    table_rows = []

    def flush_table() -> None:
        if not table_rows:
            return
        rows = [[Paragraph(plain(cell), styles["ReportCell"]) for cell in row] for row in table_rows]
        table = Table(rows, colWidths=[36 * mm, 38 * mm, 98 * mm], repeatRows=1, hAlign="LEFT")
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e6edf2")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LINEBELOW", (0, 0), (-1, 0), 0.6, colors.HexColor("#607080")),
                    ("GRID", (0, 1), (-1, -1), 0.2, colors.HexColor("#ccd4d8")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        flow.append(table)
        flow.append(Spacer(1, 8))
        table_rows.clear()

    for line in SOURCE.read_text(encoding="utf-8").splitlines():
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if not all(set(c) <= {"-", ":", " "} for c in cells):
                table_rows.append(cells)
            continue
        flush_table()
        if not line.strip():
            continue
        if line.startswith("# "):
            flow.append(Paragraph(plain(line[2:]), styles["ReportTitle"]))
            flow.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#34566b")))
        elif line.startswith("## "):
            flow.append(Spacer(1, 7))
            flow.append(Paragraph(plain(line[3:]), styles["Heading2"]))
        else:
            flow.append(Paragraph(plain(line), styles["ReportBody"]))
    flush_table()

    doc = SimpleDocTemplate(
        str(DEST),
        pagesize=(210 * mm, 297 * mm),
        leftMargin=19 * mm,
        rightMargin=19 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )
    doc.build(flow)
    print(DEST)


if __name__ == "__main__":
    main()
