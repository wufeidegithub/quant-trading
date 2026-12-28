"""生成《做T模拟盘记录表》工作簿。

三个子表：
- 记录表：每笔 T 的买卖价、数量、费用、净盈亏（公式自动计算），预置 100 行
- 汇总：自动统计次数、胜率、累计净盈亏，并给出“停 / 继续”判定
- 规则（先读）：开第一笔前要读的 10 条规则与费用测算
"""

import datetime as dt

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

from .common import (
    BODY_FONT,
    BORDER,
    HDR_FILL,
    HDR_FONT,
    NOTE_FONT,
    TITLE_FONT,
    write_header_row,
)

PREPAID_ROWS = 100
LAST = PREPAID_ROWS + 1

HEADERS = [
    "序号", "日期", "标的（代码/名称）", "正T/反T", "买入价（元）", "卖出价（元）",
    "数量（份）", "价差（元/份）", "价差率", "毛利（元）", "手续费（元）",
    "净盈亏（元）", "底仓是否恢复", "一句话理由", "是否按计划", "备注",
]
WIDTHS = [6, 12, 24, 9, 11, 11, 10, 11, 9, 10, 11, 11, 12, 36, 10, 20]

RULES = [
    "起始资金 4,500 元（= 你实盘科创仓的市值），只能用它，不加钱不取钱。",
    "只做 1 只场内 ETF，就用你实盘那只（科创半导体或科创芯片），不换标的。",
    "每天最多 1 次 T，一周最多 3 次；没想好就不做——不做也是记录。",
    "每次只用底仓的 1/3（或固定 1,000 份），不顺带加仓。",
    "费用按万1（0.01%）单边、双边 0.02% 记，ETF 无印花税；若用股票做 T，卖出另加 0.05% 印花税。",
    "每笔必须写“一句话理由”，事先写，不许事后补。",
    "必须填“底仓是否恢复”：卖了没接回来 = 没恢复，在备注写清楚，别自欺。",
    "未满 20 次不许总结“我行/不行”，只看表，不改规则。",
    "满 20 次后看汇总页的自动判定：累计≤0 或胜率<55% → 结论是“停”。",
    "“正T”= 先买后卖（先低买再高卖）；“反T”= 先卖后买（先高卖再低买）。",
    "",
    "计算公式（表内已自动写入，不用手算）：",
    "毛利 =（卖出价 − 买入价）× 数量",
    "手续费 =（买入价 + 卖出价）× 数量 × 单边费率",
    "净盈亏 = 毛利 − 手续费",
    "价差率 =（卖出价 − 买入价）÷ 买入价",
    "",
    "参考：万1 费率下（以 4,500 元仓位计）",
    "· 双边手续费合计约 0.9 元，几乎可以忽略——所以做 T 亏不亏，只取决于方向对不对。",
    "· 抓 1% 波段：赢一次 +44.1 元，错一次 −45.9 元，保本胜率 51.0%。",
    "· 抓 2% 波段：赢一次 +89.1 元，错一次 −90.9 元，保本胜率 50.5%。",
    "· 要填回 2,097 元浮亏：抓 1% 需连续约 48 次全对；抓 2% 约 24 次。",
    "· 模拟盘跑满 20 次后，把汇总页的“累计净盈亏”除以 20，就是你的平均每次——它就是答案。",
]


def _build_record_sheet(wb: Workbook, example_date: dt.date) -> None:
    ws = wb.active
    ws.title = "记录表"
    write_header_row(ws, HEADERS, WIDTHS, height=30)
    ws.freeze_panes = "A2"

    # 示例行（可删）
    ws.cell(row=2, column=1, value=1)
    ws.cell(row=2, column=2, value=example_date)
    ws.cell(row=2, column=3, value="示例：科创芯片ETF（示例行，可删）")
    ws.cell(row=2, column=4, value="正T")
    ws.cell(row=2, column=5, value=1.234)
    ws.cell(row=2, column=6, value=1.248)
    ws.cell(row=2, column=7, value=1000)
    ws.cell(row=2, column=13, value="是")
    ws.cell(row=2, column=14, value="示例：早盘低开觉得会回补，10:30 前卖出（示例行，可删除）")
    ws.cell(row=2, column=15, value="是")
    ws.cell(row=2, column=16, value="示例")

    for r in range(2, LAST + 1):
        if r > 2:
            ws.cell(row=r, column=1, value=f'=IF(B{r}="","",ROW()-1)')
        ws.cell(row=r, column=8, value=f'=IF(OR(E{r}="",F{r}="",G{r}=""),"",F{r}-E{r})')
        ws.cell(row=r, column=9, value=f'=IF(OR(E{r}="",F{r}="",G{r}=""),"",(F{r}-E{r})/E{r})')
        ws.cell(row=r, column=10, value=f'=IF(OR(E{r}="",F{r}="",G{r}=""),"",(F{r}-E{r})*G{r})')
        ws.cell(row=r, column=11,
                value=f'=IF(OR(E{r}="",F{r}="",G{r}=""),"",(E{r}+F{r})*G{r}*汇总!$B$3)')
        ws.cell(row=r, column=12, value=f'=IF(J{r}="","",J{r}-K{r})')
        for c in range(1, 17):
            cell = ws.cell(row=r, column=c)
            cell.font = BODY_FONT
            cell.border = BORDER
            cell.alignment = Alignment(vertical="center", wrap_text=(c == 14))
            if c == 2:
                cell.number_format = "yyyy-mm-dd"
            elif c in (5, 6, 8):
                cell.number_format = "0.000"
            elif c == 9:
                cell.number_format = "0.00%"
            elif c in (10, 11, 12):
                cell.number_format = "0.00"
            elif c == 7:
                cell.number_format = "#,##0"
    ws.auto_filter.ref = f"A1:P{LAST}"


