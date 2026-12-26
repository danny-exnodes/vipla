"""Đưa nhạc phim và các bản logo mới vào thư viện, ghi mục lục. Chạy lại được nhiều lần.

    "$PFX_PY" docs/vipla/tools/postfx/ost_library.py nguon <thư mục wav thô> <sổ ledger.jsonl …>     cất bản sinh gốc (FLAC 24 bit)
    "$PFX_PY" docs/vipla/tools/postfx/ost_library.py saga <thư mục đã phối bằng ost_saga.py>          cất bài một mạch 2 phút
    "$PFX_PY" docs/vipla/tools/postfx/ost_library.py thanh-pham <thư mục đã phối>                     cất bài hoàn chỉnh, từng thành phần, bản logo"""
import json
import pathlib
import shutil
import sys

import listen as Q
import mixkit as K
import ost_map as O

sys.stdout.reconfigure(encoding="utf-8")
LIB = pathlib.Path(__file__).resolve().parents[2] / "library/music"
CAT = json.loads((LIB / "catalog.json").read_text(encoding="utf-8"))
MM = "MiniMax-Music3 Community License (ghi rõ nhạc do AI tạo khi đăng công khai)"
NGUON = {"forge_s13": "nhịp công nghiệp + dàn dây, kèn; thân bài của OST và bản logo C", "theme_s21": "chủ đề Rê – Mi – Fa – Sol – La, có đoạn dâng ở giây 40–43", "theme_s24": "cú trầm sâu cách hai ô, dàn dây dập; đoạn cao trào của OST",
         "heavy_s23": "trống đập đều từng phách, trầm dày, hợp cảnh máy chạy", "march_s14": "dàn nhạc hùng tráng, hai cú nổ ở giây 13 và 19 (nhịp chưa chắc: hai cách đo ra 140 và 158)", "saga120_s52": "dàn nhạc và hợp xướng trên nền Rê, liền mạch 65 giây đầu (từ giây 92 gần như im)", "titan-choir_s13": "hợp xướng lớn, kèn, hai cú dâng", "colossus_s14": "hợp xướng ngân dài trên nền Rê, rất đều",
         "march_s12": "dàn dây dồn, kèn, hợp cảnh hành quân (nhịp chưa chắc: hai cách đo ra 139 và 168)"}


def put(e):
    CAT[:] = [c for c in CAT if c["file"] != e["file"]]
    CAT.append(e)
    print(e["file"], e["seconds"], "s", e["bpm"], e["key"])


if sys.argv[1] == "nguon":
    led = {r["file"]: r for p in sys.argv[3:] for r in map(json.loads, open(p, encoding="utf-8"))}
    (LIB / "ost/nguon").mkdir(parents=True, exist_ok=True)
    for n, use in NGUON.items():
        if not (pathlib.Path(sys.argv[2]) / f"{n}.wav").exists():        # mỗi lần chỉ cất những bản có trong thư mục đưa vào
            continue
        y, r = K.sf.read(pathlib.Path(sys.argv[2]) / f"{n}.wav", always_2d=True)
        K.sf.write(LIB / f"ost/nguon/{n}.flac", y, r, subtype="PCM_24")
        L, m = led[f"{n}.wav"], K.load(LIB / f"ost/nguon/{n}.flac").mean(0)
        put(dict(file=f"music/ost/nguon/{n}.flac", use="bản sinh gốc, chưa phối: " + use, seconds=round(len(y) / r, 1), bpm=round(O.analyse(LIB / f"ost/nguon/{n}.flac", {"theme_s21": 146, "heavy_s23": 133, "saga120_s52": 120, "titan-choir_s13": 120}.get(n, 138))["bpm"], 1), key=Q.key(m)[0], drops=[], lufs=round(K.loud(K.load(LIB / f"ost/nguon/{n}.flac"))[0], 1), source="MiniMax Music 3", licence=MM, prompt=L["prompt"], seed=L["seed"]))
