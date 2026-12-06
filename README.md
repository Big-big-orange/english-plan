# english-plan

12 个月英语自学计划（旅游英语 + 远程工作英文会议），每天北京时间 01:00 由 **cron-job.org** 触发一次 GitHub Actions，把「今天做什么」发到邮箱。

两个设计前提：

1. **邮件跟「你学完没」走，不跟日历走**（`progress.json`）——落后了也不会被日历甩下，第二天发来的还是同一课。
2. **每天最多一封**（`sent_today.py` 去重）——外部定时器、GitHub 兜底 cron、手动触发，谁先成功谁发。

## 文件

| 文件 | 作用 |
|---|---|
| `english-plan.md` | 52 周打卡表，每天一条具体动作，App 名字写死在里面 |
| `english-mail-reminder.py` | 读 md，生成邮件，通过 163 SMTP 发送（纯标准库） |
| `progress.json` | 进度锚点（已完成到第几课），决定「今天发哪一课」 |
| `checkin.bat` | 双击打卡：读 `checkin.ini` → 打卡 → commit → push，一步到位 |
| `checkin.ini` | 只放一个数字：`DAY=已完成到第几课`。双击前想改就改它 |
| `checkin_ini.py` | `checkin.bat` 的小助手，负责读写 `checkin.ini`（给 batch 输出纯 ASCII） |
| `.github/workflows/daily-mail.yml` | 实际发信的 job（被外部 cron 触发；GitHub 自己的 cron 保留作兜底） |
| `.github/scripts/sent_today.py` | 查「北京时间今天是否已发过」，重复就跳过 |

## 发送链路

```
cron-job.org  01:00 Asia/Shanghai
  └─ POST /repos/.../actions/workflows/daily-mail.yml/dispatches   {"ref":"main"}
       └─ Actions run
            ├─ sent_today.py：北京今天已有 success 的 run？ → 有则直接退出
            ├─ python english-mail-reminder.py
            └─ 163 SMTP → 邮箱
```

GitHub 自带 cron 的延迟是**小时级**（实测见文末），只是兜底：外部定时器成功的那天，兜底跑起来会被去重挡住。

## 一次性配置

### 1. 仓库

```bash
cd D:/Code/PI/03_英语学习/english-plan-repo
git remote add origin https://github.com/Big-big-orange/english-plan.git
git branch -M main
git push -u origin main
```

> 当前是公开仓库：Actions 不计分钟数。转 Private 也够用（每天 1 分钟以内）。
> 第一次推送会弹浏览器要求登录，用 GitHub 账号授权即可（Git Credential Manager）。

### 2. Secret

仓库 → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**

- Name：`ENGLISH_MAIL_CONFIG`
- Secret：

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

### 3. cron-job.org（准点触发，替代 GitHub cron）

**a. 建一个最小权限的 PAT**

GitHub → **Settings → Developer settings → Fine-grained tokens → Generate new token**

- **Repository access**：Only select repositories → `english-plan`
- **Permissions**：`Actions` → **Read and write**（其余全部 No access）
- **Expiration**：90 天

**b. 在 cron-job.org 里 Import from cURL**，粘贴：

```bash
curl -sS -X POST "https://api.github.com/repos/Big-big-orange/english-plan/actions/workflows/daily-mail.yml/dispatches" -H "Accept: application/vnd.github+json" -H "Authorization: Bearer github_pat_把你的token" -H "X-GitHub-Api-Version: 2022-11-28" -H "Content-Type: application/json" -d "{\"ref\":\"main\"}"
```

导入后确认这几项：

| 字段 | 值 |
|---|---|
| Method | `POST` |
| URL | `https://api.github.com/repos/Big-big-orange/english-plan/actions/workflows/daily-mail.yml/dispatches` |
| Headers | `Accept`、`Authorization`、`X-GitHub-Api-Version`、`Content-Type` 四条都在 |
| Body | `{"ref":"main"}` |

**c. 计划设置**

