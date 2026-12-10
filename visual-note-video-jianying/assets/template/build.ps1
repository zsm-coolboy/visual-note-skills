param(
  [Parameter(Position=0)][ValidateSet('all','stills','video','mix')][string]$Mode = 'all',
  [int]$Workers = 2,
  [string]$Ffmpeg = ''
)
$ErrorActionPreference = 'Stop'
$HERE = Split-Path -Parent $MyInvocation.MyCommand.Path
$LIB = $env:LIB
if (-not $LIB -and (Test-Path "$HERE\lib.path")) { $LIB = (Get-Content "$HERE\lib.path" -Raw).Trim() }
$env:LIB = $LIB
if (-not $LIB -or -not (Test-Path "$LIB\core\render\video.mjs")) { throw 'LIB not found: set $env:LIB=<lemo-opuscar path> or write lib.path in the project' }

$node = (Get-Command node -ErrorAction SilentlyContinue).Source
if (-not $node) { throw 'node not found (need Node 20+)' }

# ffmpeg: -Ffmpeg > $env:FFMPEG > PATH > known locations
$ff = $Ffmpeg
if (-not $ff) { $ff = $env:FFMPEG }
if (-not $ff) { $ff = (Get-Command ffmpeg -ErrorAction SilentlyContinue).Source }
if (-not $ff) {
  $cand = @("$env:USERPROFILE\Doubao\chats\2026-10-18\new-chat-1\yuekao-mg\tools\bin\ffmpeg.exe")
  foreach ($c in $cand) { if (Test-Path $c) { $ff = $c; break } }
}
if ($ff) { $env:FFMPEG = $ff; $env:PATH = (Split-Path $ff) + ';' + $env:PATH }

# headless chrome: $env:PLAYWRIGHT_CHROME > ms-playwright cache > system Chrome
if (-not $env:PLAYWRIGHT_CHROME) {
  $shells = Get-ChildItem "$env:LOCALAPPDATA\ms-playwright" -Directory -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -like 'chromium_headless_shell-*' } |
    Sort-Object Name -Descending
  foreach ($s in $shells) {
    $exe = Join-Path $s.FullName 'chrome-headless-shell-win64\headless_shell.exe'
    if (-not (Test-Path $exe)) { $exe = Join-Path $s.FullName 'chrome-win\headless_shell.exe' }
    if (Test-Path $exe) { $env:PLAYWRIGHT_CHROME = $exe; break }
  }
  if (-not $env:PLAYWRIGHT_CHROME) {
    foreach ($c in @("$env:ProgramFiles\Google\Chrome\Application\chrome.exe", "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe")) {
      if (Test-Path $c) { $env:PLAYWRIGHT_CHROME = $c; break }
    }
  }
}

$PY = Join-Path $LIB '.venv\Scripts\python.exe'
if (-not (Test-Path $PY)) { $PY = 'python' }

if (-not (Test-Path "$HERE\fonts\ZCOOLKuaiLe-Regular.ttf")) { & "$HERE\tools\fonts.ps1" -Dir $HERE }
if (-not (Test-Path "$HERE\voice\out\dur.json")) { throw 'voice/out/dur.json missing: run scripts\split_voice.py first' }

Push-Location $LIB
try {
  if ($Mode -eq 'stills') {
    & $PY "$HERE\timing.py"
    & $node core/render/still.mjs $HERE 1.2 6 12 --range 0:8:2 --size 1080x1920 --out "$HERE\stills"
    if ($LASTEXITCODE -ne 0) { throw "stills render failed ($LASTEXITCODE)" }
    Write-Output "stills -> $HERE\stills"
    exit 0
  }
  if ($Mode -eq 'all' -or $Mode -eq 'video') {
    & $PY "$HERE\timing.py"
    if ($LASTEXITCODE -ne 0) { throw "timing.py failed ($LASTEXITCODE)" }
    & $node core/render/events.mjs $HERE --size 1080x1920
    if ($LASTEXITCODE -ne 0) { throw "events.mjs failed ($LASTEXITCODE)" }
    & $node core/render/video.mjs $HERE --fps 24 --size 1080x1920 --workers $Workers --out "$HERE\out\video.mp4"
    if ($LASTEXITCODE -ne 0) { throw "video.mjs failed ($LASTEXITCODE)" }
    if ($Mode -eq 'video') { exit 0 }
  }
  & $PY "$HERE\mix.py"
  if ($LASTEXITCODE -ne 0) { throw "mix.py failed ($LASTEXITCODE)" }
  & $PY "$HERE\mux.py" "$HERE\out\video.mp4" "$HERE\out\mix.wav" "$HERE\out\film.mp4"
  if ($LASTEXITCODE -ne 0) { throw "mux.py failed ($LASTEXITCODE)" }
  Write-Output "film -> $HERE\out\film.mp4"
} finally { Pop-Location }
