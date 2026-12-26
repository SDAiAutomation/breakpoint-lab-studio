#!/usr/bin/env bash
# Exam figure + handwritten solution in ONE Reel: renders both configs, joins them with a straight cut (the solution
# opens on the exercise's last frame, work/<…>_ex_last.png, and morphs its figure: its config's "intro"), then loudnorm (two passes) to -15 LUFS / -1.5 dBTP.
#   tools/merge_parts.sh configs/<exercise>.json configs/<solution>.json out.mp4
set -euo pipefail
EX=$1; SO=$2; OUT=$3; W=$(mktemp -d); E=${NODE_PATH:-/opt/npm-tools/node_modules}
python3 tools/brief_check.py "$EX" || { echo "merge_parts: brief check failed, nothing rendered" >&2; exit 1; }
# layout gate: a solution page that overflows, overlaps, lacks contrast or leaves the safe zone is never rendered
S=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1])).get('_generated','').split(' ',1)[-1] if json.load(open(sys.argv[1])).get('_generated') else '')" "$SO")
[ -n "$S" ] && { python3 tools/sheets/sheet.py "$S" || { echo "merge_parts: sheet spec failed" >&2; exit 1; }; }
python3 tools/exam_sheet_check.py "$SO" || { echo "merge_parts: exam sheet check failed, nothing rendered" >&2; exit 1; }
python3 tools/physics_check.py "$EX" "$SO" || { echo "merge_parts: physics check failed, nothing rendered" >&2; exit 1; }
for k in ex so; do cfg=$EX; [ $k = so ] && cfg=$SO
  NODE_PATH=$E node engine/render.js timeline "$cfg" $W/$k.json >/dev/null
  NODE_PATH=$E node engine/render.js video "$cfg" $W/${k}_v.mp4 >/dev/null
  python3 engine/audio.py $W/$k.json $W/$k.wav >/dev/null
  ffmpeg -v error -y -i $W/${k}_v.mp4 -i $W/$k.wav -c:v copy -c:a pcm_s16le -shortest $W/$k.mkv
  if [ $k = ex ]; then I=$(python3 -c "import json;print(json.load(open('$SO')).get('intro',{}).get('img','')[3:])")
    [ -n "$I" ] && ffmpeg -v error -y -sseof -0.04 -i $W/ex_v.mp4 -frames:v 1 -update 1 "$I"; fi; done
ffmpeg -v error -y -i $W/ex.mkv -i $W/so.mkv -filter_complex "[0:v]fps=30,format=yuv420p[a];[1:v]fps=30,format=yuv420p[b];[a][b]concat=n=2:v=1:a=0[v];[0:a][1:a]acrossfade=d=0.15[au]" -map "[v]" -map "[au]" -c:v libx264 -preset veryfast -crf 18 -c:a pcm_s16le $W/m.mkv
J=$(ffmpeg -hide_banner -i $W/m.mkv -af loudnorm=I=-15:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | sed -n '/{/,/}/p')
M=$(python3 -c "import json,sys;d=json.loads(sys.argv[1]);print(':'.join(f'{k}={d[v]}' for k,v in [('measured_I','input_i'),('measured_TP','input_tp'),('measured_LRA','input_lra'),('measured_thresh','input_thresh'),('offset','target_offset')]))" "$J")
ffmpeg -v error -y -i $W/m.mkv -c:v copy -af "loudnorm=I=-15:TP=-1.5:LRA=11:$M,aresample=48000,alimiter=limit=0.84:level=false" -c:a aac -b:a 192k -movflags +faststart "$OUT"
# built-in limiter check: measure the true peak of the final file; above -1 dBTP, lower the audio by the excess (+0.1 dB)
TP=$(ffmpeg -hide_banner -i "$OUT" -af ebur128=peak=true -f null - 2>&1 | awk '/True peak:/{f=1} f&&/Peak:/{print $2; exit}')
if python3 -c "import sys;sys.exit(0 if float('$TP')>-1.0 else 1)" 2>/dev/null; then G=$(python3 -c "print(round(-1.1-float('$TP'),2))")
  ffmpeg -v error -y -i "$OUT" -c:v copy -af "volume=${G}dB" -c:a aac -b:a 192k -movflags +faststart $W/fix.mp4 && mv $W/fix.mp4 "$OUT"; echo "limiter: true peak $TP dBTP -> ${G} dB" >&2; fi
rm -rf $W; echo "$OUT"
