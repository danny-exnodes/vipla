"""Keys and values of the three module files that nobody reads. A slip of the pen there would pass without a word and could turn a wrong module into an OK. It is no fault: other sessions keep notes of
their own in these files."""
import difflib
import json

KEYS = {                                                     # (file, place) -> (keys the workbench reads, notes that the real files carry)
    ("manifest.json", ""): ("parts press_fits hand_edits", "frame sources repairs printable clicks trims_mm3 leg_parts_changed leg_parts_new leg_parts_removed thigh_parts_changed thigh_parts_new "
                                                           "thigh_parts_removed thigh_parts_same_but_hip_side"),
    ("manifest.json", "part"): ("name file copies link kind module colour what", "bodies body box change cover paint piece ref replaces side size_mm stub triangles volume_mm3 watertight zone"),
    ("kinematics.json", ""): ("joints bodies limits_deg carried rods sliders frames sides avoid least_angle own_side_smallest_roll both_knees_alike",
                              "flexible frame knee_axis_distance knee_drive open servo_table sign zero"),
    ("kinematics.json", "joint"): ("parent child axis point once servo catch ratio", "coupling positive_turn_moves range range_forward servo_case_direction status"),
    ("kinematics.json", "limits_deg of"): ("range drives sign", "plus"),
    ("kinematics.json", "body"): ("parts", "what"),
    ("kinematics.json", "catch of"): ("parts until_deg bend_mm strain_percent", ""),
    ("kinematics.json", "avoid"): ("pose", ""),
    ("kinematics.json", "least_angle"): ("joint against at least", ""),
    ("build-order.json", ""): ("order parts_not_placed limit_mm3 not_updated_for", "ankle_servo_service base bought_or_joined_parts clear hooks_hold not_mounted_here not_tested plug_in right_side "
                                                                                    "stand_plug_when_off_the_stand steps worst"),
    ("build-order.json", "step"): ("step parts group way_out_world path against press_fit pose_deg cranks_deg snap ok worst_overlap_mm3 between",
                                   "at_mm at_position contacts direction_deg_from_front_towards_up plug_in positions smallest_gap_between smallest_gap_mm"),
    ("build-order.json", "snap of step"): ("part bend_mm strain_percent overlap_between", "free_length_mm hook releases")}
NOTES = {"note", "notes", "why", "comment"}                  # everywhere
KINDS = ("shell", "frame", "paint", "bought")                # of a part


def strange(model):
    """One line for every key that nobody reads and every unknown 'kind', with the places and the nearest known word"""
    f = model.root / "manifest.json"
    man, found = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}, {}
    for (file, place), who, d in _places(man, model.kin or {}, model.order or {}):
        read, notes = (set(t.split()) for t in KEYS[file, place])
        for k in d if isinstance(d, dict) else ():
            if k not in read | notes | NOTES:
                found.setdefault((file, place, k), []).append(f"{place} {who}")
    out = [f"{file}: nobody reads the key '{k}'" + (f" ({_some(who)})" if place else "") + _near(k, KEYS[file, place][0].split()) for (file, place, k), who in found.items()]
    odd = {}
    for n, p in model.parts.items():
        if p.kind and p.kind not in KINDS:
            odd.setdefault(str(p.kind), []).append(n)
    return out + [f"manifest.json: kind '{k}' ({_some(who)}) is not known, only 'shell' counts as armour" + _near(k, KINDS) for k, who in odd.items()]


def _places(man, kin, order):
    """((file, place), its name, the dict found there)"""
    rows = lambda d, key: list(enumerate(v, 1)) if isinstance(v := d.get(key) if isinstance(d, dict) else None, list) else list(v.items()) if isinstance(v, dict) else []
    m, k, b = "manifest.json", "kinematics.json", "build-order.json"
    yield from (((f, ""), "", d) for f, d in ((m, man), (k, kin), (b, order)))
    yield from (((m, "part"), p.get("name", i), p) for i, p in rows(man, "parts") if isinstance(p, dict))
    for place, key in (("joint", "joints"), ("limits_deg of", "limits_deg"), ("body", "bodies"), ("avoid", "avoid"), ("least_angle", "least_angle")):
        yield from (((k, place), n, d) for n, d in rows(kin, key))
    yield from (((k, "catch of"), n, d.get("catch")) for n, d in rows(kin, "joints") if isinstance(d, dict))
    for i, s in rows(order, "order"):
        yield (b, "step"), i, s
        yield from (((b, "snap of step"), i, h) for _, h in rows(s, "snap"))


def _some(names, most=3):
    names = list(dict.fromkeys(names))
    return ", ".join(names[:most]) + (f" and {len(names) - most} more" if len(names) > most else "")


def _near(word, known):
    near = difflib.get_close_matches(word.lower(), known, 1, 0.6)
    return f"; near it: '{near[0]}'" if near else ""
