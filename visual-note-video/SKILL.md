---
name: visual-note-video
description: 把一段中文文案做成 9:16 竖屏的「视觉笔记」长卷视频（一张点阵纸从头写到尾、镜头跟着笔尖走、真实素材照片 + 手绘马克笔痕迹 + 方框内逐字变黄字幕、无 BGM、片尾总结清单）。当用户要给口播稿/图文/知识点配成抖音竖屏手写笔记视频、要求 sketchnote/学霸笔记质感、要求先看分镜再生成、或要用 lemo-opuscar 的 sketchnote 引擎出片时使用。
---

# 视觉笔记长卷

一张纸，一支笔，镜头跟着笔尖一路往下。内容决定画面，不套模板。

## 产物

- `<项目>/out/film.mp4`：1080×1920 / 24 fps / −14 LUFS / 无 BGM
- `<项目>/out/poster/*.jpg` 封面帧、`subs.srt`、整个工程目录

## 铁律（每次都查）

1. 9:16、1080×1920、24 fps；按抖音竖屏 UI 让位：**上 150 / 下 360 / 右 120 / 左 60**，关键内容 x∈[120,960]、y∈[150,1320]，内容层在 1320 硬裁，顶部 0–190 纸色渐隐；字幕箱宽 ≤840、框顶 1357、底 1543，任何一帧都不许压字幕。
2. 字幕是**方框**：宽随文字（≤840）、白底 + 墨线 + 投影，锚点 `SUB_Y = -490`（canvas `SUB_PY = 1450`）**全片一个常量，框中心不动**，框顶 = `SUB_PY − 93 = 1357`；旁白念到哪个字，哪个字立刻被荧光笔涂黄（墨字压在上面），没念到的保持浅墨。
3. 镜头跟笔：正在写的那一笔落在屏幕 y≈1080，两笔之间沿用上一笔；逐帧采样 + 临界阻尼弹簧、`keyCam` 线性插值，禁止 0.25 s 采样 + smoothstep 的一顿一顿；换块从当前机位 0.6 s 接过，比落笔再早 0.65 s 动。
4. 默认不加 BGM。只留旁白 + 笔尖/马克/贴纸拟音，拟音必须轻（笔尖 0.07、马克 0.058 幅度），旁白比拟音高 19 dB；听感上只听到沙沙的写字声。
5. 图片、图示一律在安全区内；真实素材（照片/截图/界面）占比 ≥ 40%，小图贴纸不重复。
6. 一个块一个图标，全片不许重复；开场元素要密，片尾必须是总结清单。
7. 先分镜、后生成：分镜没过用户那关，不许开渲染。

## 工作流

### 1. 读文案，拆句

- 一句旁白 = 一行字幕 = 一个块的落笔。中文 12–22 字最稳，超过 26 字拆句。
- 定三个东西：核心论点（一句话）、支撑它的 3–5 个事实/数字/步骤、结尾要记住的 3 条。
- 把原稿里的数字、专有名词、口语赘词清掉；只留能画出来的词。

### 2. 找真实素材

先搜再画，别用抽象图标糊过去。优先级与许可、下载校验、CREDITS 写法见 `references/materials.md`。

- 人物/产品/软件界面/新闻现场/真实数据 → 真实图。
- 抽象关系、流程、对比 → 手绘或图表。
- 每张图下载后打开确认：≥ 1200 px、无 watermark、主体在中间（模板按 cover 裁切）。

### 3. 出分镜（必须停在这一步等确认）

按 `references/storyboard.md` 的四张表写 `<项目>/storyboard.md`：一句话方案、镜头表（块类型/画面/素材/图标/时长）、素材清单（含许可与 CREDITS 行）、声音表（每句旁白 + 拟音点）。

- 镜头表一行 = content.json 一个块，`line` 列写旁白 id。
- 块类型只用模板支持的五种：`cover / photo / point / stat / list / quote / checklist`，6–9 个块。
- 分镜里写清"这一块为什么这么画"，不要只写"配图一张"。
- 给用户看分镜时同时说明：总时长、素材来源、哪几处是手绘。**等确认再往下走。**

