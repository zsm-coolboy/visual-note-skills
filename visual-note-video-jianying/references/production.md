# 生产手册：从工程目录到 mp4

所有渲染命令在库根目录跑（`cd "$LIB"`），Python 用库里的 venv：POSIX 是 `.venv/bin/python`，Windows 是 `.venv\Scripts\python.exe`。

## 0. 一次性环境

Windows 一条命令（推荐）：

```powershell
powershell -ExecutionPolicy Bypass -File <skill>\scripts\setup_lib.ps1 -Dir C:\Users\<你>\lemo-opuscar
```

Linux / macOS（没有 setup.sh，手动做同样四步）：

```sh
git clone https://github.com/lemomo-ai/lemo-opuscar.git && cd lemo-opuscar   # 有就 git pull
python3 -m venv .venv
.venv/bin/pip install numpy scipy soundfile soxr pillow fonttools
npm install
```

系统工具：Node 20+、ffmpeg 4.4+、Python 3.11+。库里的 `core/render/mux.sh` 要 ffmpeg 7，用本模板自带的 `mux.py`（两遍 loudnorm，4.4 就能跑）。

云主机上装 playwright 浏览器会 EACCES（`/opt/vm/preinstall/ms-playwright/__dirlock`），直接跳过，改用预装浏览器：

```sh
export PLAYWRIGHT_CHROME=/opt/vm/preinstall/ms-playwright/chromium_headless_shell-1169/chrome-linux/headless_shell
```

`faster-whisper` 可选（只给 edge-tts 那条链路做逐词校对）：装了 `build.sh` 会跑校对；没装就跳过，逐字时间按字重估算。剪映配音版不用 whisper。

## 1. 起项目

```sh
sh <skill>/scripts/new_film.sh <项目目录> "$LIB"
```

Windows：

```powershell
powershell -ExecutionPolicy Bypass -File <skill>\scripts\new_film.ps1 <项目目录> -Lib "$LIB"
```

得到：

```
<项目目录>/
├── index.html        渲染模板（长纸 + 画笔 + 贴纸 + 字幕），一般不用改
├── content.json      画面内容（你写这个）
├── timing.py         语音 → 逐字时间 + srt
├── mix.py            旁白 + 拟音（无 BGM）
├── mux.py            合画面与音轨，两遍 loudnorm 到 −14 LUFS
├── build.sh          一条命令出片（Linux / macOS）
├── build.ps1         等价流程（Windows）
├── tools/fonts.sh    三支 OFL 手写字体（POSIX）
├── tools/fonts.ps1   同上（Windows）
├── voice/lines.json  旁白（你写这个）
├── assets/           真实素材（图片）
├── lib.path          指向库的路径
└── out/ stills/
```

## 2. content.json

```json
{
  "dur": 62,
  "blocks": [
    {"type":"cover","line":"v01","kicker":"EP.01 · 成本","head":"三行标题\n用\\n换行","sub":"副标题一行","icons":["sparkle","bulb","heart"],"thumb":"assets/01.jpg"},
    {"type":"photo","line":"v02","img":"assets/02.jpg","ratio":"3:4","label":"01","cap":"图注一句","note":"说明一句","icon":"clock"},
    {"type":"point","line":"v03","head":"关键词","lines":["要点一","要点二"],"icon":"coin","thumbs":["assets/03.jpg"]},
    {"type":"stat","line":"v04","head":"小标题","num":"1/100","unit":"注解一行","note":"一句话解释","icon":"fire","thumbs":["assets/04.jpg"]},
    {"type":"list","line":"v05","head":"清单标题","items":["第一条","第二条","第三条"],"icon":"tag"},
    {"type":"quote","line":"v06","text":"便签上的一句话","by":"— 署名"},
    {"type":"checklist","line":"v07","head":"一页记住","items":["结论一","结论二","结论三"],"foot":"VISUAL NOTE · END","icon":"checkmark","credits":["图片：…（CC BY 4.0）"]}
  ]
}
```

字段规则：

