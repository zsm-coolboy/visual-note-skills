---
name: visual-note-video-jianying
description: 把一段中文文案做成 9:16 竖屏抖音「视觉笔记」视频：先用剪映「播客女」1.2 倍速配音，再基于 lemo-opuscar 生成分镜 html 并经用户确认后出片；真实素材优先，可爱 UI 小图不重复，字幕锁 y=-490 逐字变黄，连续流畅动画，无 BGM，片尾总结清单。当用户要求做视觉笔记/学霸笔记风格竖屏视频、指定剪映播客女 1.2 倍速配音、要求先看分镜再生成，或要求逐字黄高亮字幕与片尾清单时使用。
---

# 视觉笔记视频（剪映配音版）

一段文案 → 一页会自己写字的学霸笔记。旁白只认剪映「播客女」1.2 倍速，字幕是 y=-490 的方框，念到哪个字哪个字立刻变黄。

## 产物

- `<项目>\out\film.mp4`：1080×1920 / 24 fps / −14 LUFS / 无 BGM
- `<项目>\out\poster\*.jpg`、`subs.srt`、`storyboard.md`、`voice\out\vNN.wav`、整个工程目录

## 铁律（每次都查）

1. 9:16、1080×1920、24 fps；按抖音竖屏 UI 让位：**上 150 / 下 360 / 右 120 / 左 60**，关键内容放 x∈[120,960]、屏幕 y∈[150,1320]，顶部 0–190 做纸色渐隐；字幕箱宽 ≤840（120–960），框顶 1357、底 1543。内容层硬裁在 1320，任何一帧都不许压字幕。
2. 字幕是**方框**（宽随文字 ≤840、白底墨线），锚点 `SUB_Y = -490`（canvas 1450）全片一个常量，框中心不动；框顶 = `SUB_PY − 93 = 1357`；旁白念到的字立即被荧光笔涂黄，没念到的保持浅墨。
3. 镜头跟笔：跟的是**此刻正在画的元素**（不是块进度插值），正在写的那一笔落在屏幕 y≈1080，两笔之间沿用上一笔；逐帧采样 + 临界阻尼弹簧，`keyCam` 线性插值，禁止 0.25 s 采样/smoothstep 造成的一顿一顿。换块时镜头从当前机位 0.6 s 接过，比落笔再早 0.65 s 动；图片块整块落在安全区里停住，不跟笔。
4. 默认无 BGM，只留旁白 + 笔尖拟音，拟音要轻（旁白比拟音高 19 dB）。
5. 真实素材（照片/截图/界面）占比 ≥ 40%，小图贴纸不重复；每个块一个图标，全片不重复。
6. 配音只认剪映「播客女」1.2 倍速；找不到剪映或没有这个音色，停下来告诉用户，**不许用其他 TTS 冒充**。
7. 顺序固定：先配音 → 再分镜 html → 用户确认后才整片渲染。

## 工作流

### 0. 环境（第一次跑先做这一节）

- 当前任务必须在**本地电脑**（剪映跑在本机）。云电脑上先让用户切换，不要自己切。
- 一条命令装库（Windows，约 5–15 分钟，看网速）：

```powershell
powershell -ExecutionPolicy Bypass -File <skill>\scripts\setup_lib.ps1 -Dir C:\Users\<你>\lemo-opuscar
```

  它会下 lemo-opuscar 的 zip（不用 git）、建 `.venv` 装 numpy/scipy/soundfile/soxr/pillow/fonttools、`npm install`、装 playwright chromium。
- 不装浏览器（`-SkipBrowser`）也能出画面，但需要本机已有 Chrome；渲染时设 `PLAYWRIGHT_CHROME` 指向 chrome.exe。
- Linux / macOS：`git clone https://github.com/lemomo-ai/lemo-opuscar.git`，其余用同名 `.sh` 脚本。

### 1. 读文案、拆句

- 一句旁白 = 一行字幕 = 一个画面块。中文 12–22 字最稳，超过 26 字拆句。
- 定三样：一句话论点、3–5 个支撑事实/数字、结尾要记住的 3 条。
- 写 `voice\lines.json`：`id`（v01…）、`text`（上字幕）、`say`（朗读写法，数字/缩写）、`en`（可选双语）。

### 2. 剪映配音（先做，别跳）

按 `references/voice-jianying.md` 走：音色「播客女」、语速 1.2、一句一条、句间 0.25 s、导出 WAV 48 kHz 整轨到 `voice\jianying.wav`。