| 项 | 值 |
|---|---|
| Schedule | Every 1 day，`01:00` |
| Timezone | **`Asia/Shanghai`**（默认是 UTC，选错就成 09:00 收信） |
| Timeout | 30 秒 |
| Retry | 失败重试 2 次，间隔 5 分钟 |
| Notifications | 开启 failure email |

期望响应是 **`204`**（成功无 body）：`401` = token 失效，`403` = 少了 `Actions: write`，`404` = 仓库/文件名不对。

### 4. 验证

```bash
curl -sS -o /dev/null -w "%{http_code}\n" -X POST \
  "https://api.github.com/repos/Big-big-orange/english-plan/actions/workflows/daily-mail.yml/dispatches" \
  -H "Accept: application/vnd.github+json" \
  -H "Authorization: Bearer github_pat_你的token" \
  -H "X-GitHub-Api-Version: 2022-11-28" \
  -H "Content-Type: application/json" \
  -d '{"ref":"main"}'
```

返回 `204` 后，几秒内 Actions 会出现一条 `event = workflow_dispatch` 的 run，日志最后一行是 `已发送: [英语] ...`。
（如果当天已经发过，这条 run 会在去重那里退出，日志是 `[guard] 北京时间 ... 已发过`，属正常。）

## 进度模式：邮件跟着「你学完没」走

日历和进度一定会分叉（生病、出差、单纯没学），所以「第几课」由 `progress.json` 决定，
日历只用来算倒计时和落后天数。

**日常打卡：直接双击 `checkin.bat`。** 不需要开终端、不需要记命令。

```
双击 checkin.bat
  ├ 读 checkin.ini（DAY=已完成到第几课）
  ├ DAY == 进度记录 → 自动打卡下一课
  ├ DAY != 进度记录 → 按 DAY 重定基线（补账 / 纠错）
  └ 打卡 + commit + push，然后把新的数字写回 checkin.ini
```

**补账或纠错**：编辑 `checkin.ini` 里的 `DAY=`，保存，再双击。

```
DAY=14   # 记录作废，退回「已完成第 14 课」，第 15 课起重新来
DAY=20   # 一口气补到第 20 课（第 15–20 课全部标 ✅）
```

想不打开 ini 也行，命令行带参数（Git Bash 要加 `./`）：

```bash
./checkin.bat 14                            # = 把 DAY 写成 14 再双击
python english-mail-reminder.py --dry-run   # 看看明天那封信长什么样
python checkin_ini.py anchor                # 当前记录：已完成到第几课
```

`--checkin` 同时做两件事：把 `english-plan.md` 里那一天的行改成 ✅，并推进 `progress.json`。
给绝对值（`--checkin 14`）等于重定基线：第 1–14 课标 ✅、第 15 课以后退回 ☐。
**不要手改 `progress.json`**，否则计划表和进度锚点会打架。

邮件头部会印「进度 第 N 课 / 364 · 日历第 M 天 · 落后 K 天」，落后 ≥7 天时额外附一段补课办法。
没有 `progress.json` 时脚本退回日历模式（向后兼容）。

> 打卡必须 push：云端读到的是仓库里的 `progress.json`，本地 commit 不 push 等于没打卡。

## 日常怎么用

| 想做什么 | 怎么做 |
|---|---|
| 每天自动收信 | 什么都不用做，cron-job.org 01:00 触发 |
| 今天没收到 | Actions 里看当天那次 run 的日志；也可以在 cron-job.org 点 Test run |
| 今天想强制重发 | 本地 `python english-mail-reminder.py --test`（当天已发过时，云端触发会被去重挡住） |
| 打卡 | 双击 `checkin.bat` |
| 补账 / 纠错 | 改 `checkin.ini` 的 `DAY=`，保存，双击 `checkin.bat` |
| 改计划 | 改 `english-plan.md` 对应那周的文字，push，明天生效 |
| 落后了 | 什么都不用改，邮件自动停在「下一课」，按邮件里的补课办法追 |
| 换邮箱/授权码 | 改 Secret，不用改代码 |

