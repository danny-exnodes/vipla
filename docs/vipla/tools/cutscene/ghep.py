"""Trộn tiếng cho đoạn phim thử "nhát chém" rồi ghép với khung hình thành MP4.

    "$PFX_PY" docs/vipla/tools/cutscene/ghep.py <thư mục khung k_NNNN.png> <nhạc phim .wav> <ra.mp4>"""
import json
import pathlib
import subprocess
import sys

GOC = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(GOC / "tools/postfx"))
import mixkit as K

kh, nhac, ra = sys.argv[1:4]
TU, DAI, TV = 96.0, 6.0, GOC / "library"                                 # khung 120 = giây 100 của nhạc = cú mở đoạn cao trào cuối
neo = {r["file"]: r.get("anchor", 0) for r in json.load(open(TV / "sfx/catalog.json", encoding="utf-8"))}
SFX = [("mech/servo_01", 0.15, -20, 0.1), ("mech/servo_02", 1.95, -19, -0.3), ("mech/servo_03", 3.05, -18, 0.3),
       ("whoosh/heavy_01", 3.90, -11, 0), ("whoosh/fast_01", 3.95, -14, 0.2), ("mech/plate-slam_01", 4.0, -10, 0), ("impact/sub-boom_01", 4.0, -11, 0), ("energy/sparks_01", 4.03, -15, 0.2), ("tail/debris_01", 4.55, -18, 0.4)]
m = K.load(nhac)[:, int(TU * K.SR):int((TU + DAI) * K.SR)]
B = K.Track(DAI + 6)
for n, t, g, p in SFX:
    y, a = K.load(TV / f"sfx/{n}.wav"), neo.get(f"sfx/{n}.wav", 0)
    B.put(y[:, int(max(0, a - t) * K.SR):], max(0, t - a), g, p)
y = K.master(K.fade(m + B.y[:, :m.shape[1]], 0.08, 0.35), -14.0, -1.2)
w = pathlib.Path(ra).with_suffix(".wav")
K.save(w, y)
chu = r"drawtext=fontfile='C\:/Windows/Fonts/bahnschrift.ttf':text='3D SIMULATION · NOT PRINTED YET':x=w-tw-48:y=40:fontsize=24:fontcolor=white@0.62"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "30", "-i", f"{kh}/k_%04d.png", "-i", str(w), "-vf", f"vignette=PI/7,noise=alls=2:allf=t,{chu},format=yuv420p", "-c:v", "libx264", "-crf", "18", "-maxrate", "32M", "-bufsize", "32M", "-preset", "slow", "-c:a", "aac", "-b:a", "320k", "-shortest", "-movflags", "+faststart", ra], check=True)
print(ra, "LUFS và đỉnh", K.loud(y))
