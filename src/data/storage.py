"""本地数据落地与缓存。

用 parquet 存储（比 csv 快得多且保留 dtype）。缓存策略：
先查本地文件，命中且未过期就直接读，否则触发重新拉取。
"""

from datetime import datetime, timedelta

import pandas as pd

from config.settings import CACHE_DIR, PROCESSED_DIR, RAW_DIR
from src.utils.logger import get_logger

log = get_logger(__name__)


def _path(symbol: str, stage: str) -> "object":
    base = RAW_DIR if stage == "raw" else PROCESSED_DIR
    return base / f"{symbol}.parquet"


def is_fresh(symbol: str, cache_days: int = 1, stage: str = "raw") -> bool:
    """判断本地缓存是否仍在有效期内。"""
    p = _path(symbol, stage)
    if not p.exists():
        return False
    mtime = datetime.fromtimestamp(p.stat().st_mtime)
    return datetime.now() - mtime < timedelta(days=cache_days)


def save(df: pd.DataFrame, symbol: str, stage: str = "raw") -> None:
    """落盘。stage 为 raw（原始）或 processed（清洗后）。"""
    if df is None or df.empty:
        log.warning("%s 数据为空，跳过保存", symbol)
        return

    p = _path(symbol, stage)
    p.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(p, compression="snappy")
    log.debug("已保存 %s -> %s（%d 行）", symbol, p.name, len(df))


def load(symbol: str, stage: str = "raw") -> pd.DataFrame:
    """读取本地数据，不存在时返回空 DataFrame。"""
    p = _path(symbol, stage)
    if not p.exists():
        log.debug("%s 本地无缓存", symbol)
        return pd.DataFrame()
    return pd.read_parquet(p)


def cached_or_fetch(symbol: str, cache_days: int, fetch_fn) -> pd.DataFrame:
    """带缓存的获取：新鲜就读本地，否则调 fetch_fn 并落盘。"""
    if is_fresh(symbol, cache_days, stage="raw"):
        log.info("%s 命中缓存", symbol)
        return load(symbol, stage="raw")

    df = fetch_fn(symbol)
    save(df, symbol, stage="raw")
    return df


def clear_cache(symbol: str | None = None) -> int:
    """清理缓存。传 symbol 只清单只，不传清全部。返回删除文件数。"""
    targets = [CACHE_DIR / f"{symbol}.parquet"] if symbol else list(CACHE_DIR.glob("*.parquet"))
    n = 0
    for f in targets:
        if f.exists():
            f.unlink()
            n += 1
    log.info("清理缓存文件 %d 个", n)
    return n
