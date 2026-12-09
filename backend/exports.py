import csv
import re
from io import BytesIO, StringIO
from typing import Literal
from xml.sax.saxutils import escape

from fastapi import APIRouter
from fastapi.responses import Response
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from pydantic import BaseModel, Field, model_validator
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer

router = APIRouter()
ExportFormat = Literal["csv", "pdf", "xlsx"]
Cell = str | int | float | bool | None
ACCENT = "B83232"
CONTROL_CHARACTERS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


class ExportTable(BaseModel):
    heading: str
    headers: list[str] = Field(min_length=1)
    rows: list[list[Cell]] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_width(self):
        if len(set(self.headers)) != len(self.headers):
            raise ValueError("Column names must be distinct within a table")
        if any(len(row) != len(self.headers) for row in self.rows):
            raise ValueError("Every row must match the table's column count")
        return self


class ResultExport(BaseModel):
    title: str
    tables: list[ExportTable] = Field(min_length=1)


def spreadsheet_safe(value: Cell):
    if isinstance(value, str) and (
        value.startswith(("\t", "\r", "\n")) or value.lstrip().startswith(("=", "+", "-", "@"))
    ):
        return "'" + value
    return value


def make_csv(report: ResultExport) -> bytes:
    output = StringIO(newline="")
    writer = csv.writer(output)
    if len(report.tables) == 1:
        table = report.tables[0]
        writer.writerow(map(spreadsheet_safe, table.headers))
        writer.writerows(map(spreadsheet_safe, row) for row in table.rows)
    else:
        headers = list(dict.fromkeys(header for table in report.tables for header in table.headers))
        writer.writerow(["Result section", *map(spreadsheet_safe, headers)])
        for table in report.tables:
            for row in table.rows:
                values = dict(zip(table.headers, row))
                writer.writerow([spreadsheet_safe(table.heading), *(spreadsheet_safe(values.get(header)) for header in headers)])
    return output.getvalue().encode("utf-8-sig")


def make_xlsx(report: ResultExport) -> bytes:
    workbook = Workbook()
    workbook.remove(workbook.active)

    for table in report.tables:
        name = re.sub(r"[\\/*?:\[\]]", " ", CONTROL_CHARACTERS.sub("", table.heading)).strip(" '")
        sheet = workbook.create_sheet(name[:28] or "Results")
        widths = [len(header) for header in table.headers]
        for row_index, row in enumerate([table.headers, *table.rows], start=1):
            for column, value in enumerate(row, start=1):
                if isinstance(value, str):
                    value = CONTROL_CHARACTERS.sub("", value)
                cell = sheet.cell(row=row_index, column=column, value=value)
                if isinstance(value, str):
                    cell.data_type = "s"
                    widths[column - 1] = max(widths[column - 1], max(map(len, value.splitlines()), default=0))
                cell.alignment = Alignment(vertical="top", wrap_text=True)
                if row_index == 1:
                    cell.font = Font(bold=True, color="FFFFFF")
                    cell.fill = PatternFill("solid", fgColor=ACCENT)
        for column, width in enumerate(widths, start=1):
            sheet.column_dimensions[get_column_letter(column)].width = min(max(width + 2, 12), 48)
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions

    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


def make_pdf(report: ResultExport) -> bytes:
    output = BytesIO()
    document = SimpleDocTemplate(
        output, pagesize=landscape(A4), title=report.title,
        leftMargin=30, rightMargin=30, topMargin=28, bottomMargin=28,
    )
    title = ParagraphStyle("Title", fontName="Helvetica-Bold", fontSize=16, leading=20)
    heading = ParagraphStyle("Section", fontName="Helvetica-Bold", fontSize=11, leading=15, keepWithNext=True)
    body = ParagraphStyle("Cell", fontSize=8, leading=10, splitLongWords=True)
    header = ParagraphStyle("Header", parent=body, fontName="Helvetica-Bold", textColor=colors.white)

    def paragraph(value, style):
        text = "" if value is None else str(value)
        return Paragraph(escape(CONTROL_CHARACTERS.sub("", text)).replace("\n", "<br/>"), style)

    story = [paragraph(report.title, title), Spacer(1, 10)]
    for table in report.tables:
        story.append(paragraph(table.heading, heading))
        contents = [[paragraph(label, header) for label in table.headers]]
        contents += [[paragraph(value, body) for value in row] for row in table.rows]

        # Let long text columns use more space while keeping short identifiers readable.
        weights = [
            min(38, max(10, len(label), max(len(str(row[index] or "")) for row in table.rows)))
            for index, label in enumerate(table.headers)
        ]
        widths = [(document.width - 12) * weight / sum(weights) for weight in weights]
        story.append(LongTable(contents, colWidths=widths, repeatRows=1, splitInRow=1, style=[
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#" + ACCENT)),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8F9FA")]),
            ("LINEBELOW", (0, 0), (-1, -1), 0.35, colors.HexColor("#E2E8F0")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(Spacer(1, 12))
    document.build(story)
    return output.getvalue()


FORMATS = {
    "csv": (make_csv, "text/csv; charset=utf-8"),
    "pdf": (make_pdf, "application/pdf"),
    "xlsx": (make_xlsx, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
}


@router.post("/api/exports/{format}")
def export_results(format: ExportFormat, report: ResultExport):
    writer, content_type = FORMATS[format]
    filename = re.sub(r"[^a-z0-9]+", "-", report.title.lower()).strip("-")[:100] or "portfolio-results"
    return Response(
        writer(report),
        media_type=content_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}.{format}"',
            "Cache-Control": "no-store",
        },
    )
