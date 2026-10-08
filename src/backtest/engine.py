"""回测调度。

用向量化方式对信号做简化回测（信号次日开盘成交，扣手续费与滑点），
不依赖 Backtrader，方便快速验证策略逻辑。
需要更精细的撮合规则时再切到 Backtrader。
"""

from dataclasses import dataclass, field

import pandas as pd

from config.settings import DEFAULT_COMMISSION, DEFAULT_INIT_CASH, DEFAULT_SLIPPAGE
from src.backtest.metrics import summarize
from src.utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class BacktestResult:
    """回测结果容器。"""

    symbol: str
    nav: pd.Series = field(default_factory=pd.Series)      # 净值曲线
    trades: pd.DataFrame = field(default_factory=pd.DataFrame)
    metrics: dict = field(default_factory=dict)
    signals: pd.DataFrame = field(default_factory=pd.DataFrame)


class VectorBacktester:
    """轻量向量化回测器。"""

    def __init__(
        self,
        init_cash: float = DEFAULT_INIT_CASH,
        commission: float = DEFAULT_COMMISSION,
        slippage: float = DEFAULT_SLIPPAGE,
    ):
        self.init_cash = init_cash
        self.commission = commission
        self.slippage = slippage

    def run(self, symbol: str, df: pd.DataFrame, signals: pd.DataFrame) -> BacktestResult:
        """执行回测。

        df       标准行情 DataFrame
        signals  含 signal 列的信号 DataFrame（与 df 同索引）
        """
        if df.empty or signals.empty:
            log.warning("%s 数据为空，跳过回测", symbol)
            return BacktestResult(symbol=symbol)

        # 信号次日生效，避免用到未来数据
        pos = signals["signal"].shift(1).fillna(0)
        pos = pos.replace(0, pd.NA).ffill().fillna(0)  # 持有到反向信号

        # 换仓时产生成本
        turnover = pos.diff().abs().fillna(0)
        cost = turnover * (self.commission + self.slippage)

        daily_ret = df["close"].pct_change().fillna(0)
        strat_ret = pos * daily_ret - cost

        nav = (1 + strat_ret).cumprod() * self.init_cash
        trades = self._extract_trades(pos, df)

        result = BacktestResult(
            symbol=symbol,
            nav=nav,
            trades=trades,
            metrics=summarize(nav, trades),
            signals=signals.join(df["close"]),
        )

        log.info(
            "%s 回测完成：累计 %.2f%% | 最大回撤 %.2f%% | 夏普 %.2f",
            symbol,
            result.metrics["累计收益"] * 100,
            result.metrics["最大回撤"] * 100,
            result.metrics["夏普比率"],
        )
        return result

    @staticmethod
    def _extract_trades(pos: pd.Series, df: pd.DataFrame) -> pd.DataFrame:
        """从持仓序列还原成交记录。"""
        changes = pos.diff().fillna(0)
        entries = changes[changes > 0].index
        exits = changes[changes < 0].index

        rows = []
        for i, entry_date in enumerate(entries):
            exit_date = exits[exits > entry_date].min() if any(exits > entry_date) else None
            entry_px = float(df.loc[entry_date, "close"])
            exit_px = float(df.loc[exit_date, "close"]) if exit_date is not None and not pd.isna(exit_date) else entry_px
            rows.append(
                {
                    "date": entry_date,
                    "exit_date": exit_date,
                    "entry_price": entry_px,
                    "exit_price": exit_px,
                    "pnl": exit_px / entry_px - 1,
                }
            )
            if i > 5000:  # 防御性上限
                break

        return pd.DataFrame(rows)


def run_multi(symbols: list[str], data: dict[str, pd.DataFrame], strategies: dict) -> pd.DataFrame:
    """多标的批量回测，返回各标的指标对比表。"""
    bt = VectorBacktester()
    rows = []

    for symbol in symbols:
        df = data.get(symbol)
        if df is None or df.empty:
            continue
        for sname, strat in strategies.items():
            sig = strat.generate_signals(df)
            res = bt.run(f"{symbol}-{sname}", df, sig)
            rows.append({"symbol": symbol, "strategy": sname, **res.metrics})

    return pd.DataFrame(rows)
