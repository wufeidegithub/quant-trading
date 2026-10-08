"""统一日志配置。

用法：
    from src.utils.logger import get_logger
    log = get_logger(__name__)
    log.info("拉取完成，共 %d 条", n)
"""

import sys
from pathlib import Path

from loguru import logger

_LOG_DIR = Path(__file__).resolve().parent.parent.parent / "logs"
_configured = False


def _setup() -> None:
    global _configured
    if _configured:
        return

    logger.remove()

    # 控制台：带颜色，INFO 及以上
    logger.add(
        sys.stderr,
        level="INFO",
        format="<green>{time:HH:mm:ss}</green> | <level>{level: <7}</level> | <cyan>{name}</cyan> - {message}",
        colorize=True,
    )

    # 文件：全量记录，按天切分，保留 14 天
    _LOG_DIR.mkdir(parents=True, exist_ok=True)
    logger.add(
        _LOG_DIR / "quant_{time:YYYY-MM-DD}.log",
        level="DEBUG",
        rotation="00:00",
        retention="14 days",
        encoding="utf-8",
        enqueue=True,
    )

    _configured = True


def get_logger(name: str = "quant"):
    _setup()
    return logger.bind(name=name)
