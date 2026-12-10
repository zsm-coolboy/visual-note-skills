param([Parameter(Mandatory=$true)][string]$Dir)
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$F = Join-Path $Dir 'fonts'
New-Item -ItemType Directory -Force -Path $F | Out-Null
$G = 'https://github.com/google/fonts/raw/main/ofl'
$files = @{
  'Kalam-Bold.ttf'          = "$G/kalam/Kalam-Bold.ttf"
  'OFL-kalam.txt'           = "$G/kalam/OFL.txt"
  'PatrickHand-Regular.ttf' = "$G/patrickhand/PatrickHand-Regular.ttf"
  'OFL-patrickhand.txt'     = "$G/patrickhand/OFL.txt"
  'ZCOOLKuaiLe-Regular.ttf' = "$G/zcoolkuaile/ZCOOLKuaiLe-Regular.ttf"
  'OFL-zcoolkuaile.txt'     = "$G/zcoolkuaile/OFL.txt"
}
foreach ($k in $files.Keys) {
  $p = Join-Path $F $k
  if (Test-Path $p) { continue }
  $url = $files[$k]
  try {
    Invoke-WebRequest -Uri $url -OutFile $p -UseBasicParsing -TimeoutSec 60
  } catch {
    $curl = (Get-Command curl.exe -ErrorAction SilentlyContinue).Source
    if (-not $curl) { throw "font download failed: $k ($url) - $($_.Exception.Message)" }
    & $curl -fsSL -o $p $url
  }
  Write-Output "download $k"
}
Write-Output ('fonts ok: ' + ((Get-ChildItem $F | Select-Object -ExpandProperty Name) -join ' '))
