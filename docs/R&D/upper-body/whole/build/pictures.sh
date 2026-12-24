# pictures.sh <merged folder> <out folder>: views, zoom beside the concept, posed, exploded, scores both ways. From the project root, after source env/activate.sh
F="$1"; O="$2"; U="docs/R&D/upper-body"; mkdir -p "$O"
"$VIPLA_PY" "$U/tools/view.py" "$F" --angle 35,25 --out "$O/views-front-left-above.png" &
"$VIPLA_PY" "$U/tools/view.py" "$F" --angle 145,15 --out "$O/views-behind-left.png" & wait
"$VIPLA_PY" "$U/whole/build/zoom.py" "$F" "$O/zoom-concept.png" full,side2,back &
"$VIPLA_PY" "$U/whole/build/explode.py" "$F" "$O/exploded.png" 35,15 145,15 & wait
"$VIPLA_PY" "$U/whole/build/pose_view.py" "$F" "$O/posed.png" '{"waist_yaw": 9, "crunch": -4, "neck_yaw": 25, "L.shoulder_pitch": 80, "L.shoulder_roll": 20, "L.elbow": 35, "R.shoulder_pitch": 0, "R.shoulder_roll": 45, "R.elbow": 40, "R.wrist": 30, "R.hip_roll": 0}' 35,15 145,15
for s in view mean; do for z in "" torso arm head; do "$VIPLA_PY" "$U/tools/score.py" "$F" ${z:+--zone $z} --stance $s --json "$O/score-${z:-all}-$s.json" --out "$O/score-${z:-all}-$s.png" > "$O/score-${z:-all}-$s.txt" & done; wait; done
