#!/usr/bin/env bash
# Chạy từng bước làm video lắp ráp. Quy trình và lý do: docs/vipla/standards/assembly-video.md
#   bash docs/vipla/tools/legs/cine.sh build                              dựng lại 4 tệp .blend, mốc thời gian, tiếng
#   bash docs/vipla/tools/legs/cine.sh sheet <bom-tan|bullet-time|canh-toi|ket-va-sua> <khung a,b,c> <ra.png>
#   bash docs/vipla/tools/legs/cine.sh preview <đầu-cuối> <ra.mp4>        bản xem thử của đoạn lắp ráp, có tiếng (khung ≥ 119)
#   bash docs/vipla/tools/legs/cine.sh render                             dựng mọi khung bản cuối; chạy lại thì bỏ qua khung đã có
#   bash docs/vipla/tools/legs/cine.sh encode <thư mục ra>                mã hoá sáu clip và tiếng; soát xong mới chép vào video/clips
# Khung PNG nằm ở $VIPLA_FRAMES (mặc định: thư mục tạm, cần khoảng 12 GB). Sửa cảnh rồi thì phải xoá khung cũ của cảnh đó trước khi render.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../../../.."
source env/activate.sh; export PYTHONIOENCODING=utf-8
T=docs/vipla/tools/legs; V=docs/vipla/armors/Tusker/legs4/video; B=docs/vipla/armors/Tusker/legs4/blender/VPII-Tusker-legs
W=${VIPLA_FRAMES:-$(cygpath -m "${TMPDIR:-/tmp}")/vipla-frames}; mkdir -p "$W"
cat > "$W/ev.py" <<'P'
import sys; sys.path.insert(0, "docs/vipla/tools/legs")
import json, cine_events as c
E = json.load(open(c.V / "cine-events.json", encoding="utf-8")); b = c.load()["bullet"]
print(E["frames"], E["lead"], b["frames"], b["thay"])
P
read -r END LEAD BUL CUT < <("$VIPLA_PY" "$W/ev.py" | tr -d '\r')
frames() { "$FILM_BLENDER" -b "$B-$1.blend" -t 4 -P $T/render_frames.py -- "$2" "$3" --samples "$4" "${@:5}" 2>&1 | grep "XONG\|Error" | grep -v "HIP" || { echo "HỎNG: $1 $3"; exit 1; }; }
case "${1:-}" in
 build)
  for m in cine bullet canh fix; do "$FILM_BLENDER" -b --factory-startup -t 2 --python-exit-code 1 -P $T/build_blend.py -- $m > "$W/$m.log" 2>&1 || { tail -5 "$W/$m.log"; exit 1; }; echo "xong $m"; done
  "$VIPLA_PY" $T/cine_events.py > /dev/null; "$VIPLA_PY" $T/cine_sound.py "$W/sfx.wav";;
 sheet)
  rm -rf "${W:?}/sheet"; frames "$2" "$W/sheet" "$3" 32 --pct 40
  "$VIPLA_PY" - "$W/sheet" "$4" <<'P'
import glob, sys
from PIL import Image, ImageDraw
L = sorted(glob.glob(sys.argv[1] + "/f*.png")); S = Image.new("RGB", (1920, 270 * -(-len(L) // 4)))
for i, x in enumerate(L):
    S.paste(Image.open(x).convert("RGB").resize((480, 270)), (i % 4 * 480, i // 4 * 270)); ImageDraw.Draw(S).text((i % 4 * 480 + 6, i // 4 * 270 + 4), x[-9:-4], fill="yellow")
S.save(sys.argv[2])
P
  ;;
 preview)
  rm -rf "${W:?}/preview"; a=${2%-*}; frames bom-tan "$W/preview" "$2" 20 --pct 50
  ffmpeg -v error -y -framerate 30 -start_number "$a" -i "$W/preview/f%05d.png" -ss "$("$VIPLA_PY" -c "print(($LEAD+$BUL+$a-$CUT-1)/30)")" -i "$W/sfx.wav" -map 0:v -map 1:a -c:v h264_nvenc -cq 23 -b:v 0 -pix_fmt yuv420p -c:a aac -shortest -movflags +faststart "$3";;
 render)
  frames bom-tan "$W/cine" $((CUT + 1))-$END 64
  frames bom-tan "$W/lead" 1-$LEAD 64 --shift -$LEAD
  frames bullet-time "$W/bullet" 1-$BUL 64
  frames canh-toi "$W/s01" 1-180 48; frames canh-toi "$W/s11" 3445-3924 48; frames canh-toi "$W/s12" 3925-4224 48      # mốc cảnh: video/timeline.json
  frames ket-va-sua "$W/fix" 1-915 48 --fresh;;
 encode)
  O=$2; mkdir -p "$O"
  "$VIPLA_PY" $T/cine_post.py --clip "$W/s01" 1 "$O/mo-dau.mp4"; "$VIPLA_PY" $T/cine_post.py --clip "$W/s11" 3445 "$O/chuyen-dong.mp4"
  "$VIPLA_PY" $T/cine_post.py --clip "$W/s12" 3925 "$O/ket-thuc.mp4"; "$VIPLA_PY" $T/cine_post.py --clip "$W/fix" 1 "$O/ket-va-sua.mp4"
  "$VIPLA_PY" $T/cine_post.py "$W/lead" "$W/bullet" "$W/cine" "$W/sfx.wav" "$O/lap-rap-co-chu.mp4" & p=$!                 # hai bản chạy song song
  "$VIPLA_PY" $T/cine_post.py "$W/lead" "$W/bullet" "$W/cine" "$W/sfx.wav" "$O/lap-rap-khong-chu.mp4" --khong-chu; wait $p
  cp "$W/sfx.wav" "$O/lap-rap-sfx.wav";;
 *) sed -n 2,8p "${BASH_SOURCE[0]}"; exit 1;;
esac
