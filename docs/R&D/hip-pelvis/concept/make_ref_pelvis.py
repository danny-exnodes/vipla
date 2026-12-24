"""Concept map of the pelvis zone: outlines per picture -> pelvis-ref.json, class-/part-<view>.png, overlay-<view>.png.
Views are whole pictures (full, side2, back); robot right = R (x > 0), robot left = L. Painted in list order, the frozen leg reference on top.
part image: 0 background, 1..n pelvis part, 200 leg (class known, not scored here), 255 ignore (hand, forearm, blade, abdomen, doubtful)."""
import json, pathlib, sys
import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import LineString, Point

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "build"))
import kit
from kit import CLASSES, COLOURS, REF, ROOT, CAM

ring = lambda g: [[round(float(a), 1), round(float(b), 1)] for a, b in g.exterior.coords[:-1]]
line = lambda p, w: ring(LineString(p).buffer(w / 2, cap_style=2))
disc = lambda c, r: ring(Point(c).buffer(r, 6))
old = {n["id"]: n["views"] for n in json.load(open(HERE.parent / "map-thigh.json", encoding="utf-8"))["neighbours"]}
P = []
def part(id, colour, body, hides, note="", **views):
    P.append(dict(id=id, index=len(P) + 1, colour=colour, body=body, hidden_by=hides, note=note, views={k: v for k, v in views.items()}))

part("hip_core", "black", "pelvis or hip_yoke", "belt, crotch plate, thigh shells, buttock shells", "base layer: every dark opening; no readable shape, so the inner frame is free as long as it is black",
  full={"R": [[(456,614),(459,603),(475,588),(500,592),(545,610),(567,618),(572,615),(592,640),(600,658),(607,690),(604,720),(592,738),(580,738),(572,728),(560,700),(540,690),(515,660),(500,625),(485,605),(470,598)]],
        "L": [[(675,646),(687,622),(693,626),(705,638),(714,655),(719,690),(712,722),(700,745),(690,756),(680,740),(664,718),(650,702),(640,712),(660,665)]]},
  side2={"L": [[(592,586),(560,588),(520,604),(489,615),(478,638),(476,650),(480,672),(488,700),(500,680),(520,640),(540,618),(560,604),(592,600)]]},
  back={"C": [[(436,597),(500,612),(632,612),(688,596),(690,640),(690,720),(640,748),(580,742),(552,742),(490,748),(445,720),(440,640),(434,612)]]})
part("belt_liner", "black", "pelvis", "belt_gold (above)", "dark inner lip under the belt",
  full={"R": [[(457,612),(459,603),(462,595),(468,589),(476,586),(500,589),(530,600),(546,608),(560,614),(543,620),(530,612),(515,604),(500,599),(485,595),(474,595),(466,599),(461,608)]]},
  side2={"L": [[(592,584),(575,583),(560,585),(530,595),(500,609),(488,615),(500,616),(530,603),(560,591),(592,589)]]},
  back={"L": [[(436,596),(441,590),(457,594),(480,605),(500,615),(503,620),(497,618),(478,609),(457,598),(446,597),(440,602)]],
        "R": [[(687,595),(680,591),(670,592),(650,602),(632,614),(629,620),(636,618),(652,607),(670,597),(682,597),(686,602)]]})
part("belt_rail", "gunmetal", "pelvis", "belt_gold (above)", "thin polished edge inside the liner",
  full={"R": [line([(470,591),(486,592),(505,599),(525,608),(543,617)], 3)]}, side2={"L": [line([(501,613),(520,604),(545,594),(570,588),(592,587)], 2)]})
part("hip_drum", "light", "hip_yoke", "thigh_shell_outer/hip_shell_u outside, hip_shell front edge", "polished band just inside the thigh; axis close to the hip pitch axis; seen only from the front",
  full={"R": [[(510,628),(520,629),(530,634),(537,645),(540,660),(541,680),(534,676),(525,668),(515,655),(508,640)]],
        "L": [[(690,638),(697,643),(704,655),(707,668),(707,680),(703,692),(700,675),(695,656)]]})
