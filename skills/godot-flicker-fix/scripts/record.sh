#!/bin/bash
# record.sh <project> <out folder> <seconds> [--blur N] [-- <args for the scene>]
# Records one Movie Maker shot to PNG frames at 30 fps and checks that every frame is there (a run can stop early and still exit 0).
# --blur 8: records at 240 fps and averages every 8 frames into one, which gives a fast camera move real motion blur.
#           The scene must move by time (delta), not by counting frames, or the blurred version plays 8 times too fast.
# GODOT=<path to the binary> if `godot` is not on the PATH. FPS=30 changes the final frame rate. SCENE=res://x.tscn picks a scene.
# The scene has to quit by itself at the end, or the script stops it at the frame count with --quit-after.
set -euo pipefail
[ $# -ge 3 ] || { sed -n 2,8p "$0"; exit 2; }
PROJ=$1; OUT=$2; SEC=$3; shift 3; BLUR=1; FPS=${FPS:-30}
if [ "${1:-}" = --blur ]; then BLUR=$2; shift 2; fi
[ "${1:-}" = -- ] && shift
GD=${GODOT:-$(command -v godot || echo /Applications/Godot.app/Contents/MacOS/Godot)}
[ -x "$GD" ] || { echo "Godot not found; set GODOT=<path>"; exit 2; }
[ -e "$OUT" ] && [ -n "$(ls -A "$OUT")" ] && { echo "$OUT is not empty"; exit 2; }
WANT=$(python3 -c "import sys; print(round(float(sys.argv[1])*int(sys.argv[2])))" "$SEC" "$FPS"); RAWN=$((WANT * BLUR)); RATE=$((FPS * BLUR))
mkdir -p "$OUT"; RAW="$OUT"; [ "$BLUR" -gt 1 ] && RAW="$OUT/raw" && mkdir -p "$RAW"
for try in 1 2 3; do
  "$GD" --path "$PROJ" --audio-driver Dummy --write-movie "$(cd "$RAW" && pwd)/f.png" --fixed-fps "$RATE" --quit-after "$RAWN" ${SCENE:+"$SCENE"} -- "$@" > "$OUT/godot.log" 2>&1 || true
  N=$(find "$RAW" -maxdepth 1 -name 'f*.png' | wc -l | tr -d ' ')
  [ "$N" -ge "$((RAWN - 1))" ] && break
  echo "try $try: $N of $RAWN frames"
done
[ "$N" -ge "$((RAWN - 1))" ] || { echo "stopped early three times: see $OUT/godot.log"; exit 1; }
grep '^FLICKER' "$OUT/godot.log" || true
if [ "$BLUR" -gt 1 ]; then
  ffmpeg -v error -y -framerate "$RATE" -start_number 0 -i "$RAW/f%08d.png" -vf "tmix=frames=$BLUR,select='eq(mod(n,$BLUR),$((BLUR - 1)))'" -fps_mode passthrough -start_number 0 "$OUT/f%08d.png"
  N=$(find "$OUT" -maxdepth 1 -name 'f*.png' | wc -l | tr -d ' ')
fi
echo "$N frames at $FPS fps in $OUT"
