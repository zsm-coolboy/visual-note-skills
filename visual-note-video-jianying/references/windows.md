# Windows 运行手册

这台机器上没有 git / bash，所以技能自带 `.ps1` 脚本；逻辑和 Linux 的 `.sh` 一一对应。

## 1 一次装好

```powershell
powershell -ExecutionPolicy Bypass -File <skill>\scripts\setup_lib.ps1 -Dir C:\Users\<你>\lemo-opuscar
```

做四件事：

1. 下 `https://codeload.github.com/lemomo-ai/lemo-opuscar/zip/refs/heads/main`（不用 git），解压到 `-Dir`。
2. `python -m venv <LIB>\.venv`，装 `numpy scipy soundfile soxr pillow fonttools`。
3. 在 `<LIB>` 里 `npm install`（渲染脚本要 playwright / 其它 node 依赖）。
4. 有 `%LOCALAPPDATA%\ms-playwright` 缓存就直接复用，没缓存才 `npm exec --yes --package=playwright@1.63 -- playwright install chromium`（约 130 MB）；装不上就 `-SkipBrowser`，改用本机 Chrome。

装完把库路径写进项目：`new_film.ps1 <项目> -Lib <LIB>` 会自动写 `lib.path`。

## 2 依赖去哪找

| 东西 | 默认 | 兜底 |
|---|---|---|
| Python | `python`（3.11+） | `<LIB>\.venv\Scripts\python.exe` 优先，`build.ps1` 自动用 |
| Node | PATH 里的 `node` | 需要 20+，`build.ps1` 会报错提示 |
| ffmpeg | `-Ffmpeg` 参数 → `$env:FFMPEG` → PATH | 本机常见位置：`…\yuekao-mg\tools\bin\ffmpeg.exe` |
| Chromium | playwright 自带 | `$env:PLAYWRIGHT_CHROME='C:\Program Files\Google\Chrome\Application\chrome.exe'` |

设一次环境变量就够：

```powershell
$env:FFMPEG = 'D:\tools\ffmpeg.exe'
$env:PLAYWRIGHT_CHROME = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
```

## 3 编码与中文

- PowerShell 5.1 控制台按 GBK 显示，**看到的乱码多数只是显示问题**；文件本身必须是 UTF-8（无 BOM）。
- **`.ps1` 脚本一律只写 ASCII**（提示语用英文）。PS 5.1 把无 BOM 的 UTF-8 当 ANSI 读，中文会断字符串甚至解析失败；中文只放在 `.md` 和 `.py` 里。
- 生成 json / md 一律写 UTF-8：`Set-Content -Encoding UTF8` 或 Python `encoding='utf-8'`。
- 写纯路径文本（如 `lib.path`）用 `[IO.File]::WriteAllText`，避免 `Set-Content -Encoding UTF8` 在 PS 5.1 里带 BOM。
- 路径里有空格（`C:\Users\…\User Data\…`）就整段加引号，别拼相对路径。

## 4 常见故障

| 症状 | 处理 |
|---|---|
| `找不到库` | 项目里没有 `lib.path`，或 `$env:LIB` 没设 |
| `找不到 node` | 装 Node 20+，或把 node 目录加进 PATH 后重开终端 |
| `ffmpeg not found` | 传 `-Ffmpeg` 或设 `$env:FFMPEG` |
| 页面白屏 / `READY` 不置位 | 字体没下全 → 跑 `tools\fonts.ps1 -Dir <项目>`；或 chromium 不可用 |
| `playwright install` 卡住 | 换 `-SkipBrowser`，用本机 Chrome + `PLAYWRIGHT_CHROME` |
| 渲染到一半崩 | `-Workers 1` 重跑；或用 `--from/--to` 分段渲 |
| 中文变问号 | 文件写成了 GBK；重存 UTF-8（无 BOM） |
| `mix.py` 报 numpy 缺失 | venv 没装全：`<LIB>\.venv\Scripts\python.exe -m pip install numpy scipy soundfile soxr` |

## 5 和 Linux 的差异

- `build.ps1` 用 `ffmpeg.exe` 时 `-c:v copy`、`loudnorm` 行为一致；`mux.py` 读 `$env:FFMPEG`。
- 渲染仍然是同一个 `core/render/*.mjs`，参数完全相同（`--size 1080x1920 --fps 24`）。
- 时间轴、混音、字幕算法是纯 Python，跨平台一致。
