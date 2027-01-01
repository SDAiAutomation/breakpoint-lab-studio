#!/usr/bin/env bash
# One command to deliver an Exam Sheet episode to Drive (engine v3): picks the next version number, copies the MP4,
# its cover and caption to the upload branch, runs drive_upload.yml, and moves the previous versions to archive/
# (drive_archive.yml: never deleted). Prints the Drive file name to put in the Sheet (tab Explainers, column K).
#   tools/publish_explainer.sh <num> <slug> <video.mp4> [cover.jpg] [caption.txt]
# UPL: the worktree of the uploads branch (default: the session's scratchpad/upl).
set -euo pipefail
N=$(printf %02d "$1"); SLUG=$2; MP4=$3; COVER=${4:-}; CAP=${5:-}
UPL=${UPL:-/home/claude/work/upl}
D=$(date +%F); BASE="explainer-$1-$SLUG-en"; DIR="uploads/ep$1"
mkdir -p "$UPL/$DIR/current"
V=1; while ls "$UPL"/uploads/*/*/*"${BASE}_v$V".mp4 >/dev/null 2>&1; do V=$((V+1)); done
NAME="${D}_${BASE}_v$V"
mkdir -p "$UPL/$DIR/archive"; mv "$UPL/$DIR/current/"* "$UPL/$DIR/archive/" 2>/dev/null || true   # kept: the next version number counts them
cp "$MP4" "$UPL/$DIR/current/$NAME.mp4"
[ -n "$COVER" ] && cp "$COVER" "$UPL/$DIR/current/${NAME}_cover.jpg"
[ -n "$CAP" ] && cp "$CAP" "$UPL/$DIR/current/$NAME.txt"
cd "$UPL"; git add -A "$DIR"; git commit -qm "Explainer $1 v$V (publish_explainer.sh)"; git push -q
BR=$(git rev-parse --abbrev-ref HEAD)
gh workflow run drive_upload.yml --ref "$BR" -f dir="$DIR" || { sleep 10; gh workflow run drive_upload.yml --ref "$BR" -f dir="$DIR"; }   # the API sometimes answers 500 once
# the previous versions go to archive/ on Drive (same series folder)
for p in $( [ $V -gt 1 ] && echo $((V-1)) ); do   # only the version just replaced (older ones are already archived)
  gh workflow run drive_archive.yml --ref main -f prefix="$(ls "$UPL"/uploads/*/*/*"${BASE}_v$p".mp4 2>/dev/null | head -1 | xargs -r basename | sed 's/\.mp4$//')" || true; done
echo "$NAME.mp4"
