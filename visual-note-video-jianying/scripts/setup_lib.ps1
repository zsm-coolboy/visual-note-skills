param(
  [string]$Dir = "$env:USERPROFILE\lemo-opuscar",
  [switch]$SkipBrowser
)
$ErrorActionPreference = 'Stop'
$Zip = 'https://codeload.github.com/lemomo-ai/lemo-opuscar/zip/refs/heads/main'
if (Test-Path "$Dir\core\render\video.mjs") {
  Write-Output "lib already installed: $Dir"
} else {
  $tmp = Join-Path $env:TEMP ('lemo_' + [guid]::NewGuid().ToString('N'))
  New-Item -ItemType Directory -Force -Path $tmp | Out-Null
  Write-Output 'downloading lib (tens of MB)...'
  Invoke-WebRequest -Uri $Zip -OutFile "$tmp\lib.zip" -UseBasicParsing
  Expand-Archive -LiteralPath "$tmp\lib.zip" -DestinationPath $tmp -Force
  $src = (Get-ChildItem $tmp -Directory | Where-Object { $_.Name -like 'lemo-opuscar*' } | Select-Object -First 1).FullName
  if (-not $src) { throw 'unzipped folder lemo-opuscar not found' }
  if (Test-Path $Dir) { throw "target exists but is not the lib: $Dir (choose another -Dir or remove it)" }
  New-Item -ItemType Directory -Force -Path (Split-Path $Dir) | Out-Null
  Move-Item -LiteralPath $src -Destination $Dir
  Write-Output "lib installed: $Dir"
}

$py = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $py) { throw 'python not found (need 3.11+)' }
if (-not (Test-Path "$Dir\.venv\Scripts\python.exe")) {
  & $py -m venv "$Dir\.venv"
}
$vpy = "$Dir\.venv\Scripts\python.exe"
& $vpy -m pip install -q --upgrade pip
& $vpy -m pip install -q numpy scipy soundfile soxr pillow fonttools

$npm = (Get-Command npm -ErrorAction SilentlyContinue).Source
if (-not $npm) { throw 'npm not found (need Node 20+)' }
Push-Location $Dir
try { & $npm install --no-audit --no-fund } finally { Pop-Location }
if (-not $SkipBrowser) {
  if (Test-Path "$env:LOCALAPPDATA\ms-playwright") {
    Write-Output 'playwright browser cache found, skip install'
  } else {
    Push-Location $Dir
    try { & $npm exec --yes --package=playwright@1.63 -- playwright install chromium } catch { Write-Output 'browser install failed: run npx playwright install chromium later, or set PLAYWRIGHT_CHROME to your Chrome' } finally { Pop-Location }
  }
}
Write-Output "done. lib path: $Dir"
Write-Output "write lib.path in the project, or set `$env:LIB='$Dir'"
