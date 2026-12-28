# quant-trading

A 股量化交易工程 —— 数据采集、指标计算、策略回测与自动化调度。

## 技术栈

| 用途 | 选型 |
|---|---|
| 数据处理 | pandas / numpy |
| 行情数据 | akshare（A 股免费数据源） |
| 回测引擎 | Backtrader |
| 技术指标 | TA-Lib |
| 可视化 | matplotlib / plotly |
| 配置与日志 | PyYAML / loguru |

## 目录结构

```
quant-trading/
├── config/                 配置层
│   ├── settings.py         全局常量与路径
│   └── config.yaml         可调参数（标的池、时间区间、策略参数）
├── src/                    核心代码
│   ├── data/               数据层：拉取 → 清洗 → 落地
│   │   ├── fetcher.py      akshare 行情拉取
│   │   ├── cleaner.py      缺失值、停牌、复权处理
│   │   └── storage.py      本地缓存读写（parquet）
│   ├── indicators/         技术指标
│   │   └── ma.py           均线类指标
│   ├── strategies/         交易策略
│   │   ├── base.py         策略基类（统一接口）
│   │   └── ma_cross.py     双均线策略示例
│   ├── backtest/           回测
│   │   ├── engine.py       回测调度
│   │   └── metrics.py      绩效指标：年化、回撤、夏普
│   ├── risk/               风控
│   │   └── position.py     仓位管理
│   ├── journal/            模拟盘记录表（做T / 龙虎榜，openpyxl 生成 xlsx）
│   │   ├── common.py       表头样式与辅助函数
│   │   ├── t_sim.py        做T模拟盘记录表
│   │   └── lhb_sim.py      龙虎榜模拟盘记录表
│   └── utils/              通用工具
│       └── logger.py       日志
├── scripts/                自动化脚本
│   ├── daily_update.py     每日行情更新（可挂定时任务）
│   ├── run_backtest.py     执行回测并出报告
│   └── build_sim_journal.py 生成模拟盘记录表（做T / 龙虎榜）
├── data/                   数据落地（不入库，见 .gitignore）
│   ├── raw/                原始行情
│   ├── processed/          清洗后数据
│   └── cache/              临时缓存
├── output/                 回测产出
│   ├── reports/            绩效报告
│   ├── charts/             净值曲线等图表
│   └── journal/            模拟盘记录表 xlsx（不入库）
├── notebooks/              研究用 Jupyter
├── tests/                  单元测试（含 test_journal.py）
└── docs/                   策略文档（sim-journal.md 为模拟盘记录表说明）
```

## 快速开始

```bash
# 1. 创建虚拟环境
python -m venv .venv
source .venv/Scripts/activate      # Git Bash
# .venv\Scripts\activate.bat       # cmd

# 2. 安装依赖
pip install -r requirements.txt

# 3. 拉取数据
python scripts/daily_update.py

# 4. 跑回测
python scripts/run_backtest.py

# 5. 生成模拟盘记录表（做T / 龙虎榜 → output/journal/）
python scripts/build_sim_journal.py
```

## 模拟盘记录表

`src/journal/` 把“先模拟 20 笔再上真钱”的纪律做成两张可填写的 xlsx：

| 工作簿 | 子表 | 要点 |
|---|---|---|
| 做T模拟盘记录表 | 记录表 / 汇总 / 规则（先读） | 正T/反T、价差、手续费（万1）、净盈亏自动算；满 20 次按累计与胜率自动判定“停 / 可小仓试” |
| 龙虎榜模拟盘记录表 | 交易记录 / 汇总 / 规则（先读） / 示例 | T 日信号 → T+1 是否成交 → 卖出复盘；佣金+印花税+过户费联动参数区；含下拉校验 |

详见 [docs/sim-journal.md](docs/sim-journal.md)。

## 设计约定

- **数据分层**：原始数据只拉一次存 `data/raw/`，清洗结果存 `data/processed/`，避免重复请求数据源。
- **策略接口统一**：所有策略继承 `src/strategies/base.py` 的 `BaseStrategy`，实现 `generate_signals()`，便于批量回测对比。
- **配置外置**：标的、时间区间、策略参数都写在 `config/config.yaml`，不硬编码在代码里。
- **数据不入库**：行情数据和回测输出体积大，已在 `.gitignore` 中排除。

## 说明

本项目仅供策略研究与学习使用，不构成任何投资建议。