"""全局配置：路径常量与环境相关设置。

可调参数（标的池、时间区间、策略参数）统一放在 config/config.yaml，
本模块只负责路径解析和加载逻辑。
"""

from pathlib import Path

import yaml

# ---------- 路径 ----------
ROOT_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT_DIR / "config"
DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
CACHE_DIR = DATA_DIR / "cache"
OUTPUT_DIR = ROOT_DIR / "output"
REPORT_DIR = OUTPUT_DIR / "reports"
CHART_DIR = OUTPUT_DIR / "charts"

# 首次导入时确保目录存在，省去到处 mkdir
for _d in (RAW_DIR, PROCESSED_DIR, CACHE_DIR, REPORT_DIR, CHART_DIR):
    _d.mkdir(parents=True, exist_ok=True)

CONFIG_FILE = CONFIG_DIR / "config.yaml"


def load_config(path: Path | None = None) -> dict:
    """读取 YAML 配置。文件不存在时返回空字典，由调用方决定默认值。"""
    target = path or CONFIG_FILE
    if not target.exists():
        return {}
    with open(target, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


# ---------- 回测默认参数 ----------
DEFAULT_INIT_CASH = 100_000.0
DEFAULT_COMMISSION = 0.0003      # 万三
DEFAULT_SLIPPAGE = 0.001         # 千一
TRADING_DAYS_PER_YEAR = 244      # A 股年平均交易日
RISK_FREE_RATE = 0.025           # 无风险利率，用于夏普