part("hip_drum_rim", "gunmetal", "hip_yoke or thigh", "hip_shell_u", "outer grey rim beside the drum; two rims visible on the left hip only",
  full={"L": [line([(690,628),(700,635),(709,650),(714,668),(716,690)], 3)]})
part("hip_rod_front", "light", "pelvis (upper end) to thigh or yoke", "belt cap above, thigh carbon below", "thin upright rod in front of the drum",
  full={"R": [[(550,622),(555,630),(553,660),(551,692),(546,690),(547,660),(549,640)]], "L": [line([(688,634),(694,680),(702,720)], 3)]},
  side2={"L": [line([(509,620),(504,640),(500,676)], 3)]})
part("hip_hose", "gunmetal", "decor on hip_core", "crotch plate", "thin curved line and small lever; right hip only",
  full={"R": [line([(558,628),(570,648),(582,668),(588,684),(588,692),(580,697)], 2), line([(557,656),(568,648)], 2.5)]})
part("hip_piston", "gunmetal", "rod: pelvis (behind crotch plate) to thigh", "crotch plate (upper end)", "right hip: short piston to an eye on the thigh carbon; left hip: two bars to the hip_strut pivot of the leg",
  full={"R": [[(581,677),(589,681),(574,699),(567,706),(563,698)]], "L": [[(660,672),(667,672),(678,708),(668,713),(662,695)], line([(652,698),(665,716)], 4), line([(677,650),(684,680),(690,708)], 4)]})
part("hip_piston_eye", "light", "thigh", "thigh_carbon_front partly", "right hip only; the left leg carries the bigger hip_strut (frozen leg reference)",
  full={"R": [disc((563, 713), 8), [(557,706),(566,704),(571,716),(571,728),(577,746),(573,744),(563,723)]]})
part("crotch_side", "black", "pelvis", "crotch_lower", "dark side wall of the crotch plate, 10-15 px deep",
  full={"R": [[(590,641),(597,656),(607,663),(607,690),(603,715),(592,734),(584,736),(595,715),(599,690),(597,670),(590,654)]]})
part("crotch_strut", "gunmetal", "pelvis", "belt cap above, crotch plate below", "ribbed link belt cap - crotch plate, one each side",
  full={"R": [[(586,599),(601,618),(601,625),(590,641),(571,616)]], "L": [[(677,600),(684,612),(688,619),(683,636),(676,647),(670,632),(668,622),(674,612)]]},
  side2={"L": [[(479,600),(484,613),(487,618),(480,638),(474,630),(473,615),(476,600)]]})
part("crotch_upper", "white", "pelvis", "nothing in full", "upper crotch plate with two horns; the abdomen rods end behind the horns",
  full={"C": [[(609,618),(615,621),(622,627),(632,630),(650,629),(657,624),(662,621),(668,628),(675,646),(668,655),(661,663),(657,654),(653,649.5),(624,647),(621,649),(613,659),(608,662),(597,655),(590,641),(601,628),(604,621)]]},
  side2={"L": [[(466,625),(473,621),(474,631),(479,638),(476,650),(469,648),(462,648),(461,632)]]})
part("crotch_lower", "white", "pelvis", "right hand and thigh in side2", "tapered lower plate, running back under the crotch",
  full={"C": [[(608,662),(613,659),(621,649),(624,647),(653,649.5),(657,654),(661,663),(660,668),(655,680),(648,692),(640,706),(632,717),(616,730),(600,737),(582,740),(583,734),(592,732),(600,722),(605,705),(607,685)]]},
  side2={"L": [[(462,648),(469,648),(476,650),(477,661),(481,680),(488,699),(484,712),(479,702),(469,672),(462,658)]]})
part("rear_plate", "white", "pelvis", "nothing in back; forearm in side2", "rear centre plate; a thin line splits it from the belt arms; the stand must reach the frame through it",
  back={"C": [[(521,571),(528,577),(538,588),(548,593),(580,593),(592,587),(602,577),(610,571),(627,597),(632,614),(618,624),(607,638),(599,655),(592,675),(586,695),(581,712),(577,718),(557,718),(552,710),(547,692),(542,675),(535,657),(525,638),(512,622),(500,614),(503,597)]]})
