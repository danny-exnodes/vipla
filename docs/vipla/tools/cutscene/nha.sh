#!/usr/bin/env bash
# Sinh năm ảnh mặt tiền và mặt phố bằng Qwen-Image 2512 chạy tại máy (ComfyUI của claude-film-lab), ~95 giây một ảnh.
#   bash docs/vipla/tools/cutscene/nha.sh [tên ảnh …]      ảnh ra env/cache/cutscene/nha/ (không commit); ảnh đã có thì bỏ qua
set -euo pipefail
GOC="$(cd "$(dirname "$0")/../../../.." && pwd -W 2>/dev/null || pwd)"
LAB="${FILM_LAB:-D:/Projects/Danny/claude-film-lab}"; PY="$GOC/env/venv/Scripts/python.exe"; O="$GOC/env/cache/cutscene/nha"
export PYTHONIOENCODING=utf-8 FILM_COMFY_WORK="${FILM_COMFY_WORK:-$GOC/env/cache/cutscene/comfy}"
mkdir -p "$O" "$FILM_COMFY_WORK"; cd "$LAB"; "$PY" tools/comfy/comfy.py start --wait 100
NEG="text, letters, signage, logo, watermark, people, sky, street, perspective, vanishing point, tilted, fisheye, illustration, 3d render, cartoon, toy, blurry, oversaturated"
B="Photograph, perfectly flat front elevation of a building facade filling the whole frame edge to edge, camera exactly perpendicular, orthographic, no perspective, no sky, no ground, straight vertical and horizontal lines. Night, dim even ambient light, realistic exposure, fine real-world detail, dirt, rain stains and wear."
CHON=" $* "
g() { local n=$1 z=$2 sd=$3; shift 3
  [[ "$CHON" == "  " || "$CHON" == *" $n "* ]] || return 0
  [[ -f "$O/$n.png" ]] && return 0
  "$PY" tools/comfy/comfy.py run qwen-t2i --prompt "$*" --negative "$NEG" --size "$z" --steps 20 --seed "$sd" --no-ledger --keep-models --out "$O/$n.png"; }
g kinh 1056x1584 11 "$B A modern glass curtain wall office tower, twelve floors, dark blue-grey reflective glass panels with thin aluminium mullions, slab bands between floors, most offices dark, about one in five lit with neutral white ceiling lights and visible desks, blinds and columns inside."
g can-ho 1056x1584 12 "$B A concrete apartment block in a Vietnamese city, ten floors, recessed balconies with metal railings, air conditioner units, sliding doors, laundry and plants, water stains under the slabs, about a third of the rooms lit with warm yellow light seen through curtains, the rest dark."
g cu 1056x1584 13 "$B An older weathered residential building in Saigon, eight floors, stained grey and faded ochre plaster, windows with iron grilles and awnings, exposed pipes and cables, rusty air conditioner units, a few rooms lit warm, many dark."
g khach-san 1056x1584 14 "$B A dark stone and metal high-rise hotel, twelve floors, deep vertical fins, tall narrow windows, some rooms lit with soft warm lamps behind curtains, most dark, subtle bronze panels."
NEG="$NEG, building corner, converging lines"
g mat-pho 1664x928 21 "Photograph, dead straight-on front view of a long flat row of closed shopfronts at night, one single flat wall parallel to the camera, telephoto lens, no corner, no side street, no pavement. From left to right: grey metal roller shutter, concrete pillar, rusty roller shutter, concrete pillar, small shop with a lit glass door and window, concrete pillar, grey roller shutter with grime, concrete pillar, dark glass shop window. Above them a plain stained concrete band with cables, vents and electric meter boxes. All vertical lines vertical, all horizontal lines perfectly horizontal, dim even light, fine real-world detail, dirt and wear."
