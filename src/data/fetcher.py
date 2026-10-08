"""行情数据拉取。

数据源为 akshare（免费、无需 token）。对外只暴露 fetch_daily()，
内部处理重试与字段标准化，保证下游拿到统一的 DataFrame 结构。
"""

import time
from typing import Final

import pandas as pd

from src.utils.logger import get_logger

log = get_logger(__name__)

# 统一输出的列名，下游全部依赖这套
COLUMNS: Final[list[str]] = ["date", "open", "high", "low", "close", "volume", "amount"]


def fetch_daily(
    symbol: str,
    start_date: str,
    end_date: str,
    adjust: str = "qfq",
    retry: int = 3,
) -> pd.DataFrame:
    """拉取单只股票的日线行情。

    参数
    ----
    symbol     6 位股票代码，如 "600519"
    start_date 起始日期 YYYYMMDD
    end_date   结束日期 YYYYMMDD
    adjust     复权方式：qfq / hfq / ""
    retry      失败重试次数

    返回
    ----
    DataFrame，列为 COLUMNS，index 为 DatetimeIndex，按日期升序
    """
    try:
        import akshare as ak
    except ImportError as e:
        raise ImportError("缺少 akshare，请先执行 pip install -r requirements.txt") from e

    last_err: Exception | None = None

    for attempt in range(1, retry + 1):
        try:
            log.debug("拉取 %s %s~%s（第 %d 次）", symbol, start_date, end_date, attempt)

            raw = ak.stock_zh_a_hist(
                symbol=symbol,
                period="daily",
                start_date=start_date,
                end_date=end_date,
                adjust=adjust,
            )

            if raw is None or raw.empty:
                log.warning("%s 在指定区间无数据", symbol)
                return pd.DataFrame(columns=COLUMNS).set_index("date")

            return _normalize(raw, symbol)

        except Exception as e:  # noqa: BLE001 - 数据源异常类型不可控
            last_err = e
            log.warning("%s 第 %d 次拉取失败: %s", symbol, attempt, e)
            if attempt < retry:
                time.sleep(2**attempt)  # 指数退避

    raise RuntimeError(f"{symbol} 拉取失败，已重试 {retry} 次") from last_err


def _normalize(raw: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """把 akshare 的中文列名映射为标准英文列名。"""
    mapping = {
        "日期": "date",
        "开盘": "open",
        "最高": "high",
        "最低": "low",
        "收盘": "close",
        "成交量": "volume",
        "成交额": "amount",
    }
    df = raw.rename(columns=mapping)

    missing = [c for c in COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"{symbol} 返回数据缺少列: {missing}")

    df = df[COLUMNS].copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.set_index("date").sort_index()

    for col in COLUMNS[1:]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    log.debug("%s 标准化完成，%d 行", symbol, len(df))
    return df
