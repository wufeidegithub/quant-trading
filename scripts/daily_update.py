"""每日行情自动更新。

可挂到 Windows 计划任务或 Linux cron，收盘后自动拉取当日数据。

    # Windows 计划任务（每个交易日 17:00）
    schtasks /create /tn "QuantDailyUpdate" /tr "python C:\\...\\scripts\\daily_update.py" /sc daily /st 17:00
"""

import sys
from pathlib import Path

# 允许直接 python scripts/xxx.py 运行
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.settings import load_config  # noqa: E402
from src.data.cleaner import clean  # noqa: E402
from src.data.fetcher import fetch_daily  # noqa: E402
from src.data import storage  # noqa: E402
from src.utils.logger import get_logger  # noqa: E402

log = get_logger("daily_update")


def main() -> int:
    cfg = load_config()
    universe = cfg.get("universe", {})
    symbols: list[str] = universe.get("symbols", [])
    start = universe.get("start_date", "20200101")
    end = universe.get("end_date", "20241231")
    adjust = universe.get("adjust", "qfq")

    data_cfg = cfg.get("data", {})
    cache_days = data_cfg.get("cache_days", 1)
    retry = data_cfg.get("retry", 3)

    if not symbols:
        log.error("config.yaml 里未配置 universe.symbols")
        return 1

    log.info("开始更新 %d 只标的", len(symbols))
    ok, fail = 0, 0

    for symbol in symbols:
        try:
            def _fetch(sym: str):
                return fetch_daily(sym, start, end, adjust=adjust, retry=retry)

            raw = storage.cached_or_fetch(symbol, cache_days, _fetch)
            if raw.empty:
                log.warning("%s 无数据", symbol)
                fail += 1
                continue

            processed = clean(raw, symbol)
            storage.save(processed, symbol, stage="processed")
            ok += 1

        except Exception as e:  # noqa: BLE001
            log.error("%s 更新失败: %s", symbol, e)
            fail += 1

    log.info("更新完成：成功 %d，失败 %d", ok, fail)
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
