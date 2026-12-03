#!/usr/bin/env bash
# Exam figure + handwritten solution in ONE Reel: renders both configs, crossfades the exercise into the solution
# (0.5 s), then loudnorm (two passes) to -15 LUFS / -1.5 dBTP.
#   tools/merge_parts.sh configs/<exercise>.json configs/<solution>.json out.mp4
set -euo pipefail
EX=$1; SO=$2; OUT=$3; W=$(mktemp -d); E=${NODE_PATH:-/opt/npm-tools/node_modules}
for k in ex so; do cfg=$EX; [ $k = so ] && cfg=$SO
  NODE_PATH=$E node engine/render.js timeline "$cfg" $W/$k.json >/dev/null
  NODE_PATH=$E node engine/render.js video "$cfg" $W/${k}_v.mp4 >/dev/null
  python3 engine/audio.py $W/$k.json $W/$k.wav >/dev/null
  ffmpeg -v error -y -i $W/${k}_v.mp4 -i $W/$k.wav -c:v copy -c:a pcm_s16le -shortest $W/$k.mkv; done
O=$(python3 -c "print(round($(ffprobe -v error -show_entries format=duration -of csv=p=0 $W/ex.mkv)-0.5,3))")
ffmpeg -v error -y -i $W/ex.mkv -i $W/so.mkv -filter_complex "[0:v]settb=AVTB,fps=30[a];[1:v]settb=AVTB,fps=30[b];[a][b]xfade=transition=fade:duration=0.5:offset=$O,format=yuv420p[v];[0:a][1:a]acrossfade=d=0.5[au]" -map "[v]" -map "[au]" -c:v libx264 -preset veryfast -crf 18 -c:a pcm_s16le $W/m.mkv
J=$(ffmpeg -hide_banner -i $W/m.mkv -af loudnorm=I=-15:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | sed -n '/{/,/}/p')
M=$(python3 -c "import json,sys;d=json.loads(sys.argv[1]);print(':'.join(f'{k}={d[v]}' for k,v in [('measured_I','input_i'),('measured_TP','input_tp'),('measured_LRA','input_lra'),('measured_thresh','input_thresh'),('offset','target_offset')]))" "$J")
ffmpeg -v error -y -i $W/m.mkv -c:v copy -af "loudnorm=I=-15:TP=-1.5:LRA=11:$M,aresample=48000" -c:a aac -b:a 192k -movflags +faststart "$OUT"
rm -rf $W; echo "$OUT"
