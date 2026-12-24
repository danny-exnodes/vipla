"""Đưa nhạc vào thư viện: hai bản dựng 11 giây cho logo và các bản dài đáng giữ, chốt độ to, ghi mục lục (nhịp, giọng, giây rơi).

    "$PFX_PY" docs/vipla/tools/postfx/music_build.py <thư mục scratch logo/music> <thư mục mix>"""
import json
import pathlib
import shutil
import sys

import listen as Q
import mixkit as K

M, X = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
LIB = pathlib.Path(__file__).resolve().parents[2] / "library/music"
LED = {}
for p in (M / "raw/ledger.jsonl", M / "raw2/ledger.jsonl"):
    LED.update({r["file"]: r for r in map(json.loads, open(p, encoding="utf-8"))})
CAT = []
BED = [("r2/drive/drive_s27", "epic", "dồn dập, gõ nửa ô rồi nổ trống; nguồn của bản logo A"),
       ("r2/old/hybrid_s12", "epic", "dàn dây ngân, dâng, nổ hùng tráng; nguồn của bản logo B"),
       ("r2/old/heroic_s11", "epic", "trống đều sau điểm nổ, hợp cảnh giới thiệu"),
       ("r2/old/hybrid_s14", "epic", "từng cú nhấn cách hai ô, hợp cảnh lật từng hình"),
       ("r2/drive/drive_s28", "action", "nhấn mạnh từng ô rồi vào nhịp, hợp cảnh lắp ráp"),
       ("r2/drive/drive_s21", "action", "trống dập cách hai ô, tích tắc ở giữa, hợp cảnh đếm chi tiết"),
       ("r2/assembly/assembly_s29", "tech", "cú nhấn trầm và khoảng lặng, có cú kết cuối bài"),
       ("r2/assembly/assembly_s21", "tech", "cụm kèn – trống ngắn, lặng xen kẽ, hợp cảnh công nghệ"),
       ("r2/finalhit/finalhit_s43", "ending", "dâng rồi một cú kết ngân dài")]
for f, kind, use in BED:
    y = K.load(M / f"{f}.wav")
    m, n = y.mean(0), pathlib.Path(f).name
    g = Q.grid(m, 138)
    D = sorted(round(float(t), 2) for _, t, *_ in Q.drops(m, g, need_pre=2, need_post=3)[:3])
    z = K.master(y, -16, -1.2)
    K.save(LIB / kind / f"{n.replace('_s', '_')}.wav", z)
    L = LED[f"{n}.wav"]
    CAT.append(dict(file=f"music/{kind}/{n.replace('_s', '_')}.wav", use=use, seconds=round(y.shape[1] / K.SR, 1), bpm=round(g["bpm"], 1), key=Q.key(m)[0], drops=D, lufs=K.loud(z)[0], source="ACE-Step 1.5 turbo", licence="MIT", prompt=L["prompt"], seed=L["seed"]))
    print(n, CAT[-1]["bpm"], CAT[-1]["key"], D, flush=True)
(LIB / "logo-cutscene").mkdir(parents=True, exist_ok=True)
for n, u, src in (("a-don-dap", "nổ ở 5,43 s, chốt ở 7,17 s (chữ A)", "drive_s27"), ("b-hung-trang", "nổ ở 5,43 s, chốt ở 8,90 s (sau vệt quét)", "hybrid_s12")):
    shutil.copy(X / f"logo-music_{n}.wav", LIB / f"logo-cutscene/logo-music_{n}.wav")
    CAT.insert(0, dict(file=f"music/logo-cutscene/logo-music_{n}.wav", use=f"nhạc nền cảnh logo 11 s, {u}", seconds=11.0, bpm=138.46, key="D minor", drops=[5.43], lufs=-14.0, source=f"ACE-Step 1.5 turbo ({src}) + tổng hợp bằng mã", licence="MIT / của Vipla"))
(LIB / "catalog.json").write_text(json.dumps(CAT, ensure_ascii=False, indent=1), encoding="utf-8")
