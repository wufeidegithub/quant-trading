"""模拟盘记录表共用的样式与辅助函数。"""

from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

HDR_FILL = PatternFill("solid", fgColor="1F3864")
HDR_FONT = Font(name="Microsoft YaHei", size=10, bold=True, color="FFFFFF")
BODY_FONT = Font(name="Microsoft YaHei", size=10)
TITLE_FONT = Font(name="Microsoft YaHei", size=13, bold=True, color="1F3864")
NOTE_FONT = Font(name="Microsoft YaHei", size=9, color="808080")
SEC_FONT = Font(name="Microsoft YaHei", size=10, bold=True, color="1F3864")
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def write_header_row(
    ws: Worksheet,
    headers: list[str],
    widths: list[int],
    row: int = 1,
    height: int = 30,
) -> None:
    """写表头行：深蓝底白字、居中换行、加边框，并按 widths 设置列宽。"""
    for i, h in enumerate(headers, 1):
        c = ws.cell(row=row, column=i, value=h)
        c.fill = HDR_FILL
        c.font = HDR_FONT
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BORDER
        ws.column_dimensions[get_column_letter(i)].width = widths[i - 1]
    ws.row_dimensions[row].height = height