elif sys.argv[1] == "saga":
    X, n = pathlib.Path(sys.argv[2]), "vipla-ost_nguoi-gac-thanh-pho"
    for f in (f"{n}.wav", f"{n}_moc.json"):
        shutil.copy(X / f, LIB / "ost" / f)
    y = K.load(X / f"{n}.wav")
    put(dict(file=f"music/ost/{n}.wav", use="nhạc phim một mạch cho phim ngắn 'Bảo vệ thành phố' (bản 4, Danny duyệt 24/12/2026), không khoảng lặng: thành phố, triệu hồi, lắp ghép, chủ đề, chiến đấu, nguy, chủ đề lên một giọng, kết; bè rời dựng lại bằng ost_saga.py", seconds=round(y.shape[1] / K.SR, 1), bpm=120.0, key="D minor → E", drops=[52.0, 100.0, 116.0], lufs=round(K.loud(y)[0], 1), source="MiniMax Music 3 (saga120_s52, titan-choir_s13, colossus_s14, forge_s13) + dây, hợp xướng, kèn, trầm, trống và giai điệu soạn bằng mã", licence=MM))
else:
    X = pathlib.Path(sys.argv[2])
    n = "vipla-ost_co-may-thuc-giac"
    y = K.load(X / f"{n}.wav")
    moc = json.loads((X / f"{n}_moc.json").read_text(encoding="utf-8"))
    shutil.copy(X / f"{n}.wav", LIB / f"ost/{n}.wav")
    shutil.copy(X / f"{n}_moc.json", LIB / f"ost/{n}_moc.json")
    (LIB / "ost/thanh-phan").mkdir(parents=True, exist_ok=True)
    B = {s: K.sf.read(X / f"{n}_{s}.wav", always_2d=True) for s in ("nhac", "ken", "tram", "trong")}
    g = 0.97 / max(abs(a).max() for a, _ in B.values())                                                   # cả bốn bè hạ cùng một mức để không vượt đỉnh, tỉ lệ giữ nguyên
    for s, (a, r) in B.items():
        K.sf.write(LIB / f"ost/thanh-phan/{n}_{s}.flac", a * g, r, subtype="PCM_24")
    print("bốn bè hạ", round(20 * float(K.np.log10(g)), 1), "dB")
    drops = [round(m["bat_dau"], 2) for p, m in zip(moc["doan"], moc["doan"][1:]) if p["kieu"] == "nen"]
    put(dict(file=f"music/ost/{n}.wav", use="nhạc phim chủ đề Vipla hoàn chỉnh: mở, dồn, chủ đề, cao trào, nghỉ, cao trào cuối, kết; các bè rời ở ost/thanh-phan", seconds=round(y.shape[1] / K.SR, 1), bpm=138.46, key="D minor", drops=drops, lufs=round(K.loud(y)[0], 1), source="MiniMax Music 3 (forge_s13, theme_s21, theme_s24) + trầm, trống, kèn tổng hợp bằng mã", licence=MM))
    for v, use, src, lic in (("b2-tram", "bản B thêm bè trầm: nổ ở 5,43 s, chốt ở 8,90 s", "ACE-Step 1.5 turbo (hybrid_s12) + tổng hợp bằng mã", "MIT / của Vipla"),
                             ("c-ost", "cắt từ OST: nổ ở 5,43 s, năm nốt Rê – Mi – Fa – Sol – La theo năm chữ, chốt ở 8,90 s", "MiniMax Music 3 (forge_s13, theme_s21, theme_s24) + tổng hợp bằng mã", MM)):
        shutil.copy(X / f"logo-music_{v}.wav", LIB / f"logo-cutscene/logo-music_{v}.wav")
        put(dict(file=f"music/logo-cutscene/logo-music_{v}.wav", use="nhạc nền cảnh logo 11 s, " + use, seconds=11.0, bpm=138.46, key="D minor", drops=[5.43], lufs=-14.0, source=src, licence=lic))
(LIB / "catalog.json").write_text(json.dumps(CAT, ensure_ascii=False, indent=1), encoding="utf-8")
