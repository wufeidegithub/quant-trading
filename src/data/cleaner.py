"""数据清洗。

原始行情里的常见问题：停牌导致的缺失、异常极值、重复行。
清洗结果写 data/processed/，与原始数据分开存放，便于回溯。
"""

import pandas as pd

from src.utils.logger import get_logger

log = get_logger(__name__)


def clean(df: pd.DataFrame, symbol: str = "") -> pd.DataFrame:
    """执行完整清洗流程。"""
    if df is None or df.empty:
        return pd.DataFrame()

    n0 = len(df)
    out = df.copy()

    out = _drop_duplicates(out)
    out = _drop_bad_prices(out)
    out = _fill_suspended(out)
    out = _drop_outliers(out)

    log.info("%s 清洗完成: %d -> %d 行", symbol or "数据", n0, len(out))
    return out


def _drop_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """去掉重复日期，保留最后一条。"""
    dup = df.index.duplicated(keep="last")
    if dup.any():
        log.debug("去除重复行 %d 条", int(dup.sum()))
    return df[~dup]


def _drop_bad_prices(df: pd.DataFrame) -> pd.DataFrame:
    """剔除价格为 0 / 负数 / 空值的行，这些通常是停牌占位。"""
    mask = (df[["open", "high", "low", "close"]] > 0).all(axis=1)
    dropped = int((~mask).sum())
    if dropped:
        log.debug("剔除无效价格 %d 行", dropped)
    return df[mask]


def _fill_suspended(df: pd.DataFrame) -> pd.DataFrame:
    """停牌日：成交量补 0，价格用前值填充，保持时间序列连续。"""
    out = df.copy()
    date_index = pd.date_range(out.index.min(), out.index.max(), freq="B")
    out = out.reindex(date_index)

    price_cols = ["open", "high", "low", "close"]
    out[price_cols] = out[price_cols].ffill()
    out[["volume", "amount"]] = out[["volume", "amount"]].fillna(0)

    out.index.name = "date"
    return out.dropna(subset=["close"])


def _drop_outliers(df: pd.DataFrame, z_thresh: float = 8.0) -> pd.DataFrame:
    """用涨跌幅的 z-score 剔除极端异常值（多为数据源错误）。"""
    ret = df["close"].pct_change()
    if ret.std() == 0 or ret.std() != ret.std():  # 0 或 NaN
        return df

    z = (ret - ret.mean()) / ret.std()
    mask = z.abs() < z_thresh
    dropped = int((~mask & z.notna()).sum())
    if dropped:
        log.warning("剔除异常波动 %d 行（z-score > %.1f）", dropped, z_thresh)
    return df[mask | z.isna()]


def to_returns(df: pd.DataFrame) -> pd.Series:
    """转成日收益率序列。"""
    return df["close"].pct_change().dropna()