### 4. 起工程、写内容

```sh
sh <skill>/scripts/new_film.sh <项目目录> "$LIB"
```

- `$LIB` = lemo-opuscar 库根（默认取 `lib.path`，没有就问用户或 clone）。
- 写 `voice/lines.json`（旁白，每行一句，可带 `en`）和 `content.json`（画面块）。
- 字段、字数上限、块类型细节见 `references/production.md`。
- 图片放 `<项目>/assets/`，`content.json` 里写相对路径。

### 5. 出片

```sh
cd <项目>
sh build.sh stills      # 先看静帧：构图、字幕、安全区（没有配音时按片长均分块时间也能看）
sh build.sh             # 配音 → 校对 → 逐字时间 → 画面 → 拟音 → 合成
```

- 渲染很慢（软件渲染，实测约 1.5 帧/秒/3 worker：28 s ≈ 5 分钟，60 s ≈ 10–12 分钟）。先用 `stills` 把版式调对，再整片。
- 时间轴由 `timing.py` 从真实语音生成，不要手写 `t`。
- 有 `faster-whisper` 时 `build.sh` 会跑 `asr_check.py` 出逐词时间戳（字更准）；没装就跳过，`timing.py` 按字重（标点算停顿）估算，仍能对齐。

### 6. 自检（不过就改，别交付）

```sh
python3 <skill>/scripts/check_content.py <项目>/content.json   # 块数/图标重复/字数上限/片尾 CREDITS
```

- 逐帧抽查 5 个时间点：字幕框始终停在 y=1450 那一行不动，框宽随句子变；高亮跟着语音逐字走。
- 镜头跟着笔尖：跟的是此刻正在画的元素，正在写的那一笔落在屏幕 y≈1080；每块提前 0.45 s 起笔，镜头比落笔再早 0.65 s 换块；图片块整体落在 150–1236 的安全区里。
- 内容最低点 ≤1320，字幕框 1357 上方留白；图片没出安全区、没有被字幕框压住主体。
- 图标/贴纸没有重复；真实素材占比 ≥ 40%。
- 没有 BGM；响度 −14 LUFS；首尾无黑帧。
- 片尾清单完整出现 ≥ 2 s，CREDITS 行与实际素材一致。

## 命令与环境

```sh
git clone https://github.com/lemomo-ai/lemo-opuscar.git          # 库
sh "$LIB/plugin/skills/lemo-opuscar/scripts/setup.sh" deps      # node + playwright + python
export PLAYWRIGHT_CHROME=/opt/vm/preinstall/ms-playwright/chromium_headless_shell-1169/chrome-linux/headless_shell  # 预装浏览器
sh <项目>/tools/fonts.sh <项目>                                  # 三支 OFL 手写字体，缺字体会白屏
node "$LIB/core/render/still.mjs" <项目> 3 12 --size 1080x1920   # 单帧
node "$LIB/core/render/video.mjs" <项目> --fps 24 --size 1080x1920 --workers 3 --out <项目>/out/video.mp4
```

不用 `setup.sh` 装浏览器（云主机上会 EACCES 在 `ms-playwright/__dirlock`）；直接用预装 headless_shell。
Python 依赖装在 `$LIB/.venv`（`numpy scipy soundfile soxr pillow fonttools` + `edge-tts`），渲染脚本用 `$LIB/.venv/bin/python`。缺配音就 `"$LIB/.venv/bin/pip" install edge-tts`（在线合成，需联网）。

## 参考

- `references/storyboard.md`：分镜四张表的写法与评审要点
- `references/production.md`：content.json 字段、命令、画面结构、故障表
- `references/materials.md`：素材优先级、许可、下载校验、CREDITS
- `assets/template/`：渲染模板（长纸引擎 + 字幕 + 拟音 + 构建脚本），`new_film.sh` 会整份复制