- `line` 绑定旁白行 id，块的开始时间自动取该句起点（`timing.json`）。没有 `line` 时用 `t` 秒。
- `dur` 先随便写，`timing.py` 会按真实语音改成实际片长。
- `photo.ratio` 默认 `3:4`（竖屏最满），也可 `4:3 / 1:1 / 16:9`；`big:true` 更宽。图片按 cover 裁切，不拉伸。
- `thumb/thumbs` 是 240×280 的小真实素材贴纸，用在封面右下、观点块/数字块/清单块右侧；同一张图不要在两处重复。
- 每个块只能用一个 `icon`；全片不许重复。可用：`sparkle star bulb clock pin tag heart smile leaf book fire magnifier coin question arrowdown checkmark`。
- `cover.icons` 三个，也别和后面重复。
- `checklist.credits` 是片尾 CREDITS 行（≤5 条，每条 ≤30 字），必须和 `materials.md` 记录的来源一致。
- 字数上限（超了自动缩字号并 `console.warn`）：封面标题每行 ≤ 9 字、副标题 ≤ 18 字；photo 图注 ≤ 16 字、说明 ≤ 24 字；point 关键词 ≤ 8 字、要点 ≤ 16 字；stat 数字 ≤ 6 字符、注解 ≤ 18 字、解释 ≤ 22 字；list 每条 ≤ 16 字；checklist 每条 ≤ 15 字。写完跑 `python3 scripts/check_content.py content.json`。
- 一张片子 6–9 个块。少于 6 个显得空，多于 9 个镜头会赶；真素材块（photo）建议 ≥ 2 块。

## 3. voice/lines.json

```json
[
 {"id":"v01","text":"AI 把一件事的成本，打到了零。","en":"AI took the cost of making things to zero.","voice":"zh-CN-XiaoxiaoNeural","rate":"+6%"},
 {"id":"v02","text":"三年才做出来的东西，现在三天。","say":"三年才做出来的东西，现在三天。"}
]
```

- 一行 = 一句字幕。中文一句 12–22 字最稳；超过 26 字拆句，否则字幕挤成两行。
- `text` 进字幕；`say` 是真正朗读的写法（数字、缩写）；`en` 可选，写了就是双语字幕。
- 语速 `rate` 用 `+6%` 到 `+12%`，默认 +6%。

## 4. 跑

```sh
sh build.sh stills     # 先出静帧（1.2s、6s、12s + 每 2 秒），检查画面
sh build.sh            # 配音 → 校对 → 时间 → 画面 → 拟音 → 合成
sh build.sh video      # 只重渲画面（配音没问题时）
```

