"""双均线策略：快线上穿慢线买入，下穿卖出。

最简单的趋势跟随策略，作为策略框架的参考实现。
"""

import pandas as pd

from src.indicators.ma import ma_cross_signal
from src.strategies.base import BaseStrategy, StrategyRegistry


@StrategyRegistry.register("ma_cross")
class MaCrossStrategy(BaseStrategy):
    """双均线交叉策略。

    参数
    ----
    fast_period   快线周期，默认 5
    slow_period   慢线周期，默认 20
    confirm_days  信号确认天数，默认 1（不过滤抖动的原始信号）
    """

    def __init__(
        self,
        fast_period: int = 5,
        slow_period: int = 20,
        confirm_days: int = 1,
    ):
        super().__init__(
            fast_period=fast_period,
            slow_period=slow_period,
            confirm_days=confirm_days,
        )
        self.fast_period = fast_period
        self.slow_period = slow_period
        self.confirm_days = confirm_days

    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            return df.assign(signal=pd.Series(dtype=int))

        out = ma_cross_signal(
            df["close"],
            fast=self.fast_period,
            slow=self.slow_period,
            confirm_days=self.confirm_days,
        )

        # 指标未成形的前 slow_period 天不产生信号
        out.loc[out["slow_ma"].isna(), "signal"] = 0

        return out
