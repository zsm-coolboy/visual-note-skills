#!/bin/sh
# 下载三支手写字体（全部 SIL OFL 1.1，许可证一起下载）
# usage: sh tools/fonts.sh <项目目录>
set -e
F="$1/fonts"; mkdir -p "$F"
G=https://github.com/google/fonts/raw/main/ofl
[ -f "$F/Kalam-Bold.ttf" ]            || curl -sfL -o "$F/Kalam-Bold.ttf" "$G/kalam/Kalam-Bold.ttf"
[ -f "$F/OFL-kalam.txt" ]             || curl -sfL -o "$F/OFL-kalam.txt" "$G/kalam/OFL.txt"
[ -f "$F/PatrickHand-Regular.ttf" ]   || curl -sfL -o "$F/PatrickHand-Regular.ttf" "$G/patrickhand/PatrickHand-Regular.ttf"
[ -f "$F/OFL-patrickhand.txt" ]       || curl -sfL -o "$F/OFL-patrickhand.txt" "$G/patrickhand/OFL.txt"
[ -f "$F/ZCOOLKuaiLe-Regular.ttf" ]   || curl -sfL -o "$F/ZCOOLKuaiLe-Regular.ttf" "$G/zcoolkuaile/ZCOOLKuaiLe-Regular.ttf"
[ -f "$F/OFL-zcoolkuaile.txt" ]       || curl -sfL -o "$F/OFL-zcoolkuaile.txt" "$G/zcoolkuaile/OFL.txt"
echo "fonts ok: $(ls "$F" | tr '\n' ' ')"
