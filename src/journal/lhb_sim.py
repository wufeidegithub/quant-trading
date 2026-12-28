"""生成《龙虎榜模拟盘记录表》工作簿。

四个子表：
- 交易记录：T 日龙虎榜信号 → T+1 是否成交 → 卖出复盘，全链路公式自动算费用与净盈亏
- 汇总：参数设置 + 统计指标 + “停 / 继续模拟”自动判定
- 规则（先读）：入池条件、交易规则、关键概念与填表说明
- 示例：一行填写示例（可删）
"""

import datetime as dt

from openpyxl import Workbook
from openpyxl.styles import Alignment
from openpyxl.worksheet.datavalidation import DataValidation

from .common import (
    BODY_FONT,
    BORDER,
    HDR_FILL,
    HDR_FONT,
    NOTE_FONT,
    SEC_FONT,
    TITLE_FONT,
    write_header_row,
)

PREPAID_ROWS = 100
LAST = PREPAID_ROWS + 1

HEADERS = [
    "序号", "龙虎榜日期(T)", "股票代码", "股票名称", "上榜原因", "关键买方席位",
    "净买入额(万元)", "T+1开盘涨幅", "是否成交", "买入价", "买入股数", "买入金额(元)",
    "卖出日", "卖出价", "持有交易日数", "卖出原因", "毛利(元)", "费用(元)",
    "净盈亏(元)", "收益率", "是否按规则", "一句话复盘",
]
WIDTHS = [5, 12, 10, 12, 20, 18, 12, 11, 8, 9, 9, 12, 11, 9, 9, 10, 10, 9, 10, 9, 9, 30]

RULES = [
    ("", "一、为什么用模拟盘"),
    ("", "龙虎榜是收盘后公布的信息，T+1 才能买；你永远在“已公布的消息”之后行动。"
         "先拿 10,000 元虚拟资金跑 20 笔，验证这套规则是否真的有超额。"),
    ("", ""),
    ("", "二、入池条件（三条同时满足才记录）"),
    ("1", "只看当日龙虎榜中“净买入为正”的个股（买入前五合计 − 卖出前五合计 > 0）。"),
    ("2", "买一或买二席位是：机构专用、沪股通/深股通专用、或知名游资营业部。"),
    ("3", "上榜原因不能是“跌幅偏离值达7%”“换手率异常”这类看空/异动信号。"),
    ("", ""),
    ("", "三、交易规则"),
    ("4", "T+1 开盘决定：开盘涨幅在 −5% ～ +5% 之间才买；超出区间直接放弃，"
          "也要在表里记一行（“是否成交”填否）。"),
    ("5", "单笔 ≤ 总资金 20%（10,000 → 2,000 元），同时最多持有 2 只；不补仓、不加仓。"),
    ("6", "卖出三选一：① 止损 −5%；② 止盈 +10%；③ 持有满 3 个交易日无条件卖出。"),
    ("7", "每天最多新开 1 笔；同一只股票一个月内不重复做。"),
    ("8", "费用：佣金万1（双边）+ 印花税 0.05%（卖出）+ 过户费 0.001%（双边）。表里自动算。"),
    ("9", "每笔必须写“一句话复盘”：做对了什么 / 做错了什么，不许写“运气”。"),
    ("10", "满 20 笔才复盘；累计净盈亏 ≤ 0 或 胜率 < 50% → 结论是“停”。"),
    ("", ""),
    ("", "四、关键概念"),
    ("", "净买入额 = 买入金额前五名合计 − 卖出金额前五名合计（单位：万元）。"),
    ("", "常见上榜原因：日涨幅偏离值达 7%、日跌幅偏离值达 7%、日振幅值达 15%、"
         "日换手率达 20%、连续三个交易日收盘涨幅偏离值累计达 20%、无价格涨跌幅限制的股票等。"),
    ("", "席位类型：机构专用（公募/私募/量化等）、沪股通/深股通专用（北向）、游资营业部（活跃短线资金）。"
         "同一席位既可能买入也可能砸盘，龙虎榜只告诉你“今天谁买了”，不告诉你“明天会不会卖”。"),
    ("", ""),
    ("", "五、填表说明"),
    ("", "· 交易日填 T 日（龙虎榜公布日）；卖出日填实际卖出当天。"),
    ("", "· 未成交的记录：只填到“是否成交=否”及备注（一句话复盘写放弃原因），买入价、股数留空。"),
    ("", "· 所有公式只对填了买入价、股数、卖出价的记录生效，空行自动留空。"),
    ("", "· 示例见“示例”子表（一行，看完可删）。"),
]


