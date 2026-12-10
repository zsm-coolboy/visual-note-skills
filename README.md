# visual-note-skills

两套可直接安装的「视觉笔记」竖屏视频 Skill，共用同一套 lemo-opuscar 长纸渲染引擎。

- `visual-note-video/`：基线版，edge-tts 配音，适合快速验证画面。
- `visual-note-video-jianying/`：主版本，剪映「播客女」1.2 倍速配音，Windows / macOS 双脚本。

## 共同规格

- 1080×1920 / 24 fps / 9:16 抖音竖屏，无 BGM，−14 LUFS。
- 一张连续向下的长纸，镜头跟着正在写的笔尖走，笔尖恒在屏幕 y≈1080。
- 方框字幕锁 `SUB_Y = -490`（框顶 1357、框底 1543），旁白念到哪个字哪个字立即变黄。
- 内容层硬裁在 y≤1320，字幕带永远是干净纸面；抖音安全区上 150 / 下 360 / 右 120 / 左 60。
- 逐帧采样 + 临界阻尼弹簧运镜，`keyCam` 线性插值，不会 0.25 s 一顿一顿。
- 先分镜、用户确认后再整片渲染。

## 安装

把对应目录整个复制到本机 Skill 目录，例如：

```powershell
# Windows
Copy-Item .\visual-note-video-jianying "$env:LOCALAPPDATA\Doubao\User Data\Default\.doubao\agent_mode\workspace\.user_skills\visual-note-video-jianying" -Recurse
```

```sh
# macOS / Linux
cp -R ./visual-note-video-jianying ~/.doubao/agent_mode/workspace/.user_skills/
```

## 依赖

渲染依赖 [`lemo-opuscar`](https://github.com/lemomo-ai/lemo-opuscar)、Node 20+、Python 3.11+、ffmpeg 4.4+。

```powershell
powershell -ExecutionPolicy Bypass -File .\visual-note-video-jianying\scripts\setup_lib.ps1 -Dir C:\Users\<you>\lemo-opuscar
```

剪映配音版还需要本机剪映与「播客女」音色；找不到就停下来，不要用其他 TTS 冒充。

## 目录

```
visual-note-video/
  SKILL.md  agents/  references/  scripts/
  assets/template/       长纸引擎 + Windows/POSIX 构建脚本
visual-note-video-jianying/
  SKILL.md  agents/  references/  scripts/
  assets/template/       同一套引擎 + build.ps1 / setup_lib.ps1
```

## 使用

两套 Skill 都以 `SKILL.md` 为入口；配音版流程是：读文案 → 剪映配音 → 切句 → 分镜 → 用户确认 → 出片。
