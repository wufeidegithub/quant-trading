"""策略基类。

所有策略继承 BaseStrategy 并实现 generate_signals()，
返回的信号列约定与 src/indicators/ma.py 一致（1 买入 / -1 卖出 / 0 持有），
这样回测引擎可以一视同仁地跑任何策略，方便横向对比。
"""

from abc import ABC, abstractmethod

import pandas as pd


class BaseStrategy(ABC):
    """策略抽象基类。"""

    #: 策略名，用于报告和日志
    name: str = "base"

    def __init__(self, **params):
        self.params = params

    @abstractmethod
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """生成交易信号。

        参数
        ----
        df  单只股票的标准行情 DataFrame（列为 open/high/low/close/volume/amount）

        返回
        ----
        DataFrame，至少包含 signal 列（1/-1/0），可额外附带指标列用于绘图
        """

    def describe(self) -> str:
        """参数摘要，写进回测报告。"""
        if not self.params:
            return self.name
        kv = ", ".join(f"{k}={v}" for k, v in sorted(self.params.items()))
        return f"{self.name}({kv})"

    def __repr__(self) -> str:
        return f"<{type(self).__name__} {self.describe()}>"


class StrategyRegistry:
    """策略注册表：按名字取策略类，便于配置驱动。"""

    _registry: dict[str, type[BaseStrategy]] = {}

    @classmethod
    def register(cls, name: str):
        def deco(klass: type[BaseStrategy]):
            klass.name = name
            cls._registry[name] = klass
            return klass

        return deco

    @classmethod
    def get(cls, name: str) -> type[BaseStrategy]:
        if name not in cls._registry:
            raise KeyError(f"未注册的策略: {name}，可用: {sorted(cls._registry)}")
        return cls._registry[name]

    @classmethod
    def available(cls) -> list[str]:
        return sorted(cls._registry)
