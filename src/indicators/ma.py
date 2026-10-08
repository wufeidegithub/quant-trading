"""均线类技术指标。

全部为纯函数：输入 DataFrame，输出 Series/DataFrame，不做副作用，
方便单元测试和在 Jupyter 里单独调用。
"""

import pandas as pd


def sma(close: pd.Series, period: int) -> pd.Series:
    """简单移动平均。"""
    return close.rolling(window=period, min_periods=period).mean()


def ema(close: pd.Series, period: int) -> pd.Series:
    """指数移动平均。"""
    return close.ewm(span=period, adjust=False).mean()


def ma_cross_signal(
    close: pd.Series,
    fast: int = 5,
    slow: int = 20,
    confirm_days: int = 1,
) -> pd.DataFrame:
    """双均线交叉信号。

    返回 DataFrame，含 fast_ma / slow_ma / signal 三列：
        signal =  1  金叉（快线上穿慢线）
        signal = -1  死叉（快线下穿慢线）
        signal =  0  无信号

    confirm_days 用于过滤抖动：需要连续 N 天维持同一方向才确认。
    """
    if fast >= slow:
        raise ValueError(f"快线周期({fast})必须小于慢线周期({slow})")

    df = pd.DataFrame(
        {
            "fast_ma": sma(close, fast),
            "slow_ma": sma(close, slow),
        }
    )

    # 快线在慢线上方为 1，下方为 -1
    above = (df["fast_ma"] > df["slow_ma"]).astype(int)
    diff = above.diff()

    raw = pd.Series(0, index=df.index, dtype=int)
    raw[diff == 1] = 1
    raw[diff == -1] = -1

    if confirm_days > 1:
        # 连续 confirm_days 天同向才保留
        kept = raw.rolling(window=confirm_days).sum().abs() == confirm_days
        raw = raw.where(kept, 0)

    df["signal"] = raw
    return df


def bias(close: pd.Series, period: int = 20) -> pd.Series:
    """乖离率：(收盘 - N 日均线) / N 日均线。"""
    ma = sma(close, period)
    return (close - ma) / ma


def atr(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
    """平均真实波幅，用于动态止损。"""
    prev_close = close.shift(1)
    tr = pd.concat(
        [
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    return tr.rolling(window=period, min_periods=period).mean()
