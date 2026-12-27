#!/bin/zsh
# run.sh <project dir> <job.json> <scene res path, without res://> [x y z x_rot y_rot distance]
#   -> <project dir>/out/replay/<job name>/NNNNN.jpg (every editor frame) and <job name>.log beside it
# The project must have the film_driver addon enabled. GODOT names the Godot 4 binary (default: godot, or the macOS app).
G="${1:A}"; JOB="${2:A}"; SC=$3; shift 3
GODOT=${GODOT:-$(command -v godot || echo /Applications/Godot.app/Contents/MacOS/Godot)}
J="${JOB:t:r}"; J="${J#job-}"
if [ $# -ge 6 ]; then /usr/bin/python3 "${0:A:h}/set_view.py" "$G" "$SC" "$@" || exit 1; fi
O="$G/out/replay/$J"; rm -rf "$O"; mkdir -p "$O"
( FILM_JOB="$JOB" FILM_OUT="$O" "$GODOT" --path "$G" -e "res://$SC" > "$G/out/replay/$J.log" 2>&1 & pid=$!
  n=0; while kill -0 $pid 2>/dev/null && [ $n -lt ${FILM_TIMEOUT:-200} ]; do sleep 1; n=$((n+1)); done
  kill -0 $pid 2>/dev/null && { kill $pid; echo "KILLED after ${FILM_TIMEOUT:-200} s"; } )
grep -E "driver\] (state|plugin|key|tool setting|brush|delete|  block|click_button|done)|SCRIPT ERROR" "$G/out/replay/$J.log" | cut -c1-190
echo "frames: $(ls "$O" | wc -l | tr -d ' ') in $O"
