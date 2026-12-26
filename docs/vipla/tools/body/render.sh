#!/usr/bin/env bash
# Dựng khung tập 3 theo khúc, mỗi khúc xếp hàng GPU riêng để không giữ máy của phiên khác. Khung đã có thì bỏ qua.
#   bash docs/vipla/tools/body/render.sh <thư mục> <pct> <mẫu> [đầu] [cuối] [bước khúc]
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../../../.."; source env/activate.sh; R=$(pwd -W)
O=$1; P=$2; S=$3; A=${4:-0}; Z=${5:-3479}; K=${6:-290}
for ((i = A; i <= Z; i += K)); do
  j=$((i + K - 1 < Z ? i + K - 1 : Z))
  python D:/Projects/Danny/claude-film-lab/tools/gpu_run.py --label ep3-render -- "$FILM_BLENDER" -b "$R/env/cache/ep3/tap3.blend" -t 4 -P "$R/docs/vipla/tools/legs/render_frames.py" -- "$R/$O" "$i-$j" --samples "$S" --pct "$P" 2>&1 | grep "XONG\|Error" | grep -v HIP | sed "s/^/$i-$j /"
done
