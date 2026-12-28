"""模拟盘记录表生成测试。

不依赖网络：只构造工作簿、检查表结构、公式与数据校验，并验证能正常落盘重载。

    pytest tests/test_journal.py -v
"""

import datetime as dt

from openpyxl import load_workbook

from scripts.build_sim_journal import main as build_cli
from src.journal import build_lhb_sim_workbook, build_t_sim_workbook


class TestTSimWorkbook:
    def test_工作表齐全(self):
        wb = build_t_sim_workbook(dt.date(2026, 12, 29))
        assert wb.sheetnames == ["记录表", "汇总", "规则（先读）"]

    def test_表头与冻结窗格(self):
        ws = build_t_sim_workbook().active
        assert ws.max_column == 16
        assert ws.cell(row=1, column=1).value == "序号"
        assert ws.cell(row=1, column=16).value == "备注"
        assert ws.freeze_panes == "A2"
        assert ws.auto_filter.ref == "A1:P101"

    def test_记录行公式(self):
        ws = build_t_sim_workbook(dt.date(2026, 12, 29)).active
        assert ws.cell(row=2, column=1).value == 1
        assert ws.cell(row=3, column=1).value == '=IF(B3="","",ROW()-1)'
        assert ws.cell(row=2, column=8).value == '=IF(OR(E2="",F2="",G2=""),"",F2-E2)'
        assert ws.cell(row=2, column=10).value == '=IF(OR(E2="",F2="",G2=""),"",(F2-E2)*G2)'
        assert ws.cell(row=2, column=11).value == '=IF(OR(E2="",F2="",G2=""),"",(E2+F2)*G2*汇总!$B$3)'
        assert ws.cell(row=2, column=12).value == '=IF(J2="","",J2-K2)'
        assert ws.cell(row=2, column=2).value == dt.date(2026, 12, 29)

    def test_汇总参数与判定公式(self):
        ws2 = build_t_sim_workbook().worksheets[1]
        assert ws2["B2"].value == 4500
        assert ws2["B3"].value == 0.0001
        assert ws2["B9"].value == "=SUM(记录表!L2:L101)"
        assert "样本不足 20 次" in ws2["B16"].value
        assert "胜率<55%" in ws2["B16"].value

    def test_规则表可读(self):
        ws3 = build_t_sim_workbook().worksheets[2]
        assert ws3["A1"].value == "做T模拟盘 · 规则（开第一笔前先读完）"
        values = [ws3.cell(row=r, column=2).value for r in range(3, 10)]
        assert all(v for v in values)


class TestLhbSimWorkbook:
    def test_工作表齐全(self):
        wb = build_lhb_sim_workbook(dt.date(2026, 12, 24))
        assert wb.sheetnames == ["交易记录", "汇总", "规则（先读）", "示例"]

    def test_交易记录公式与下拉校验(self):
        ws = build_lhb_sim_workbook().active
        assert ws.max_column == 22
        assert ws.cell(row=2, column=1).value == '=IF(B2="","",ROW()-1)'
        assert ws.cell(row=2, column=12).value == '=IF(OR(J2="",K2=""),"",J2*K2)'
        assert ws.cell(row=2, column=17).value == '=IF(OR(J2="",K2="",N2=""),"",(N2-J2)*K2)'
        assert "汇总!$B$5+汇总!$B$7" in ws.cell(row=2, column=18).value
        assert ws.cell(row=2, column=19).value == '=IF(R2="","",Q2-R2)'
        assert ws.cell(row=2, column=20).value == '=IF(OR(S2="",L2=""),"",S2/L2)'
        assert ws.freeze_panes == "A2"
        assert len(ws.data_validations.dataValidation) == 2

    def test_汇总参数与指标(self):
        ws2 = build_lhb_sim_workbook().worksheets[1]
        assert ws2["B4"].value == 10000
        assert ws2["B5"].value == 0.0001
        assert ws2["B6"].value == 0.0005
        assert ws2["B18"].value == "=SUM(交易记录!S2:S101)"
        assert "样本不足 20 笔" in ws2["B26"].value

    def test_示例行写入(self):
        ws4 = build_lhb_sim_workbook(dt.date(2026, 12, 24)).worksheets[3]
        assert ws4.cell(row=2, column=4).value == "示例股（非真实）"
        assert ws4.cell(row=2, column=2).value == dt.date(2026, 12, 24)
        assert ws4.cell(row=2, column=13).value == dt.date(2026, 12, 25)


class TestBuildScript:
    def test_命令行生成两张表并能重新打开(self, tmp_path):
        assert build_cli(["--kind", "all", "--out-dir", str(tmp_path)]) == 0
        t_file = tmp_path / "做T模拟盘记录表.xlsx"
        lhb_file = tmp_path / "龙虎榜模拟盘记录表.xlsx"
        assert t_file.exists() and lhb_file.exists()

        wb_t = load_workbook(t_file)
        wb_lhb = load_workbook(lhb_file)
        assert wb_t.sheetnames[0] == "记录表"
        assert wb_lhb.sheetnames[0] == "交易记录"

    def test_只生成做T(self, tmp_path):
        assert build_cli(["--kind", "t", "--out-dir", str(tmp_path)]) == 0
        assert (tmp_path / "做T模拟盘记录表.xlsx").exists()
        assert not (tmp_path / "龙虎榜模拟盘记录表.xlsx").exists()