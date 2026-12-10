param(
  [Parameter(Mandatory=$true, Position=0)][string]$Project,
  [string]$Lib = ''
)
$ErrorActionPreference = 'Stop'
$HERE = Split-Path -Parent $MyInvocation.MyCommand.Path
$SKILL = Split-Path -Parent $HERE
$TPL = Join-Path $SKILL 'assets\template'
if (-not (Test-Path $TPL)) { throw "template missing: $TPL" }
if (Test-Path $Project) {
  $n = (Get-ChildItem $Project -File -ErrorAction SilentlyContinue | Measure-Object).Count
  if ($n -gt 0) { throw "folder exists and is not empty: $Project" }
} else { New-Item -ItemType Directory -Force -Path $Project | Out-Null }
Copy-Item "$TPL\*" $Project -Recurse -Force
foreach ($d in @('voice\out','assets','out','stills','fonts')) { New-Item -ItemType Directory -Force -Path (Join-Path $Project $d) | Out-Null }
if ($Lib) { [IO.File]::WriteAllText((Join-Path $Project 'lib.path'), $Lib) }
Write-Output "project ready: $Project"
Write-Output 'next: 1) write voice\lines.json  2) export voice\jianying.wav from Jianying  3) run scripts\split_voice.py'
