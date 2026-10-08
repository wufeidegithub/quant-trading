"""绩效指标单元测试。

用构造出来的净值曲线验证计算逻辑，不依赖网络和真实数据。

    pytest tests/ -v
"""

import numpy as np
import pandas as pd

from src.backtest.metrics import (
    annual_return,
    max_drawdown,
    sharpe_ratio,
    summarize,
    total_return,
    win_rate,
)


def _make_nav(returns: list[float]) -> pd.Series:
    """由收益率序列构造净值曲线，起点 1.0。"""
    return pd.Series([1.0 * np.cumprod([1 + r for r in returns])[i] for i in range(len(returns))])


def test_total_return_上涨():
    nav = pd.Series([1.0, 1.1, 1.2])
    assert abs(total_return(nav) - 0.2) < 1e-9


def test_total_return_下跌():
    nav = pd.Series([1.0, 0.9, 0.8])
    assert abs(total_return(nav) - (-0.2)) < 1e-9


def test_total_return_空序列():
    assert total_return(pd.Series(dtype=float)) == 0.0


def test_max_drawdown():
    # 1.0 -> 1.5 -> 1.2，自高点最大回撤 20%
    nav = pd.Series([1.0, 1.2, 1.5, 1.2])
    assert abs(max_drawdown(nav) - (-0.2)) < 1e-6


def test_max_drawdown_单调上涨时为零():
    nav = pd.Series([1.0, 1.1, 1.2, 1.3])
    assert max_drawdown(nav) == 0.0


def test_annual_return_一年翻倍():
    # 244 个交易日，净值翻倍 -> 年化约 100%
    nav = pd.Series(np.linspace(1.0, 2.0, 244))
    ar = annual_return(nav)
    assert 0.8 < ar < 1.2, f"年化收益偏离预期: {ar}"


def test_sharpe_ratio_稳定上涨为正():
    nav = _make_nav([0.001] * 100)
    # 收益恒定则标准差为 0，应返回 0 而不是无穷
    assert sharpe_ratio(nav) == 0.0


def test_sharpe_ratio_有波动时为正():
    rng = np.random.default_rng(42)
    returns = rng.normal(0.001, 0.01, 244)
    nav = pd.Series(np.cumprod(1 + returns))
    assert sharpe_ratio(nav) > 0


def test_win_rate():
    trades = pd.DataFrame({"pnl": [0.1, -0.05, 0.2, 0.03, -0.02]})
    assert abs(win_rate(trades) - 0.6) < 1e-9


def test_win_rate_空交易():
    assert win_rate(pd.DataFrame()) == 0.0
    assert win_rate(None) == 0.0


def test_summarize_返回所有字段():
    nav = pd.Series(np.linspace(1.0, 1.5, 244))
    trades = pd.DataFrame({"pnl": [0.1, -0.05, 0.2]})
    s = summarize(nav, trades)

    for key in ["累计收益", "年化收益", "最大回撤", "夏普比率", "卡玛比率", "年化波动", "交易次数", "胜率"]:
        assert key in s, f"缺少字段: {key}"
    assert s["交易次数"] == 3