def _build_trade_sheet(wb: Workbook) -> None:
    ws = wb.active
    ws.title = "交易记录"
    write_header_row(ws, HEADERS, WIDTHS, height=32)
    ws.freeze_panes = "A2"

    for r in range(2, LAST + 1):
        ws.cell(row=r, column=1, value=f'=IF(B{r}="","",ROW()-1)')
        ws.cell(row=r, column=12, value=f'=IF(OR(J{r}="",K{r}=""),"",J{r}*K{r})')
        ws.cell(row=r, column=17,
                value=f'=IF(OR(J{r}="",K{r}="",N{r}=""),"",(N{r}-J{r})*K{r})')
        ws.cell(
            row=r,
            column=18,
            value=(
                f'=IF(OR(J{r}="",K{r}="",N{r}=""),"",'
                f'J{r}*K{r}*(汇总!$B$5+汇总!$B$7)+N{r}*K{r}*(汇总!$B$5+汇总!$B$7+汇总!$B$6))'
            ),
        )
        ws.cell(row=r, column=19, value=f'=IF(R{r}="","",Q{r}-R{r})')
        ws.cell(row=r, column=20, value=f'=IF(OR(S{r}="",L{r}=""),"",S{r}/L{r})')
        for c in range(1, 23):
            cell = ws.cell(row=r, column=c)
            cell.font = BODY_FONT
            cell.border = BORDER
            cell.alignment = Alignment(vertical="center", wrap_text=(c in (5, 22)))
            if c in (2, 13):
                cell.number_format = "yyyy-mm-dd"
            elif c == 8:
                cell.number_format = "+0.00%;-0.00%;0.00%"
            elif c in (10, 14):
                cell.number_format = "0.000"
            elif c == 7:
                cell.number_format = "#,##0.0"
            elif c == 11:
                cell.number_format = "#,##0"
            elif c in (12, 17, 18, 19):
                cell.number_format = "#,##0.00"
            elif c == 20:
                cell.number_format = "+0.00%;-0.00%;0.00%"
    ws.auto_filter.ref = f"A1:V{LAST}"

    dv_yn = DataValidation(type="list", formula1='"是,否"', allow_blank=True)
    dv_reason = DataValidation(type="list", formula1='"止损,止盈,持有到期,其他"', allow_blank=True)
    ws.add_data_validation(dv_yn)
    ws.add_data_validation(dv_reason)
    dv_yn.add(f"I2:I{LAST}")
    dv_yn.add(f"U2:U{LAST}")
    dv_reason.add(f"P2:P{LAST}")