```powershell
python <skill>\scripts\split_voice.py --wav voice\jianying.wav --lines voice\lines.json --out voice\out --timeline voice\timeline.json
```

切出 `vNN.wav + dur.json`。**优先用 `--timeline`**（剪映/ASR 对齐得到的逐句 `t0/t1`，或 `[{id,t0,t1}]`）精确切片；没有时间轴才退回静音切分。逐句验听：不吞字、不改字、句尾不拖尾；单句有问题只重配那一句。
段数对不上就调 `--min-gap` 或重配连读的那句，不要硬凑。

### 3. 找真实素材

先搜再画，别用抽象图标糊过去。优先级、许可、下载校验、CREDITS 见 `references/materials.md`。

- 人物/产品/软件界面/新闻现场/真实数据 → 真实图；抽象关系、流程、对比 → 手绘或图表。
- 每张图下载后打开确认：≥1200 px、无水印、主体居中（模板按 cover 裁切）。

### 4. 分镜 html（必须停在这里等确认）

按 `references/storyboard.md` 写 `storyboard.md`（一句话方案、镜头表、素材清单含许可、声音表），
再写 `content.json`，用模板出几张静帧给用户看构图：

```powershell
powershell -ExecutionPolicy Bypass -File <项目>\build.ps1 stills
```

回复里给：总时长、每块画面、真实素材占比、哪几处手绘、片尾清单三句话。
**用户说完「可以」再往下，没确认不渲染整片。**

### 5. 出片

```powershell
cd <项目>
powershell -ExecutionPolicy Bypass -File .\build.ps1 -Workers 3     # 时间轴 → 画面 → 拟音 → 合成
```

- 时间轴由 `timing.py` 从真实配音生成，不手写 `t`；没有 `dur.json` 就先跑第 2 步。
- 渲染速度：本机实测 2 worker ≈25 帧/秒（15 s 片 13 s 渲完）；老机器或云主机可能掉到 1–2 帧/秒，别急着加 worker，先 `stills` 调版式。
- 片尾清单在音频结束后逐条打勾，CREDITS 只写真实用到的素材来源。

### 6. 自检（不过就改）

```powershell
python <skill>\scripts\check_content.py <项目>\content.json
```

- 抽 5 帧：字幕框不动、逐字高亮跟语音；笔迹落在 y≈1080；图片没出安全区。
- **重点查抖音安全区**：关键内容不越过 上 150 / 下 1560 / 右 960 / 左 60；字幕箱 ≤840 宽、box 底 1543；块切换前后各抽一帧。
- **重点查字幕不打架**：每帧内容最低点 ≤1320，字幕框上沿 1357 上方必须留白；逐句切块前后各抽一帧（最容易在块切换时压字幕）。
- 图标/贴纸不重复、真实素材 ≥40%、无 BGM、−14 LUFS、首尾无黑帧、片尾清单完整 ≥2 s。

## 命令速查

| 事 | Windows | Linux / macOS |
|---|---|---|
| 装库 | `setup_lib.ps1 -Dir <LIB>` | `git clone …` 后建 `.venv` 装同款依赖（见 `references/production.md`） |
| 建工程 | `new_film.ps1 <项目> -Lib <LIB>` | `new_film.sh <项目> "$LIB"` |
| 静帧 | `<项目>\build.ps1 stills` | `sh build.sh stills` |
| 整片 | `<项目>\build.ps1 -Workers 3` | `sh build.sh` |
| 只重画面 | `<项目>\build.ps1 video` | `sh build.sh video` |
| 切配音 | `split_voice.py --wav … --lines … --out … --timeline …` | 同 |

ffmpeg：`build.ps1` 会依次找 `-Ffmpeg` 参数、`$env:FFMPEG`、PATH、常见安装位置；找不到就把 ffmpeg.exe 放到 PATH 或传 `-Ffmpeg`。
库里的 `core/render/mux.sh` 要 ffmpeg 7，别用；模板自带的 `mux.py` 4.4 就能跑，两遍 loudnorm 到 −14 LUFS。

## 参考

- `references/voice-jianying.md`：剪映播客女 1.2x 配音、导出、切句、验听、故障
- `references/windows.md`：Windows 下的路径、编码、ffmpeg / chromium 排查
- `references/storyboard.md`：分镜四张表写法与评审要点
- `references/production.md`：content.json 字段、命令、画面结构、故障表
- `references/materials.md`：素材优先级、许可、CREDITS
- `assets/template/`：长纸引擎（方框字幕 / 跟笔镜头 / 拟音 / 合成）+ Windows 脚本