Windows 用同名 `.ps1`（`build.ps1` 内部已含 `timing.py` → `events.mjs` → `video.mjs` → `mix.py` → `mux.py`，任一步失败直接抛错，不会假成功）：

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1 stills
powershell -ExecutionPolicy Bypass -File .\build.ps1 -Workers 2
powershell -ExecutionPolicy Bypass -File .\build.ps1 video
```

- 画面参数固定：`--size 1080x1920 --fps 24`，2–3 个 worker。
- 渲染耗时：本机 Windows 实测 2 worker ≈25 帧/秒（15 s 片 13 s 渲完）；云主机可能只有 1–2 帧/秒，28 s 要 5 分钟以上，别拿云主机的数字判断本机。
- 断点重渲：`node core/render/video.mjs "$HERE" --size 1080x1920 --from 20 --to 30 --out ...` 只渲一段，最后整片再合。

## 5. 画面结构（改模板前必读）

- 世界坐标 = 一张宽 1080、高 `pageH` 的长纸，y 向下增长。镜头一路向下推。
- 抖音竖屏安全区（1080×1920）：上 150、下 360、右 120、左 60。页面左右边距 `M = 120`，正文 x ∈ [120, 960]；画布上方 y < 150 留给 tabs/search。
- 块高由内容算（`contentSpan`）。镜头是**跟笔**的：`PEN_SCREEN = 1080`，跟的是**此刻正在动的元素**（`focusY(t)` 取 EL 里 `wy` 最大且在动的那个），不是按块进度插值；两笔之间沿用上一笔（`LAST_FY`），不会掉回块头。
- 镜头每帧（1/24 s）采一次 `camTarget`，再用临界阻尼弹簧（`ω=8`，`a = ω²(target−y) − 2ωv`）平滑 `y` 和 `z`；`keyCam` 帧间线性插值。禁止退回 0.25 s 采样 + 每段 smoothstep，那会 4 Hz 一顿一顿。
- 文本块的 `y` 就是 `penCam(focusY)`，笔尖恒在 1080，不在块底停死；换块时从当前机位用 0.6 s `easeInOut` 接到新块目标，镜头在 `b.vt − 0.65`（`CAM_LEAD`）就开始动，笔再落。
- 每块提前 0.45 s 起笔（`LEAD_DRAW`）；新块内容一律裁在 `BODY_B = 1320` 以内，字幕带 1320–1920 是干净纸面。首块 `vt = -0.75`，第 0 帧就在写封面标题，禁止开头空白。
- `photo / cover` 不跟笔：整块按 150–1236 安全区取景，`h > 1086` 时自动缩 `z = (SAFE_B−SAFE_T)/h`，停稳后整张在安全区内。
- 顶部 `0–190 px` 叠一层纸色线性渐隐（`rgba(251,250,246)` 100%→0），压在 150 px 的抖音 tabs/search 带上，字是淡出不是硬切。
- 全片没有空白帧：块间用波浪箭头 / 三点 / 星线（`drawGapBridge`）连起来。
- 字幕是**方框**：`bw = min(840, 文字宽 + 104)`、`bh = 186`，`by = SUB_PY − 93`（**框顶 1357、框底 1543**），白底 `#FFFDF8` + 2.6 px 墨线 + 7/9 px 投影 + 左上角一小块黄。两行英文在框内第二行（26 px）。锚点 `SUB_Y = -490` 是唯一常量（`SUB_PY = H/2 − SUB_Y`），箱体 x 120–960。
- 逐字高亮是**荧光笔块**（`rgba(255,214,10,0.66)` + multiply），按 `subs.json` 的 `chars[i].t` 亮，标点跟着前一个字一起亮；没念到的字用 50% 浅墨。
- 内容安全区：x ∈ [120, 960]，屏幕 y ∈ [150, 1320]；字幕框 1357 上方必须留白，下方 1560 起是抖音文案条。
- 左页边有竖排 `03/07` 页码（纸面家具，不参与内容）。
- 逐字变黄读 `subs.json` 的 `chars[i].t`；没有 words.json 时 `timing.py` 按字数均分，仍能对齐。

## 6. 常见故障

| 症状 | 原因 / 处理 |
|------|-------------|
| `BOOT FAILED: ...` | 打开 `stills` 里任一帧看 console 输出；多半是 content.json 语法或图片路径 |
| 画面全空 | `READY` 没置位：字体没下全 → `sh tools/fonts.sh <项目>` |
| 字幕不出现 | 缺 `subs.json`；先跑 `timing.py` |
| 字幕错位 | 用了 `--from` 局部渲染时 `window.DUR` 与整片不一致；整片渲染即可 |
| 字幕被内容压住 | 查三处：`BODY_B = 1320` 的底部 clip 还在；`drawSubs` 的框顶是 `SUB_PY − 93 = 1357`（不是 −74）；`b.vt` 别把整块提前到字幕带上。改块高后抽块切换前后各一帧 |
| 镜头跳动 / 一卡一卡 | 确认 `buildCam` 是逐帧 + 弹簧、`keyCam` 线性；若仍顿，先查 `focusY` 有没有断（元素没传 `wy`）或 `LAST_FY` 被清空，再看 `CAM_LEAD` 是否小于 0.5 导致镜头追不上笔 |
| 写字声太响 | `mix.py` 里 `pen/marker` 幅度和 `19 dB` 分离度，别去掉 |
| 图片变形 | `ratio` 和实际图片比例差太远；模板按 cover 裁切，不会拉伸 |
| 渲染报音频被截断 | 片尾留白不够：`timing.py` 的 `TAIL` 保证 7 s，别手改 `dur` |
| 中文字体报错 | 字体是整包 1.5 MB TTF，路径 `fonts/ZCOOLKuaiLe-Regular.ttf` |

## 7. 交付

`out/film.mp4`（1080×1920, 24 fps, −14 LUFS, 无 BGM）+ `subs.srt` + `out/poster/t_*.jpg` 封面 + 整个工程目录 + `storyboard.md`。

片尾 CREDITS 只写真实用到的素材来源；不要 LemoLab 署名（那是库的样片才有的）。
