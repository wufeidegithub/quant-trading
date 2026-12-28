"""A 股模拟盘记录表生成：做T记录表、龙虎榜博弈记录表。"""

from .lhb_sim import build_lhb_sim_workbook
from .t_sim import build_t_sim_workbook

__all__ = ["build_lhb_sim_workbook", "build_t_sim_workbook"]