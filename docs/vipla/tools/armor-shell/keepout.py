"""Vùng cấm của từng khâu: hợp mọi chỗ mà bao của các khâu khác đi qua, nhìn từ hệ toạ độ của khâu đó, qua mọi tư
thế trong poses.json. Giáp gắn vào khâu L không được chạm vào vùng cấm của L thì sẽ không chạm khâu nào ở tư thế nào.

    python keepout.py --frame <frames/VPI> --out <thư mục cache> [--links chest,head,...] [--grow 0.5]

Kết quả: <out>/<khâu>.stl ở toạ độ lắp ráp (tư thế nghỉ của khâu đó), đã nới `grow` mm. Không sửa gì của khung."""
import argparse, importlib.util, json, os, time
import numpy as np
import trimesh
import manifold3d as m3


def to_man(tm):
    return m3.Manifold(m3.Mesh(vert_properties=np.asarray(tm.vertices, np.float32), tri_verts=np.asarray(tm.faces, np.uint32)))


def to_tm(man):
    me = man.to_mesh()
    return trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts), process=True)


def xf(m, M):
    return m.transform([list(map(float, M[i, :4])) for i in range(3)])


def grow(m, g):
    """Nới khối m ra g mm theo 6 hướng trục (đủ cho khe hở; rẻ hơn offset thật)."""
    out = m
    for ax in range(3):
        for s in (-g, g):
            t = [0.0, 0.0, 0.0]; t[ax] = s
            out = out + m.translate(t)
    return out


def load_rig(frame):
    spec = importlib.util.spec_from_file_location("kin_check", os.path.join(frame, "kin_check.py"))
    kc = importlib.util.module_from_spec(spec); spec.loader.exec_module(kc)
    return kc.Rig()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--links", default=""); ap.add_argument("--grow", type=float, default=0.5)
    ap.add_argument("--reach", type=float, default=30.0, help="chỉ xét khâu khác lọt vào hộp bao của khâu nới ra reach mm")
    ap.add_argument("--only", default="", help="chỉ dùng các tư thế này (phẩy ngăn cách)")
    ap.add_argument("--skip-prefix", default="", help="bỏ các tư thế có tên bắt đầu bằng chuỗi này (vd. motion_)")
    ap.add_argument("--skip-links", default="", help="bỏ các khâu này khỏi vùng cấm (vd. base: giá đỡ trưng bày)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rig = load_rig(os.path.abspath(a.frame))
    poses = json.load(open(f"{a.frame}/poses.json", encoding="utf-8"))
    env = {os.path.splitext(f)[0]: to_man(trimesh.load(f"{a.frame}/envelopes/{f}", force="mesh"))
           for f in os.listdir(f"{a.frame}/envelopes")}
    links = [l for l in (a.links.split(",") if a.links else list(env)) if l != "base"]
    only = set(filter(None, a.only.split(",")))
    Ts = {pn: rig.world(ang) for pn, ang in poses.items()
          if not (a.skip_prefix and pn.startswith(a.skip_prefix)) and (not only or pn in only)}
    for sk in filter(None, a.skip_links.split(",")):
        env.pop(sk, None)
    for L in links:
        t0 = time.time()
        bb = np.array(env[L].bounding_box()); lo, hi = bb[:3] - a.reach, bb[3:] + a.reach
        pieces = []
        for pn, T in Ts.items():
            inv = np.linalg.inv(T[L])
            for K, m in env.items():
                if K == L:
                    continue
                M = inv @ T[K]                                     # khâu K nhìn từ hệ của L ở tư thế pn
                mk = xf(m, M); kb = np.array(mk.bounding_box())
                if (kb[:3] > hi).any() or (kb[3:] < lo).any():
                    continue
                pieces.append(mk)
        u = m3.Manifold.batch_boolean(pieces, m3.OpType.Add) if pieces else m3.Manifold()
        u = grow(u, a.grow) if a.grow else u
        to_tm(u).export(f"{a.out}/{L}.stl")
        print(f"{L:10s} {len(pieces):5d} mảnh  {u.volume() / 1000:8.1f} cm³  {time.time() - t0:5.1f} s")


if __name__ == "__main__":
    main()