part("buttock_rim", "gunmetal", "same body as buttock_shell", "buttock_shell", "grey edge above and beside the buttock shell",
  back={"L": [[(446,597),(457,598),(478,609),(497,618),(505,620),(514,629),(524,646),(530,662),(516,644),(500,628),(476,611),(451,604),(441,605)]],
        "R": [[(682,597),(670,597),(652,607),(634,619),(622,628),(611,645),(603,662),(616,644),(632,628),(653,613),(668,605),(684,604)]]})
part("buttock_shell", "white", "hip_yoke or thigh (moves with pitch) - fixed to pelvis would block rearward swing", "forearm and blade in side2", "large rear oval, one each side",
  back={"L": [old["vo_mong"]["back_L"]], "R": [old["vo_mong"]["back_R"]]}, side2={"L": [old["vo_mong"]["side2"]]})
part("belt_gold", "gold", "pelvis", "forearm in side2", "gold band; ends 8 mm behind the front cap and at the rear plate line",
  full={"R": [[(479,556),(487,556),(500,558),(512,562),(524,567),(536,575),(546,583),(554,590),(559,598),(562,606),(563,613),(558,613.5),(546,609),(530,601),(515,595),(500,590),(488,587),(476,586.5),(468,589),(462,595),(459,603),(457,612),(454,613),(454,606),(457,597),(461,584),(466,572),(473,562)]],
        "L": [[(685,576),(691,587),(696,599),(698,612),(695,617),(688,624),(689,612),(689,592)]]},
  side2={"L": [[(486,614),(485,608),(487,600),(493,590),(505,578),(520,568),(540,558),(560,553),(580,551),(601,551),(593,584),(575,583),(560,585),(530,595),(500,609),(489,615)]]},
  back={"L": [[(447,560),(457,560),(467,565),(485,582),(502,593),(504,597),(500,615),(480,605),(457,594),(441,590),(436,596),(438,582)]],
        "R": [[(677,559),(684,577),(687,592),(687,596),(680,591),(670,592),(650,602),(632,615),(630,596),(645,586),(657,571),(667,561)]]})
part("belt_white", "white", "pelvis", "forearm in side2; abdomen rods stand in front of its upper edge", "upper band and front cap of the belt, one piece",
  full={"R": [[(479,556),(483,549),(488,543),(494,541),(503,541.5),(512,544),(525,550),(540,558),(553,565),(560,569),(570,576),(578,583),(584,589),(585,594),(582,600),(575,609),(571,615),(567,618),(563,615),(562,606),(559,598),(554,590),(546,583),(536,575),(524,567),(512,562),(500,558),(487,556)]],
        "L": [[(680,566),(685,576),(689,592),(689,612),(688,620),(684,612),(677,600),(677,585)]]},
  side2={"L": [[(604,539),(600,537),(585,536.5),(568,537),(550,540),(530,547),(507,560),(480,583),(478,588),(478,598),(481,609),(486,615),(485,608),(487,600),(493,590),(505,578),(520,568),(540,558),(560,553),(580,551),(601,551)]]},
  back={"L": [[(451,550),(456,546),(465,546),(500,561),(521,571),(503,597),(502,593),(485,582),(467,565),(457,560),(447,560)]],
        "R": [[(676,550),(671,546),(662,547),(630,561),(610,571),(627,597),(630,596),(645,586),(657,571),(667,561),(677,559)]]})
IGNORE = {"side2": [[(640,500),(600,545),(592,590),(592,610),(580,648),(568,690),(565,705),(560,711),(540,735),(525,760),(524,800),(612,800),(610,735),(625,712),(650,662),(666,637),(675,620),(684,665),(700,600),(714,550),(722,520),(715,500)],
                    [(455,670),(470,672),(479,702),(484,712),(478,800),(440,800),(440,740)]],      # near forearm, blade, hand; far hand
          "full": [], "back": []}
IMG = {v: ROOT / CAM["views"][v]["image"] for v in ("full", "side2", "back")}
LEGS = {"full": ("full_R", "full_L"), "side2": ("side2",), "back": ("back_L", "back_R")}
ZONE = {"full": (445, 535, 730, 760), "side2": (445, 530, 690, 730), "back": (425, 540, 700, 755)}      # scored window

