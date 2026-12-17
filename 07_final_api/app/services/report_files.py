import re
from io import BytesIO

from docx import Document
from fastapi.responses import Response
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference

INVALID_XML = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")


def report_file(format, filename, title, columns, rows, *, progress_chart=False):
    output = BytesIO()
    title = INVALID_XML.sub(" ", title)
    rows = [
        tuple(
            INVALID_XML.sub(" ", value) if isinstance(value, str) else value
            for value in row
        )
        for row in rows
    ]
    if format == "docx":
        document = Document()
        document.add_heading(title, 0)
        table = document.add_table(rows=0, cols=len(columns), style="Table Grid")
        for row in (columns, *rows):
            for cell, value in zip(table.add_row().cells, row, strict=True):
                cell.text = str(value)
        document.save(output)
        media_type = (
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )
    else:
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Отчёт"
        sheet.append([title])
        sheet.append(list(columns))
        sheet.freeze_panes = "A3"
        for row in rows:
            sheet.append(list(row))
            # User-entered text must remain text, including values beginning with '='.
            for cell, value in zip(sheet[sheet.max_row], row, strict=True):
                if isinstance(value, str):
                    cell.data_type = "s"
        for column in sheet.columns:
            letter = column[0].column_letter
            sheet.column_dimensions[letter].width = min(
                60, max(14, max(len(str(cell.value or "")) for cell in column) + 2)
            )
        if progress_chart:
            chart = BarChart()
            chart.title = "Выполнение задач по месяцам"
            chart.x_axis.title = "Месяц"
            chart.y_axis.title = "Выполнено, %"
            chart.y_axis.scaling.min = 0
            chart.y_axis.scaling.max = 100
            chart.add_data(
                Reference(sheet, min_col=4, min_row=2, max_row=sheet.max_row),
                titles_from_data=True,
            )
            chart.set_categories(
                Reference(sheet, min_col=1, min_row=3, max_row=sheet.max_row)
            )
            sheet.add_chart(chart, "F2")
        workbook.save(output)
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return Response(
        output.getvalue(),
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}.{format}"',
            "Cache-Control": "no-store",
        },
    )
