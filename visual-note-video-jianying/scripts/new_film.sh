#!/bin/sh
# 从模板起一个新片子：node 不参与，纯 shell。
#   sh scripts/new_film.sh <项目目录> <LIB>
# 产物：<项目目录>/index.html, content.json, timing.py, mix.py, build.sh, tools/, lib.path, voice/, assets/
set -e
if [ -z "$2" ]; then echo "用法: sh new_film.sh <项目目录> <LIB>"; exit 1; fi
SKILL=$(cd "$(dirname "$0")/.." && pwd)
DST=$1; LIB=$2
mkdir -p "$DST/assets" "$DST/voice/out" "$DST/stills" "$DST/out"
cp "$SKILL/assets/template/index.html" "$DST/index.html"
cp "$SKILL/assets/template/timing.py" "$DST/timing.py"
cp "$SKILL/assets/template/mix.py" "$DST/mix.py"
cp "$SKILL/assets/template/mux.py" "$DST/mux.py"
cp "$SKILL/assets/template/build.sh" "$DST/build.sh"
mkdir -p "$DST/tools"
cp "$SKILL/assets/template/tools/fonts.sh" "$DST/tools/fonts.sh"
[ -f "$DST/content.json" ] || cp "$SKILL/assets/template/content.example.json" "$DST/content.json"
echo "$LIB" > "$DST/lib.path"
echo "created: $DST"
