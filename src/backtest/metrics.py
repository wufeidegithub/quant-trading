"""回测绩效指标。

输入是每日净值序列（策略收益率），输出年化收益、最大回撤、夏普等。
全部为纯函数，trades 可为空。
"""

import numpy as np
import pandas as pd

from config.settings import RISK_FREE_RATE, TRADING_DAYS_PER_YEAR


def total_return(nav: pd.Series) -> float:
    """累计收益率。"""
    if nav.empty:
        return 0.0
    return float(nav.iloc[-1] / nav.iloc[0] - 1)


def annual_return(nav: pd.Series) -> float:
    """年化收益率（按交易日折算）。"""
    if len(nav) < 2:
        return 0.0
    n_years = len(nav) / TRADING_DAYS_PER_YEAR
    if n_years <= 0:
        return 0.0
    return float((nav.iloc[-1] / nav.iloc[0]) ** (1 / n_years) - 1)


def max_drawdown(nav: pd.Series) -> float:
    """最大回撤，返回负数（如 -0.235 表示最大回撤 23.5%）。"""
    if nav.empty:
        return 0.0
    running_max = nav.cummax()
    dd = nav / running_max - 1
    return float(dd.min())


def sharpe_ratio(nav: pd.Series, risk_free: float = RISK_FREE_RATE) -> float:
    """夏普比率。"""
    returns = nav.pct_change().dropna()
    if returns.empty or returns.std() == 0:
        return 0.0
    excess = returns - risk_free / TRADING_DAYS_PER_YEAR
    return float(excess.mean() / returns.std() * np.sqrt(TRADING_DAYS_PER_YEAR))


def volatility(nav: pd.Series) -> float:
    """年化波动率。"""
    returns = nav.pct_change().dropna()
    if returns.empty:
        return 0.0
    return float(returns.std() * np.sqrt(TRADING_DAYS_PER_YEAR))


def calmar_ratio(nav: pd.Series) -> float:
    """卡玛比率 = 年化收益 / 最大回撤绝对值。"""
    mdd = abs(max_drawdown(nav))
    if mdd == 0:
        return 0.0
    return annual_return(nav) / mdd


def win_rate(trades: pd.DataFrame) -> float:
    """胜率。trades 需含 pnl 列。"""
    if trades is None or trades.empty or "pnl" not in trades.columns:
        return 0.0
    return float((trades["pnl"] > 0).mean())


def summarize(nav: pd.Series, trades: pd.DataFrame | None = None) -> dict:
    """汇总所有指标，供写报告使用。"""
    return {
        "累计收益": round(total_return(nav), 4),
        "年化收益": round(annual_return(nav), 4),
        "最大回撤": round(max_drawdown(nav), 4),
        "夏普比率": round(sharpe_ratio(nav), 3),
        "卡玛比率": round(calmar_ratio(nav), 3),
        "年化波动": round(volatility(nav), 4),
        "交易次数": 0 if trades is None else len(trades),
        "胜率": round(win_rate(trades), 4) if trades is not None else 0.0,
    }