def _build_summary_sheet(wb: Workbook) -> None:
    ws2 = wb.create_sheet("汇总")
    for col, w in {"A": 30, "B": 20, "C": 44}.items():
        ws2.column_dimensions[col].width = w
    ws2["A1"] = "龙虎榜模拟盘 · 汇总（自动计算）"
    ws2["A1"].font = TITLE_FONT

    ws2["A3"] = "参数设置"
    ws2["A3"].font = SEC_FONT
    params = [
        (4, "起始模拟资金（元）", 10000, "#,##0", "只做模拟，不加钱不取钱"),
        (5, "佣金率（单边）", 0.0001, "0.00%", "万1，无最低5元"),
        (6, "印花税率（卖出）", 0.0005, "0.00%", "0.05%，仅卖出收"),
        (7, "过户费率（单边）", 0.00001, "0.000%", "0.001%，沪深双边"),
        (8, "单笔仓位上限", 0.2, "0%", "占总资金 20%"),
        (9, "止损线", -0.05, "0.0%", "浮亏到 -5% 卖出"),
        (10, "止盈线", 0.10, "0.0%", "浮盈到 +10% 卖出"),
    ]
    for r, name, val, fmt, desc in params:
        ws2.cell(row=r, column=1, value=name).font = BODY_FONT
        c = ws2.cell(row=r, column=2, value=val)
        c.font = BODY_FONT
        c.number_format = fmt
        ws2.cell(row=r, column=3, value=desc).font = NOTE_FONT
        for cc in range(1, 4):
            ws2.cell(row=r, column=cc).border = BORDER

    for i, h in enumerate(["统计指标", "数值", "说明"], 1):
        c = ws2.cell(row=12, column=i, value=h)
        c.fill = HDR_FILL
        c.font = HDR_FONT
        c.border = BORDER
        c.alignment = Alignment(horizontal="center")

    stats = [
        ("龙虎榜信号数（记录行数）", "=COUNTA(交易记录!B2:B101)", "所有填了日期的信号，含放弃的", None),
        ("实际成交笔数", "=COUNT(交易记录!J2:J101)", "填了买入价的才计数", None),
        ("放弃笔数", "=B13-B14", "开盘涨幅超区间 / 不满足条件", None),
        ("盈利笔数", '=COUNTIF(交易记录!S2:S101,">0")', "净盈亏 > 0", None),
        ("胜率", '=IF(B14=0,"",B16/B14)', "盈利笔数 ÷ 成交笔数", "0.0%"),
        ("累计净盈亏（元）", "=SUM(交易记录!S2:S101)", "已扣全部费用", "#,##0.00"),
        ("累计费用（元）", "=SUM(交易记录!R2:R101)", "佣金+印花税+过户费", "#,##0.00"),
        ("平均每笔收益率", '=IF(B14=0,"",AVERAGE(交易记录!T2:T101))', "简单平均", "+0.00%;-0.00%"),
        ("最大单笔亏损（元）", '=IF(B14=0,"",MIN(交易记录!S2:S101))', "", "#,##0.00"),
        ("最大单笔盈利（元）", '=IF(B14=0,"",MAX(交易记录!S2:S101))', "", "#,##0.00"),
        ("期末模拟权益（元）", "=B4+B18", "起始资金 + 累计净盈亏", "#,##0.00"),
        ("对照：什么都不做", "=B4", "不做任何交易的权益", "#,##0.00"),
    ]
    for i, (name, formula, note, fmt) in enumerate(stats, 13):
        ws2.cell(row=i, column=1, value=name).font = BODY_FONT
        c = ws2.cell(row=i, column=2, value=formula)
        c.font = BODY_FONT
        c.alignment = Alignment(horizontal="right")
        if fmt:
            c.number_format = fmt
        ws2.cell(row=i, column=3, value=note).font = NOTE_FONT
        for cc in range(1, 4):
            ws2.cell(row=i, column=cc).border = BORDER

    ws2["A26"] = "自动判定"
    ws2["A26"].font = SEC_FONT
    ws2["B26"] = (
        '=IF(B14<20,"样本不足 20 笔，不下结论",'
        'IF(B18<=0,"累计≤0 → 结论：停",'
        'IF(B17<0.5,"胜率<50% → 结论：停",'
        '"累计>0 且胜率≥50% → 通过，可继续模拟")))'
    )
    ws2["B26"].font = BODY_FONT
    ws2.merge_cells("B26:C26")


def _build_rules_sheet(wb: Workbook) -> None:
    ws3 = wb.create_sheet("规则（先读）")
    ws3.column_dimensions["A"].width = 5
    ws3.column_dimensions["B"].width = 100
    ws3["A1"] = "龙虎榜博弈模拟盘 · 规则（开第一笔前先读完）"
    ws3["A1"].font = TITLE_FONT
    ws3.merge_cells("A1:B1")

    for i, (num, t) in enumerate(RULES, 3):
        if num:
            ws3.cell(row=i, column=1, value=num).font = BODY_FONT
        c = ws3.cell(row=i, column=2, value=t)
        c.font = SEC_FONT if t[:2] in ("一、", "二、", "三、", "四、", "五、") else BODY_FONT
        c.alignment = Alignment(wrap_text=True, vertical="center")


def _build_example_sheet(wb: Workbook, example_date: dt.date) -> None:
    ws4 = wb.create_sheet("示例")
    write_header_row(ws4, HEADERS, WIDTHS, height=32)
    ex = [
        "示例", example_date, "XXXXXX", "示例股（非真实）", "日涨幅偏离值达7%", "机构专用",
        8500, 0.021, "是", 10.00, 200, 2000,
        dt.date(example_date.year, example_date.month, example_date.day) + dt.timedelta(days=1),
        11.00, 3, "止盈", 200, 1.56, 198.44, 0.0992, "是",
        "示例：T+1 低开回踩后买，第3日触及止盈走；只是演示，不是真实交易",
    ]
    for i, v in enumerate(ex, 1):
        c = ws4.cell(row=2, column=i, value=v)
        c.font = BODY_FONT
        c.border = BORDER
        c.alignment = Alignment(vertical="center", wrap_text=(i == 22))
    ws4.cell(
        row=4,
        column=1,
        value="注：本表为填写示例，不代表任何真实股票或收益；正式记录请在“交易记录”子表填写。",
    ).font = NOTE_FONT


def build_lhb_sim_workbook(example_date: dt.date | None = None) -> Workbook:
    """构造《龙虎榜模拟盘记录表》工作簿（不落盘，由调用方 save）。"""
    example_date = example_date or dt.date.today()
    wb = Workbook()
    _build_trade_sheet(wb)
    _build_summary_sheet(wb)
    _build_rules_sheet(wb)
    _build_example_sheet(wb, example_date)
    return wb