"""Example zone file: two knee discs, one per side, scored against the concept.

    source env/activate.sh && "$VIPLA_PY" "docs/R&D/leg-straight/build/example_zone.py" <your temp folder>
Copy it into your own zone file, change parts() and keep the rest."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import score  # noqa: E402
from kit import *  # noqa: E402,F403
from kit import F_knee, Part, at, build, check, save, stepped_disc  # noqa: E402

ZONE = "knee"


def parts():
    # turned disc in the knee frame: X along the disc axis (outer +), face plane at x = 18.6; rings (radius, x relative to the face), rim first
    disc = stepped_disc(18.6, 15.0, [(13.15, -2.2), (11.7, -1.2), (9.2, 0.0), (6.6, -1.0)], r=0.35)
    lo, hi = [14, -14.5, -14.5], [19.5, 14.5, 14.5]
    return [
        Part("knee_disc_out", "gunmetal", ZONE, disc, lo, hi, link="core", F=F_knee),
        Part("knee_disc_in", "gunmetal", ZONE, at(disc, (-X, Y, Z)), [-19.5, -14.5, -14.5], [-14, 14.5, 14.5], link="core", F=F_knee),
    ]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "C:/Users/ADMIN/AppData/Local/Temp/claude/s/507631055265/scratchpad/lsb/tools/example")
    M = build(parts(), pitch=0.3)
    save(M, out)                                              # STL + manifest.json, also for:  score.py <folder> --zone knee --out x.png
    r = score.run(M, ZONE, out=out / "example.png", big=True)
    print("this zone only fills two parts:", {k: r["mean"]["part_iou"][k] for k in ("knee_disc_out", "knee_disc_in")})
    print(check(M))
