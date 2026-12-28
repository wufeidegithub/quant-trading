"""生成 A 股模拟盘记录表（做T / 龙虎榜）。

产出带公式与自动汇总的 xlsx 工作簿，可直接填写使用：

    python scripts/build_sim_journal.py                 # 两张表都生成到 output/journal/
    python scripts/build_sim_journal.py --kind t        # 只生成做T记录表
    python scripts/build_sim_journal.py --kind lhb --out-dir output/journal
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.journal import build_lhb_sim_workbook, build_t_sim_workbook  # noqa: E402

BUILDERS = {
    "t": ("做T模拟盘记录表.xlsx", build_t_sim_workbook),
    "lhb": ("龙虎榜模拟盘记录表.xlsx", build_lhb_sim_workbook),
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="生成 A 股模拟盘记录表（做T / 龙虎榜）")
    parser.add_argument(
        "--kind", choices=["t", "lhb", "all"], default="all", help="生成哪张表，默认 all"
    )
    parser.add_argument(
        "--out-dir",
        default=str(Path(__file__).resolve().parent.parent / "output" / "journal"),
        help="输出目录，默认 output/journal/",
    )
    args = parser.parse_args(argv)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    kinds = ["t", "lhb"] if args.kind == "all" else [args.kind]
    for kind in kinds:
        filename, builder = BUILDERS[kind]
        path = out_dir / filename
        builder().save(path)
        print(f"[ok] {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())