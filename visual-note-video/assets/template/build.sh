#!/bin/sh
# 一条命令出片：字体 → 配音 → 逐字时间 → 画面 → 拟音 → 合成
#   sh build.sh            全流程
#   sh build.sh stills     只出几张静帧（先看画面，不渲染整片）
#   sh build.sh video      只渲染画面（已配好音）
# 需要 $LIB 或同目录的 lib.path 指向 lemo-opuscar 库。
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
LIB=${LIB:-$(cat "$HERE/lib.path" 2>/dev/null || true)}
export LIB
[ -f "$LIB/core/render/video.mjs" ] || { echo "找不到库：设 LIB=<lemo-opuscar 路径> 或写 lib.path"; exit 1; }
PY="$LIB/.venv/bin/python"
SIZE=1080x1920
FPS=24
WORKERS=${WORKERS:-2}
cd "$LIB"
MODE=${1:-all}

if [ ! -f "$HERE/fonts/Kalam-Bold.ttf" ] || [ ! -f "$HERE/fonts/ZCOOLKuaiLe-Regular.ttf" ]; then
  sh "$HERE/tools/fonts.sh" "$HERE"
fi

if [ "$MODE" = "stills" ]; then
  node core/render/still.mjs "$HERE" 1.2 6 12 --range 0:8:2 --size $SIZE --out "$HERE/stills"
  echo "stills -> $HERE/stills"
  exit 0
fi

if [ "$MODE" != "video" ]; then
  if [ ! -f "$HERE/voice/out/dur.json" ]; then
    echo "配音：edge-tts（中文，需要联网）"
    "$PY" core/tts/tts_zh.py "$HERE/voice/lines.json" "$HERE/voice/out" ${VOICE:+--voice $VOICE}
  fi
  if "$PY" -c "import faster_whisper" 2>/dev/null; then
    "$PY" core/tts/asr_check.py "$HERE/voice/lines.json" "$HERE/voice/out" --lang zh
  else
    echo "跳过 asr_check（未装 faster-whisper，逐字时间按字重估算）"
  fi
  "$PY" "$HERE/timing.py"
fi

node core/render/events.mjs "$HERE" --size $SIZE
node core/render/video.mjs "$HERE" --fps $FPS --size $SIZE --workers "$WORKERS" --out "$HERE/out/video.mp4"

if [ "$MODE" != "video" ]; then
  "$PY" "$HERE/mix.py"
  "$PY" "$HERE/mux.py" "$HERE/out/video.mp4" "$HERE/out/mix.wav" "$HERE/out/film.mp4"
fi

# 封面帧：片尾清单完全出现之后
DUR=$(node -e "console.log(require('$HERE/content.json').dur)")
POST_T=$(node -e "console.log(Math.max(1, require('$HERE/content.json').dur - 3))")
node core/render/still.mjs "$HERE" "$POST_T" --size $SIZE --out "$HERE/out/poster" --q 'nosub=1' > /dev/null || true
echo "done: $HERE/out/film.mp4"
