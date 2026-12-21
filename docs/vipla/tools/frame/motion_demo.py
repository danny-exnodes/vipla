"""Tạo chuỗi tư thế cho ảnh động (từ poses.json của khung) và ghép ảnh render thành GIF/MP4-không-cần.

    "$VIPLA_PY" motion_demo.py poses --frame <frames/VPII> --out <thư mục>      # ghi demo_poses.json, dance_poses.json
    "$VIPLA_PY" motion_demo.py gif --frames <thư mục ảnh> --prefix demo_ --yaw 030 --out demo.gif [--fps 12]

Chuỗi "demo": nghỉ → các tư thế tĩnh lần lượt (nội suy 6 bước đi và 4 bước về). Chuỗi "dance": các khung motion_f*
theo thứ tự (đã thu tầm cho VPII)."""
import argparse
import glob
import json
import os

ORDER = ["tay_ngang_truoc", "tay_dang_ngang", "tay_gio_cao_vay", "cui_nguoi", "nga_sau", "da_chan_truoc", "nhac_goi",
         "dang_chan", "nghieng_dau"]


def lerp(a, b, t):
    keys = set(a) | set(b)
    return {k: round(a.get(k, 0.0) + (b.get(k, 0.0) - a.get(k, 0.0)) * t, 2) for k in keys}


def make_poses(frame, out):
    P = json.load(open(os.path.join(frame, "poses.json"), encoding="utf-8"))
    demo, k = {}, 0
    rest = {}
    for name in ORDER:
        if name not in P:
            continue
        for i in range(1, 7):
            demo[f"demo_{k:03d}"] = lerp(rest, P[name], i / 6); k += 1
        for _ in range(3):
            demo[f"demo_{k:03d}"] = P[name]; k += 1
        for i in range(1, 5):
            demo[f"demo_{k:03d}"] = lerp(P[name], rest, i / 4); k += 1
    dance = {f"dance_{i:03d}": P[n] for i, n in enumerate(sorted(n for n in P if n.startswith("motion_")))}
    os.makedirs(out, exist_ok=True)
    json.dump(demo, open(os.path.join(out, "demo_poses.json"), "w", encoding="utf-8"), indent=1)
    json.dump(dance, open(os.path.join(out, "dance_poses.json"), "w", encoding="utf-8"), indent=1)
    print("demo", len(demo), "dance", len(dance))


def make_gif(frames, prefix, yaw, out, fps, scale):
    from PIL import Image
    files = sorted(glob.glob(os.path.join(frames, f"{prefix}*_{yaw}.png")))
    ims = []
    for f in files:
        im = Image.open(f).convert("RGB")
        if scale != 1.0:
            im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
        ims.append(im.convert("P", palette=Image.ADAPTIVE, colors=128))
    ims[0].save(out, save_all=True, append_images=ims[1:], duration=int(1000 / fps), loop=0, optimize=True)
    print(out, len(ims), "khung")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["poses", "gif"])
    ap.add_argument("--frame"); ap.add_argument("--out"); ap.add_argument("--frames"); ap.add_argument("--prefix")
    ap.add_argument("--yaw", default="030"); ap.add_argument("--fps", type=float, default=12); ap.add_argument("--scale", type=float, default=1.0)
    a = ap.parse_args()
    if a.cmd == "poses":
        make_poses(a.frame, a.out)
    else:
        make_gif(a.frames, a.prefix, a.yaw, a.out, a.fps, a.scale)


if __name__ == "__main__":
    main()
