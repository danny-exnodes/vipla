from core import *
low_priority(); W = World(); m = W.moving & (W.nb > 1) & ~W.legonly
S = {"A": {'crunch': -25.0, 'L.hip_roll': 18.27, 'L.hip_pitch': -8.78, 'L.shoulder_pitch': 20.0, 'L.shoulder_roll': 5, 'L.arm_twist': -45.0, 'L.elbow': 5.4, 'L.wrist': -56.2},
     "A straight chest and hip": {'L.shoulder_pitch': 20.0, 'L.arm_twist': -45.0, 'L.elbow': 5.4, 'L.wrist': -56.2}, "A crunch 0": {'L.hip_roll': 18.27, 'L.shoulder_pitch': 20.0, 'L.shoulder_roll': 5, 'L.arm_twist': -45.0, 'L.elbow': 5.4, 'L.wrist': -56.2},
     "A roll 0": {'crunch': -25.0, 'L.shoulder_pitch': 20.0, 'L.arm_twist': -45.0, 'L.elbow': 5.4, 'L.wrist': -56.2},
     "B": {'waist_yaw': 13.6, 'crunch': -25.0, 'R.hip_roll': 19.64, 'R.hip_pitch': 45.0, 'R.knee': 69.22, 'R.shoulder_pitch': 57.42, 'R.shoulder_roll': 5.0, 'R.arm_twist': -45.0, 'R.elbow': -30, 'R.wrist': 10.29},
     "C": {'waist_yaw': 7.54, 'crunch': 15.0, 'R.hip_roll': 20.0, 'R.hip_pitch': 45.0, 'R.shoulder_pitch': 20.26, 'R.shoulder_roll': 5, 'R.arm_twist': -0.95, 'R.elbow': -30.0, 'R.wrist': 48.39}}
for n, q in S.items():
    r = sorted(W.test(q, m, .002), key=lambda x: -x[2]); print(n, "rules broken:", broken(q), "|", [(a, b, v, "full meshes", W.confirm(a, b, q)) for a, b, v, _ in r[:1]], len(r), "pairs, sum", round(sum(x[2] for x in r), 1))
# how the clash A goes away: crunch, shoulder pitch, twist, roll
base = S["A"]
for j, V in (("crunch", (-25, -20, -15, -10, -5, 0)), ("L.shoulder_pitch", (20, 25, 30, 35, 40, 45)), ("L.arm_twist", (-45, -30, -20, -10, 0)), ("L.hip_roll", (0, 5, 10, 11, 14, 20)), ("L.shoulder_roll", (5, 10, 15, 20)), ("L.elbow", (5, 20, 40))):
    print("A with", j, {v: round(sum(x[2] for x in W.test({**base, j: v}, m, .002)), 1) for v in V})