## 需要注意

- **主力是 cron-job.org，GitHub cron 只是兜底**：2026-11-04 ~ 12-02 的 29 次 GitHub 定时 run 全部成功，
  但比 01:00 晚 **3.9–21.3 小时**（中位 6.7 小时），最晚一次 22:18——job 本身只跑 10–17 秒，
  是 GitHub 对「每天只跑一次的低活跃仓库」降权调度。所以准点交给外部定时器。
- **PAT 90 天到期**：届时 cron-job.org 开始返回 401，邮件回落到兜底 cron（早上才到）。到期前记得换新 token，
  或看 cron-job.org 的失败邮件提醒。
- **别点 `Disable workflow`**：会把 `workflow_dispatch` 一起禁掉，外部触发直接 404。要停就改 yml 里的 cron。
- **去重只认 success**：发信失败不会占用当天的名额，后面的兜底槽位会自动重试。
- **60 天不活跃**：只停 GitHub 自己的 `schedule` 槽位，外部 dispatch 不受影响；正常打卡每周都有 commit，碰不到。
- **失败会通知**：job 失败时 GitHub 会发邮件到注册邮箱；cron-job.org 那边也开了 failure email，两头都有。
- **别把授权码提交进仓库**：`.gitignore` 已屏蔽 `english-mail.config.json`，Secret 里的值只有 Actions 能读。
- **录音不进仓库**：`.gitignore` 已屏蔽 `audio/`、`*.m4a`、`*.wav`、`*.mp3`，避免 `git add -A` 把几十 MB 录音推上去。

## git 连不上 GitHub（中国大陆，已解决）

现象：浏览器能打开 github.com，但 `git push` 报
`Failed to connect to github.com:443 after 21081 ms` 或 `Recv failure: Connection was reset`。

原因：浏览器跟随「系统代理」，而 **git 只认自己的 `http.proxy`，不读系统代理**，
所以看起来「网是通的」，git 却在直连 443——再加上 `github.com` 的 DNS 被污染。

### 现在走 SSH over 443，不依赖代理

```
origin = ssh://git@ssh.github.com:443/Big-big-orange/english-plan.git
```

这条通道走 443 端口的 SSH 协议，既没有 TLS SNI 特征、也不指向被污染的 IP，实测：

```
$ ssh -p 443 -T git@ssh.github.com
Hi Big-big-orange! You've successfully authenticated, but GitHub does not provide shell access.
```

好处：**代理开不开、端口是不是 7897，都不影响 git**，也不用维护 `http.proxy` 配置
（仓库里那份全局代理配置已经撤掉了）。

想让它对别的仓库也生效（以后 clone 用 `git@github.com:...` 也能走 443），写 `~/.ssh/config`：

```
Host github.com
  HostName ssh.github.com
  Port 443
  User git
```

### 万一 SSH 也被挡，回落到 HTTPS + 代理

```bash
git remote set-url origin https://github.com/Big-big-orange/english-plan.git
git config --global http.https://github.com.proxy http://127.0.0.1:7897
git ls-remote origin main            # 列出 sha 就是通了

# 代理关掉后要撤，否则会报「连不上 127.0.0.1:7897」
git config --global --unset http.https://github.com.proxy
```

端口不确定时先查（Clash Verge 默认 7897，Clash for Windows 常见 7890，V2RayN 的 HTTP 端口通常 10809）：

```bash
netstat -ano | findstr LISTENING | findstr /r ":789[0-9] :10809"
curl -x http://127.0.0.1:7897 -o /dev/null -w "%{http_code}
" https://github.com   # 200 即代理可用
```

## 本地想手动发一封

```bash
cp english-mail.config.example.json english-mail.config.json   # 首次
python english-mail-reminder.py --dry-run     # 预览，不发
python english-mail-reminder.py --test        # 真发（绕过去重）
```