def _build_summary_sheet(wb: Workbook) -> None:
    ws2 = wb.create_sheet("汇总")
    ws2.column_dimensions["A"].width = 30
    ws2.column_dimensions["B"].width = 22
    ws2.column_dimensions["C"].width = 46

    ws2["A1"] = "做T模拟盘 · 汇总（自动计算）"
    ws2["A1"].font = TITLE_FONT

    ws2["A2"] = "起始模拟资金（元）"
    ws2["B2"] = 4500
    ws2["C2"] = "对应实盘科技仓市值；不加钱、不取钱"
    ws2["A3"] = "单边费率"
    ws2["B3"] = 0.0001
    ws2["C3"] = "万1（0.01%）；双边共 0.02%；ETF 无印花税"
    ws2["B3"].number_format = "0.00%"
    ws2["B2"].number_format = "#,##0"

    rows = [
        ("已完成 T 次数", "=COUNTA(记录表!B2:B101)", "B 列填了日期才算一次"),
        ("盈利次数", '=COUNTIF(记录表!L2:L101,">0")', "净盈亏 > 0"),
        ("胜率", '=IF(B6=0,"",B7/B6)', "盈利次数 ÷ 总次数"),
        ("累计净盈亏（元）", "=SUM(记录表!L2:L101)", "已扣手续费"),
        ("累计手续费（元）", "=SUM(记录表!K2:K101)", "万1 双边"),
        ("平均每次净盈亏（元）", '=IF(B6=0,"",B9/B6)', ""),
        ("最大单笔亏损（元）", '=IF(B6=0,"",MIN(记录表!L2:L101))', "最差那一笔"),
        ("对照基准：不做任何 T", "=0", "做 T 的相对收益基准是 0"),
        ("相对“不动”多做出/多亏掉（元）", "=B9", "= 累计净盈亏"),
    ]
    hr = 5
    for i, h in enumerate(["指标", "数值", "计算口径"], 1):
        c = ws2.cell(row=hr, column=i, value=h)
        c.fill = HDR_FILL
        c.font = HDR_FONT
        c.border = BORDER
        c.alignment = Alignment(horizontal="center", vertical="center")

    for i, (name, formula, note) in enumerate(rows, hr + 1):
        ws2.cell(row=i, column=1, value=name).font = BODY_FONT
        c = ws2.cell(row=i, column=2, value=formula)
        c.font = BODY_FONT
        c.alignment = Alignment(horizontal="right")
        ws2.cell(row=i, column=3, value=note).font = NOTE_FONT
        for cc in range(1, 4):
            ws2.cell(row=i, column=cc).border = BORDER
        if name == "胜率":
            c.number_format = "0.0%"
        elif "（元）" in name:
            c.number_format = "#,##0.00"

    verdict_row = hr + len(rows) + 2
    ws2[f"A{verdict_row}"] = "自动判定"
    ws2[f"A{verdict_row}"].font = Font(name="Microsoft YaHei", size=10, bold=True)
    ws2[f"B{verdict_row}"] = (
        '=IF(B6<20,"样本不足 20 次，不下结论",'
        'IF(B9<=0,"累计≤0 → 结论：停",'
        'IF(B8<0.55,"胜率<55% → 结论：停","累计>0 且胜率≥55% → 通过，可小仓试")))'
    )
    ws2[f"B{verdict_row}"].font = BODY_FONT
    ws2.merge_cells(
        start_row=verdict_row, start_column=2, end_row=verdict_row, end_column=3
    )


def _build_rules_sheet(wb: Workbook) -> None:
    ws3 = wb.create_sheet("规则（先读）")
    ws3.column_dimensions["A"].width = 6
    ws3.column_dimensions["B"].width = 96
    ws3["A1"] = "做T模拟盘 · 规则（开第一笔前先读完）"
    ws3["A1"].font = TITLE_FONT
    ws3.merge_cells("A1:B1")

    for i, t in enumerate(RULES, 3):
        is_note_head = t.startswith("计算") or t.startswith("参考")
        ws3.cell(
            row=i,
            column=1,
            value=(i - 2 if t and not is_note_head and t[0] not in "·" else None),
        )
        c = ws3.cell(row=i, column=2, value=t)
        c.font = BODY_FONT
        c.alignment = Alignment(wrap_text=True, vertical="center")
        if is_note_head:
            c.font = Font(name="Microsoft YaHei", size=10, bold=True, color="1F3864")


def build_t_sim_workbook(example_date: dt.date | None = None) -> Workbook:
    """构造《做T模拟盘记录表》工作簿（不落盘，由调用方 save）。"""
    example_date = example_date or dt.date.today()
    wb = Workbook()
    _build_record_sheet(wb, example_date)
    _build_summary_sheet(wb)
    _build_rules_sheet(wb)
    return wb