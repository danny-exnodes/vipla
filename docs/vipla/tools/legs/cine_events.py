"""Ghép mốc của đoạn bom tấn với cảnh bullet time (thay 118 khung đầu): một trục thời gian chung, khung 1 là khung đầu sau đoạn dẫn vào.

    "$VIPLA_PY" docs/vipla/tools/legs/cine_events.py      ghi legs4/video/assembly-events.json (kèm giây trong clip cho content-creator)"""
import json

import parts as P

V = P.ROOT / "docs/vipla/armors/Tusker/legs4/video"
read = lambda n: json.loads((V / n).read_text(encoding="utf-8"))


def load():
    E, B = read("cine-events.json"), read("bullet-events.json")
    s = B["frames"] - B["thay"]                                        # mọi khung sau cảnh 0 lùi lại chừng này
    for e in E["su_kien"]:
        e["bay"] += s
        e["dong"] += s
    for c in E["canh"]:
        c["start"] += s
        c["end"] += s
    for c in E["may_quay"]:
        c["di"] += s
        c["toi"] += s
    E["canh"][0]["start"] = 1
    E["booms"] = B["booms"] + [dict(b, f=b["f"] + s) for b in E["booms"] if b["f"] > B["thay"]]
    E["frames"] += s
    return dict(E, bullet=B, lech=s)


if __name__ == "__main__":
    E = load()
    sec = lambda f: round((f - 1 + E["lead"]) / E["fps"], 2)
    b = E["bullet"]
    d = dict(fps=E["fps"], so_manh=E["so_manh"], giay=round((E["frames"] + E["lead"]) / E["fps"], 2), canh=[dict(ten=c["ten"], tu=sec(c["start"]), den=sec(c["end"] + 1)) for c in E["canh"]],
             may_quay=[dict(ten=c["ten"], di=sec(c["di"]), toi=sec(c["toi"])) for c in E["may_quay"]],
             no_tung=sec(b["booms"][0]["f"]), dong_bang=sec(b["dong_bang"]), servo=[dict(khoi=q["khoi"], toi=sec(q["toi"]), roi=sec(q["roi"])) for q in b["servo"]], chay_lai=sec(b["chay_lai"]),
             cu_lon=[sec(q["f"]) for q in E["booms"]], dong=[dict(ten=e["ten"], chan=e["chan"], giay=sec(e["dong"])) for e in sorted(E["su_kien"], key=lambda e: e["dong"])])
    (V / "assembly-events.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print({k: v for k, v in d.items() if k != "dong"})
