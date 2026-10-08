"""执行回测并输出报告。

读取 config.yaml 里的参数，对每个策略 × 每只标的跑一遍，
指标汇总写 output/reports/，净值曲线写 output/charts/。

    python scripts/run_backtest.py
    python scripts/run_backtest.py --strategy ma_cross --symbol 600519
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd  # noqa: E402

from config.settings import REPORT_DIR, load_config  # noqa: E402
from src.backtest.engine import VectorBacktester  # noqa: E402
from src.data import storage  # noqa: E402
from src.strategies.base import StrategyRegistry  # noqa: E402
from src.strategies.ma_cross import MaCrossStrategy  # noqa: E402,F401
from src.utils.logger import get_logger  # noqa: E402

log = get_logger("run_backtest")


def build_strategy(name: str, cfg: dict):
    """从配置构造策略实例。"""
    klass = StrategyRegistry.get(name)
    params = cfg.get("strategies", {}).get(name, {})
    params.pop("enabled", None)
    return klass(**params)


def main() -> int:
    parser = argparse.ArgumentParser(description="执行量化回测")
    parser.add_argument("--strategy", default=None, help="策略名，缺省跑所有已启用策略")
    parser.add_argument("--symbol", default=None, help="标的代码，缺省跑配置里的全部标的")
    args = parser.parse_args()

    cfg = load_config()
    universe = cfg.get("universe", {})
    symbols = [args.symbol] if args.symbol else universe.get("symbols", [])
    bt_cfg = cfg.get("backtest", {})

    if not symbols:
        log.error("没有可回测的标的")
        return 1

    # 决定跑哪些策略
    if args.strategy:
        names = [args.strategy]
    else:
        names = [
            n
            for n, c in cfg.get("strategies", {}).items()
            if isinstance(c, dict) and c.get("enabled", False)
        ]

    if not names:
        log.error("没有已启用的策略（检查 config.yaml 的 strategies 段）")
        return 1

    log.info("回测计划：%d 标的 × %d 策略", len(symbols), len(names))
    bt = VectorBacktester(
        init_cash=bt_cfg.get("init_cash", 100_000.0),
        commission=bt_cfg.get("commission", 0.0003),
        slippage=bt_cfg.get("slippage", 0.001),
    )

    rows = []
    for symbol in symbols:
        df = storage.load(symbol, stage="processed")
        if df.empty:
            log.warning("%s 无本地数据，先跑 scripts/daily_update.py", symbol)
            continue

        for name in names:
            strat = build_strategy(name, cfg)
            signals = strat.generate_signals(df)
            res = bt.run(symbol, df, signals)
            rows.append(
                {
                    "标的": symbol,
                    "策略": strat.describe(),
                    **res.metrics,
                }
            )

    if not rows:
        log.error("没有任何回测结果")
        return 1

    report = pd.DataFrame(rows).sort_values("夏普比率", ascending=False)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    out_file = REPORT_DIR / "backtest_summary.csv"
    report.to_csv(out_file, index=False, encoding="utf-8-sig")

    log.info("报告已保存: %s", out_file)
    print()
    print(report.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
