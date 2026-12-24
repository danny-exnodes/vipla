"""Hậu kỳ cho cảnh phố dựng kiểu thật: sương theo độ sâu, ánh sáng tán trong sương, quầng ống kính, màu phim AgX, hạt phim.

    "$PFX_PY" docs/vipla/tools/cutscene/hau_ky.py <thư mục EXR> <thư mục PNG ra> [độ dày sương] [phơi sáng]

EXR do that.dung_that() xuất: Combined tuyến tính và Mist (0..120 đơn vị, 1 đơn vị = 6 m). Khung chưa đổi thì bỏ qua."""
import pathlib
import sys

import torch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "postfx"))
import fx

VAO, RA = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
DAY, PHOI = (float(sys.argv[i]) if len(sys.argv) > i else d for i, d in ((3, 0.021), (4, 1.35)))
RA.mkdir(parents=True, exist_ok=True)


def mist(p):
    import numpy as np
    import OpenEXR
    C = {k: v for q in OpenEXR.File(str(p), separate_channels=True).parts for k, v in q.channels.items()}
    k = next(k for k in C if ".Mist." in k)
    return torch.from_numpy(C[k].pixels.astype(np.float32)).to(fx.DEV)[None]


def khung(p, look):
    x = fx.read_exr(p)["Combined"].clamp(0, 400)
    H, W = x.shape[-2:]
    s = H / 1080
    xa = mist(p).clamp(0, 1) * 120                                       # đơn vị cảnh
    Y = fx.mesh(H, W)[1][None]
    thap = 0.55 + 0.45 * torch.sigmoid((Y - 0.45) * 7)                   # sương đọng thấp, loãng dần lên trời
    T = torch.exp(-DAY * (xa - 4).clamp(0, 46) * thap)
    # Trong sương, ánh sáng của đám cháy và cửa sổ loang ra: lấy chính ảnh nhoè rộng làm màu sương, cộng chút xanh của trời đêm
    nhoe = 0.5 * fx.gauss(x.clamp(0, 14), 46 * s) + 0.5 * fx.gauss(x.clamp(0, 14), 170 * s)
    suong = nhoe * 0.62 + fx.col((0.020, 0.026, 0.036))
    x = x * T + suong * (1 - T)
    vua = fx.gauss(x.clamp(0, 14), 9 * s)                                # xa thì mềm nét đi một chút
    x = x + (vua - x) * (1 - T) * 0.35
    x = x * PHOI
    x = x + fx.bloom(x, thr=1.6, gain=0.055, levels=7, spread=0.8)
    # Ngả màu: bớt cam đều khắp hình, vùng tối nghiêng xanh lạnh, da cam chỉ còn quanh lửa
    l = fx.luma(x)
    x = l + (x - l) * (0.80 + 0.12 * (l / (l + 0.6)))
    toi = torch.exp(-l * 9)
    x = x * (1 + toi * fx.col((-0.10, 0.00, 0.12)))
    return look(x)


if __name__ == "__main__":
    from PIL import Image
    look = fx.Look(pathlib.Path(__file__).resolve().parents[2] / "library/vfx/lut")
    n = 0
    for p in sorted(VAO.glob("k_*.exr")):
        q = RA / (p.stem + ".png")
        if q.exists() and q.stat().st_mtime > p.stat().st_mtime:
            continue
        y = khung(p, look)
        y = fx.grain(fx.aberrate(y, 0.0012), 0.012 * y.shape[-2] / 1080, int(p.stem[2:])).clamp(0, 1)
        Image.fromarray((y.permute(1, 2, 0) * 255 + 0.5).byte().cpu().numpy()).save(q, compress_level=2)
        n += 1
    print("HAU KY", n, "khung")