FAR = {"side2": 1}       # index in IGNORE: things BEHIND the pelvis; the envelope treats them as background

def paint(v, far_as_bg=False):
    L = {k: np.array(Image.open(HERE.parent / f"build/ref/part-{k}.png")).astype(int) for k in LEGS[v]}
    C = {k: np.array(Image.open(HERE.parent / f"build/ref/class-{k}.png")).astype(int) for k in LEGS[v]}
    bg = np.any([a == 0 for a in L.values()], 0)
    im = Image.new("L", (1104, 1472), 0); d = ImageDraw.Draw(im)
    for p in P:
        for sd in p["views"].get(v, {}).values():
            for q in sd: d.polygon([(a, b) for a, b in q], fill=p["index"])
    A = np.array(im).astype(int)
    part_ = np.where(A > 0, A, np.where(bg, 0, 255))
    ig = Image.new("L", im.size, 0); d = ImageDraw.Draw(ig)
    for q in IGNORE[v]: d.polygon(q, fill=1)
    ig = np.array(ig) > 0
    idx = np.array([0] + [CLASSES.index(p["colour"]) for p in P])
    cls = np.where(part_ < 200, idx[np.where(part_ < 200, part_, 0)], 255)
    part_[ig] = cls[ig] = 255
    if far_as_bg and v in FAR:
        g = Image.new("L", im.size, 0); ImageDraw.Draw(g).polygon(IGNORE[v][FAR[v]], fill=1); g = (np.array(g) > 0) & (A == 0); part_[g] = cls[g] = 0
    for k in L:
        m = (L[k] > 0) & (L[k] < 255)
        part_[m], cls[m] = 200, C[k][m]
    x0, y0, x1, y1 = ZONE[v]
    out = np.ones_like(part_, bool); out[y0:y1, x0:x1] = False
    return part_, cls, out

if __name__ == "__main__":
    stat = {}
    for v in IMG:
        part_, cls, out = paint(v)
        Image.fromarray(part_.astype(np.uint8)).save(HERE / f"part-{v}.png"); Image.fromarray(cls.astype(np.uint8)).save(HERE / f"class-{v}.png")
        im = np.array(Image.open(IMG[v]).convert("RGB")) / 255.; b = np.minimum(1, im ** .55 * 1.1)
        spill = {p["id"]: int(((part_ == p["index"]) & (np.any([np.array(Image.open(HERE.parent / f"build/ref/part-{k}.png")) == 0 for k in LEGS[v]], 0))).sum()) for p in P}
        lum = {p["id"]: [round(float(q), 2) for q in np.percentile(im.max(2)[part_ == p["index"]], (25, 50, 75))] for p in P if (part_ == p["index"]).any()}
        un = (part_ == 255) & ~out
        stat[v] = dict(px={p["id"]: int((part_ == p["index"]).sum()) for p in P}, on_background_px={k: s for k, s in spill.items() if s}, ignored_in_window=int(un.sum()), brightness_quartiles=lum)
        col = np.array([(70, 74, 82)] + [COLOURS[c] for c in CLASSES[1:]]) / 255.
        pic = np.where((cls < 9)[..., None], col[np.where(cls < 9, cls, 0)], b * .35 + np.array([.35, 0, .3]))
        E = np.zeros(part_.shape, bool); E[1:] |= part_[1:] != part_[:-1]; E[:, 1:] |= part_[:, 1:] != part_[:, :-1]
        b2 = b.copy(); b2[E] = (1, .1, .1)
        x0, y0, x1, y1 = ZONE[v]; x0 -= 10; y0 -= 15; x1 += 10; y1 += 15; S = 4
        o = np.concatenate([b2[y0:y1, x0:x1], pic[y0:y1, x0:x1]], 1)
        Image.fromarray((o * 255).astype(np.uint8)).resize((o.shape[1] * S, o.shape[0] * S), 0).save(HERE / f"overlay-{v}.png")
    json.dump(dict(classes=CLASSES, codes={"200": "leg", "255": "ignore"}, window=ZONE, ignore=IGNORE, parts=P, stat=stat), open(HERE / "pelvis-ref.json", "w", encoding="utf-8"), indent=1)
    for v in stat: print(v, json.dumps(stat[v]))
