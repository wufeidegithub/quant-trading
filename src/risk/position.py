"""仓位管理与风控。

两个职责：
1. 决定每只标的买多少（PositionSizer）
2. 判断何时该离场（RiskManager：止损 / 止盈）
"""

from dataclasses import dataclass

import pandas as pd


@dataclass
class PositionPlan:
    """一笔买入计划。"""

    symbol: str
    shares: int          # 股数（A 股必须为 100 的整数倍）
    price: float
    amount: float        # 占用资金


class PositionSizer:
    """等权分配仓位。"""

    def __init__(self, init_cash: float, max_position_pct: float = 0.3, max_holdings: int = 5):
        self.init_cash = init_cash
        self.max_position_pct = max_position_pct
        self.max_holdings = max_holdings

    def size(self, symbol: str, price: float, available_cash: float) -> PositionPlan | None:
        """计算买入计划。资金不足 1 手时返回 None。"""
        if price <= 0:
            return None

        budget = min(available_cash, self.init_cash * self.max_position_pct)
        shares = int(budget / price / 100) * 100  # 向下取整到 100 股

        if shares < 100:
            return None

        amount = shares * price
        return PositionPlan(symbol=symbol, shares=shares, price=price, amount=amount)


class RiskManager:
    """止损 / 止盈判断。"""

    def __init__(self, stop_loss_pct: float = 0.08, take_profit_pct: float = 0.20):
        self.stop_loss_pct = stop_loss_pct
        self.take_profit_pct = take_profit_pct

    def should_exit(self, entry_price: float, current_price: float) -> tuple[bool, str]:
        """返回 (是否离场, 原因)。"""
        if entry_price <= 0:
            return False, ""

        ret = current_price / entry_price - 1

        if ret <= -self.stop_loss_pct:
            return True, f"止损({ret:.2%})"
        if ret >= self.take_profit_pct:
            return True, f"止盈({ret:.2%})"
        return False, ""

    def apply_trailing_stop(
        self,
        entry_price: float,
        highest_price: float,
        current_price: float,
    ) -> tuple[bool, str]:
        """移动止损：回撤超过阈值即离场。"""
        if highest_price <= entry_price:
            return False, ""
        drawdown = current_price / highest_price - 1
        if drawdown <= -self.stop_loss_pct:
            return True, f"移动止损(自高点回撤{drawdown:.2%})"
        return False, ""


def max_concurrent_check(current_holdings: list[str], new_symbol: str, limit: int) -> bool:
    """检查是否还能开新仓。"""
    if new_symbol in current_holdings:
        return True
    return len(current_holdings) < limit


def equity_curve(trades: list[dict], init_cash: float) -> pd.Series:
    """由成交记录重建净值曲线，用于手工核对回测结果。"""
    if not trades:
        return pd.Series(dtype=float)

    df = pd.DataFrame(trades)
    if "date" not in df.columns or "pnl" not in df.columns:
        return pd.Series(dtype=float)

    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date")
    daily = df.groupby("date")["pnl"].sum()
    return init_cash + daily.cumsum()
