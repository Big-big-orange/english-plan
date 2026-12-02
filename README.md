# english-plan

12 个月英语自学计划（旅游英语 + 远程工作英文会议），每天早上自动发一封「今天做什么」到邮箱。
发送时刻不保证准点（GitHub 的 cron 是共享队列，实测晚 4–21 小时），但**每个北京时间自然日只发一封**，
而且邮件跟「你学完没」走、不跟日历走 —— 迟到一小时或迟到一天都不会漏课。

- `english-plan.md` —— 52 周打卡表，每天一条具体动作，App 名字写死在里面
- `english-mail-reminder.py` —— 读 md，生成邮件，通过 163 SMTP 发送（纯标准库）
- `.github/workflows/daily-mail.yml` —— 云端跑，不依赖本机开机；一天 5 个 cron 槽位 + `sent_today.py` 去重，保证每天只一封
- `progress.json` —— 进度锚点（已完成到第几课），决定「今天发哪一课」
- `.github/scripts/sent_today.py` —— 查「北京时间今天是否已发过」，防止多个 cron 槽位重复发信

## 一次性配置（10 分钟）

### 1. 建仓库并推送

```bash
# 在 GitHub 网页上新建仓库，名字 english-plan，选 Private
cd D:/Code/PI/03_英语学习/english-plan-repo
git remote add origin https://github.com/Big-big-orange/english-plan.git
git branch -M main
git push -u origin main
```

> 第一次推送会弹浏览器要求登录，用你的 GitHub 账号授权即可（Git Credential Manager）。

### 2. 加 Secret

仓库 → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**

- Name：`ENGLISH_MAIL_CONFIG`
- Secret：把下面这段填进去（换成你的授权码）

```json
{
  "smtp_host": "smtp.163.com",
  "smtp_port": 465,
  "user": "bigbigrao_model@163.com",
  "auth_code": "你的16位授权码",
  "to": "bigbigrao_model@163.com",
  "sender_name": "English Coach",
  "start_date": "2026-11-03",
  "trip_date": "2027-11-02",
  "tz_offset_hours": 8
}
```

### 3. 手动跑一次验证

仓库 → **Actions** → 左侧 `english-mail` → 右侧 **Run workflow** → 绿色按钮

跑完看日志，最后一行是 `已发送: [英语] ...` 就成功了。

## 进度模式：邮件跟着「你学完没」走，不跟日历走

日历和进度一定会分叉（生病、出差、单纯没学），所以「第几天」由 `progress.json` 决定，
日历只用来算倒计时和落后天数。落后了也不会被日历甩下——第二天发来的还是同一课。

```bash
python english-mail-reminder.py --checkin        # 今天这课上完，进度 +1
python english-mail-reminder.py --checkin 14     # 直接对齐到「已完成 14 课」
python english-mail-reminder.py --dry-run        # 看看明天那封信长什么样
git add -A && git commit -m "checkin: day 15" && git push
```

`--checkin` 会同时做两件事：把 `english-plan.md` 里那一天的行改成 ✅，并推进 `progress.json`。
给绝对值（`--checkin 14`）等于重定基线：第 1–14 课标 ✅、第 15 课以后退回 ☐，所以补账和纠错都用它，
**不要手改 `progress.json`**，否则计划表和进度锚点会打架。
邮件头部会印上「进度 第 N 课 / 364 · 日历第 M 天 · 落后 K 天」，落后 ≥7 天时额外附一段补课办法。

> 每次打卡都要 commit + push，否则云端读到的还是旧进度。
> 没有 `progress.json` 时脚本退回原来的日历模式（向后兼容）。

## 日常怎么用

| 想做什么 | 怎么做 |
|---|---|
| 每天自动收信 | 什么都不用做，01:00 自动发 |
| 今天没收到 | Actions 里看那次 run 的日志，或补跑一次 Run workflow |
| 改计划 | 直接改 `english-plan.md` 里对应那周的文字，push 上去，第二天生效 |
| 打卡 | 双击 `checkin.bat`（= `--checkin` + commit + push），或手跑 `python english-mail-reminder.py --checkin` |
| 落后了 | 什么都不用改，邮件自动停在「下一课」；按邮件里的补课办法追 |
| 换邮箱/授权码 | 改 Secret，不用改代码 |

```bash
git add -A && git commit -m "week(07): 5/7 天，卡点=didja 连读" && git push
```

## 需要注意

- **延迟（实测数据）**：2026-11-04 ~ 12-02 共 29 次定时 run，全部成功的，但比 01:00 晚
  **3.9–21.3 小时**（中位 6.7 小时）：多数在 05:00–11:00 到，最晚一次 22:18。这不是脚本慢
  （job 本身只跑 10–17 秒），是 GitHub 免费队列对「每天只跑一次的低活跃仓库」降权调度。
  想更准点只有两条路：① 外部定时器（cron-job.org / Cloudflare Cron）到点调 `workflow_dispatch`，
  需要配一个只带 `Actions: write` 的 PAT；② 本机 Windows 任务计划程序跑 `run-mail.bat`，但要开机。
- **重复保护**：`.github/scripts/sent_today.py` 会读本 workflow 今天的 run 列表，
  已有成功记录就直接退出，所以多槽位不会刷重复邮件。
- **60 天不活跃会被停**：仓库连续 60 天没有任何提交，定时任务会被自动禁用。每周打卡 commit 一次就不会触发。
- **额度**：私有仓库免费 2000 分钟/月，这个任务每天约 20 秒，一个月不到 10 分钟。
- **失败会通知**：脚本报错会让 job 失败，GitHub 会发邮件提醒你（就发到你 GitHub 注册邮箱）。
- **别把授权码提交进仓库**：`.gitignore` 已屏蔽 `english-mail.config.json`，Secret 里的值只有 Actions 能读。

## 本地想手动发一封

```bash
cp english-mail.config.example.json english-mail.config.json   # 首次
python english-mail-reminder.py --dry-run     # 预览
python english-mail-reminder.py --test        # 真发
```
