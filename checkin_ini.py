#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
checkin_ini.py —— 维护 checkin.ini 里的「已完成到第几课」，让双击打卡不用记命令。

  python checkin_ini.py read          # 输出: <target> <mode> <anchor>
                                      #   mode = plus  (正常打卡，下一课)
                                      #        = reset (ini 与记录的进度不同 → 重定基线)
  python checkin_ini.py write 15      # 把 ini 的 DAY 改回 15

checkin.bat 只负责读这两行输出，不自己解析文本，避免 batch 里的编码/引号坑。
"""

import json
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
INI = BASE / "checkin.ini"
PROGRESS = BASE / "progress.json"
TOTAL_DAYS = 52 * 7

TEMPLATE = """# checkin.ini —— 已完成到第几课
#
# 用法：把下面这行数字改成「已经完成到第几课」，保存，然后双击 checkin.bat。
#   DAY=14  → 第 1–14 课已完成，下一课是第 15 课
#
# 双击时的判断规则：
#   · DAY 和 progress.json 一致（平时根本不用改） → 自动打卡下一课，然后把 DAY 改成新的值
#   · DAY 和记录不一致（补账 / 纠错）            → 直接重定基线到 DAY，第 DAY+1 课以后退回未完成
#
# 注意：这里写的是「已完成到」，不是「要打卡第几课」。
DAY={day}
"""


def read_anchor() -> int:
    try:
        data = json.loads(PROGRESS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return 0
    v = data.get("completed_through_day")
    if isinstance(v, bool) or not isinstance(v, int):
        return 0
    return max(0, min(TOTAL_DAYS, v))


def read_day():
    if not INI.exists():
        return None
    try:
        text = INI.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    m = re.search(r"^\s*DAY\s*=\s*(\d+)\s*$", text, re.I | re.M)
    return int(m.group(1)) if m else None


def write_day(n: int) -> None:
    INI.write_text(TEMPLATE.format(day=n).replace("\n", "\r\n"), encoding="utf-8", newline="")


def main(argv) -> int:
    if argv and argv[0] == "anchor":
        print(read_anchor())
        return 0

    if argv and argv[0] == "write":
        n = max(1, min(TOTAL_DAYS, int(argv[1])))
        write_day(n)
        print(n)
        return 0

    anchor = read_anchor()
    day = read_day()
    if day is None or day == 0:          # 首次使用 / 被清空 / 手滑写了 0
        write_day(anchor)
        day = anchor

    if day != anchor:
        print(f"{max(1, min(TOTAL_DAYS, day))} reset {anchor}")
    else:
        print(f"{min(TOTAL_DAYS, anchor + 1)} plus {anchor}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
