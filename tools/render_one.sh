#!/usr/bin/env bash
# One-part explainer (e.g. the gates engine): render, synth sound, loudnorm (-15 LUFS / -1.5 dBTP), limiter check.
#   tools/render_one.sh configs/<config>.json out.mp4
set -euo pipefail
CFG=$1; OUT=$2; W=$(mktemp -d); E=${NODE_PATH:-/opt/npm-tools/node_modules}
python3 tools/brief_check.py "$CFG" || { echo "render_one: brief check failed, nothing rendered" >&2; exit 1; }
NODE_PATH=$E node engine/render.js timeline "$CFG" $W/tl.json >/dev/null
NODE_PATH=$E node engine/render.js video "$CFG" $W/v.mp4 >/dev/null
python3 engine/audio.py $W/tl.json $W/a.wav >/dev/null
ffmpeg -v error -y -i $W/v.mp4 -i $W/a.wav -c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p -c:a pcm_s16le -shortest $W/m.mkv
J=$(ffmpeg -hide_banner -i $W/m.mkv -af loudnorm=I=-15:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | sed -n '/{/,/}/p')
M=$(python3 -c "import json,sys;d=json.loads(sys.argv[1]);print(':'.join(f'{k}={d[v]}' for k,v in [('measured_I','input_i'),('measured_TP','input_tp'),('measured_LRA','input_lra'),('measured_thresh','input_thresh'),('offset','target_offset')]))" "$J")
ffmpeg -v error -y -i $W/m.mkv -c:v copy -af "loudnorm=I=-15:TP=-1.5:LRA=11:$M,aresample=48000,alimiter=limit=0.84:level=false" -c:a aac -b:a 192k -movflags +faststart "$OUT"
TP=$(ffmpeg -hide_banner -i "$OUT" -af ebur128=peak=true -f null - 2>&1 | awk '/True peak:/{f=1} f&&/Peak:/{print $2; exit}')
if python3 -c "import sys;sys.exit(0 if float('$TP')>-1.0 else 1)" 2>/dev/null; then G=$(python3 -c "print(round(-1.1-float('$TP'),2))")
  ffmpeg -v error -y -i "$OUT" -c:v copy -af "volume=${G}dB" -c:a aac -b:a 192k -movflags +faststart $W/fix.mp4 && mv $W/fix.mp4 "$OUT"; echo "limiter: $TP dBTP -> ${G} dB" >&2; fi
rm -rf $W; echo "$OUT"
