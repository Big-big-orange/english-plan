#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sent_today.py —— 判断「北京时间今天」是否已经成功发过一封。

为什么需要它：GitHub 的 schedule 不是闹钟，实测这批 run 比 01:00 晚 4–21 小时，
所以 workflow 现在挂了一天多个 cron 槽位（01:00 / 04:00 / 07:00 / 10:00 / 14:00）。
第一个跑成功之后，后面的槽位必须能认出「今天已经发过了」并直接退出，否则会刷一堆邮件。

用法：python .github/scripts/sent_today.py
退出码 0 = 已发过（调用方应跳过发送）；1 = 还没发（继续发）
"""

import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request

TZ = dt.timezone(dt.timedelta(hours=8))  # 北京时间


def main() -> int:
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not token or not repo:
        # 本地/手动跑的时候没有这些变量，就别拦着
        print("[guard] 没有 GH_TOKEN / GITHUB_REPOSITORY，跳过重复检查")
        return 1

    url = (f"https://api.github.com/repos/{repo}/actions/workflows/daily-mail.yml"
           f"/runs?per_page=50")
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            runs = json.load(resp).get("workflow_runs", [])
    except (urllib.error.URLError, ValueError) as e:
        print(f"[guard] 查询失败（{e}），保守起见照常发送")
        return 1

    today = dt.datetime.now(TZ).date()
    for r in runs:
        if r.get("conclusion") != "success":
            continue
        created = dt.datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")).astimezone(TZ)
        if created.date() == today:
            print(f"[guard] 北京时间 {today} 已发过（run #{r['run_number']} @ {created:%H:%M}），本次跳过")
            return 0
    print(f"[guard] 北京时间 {today} 还没发过，继续")
    return 1


if __name__ == "__main__":
    sys.exit(main())
