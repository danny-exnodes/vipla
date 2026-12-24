"""Ghi README của thư viện hậu kỳ từ ba tệp catalog.json. Sửa mô tả thì sửa trong *_build.py rồi chạy lại, không sửa tay phần bảng.

    "$VIPLA_PY" docs/vipla/tools/postfx/library_index.py"""
import json
import pathlib
import sys

sys.stdout.reconfigure(encoding="utf-8")
L = pathlib.Path(__file__).resolve().parents[2] / "library"
C = {k: json.loads((L / k / "catalog.json").read_text(encoding="utf-8")) for k in ("music", "sfx", "vfx")}
C["music"].sort(key=lambda c: (c["file"].split("/")[1] not in ("ost", "logo-cutscene"), "nguon" in c["file"], c["file"]))
HEAD = """# Thư viện hậu kỳ Vipla: nhạc, tiếng động, hiệu ứng hình

Mọi mẫu ở đây là bản đã chốt, dùng lại được cho mọi video. Công cụ sinh ra chúng nằm ở `docs/vipla/tools/postfx/`. Phần bảng do `library_index.py` ghi từ `music/catalog.json`, `sfx/catalog.json`, `vfx/catalog.json`.

## Dùng nhanh

- **Nhạc**: WAV 48 kHz 24 bit. Cột *giây rơi* là chỗ nhạc nổ; đặt chỗ đó trùng cú cắt hoặc cú đập chính.
- **Tiếng động**: WAV 48 kHz 24 bit, đỉnh −1 dBFS. *Điểm neo* là giây của cú đập (với tiếng dâng là lúc dứt). Muốn tiếng rơi đúng giây `t` thì đặt đầu tệp ở `t − điểm neo`.
- **Hiệu ứng hình**: MP4 1920×1080, 30 khung/giây, nền đen, tâm ở giữa khung. Chồng kiểu *screen*, dời và phóng tuỳ ý.
- Tiếng ghi `key: D` hợp với nhạc giọng Rê. Nhạc giọng khác thì đổi cao độ bằng `mixkit.stretch(y, 1.0, số nửa cung)`.

Chồng vành sáng, tàn lửa và sóng xung kích lên một ảnh (đã chạy thử với logo):

```bash
ffmpeg -loop 1 -framerate 30 -t 1 -i anh.png -i vfx/distort/shockwave-map-x_01.mp4 -i vfx/distort/shockwave-map-y_01.mp4 \\
  -i vfx/ring/shock-ring_cam_01.mp4 -i vfx/particle/ember-burst_01.mp4 -filter_complex \\
  "[0:v]scale=1920:1080,format=gbrp[a];[1:v]scale=in_range=tv:out_range=pc,format=gbrp[x];[2:v]scale=in_range=tv:out_range=pc,format=gbrp[y];[a][x][y]displace=edge=mirror[d];[3:v]format=gbrp[r];[4:v]format=gbrp[e];[d][r]blend=all_mode=screen[t];[t][e]blend=all_mode=screen,format=yuv420p" ra.mp4
```

Phải đổi sang `gbrp` trước khi chồng: chồng thẳng ở YUV thì màu ám tím.

## Nhạc phim

`music/ost/`: bài hoàn chỉnh, tệp mốc thời gian từng đoạn, bốn bè rời (`thanh-phan/`: nhạc nền, kèn, trầm, trống, cùng hạ một mức nên tỉ lệ giữ nguyên) và bản sinh gốc (`nguon/`). Muốn phối lại: sửa `tools/postfx/requests/phoi-ost.json` rồi chạy `ost_build.py` với `library/music/ost/nguon`. Bài một mạch `vipla-ost_nguoi-gac-thanh-pho` không cất bè rời: `ost_saga.py` dựng lại cả bài và sáu bè trong khoảng 45 giây.

## Giấy phép

| Nguồn | Giấy phép | Lưu ý |
|---|---|---|
| ACE-Step 1.5 (nhạc) | MIT | dùng thương mại được |
| MiniMax Music 3 (hai bài nhạc phim, bản logo C) | MiniMax-Music3 Community License | dùng thương mại được; **đăng công khai phải ghi rõ nhạc do AI tạo**; phải xin phép riêng khi doanh thu trên 20 triệu USD mỗi năm |
| Stable Audio 3 small-sfx (một phần tiếng động) | Stability AI Community License | miễn phí khi doanh thu dưới 1 triệu USD mỗi năm; vượt mức phải mua giấy phép |
| Tiếng và hình tổng hợp bằng mã | của Vipla | không ràng buộc |

Nền tảng đăng video có thể yêu cầu ghi nhận nội dung do AI tạo; kiểm tra quy định của nơi đăng trước khi phát hành.

## Bản demo

`demo/logo-cutscene/`: cảnh logo 11 giây với hiệu ứng, tiếng và nhạc mới; bản A (dồn dập), bản B (hùng tráng), bản B2 (bản B thêm trầm, bớt chói), bản C (cắt từ nhạc phim), và riêng phần tiếng động. **Bản C là bản chính thức** (Danny chọn 24/12/2026), builder đã đặt ở `docs/vipla/brand/logo/v2/vipla-logo-sting_v2.mp4`, bản v1 giữ lại; A, B, B2 là bản nháp. Đăng công khai phải ghi nhạc do AI tạo.

`demo/cutscene-thu/`: ba ảnh dựng thử cho phim ngắn "Bảo vệ thành phố", xem `tools/cutscene/README.md`.
"""
o = [HEAD, f"\n## Nhạc ({len(C['music'])})\n\n| Tệp | Dùng cho | Dài | BPM | Giọng | Giây rơi |\n|---|---|---|---|---|---|"]
o += [f"| `{c['file']}` | {c['use']} | {c['seconds']} s | {c['bpm']} | {c['key']} | {', '.join(map(str, c['drops']))} |" for c in C["music"]]
o += ["\nBPM và giọng do máy đo, có thể lệch (giọng trưởng và thứ song song dễ lẫn).", f"\n## Tiếng động ({len(C['sfx'])})\n\n| Tệp | Dùng cho | Dài | Điểm neo | Nguồn |\n|---|---|---|---|---|"]
o += [f"| `{c['file']}` | {c['use']} | {c['seconds']} s | {c['anchor']} s | {'SA3' if 'Stable' in c['source'] else 'mã'} |" for c in C["sfx"]]
o += [f"\n## Hiệu ứng hình ({len(C['vfx'])})\n\n| Tệp | Dùng cho | Dài | Cách chồng |\n|---|---|---|---|"]
o += [f"| `{c['file']}` | {c['use']} | {str(c['seconds']) + ' s' if c['seconds'] else '–'} | {c['blend'] if c['blend'] != 'xem README' else 'xem phần Dùng nhanh'} |" for c in C["vfx"]]
(L / "README.md").write_text("\n".join(o) + "\n", encoding="utf-8", newline="\n")
thieu = [c["file"] for k in C for c in C[k] if not (L / c["file"]).exists()]
print({k: len(v) for k, v in C.items()}, "thiếu:", thieu)
