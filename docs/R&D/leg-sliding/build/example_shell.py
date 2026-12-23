"""Example of the shell workflow: a white shin shell with its carbon window, cut along the concept outlines without typing one coordinate.

    "$VIPLA_PY" "docs/R&D/leg-straight/build/example_shell.py" <your temp folder>
1 guide body from the silhouettes, 2 paint it with the concept, 3 take the outlines as 3D curves, 4 cut a lipped shell and engrave a groove.
A quick trial, not a finished part: the edges are as ragged as the raw outlines. Replace them by clean curves through the same points."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import score  # noqa: E402
from kit import *  # noqa: E402,F403
from kit import F_shin, Part, X, boxed, build, groove, hull, image_line, loc, near_half, np, polar, polar_from, put, ref_line, save, shell, vmax, wbox, wrap, wrap_edge  # noqa: E402

C = (1.5, -20.0)                                              # vertical axis inside the shin, (w, y) in the leg frame


def main(out):
    # 1. the visual hull is angular: turn it into a radius table and smooth it (cells: 2 degrees, 1 mm)
    th, z, R = polar_from(hull(slack=0.1), F_shin, np.arange(-120, 10, 1.0), C)
    body = put(polar(th, z, np.minimum(R, 34), C, smooth=(4, 2)), F_shin)
    # 2. paint: every triangle gets the part the views show there. This score is the best that this body can reach.
    P = score.paint(build([Part("guide", "white", "shin", *boxed(body, "shin"), ref="")], 0.4))
    print("best possible on this body:", {k: score.run(P, "shin", quiet=True)["mean"][k] for k in ("sil", "colour")})
    # 3. outlines in 3D; loc(F, points) gives (w, y, z) in the limb frame
    rims, strip = score.rim(P["shin_shell"]), score.rim(P["calf_strip"])[0]
    top = next(r for r in rims if loc(F_shin, r)[:, 2].mean() > -40)
    hem = next(r for r in rims if loc(F_shin, r)[:, 2].mean() < -60)
    q = loc(F_shin, hem)
    a = np.degrees(np.arctan2(q[:, 1] - C[1], q[:, 0] - C[0])) % 360
    hem = hem[(q[:, 2] < -85) & ((a < 235) | (a > 285))]      # this rim also follows the strip: keep the hem only
    # 4. below the top edge, above the hem, outside the strip; lips and a groove
    area = vmax(wrap_edge(F_shin, top, C), -wrap_edge(F_shin, hem, C), 0.3 - wrap(F_shin, strip, C))
    white = shell(body, area, t=1.5, lip=2.0, lip_r=0.8)
    line = image_line("side2", ref_line("side2", "shin_shell", "shin_groove")) + 3 * vmax(near_half("side2", c=C), 0)      # near wall only
    white = groove(white, body, line)
    carbon = shell(body + 0.5, vmax(wrap(F_shin, strip, C), -wrap_edge(F_shin, hem, C) - 3), t=1.0, lip=1.0, lip_r=0.3)
    lo, hi = wbox(F_shin, [-30, -56, -120], [32, 16, 10])
    M = build([Part("shin_shell", "white", "shin", white, lo, hi, link="shin"), Part("calf_strip", "carbon", "shin", carbon, lo, hi, link="shin")], 0.35)
    save(M, out)
    return score.run(M, "shin", out=pathlib.Path(out) / "shell.png")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1] if len(sys.argv) > 1 else "C:/Users/ADMIN/AppData/Local/Temp/claude/s/507631055265/scratchpad/lsb/tools/example_shell")
