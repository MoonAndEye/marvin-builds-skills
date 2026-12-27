#!/bin/zsh
# to_clip.sh <frames dir> <out.mp4> [crop, default the whole window scaled to 1920 wide]
#   e.g. to_clip.sh out/replay/bridge bridge.mp4 1920:1080:400:150   (a 1920x1080 window cut out of a 2560 px wide editor)
D=$1; OUT=$2; CROP=$3
VF="scale=1920:-2:flags=lanczos"; [ -n "$CROP" ] && VF="crop=$CROP"
ffmpeg -v error -y -framerate 30 -i "$D/%05d.jpg" -vf "$VF" -c:v libx264 -crf 12 -preset medium -pix_fmt yuv420p "$OUT" && echo "$OUT $(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT") s"
