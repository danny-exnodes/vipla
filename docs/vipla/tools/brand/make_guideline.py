"""Sổ hướng dẫn dùng logo VIPLA (PDF 16:9).

    "$VIPLA_PY" docs/vipla/tools/brand/make_guideline.py [thư mục ảnh vừa dựng bằng mockups.py]

Có tham số: chép ảnh mới vào brand/guideline/mockup (JPG) và brand/guideline/3d (PNG) trước. Sau đó viết trang HTML vào env/cache/brand rồi in ra
brand/guideline/VIPLA-logo-guideline.pdf bằng Chrome. Mọi tỉ lệ, độ tương phản trong sổ do script tính từ logo-outline.json và mã màu, không gõ tay."""
import json
import pathlib
import re
import subprocess
import sys

import numpy as np
from PIL import Image
from shapely import Polygon

ROOT = pathlib.Path(__file__).resolve().parents[4]
B = ROOT / "docs/vipla/brand"
G, F, TMP = B / "guideline", B / "logo/v2/files", ROOT / "env/cache/brand"
CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe"
DATE = "24/12/2026"
for d in ("mockup", "3d"):
    (G / d).mkdir(parents=True, exist_ok=True)
if len(sys.argv) > 1:
    for p in pathlib.Path(sys.argv[1]).glob("*.png"):
        if p.stem.startswith("3d-"):
            im = Image.open(p)
            x0, y0, x1, y1 = im.getbbox()
            m = 60
            im.crop((max(x0 - m, 0), max(y0 - m, 0), min(x1 + m, im.width), min(y1 + m, im.height))).save(G / "3d" / f"vipla-logo_{p.stem}.png", optimize=True)
        else:
            Image.open(p).convert("RGB").save(G / "mockup" / f"vipla-mockup_{p.stem}.jpg", quality=92)

# ------------------------------------------------------------------ số đo
O = {k: np.array(v) for k, v in json.loads((B / "logo/v2/logo-outline.json").read_text()).items()}
W = O["right"][:, 0].max() - O["left"][:, 0].min()                         # bề rộng chữ V
GAP = Polygon(O["left"]).distance(Polygon(O["right"])) / W                 # khe hẹp nhất / bề rộng
r = O["right"]
knob = r[(r[:, 0] < -0.41) & (r[:, 1] > -0.75) & (r[:, 1] < 0.30)]
KNOB = 2 * (-0.41 - knob[:, 0].min()) / W                                  # đường kính đầu chốt tròn / bề rộng
STROKE = np.ptp(O["I"][:, 0]) / W
vn = lambda x, n=1: f"{x:.{n}f}".replace(".", ",")
print("khe", round(GAP, 4), "đầu chốt", round(KNOB, 4), "nét chữ I", round(STROKE, 4))


def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def con(a, b):
    a, b = sorted((lum(a), lum(b)), reverse=True)
    return (a + 0.05) / (b + 0.05)


BLACK, WHITE, GOLD, BRIGHT = "#131418", "#FFFFFF", "#B5832A", "#D9A63F"
uri = lambda p: pathlib.Path(p).resolve().as_uri()
svg = lambda k, c: uri(F / f"vipla-{k}_{c}.svg")


def small(p, w):
    """Bản nhỏ của ảnh 3D để PDF không quá nặng."""
    q = TMP / "pdf" / (p.stem + ".png")
    q.parent.mkdir(parents=True, exist_ok=True)
    im = Image.open(p)
    im.thumbnail((w, w))
    im.save(q)
    return uri(q)


T3 = {k: small(G / "3d" / f"vipla-logo_3d-{k}.png", 1000) for k in ("front", "angle", "mark", "layers", "black", "white", "gold")}
mk = lambda n: uri(G / "mockup" / f"vipla-mockup_{n}.jpg")
P = []


def page(title, body, cls="", lead=""):
    P.append((title, f'<section class="{cls}">' + (f"<h1>{title}</h1>" if title else "") + (f'<p class="lead">{lead}</p>' if lead else "") + body + "@@FOOT@@</section>"))


# ------------------------------------------------------------------ các trang
P.append(("", f'''<section class="cover dark"><img class="hero" src="{T3['mark']}"><img class="cl" src="{svg('logo', 'color-dark')}">
<div class="ct"><h1>Hướng dẫn<br>dùng logo</h1><p>2D, 3D, đơn sắc, có màu,<br>mockup trên hộp và nhiều vật liệu</p><p class="d">Bản đầu, {DATE}</p></div></section>'''))

page("Hai mảnh khớp vào nhau", f'''<div class="cols"><div class="stage" style="flex:1.05"><img src="{svg('logo', 'color-light')}" style="height:520px"></div>
<div class="txt"><p>Chữ V ghép từ hai mảnh. Mảnh phải có đầu chốt tròn, mảnh trái có lỗ ôm đúng đầu chốt đó. Đây là cách mọi chi tiết của VIPLA lắp vào nhau: bấm khớp, không keo, không ốc.</p>
<h2>Hai dạng của logo</h2><div class="two"><div><div class="chip"><img src="{svg('logo', 'dark')}"></div><b>Logo đầy đủ</b><span>Bìa, hộp, trang giới thiệu, lần đầu người xem gặp VIPLA.</span></div>
<div><div class="chip"><img src="{svg('mark', 'dark')}"></div><b>Chữ V</b><span>Ảnh đại diện, biểu tượng, dấu nhỏ trên chi tiết, chỗ đã có tên VIPLA bên cạnh.</span></div></div></div></div>''')

rows = "".join(f"<tr><td>{w} mm</td><td>{vn(w * GAP, 2)} mm</td><td>{vn(w * STROKE, 2)} mm</td></tr>" for w in (8, 15, 20, 30))
k = KNOB * 100
page("Khoảng trống và cỡ nhỏ nhất", f'''<div class="cols"><div class="stage" style="flex:1.05"><div class="clear"><img src="{svg('mark', 'dark')}"><i class="a"></i><i class="b"></i><i class="c"></i><i class="e"></i></div></div>
<div class="txt"><p>Quanh logo luôn chừa một khoảng bằng <b>đường kính đầu chốt tròn</b> (ô vàng), tức {vn(k, 0)} % bề rộng chữ V. Không để chữ, đường kẻ hay mép giấy lọt vào khoảng này. Lề có sẵn trong tệp nhỏ hơn mức đó, nên vẫn phải chừa thêm.</p>
<h2>Cỡ nhỏ nhất</h2><table><tr><th></th><th>Trên màn hình</th><th>In phẳng</th><th>Đắp nổi, khắc</th></tr><tr><td>Logo đầy đủ</td><td>64 px</td><td>20 mm</td><td>30 mm</td></tr><tr><td>Chữ V</td><td>16 px</td><td>8 mm</td><td>15 mm</td></tr></table>
<h2>Khe và nét mảnh nhất theo bề rộng</h2><table><tr><th>Bề rộng</th><th>Khe giữa hai mảnh</th><th>Nét chữ I</th></tr>{rows}</table>
<p class="note">Khe là chỗ hỏng trước tiên: mực loang hoặc sơn dày sẽ lấp kín. Cỡ nhỏ nhất là mức đề xuất, chưa in thử. Hỏi xưởng khe hẹp nhất họ làm được rồi đối chiếu bảng này.</p></div></div>''')

sw = lambda n, h, use, fg: f'<div class="sw" style="background:{h};color:{fg}"><b>{n}</b><span>{h}</span><span>RGB {int(h[1:3], 16)}, {int(h[3:5], 16)}, {int(h[5:], 16)}</span><em>{use}</em></div>'
page("Màu", f'''<div class="sws">{sw("Đen carbon", BLACK, "Màu chính trên nền sáng, và màu nền tối", "#fff")}{sw("Trắng giáp", WHITE, "Màu chính trên nền tối", BLACK)}{sw("Vàng khớp đậm", GOLD, "Mảnh phải, khi nền sáng", "#fff")}{sw("Vàng khớp sáng", BRIGHT, "Mảnh phải, khi nền tối", BLACK)}</div>
<div class="three"><div><h2>Vì sao có hai màu vàng</h2><p>Vàng sáng đặt trên giấy trắng thì chìm (tương phản {vn(con(BRIGHT, WHITE))}), vàng đậm đặt trên nền đen thì xỉn. Mỗi nền dùng một màu để mắt thấy cùng một sắc vàng.</p></div>
<div><h2>Giữ màu vàng cho chỗ khớp</h2><p>Trong logo chỉ mảnh có đầu chốt là vàng. Trên trang và trên hộp, màu vàng làm điểm nhấn nhỏ, không dùng làm nền lớn.</p></div>
<div><h2>Mã màu in</h2><p>CMYK và Pantone: <b>?</b><br>Hai mã này phải chọn theo bảng màu thật và bản in thử của xưởng. Khi đã chốt sẽ bổ sung vào trang này.</p></div></div>''',
     lead="Lấy từ chính robot: giáp trắng, khung carbon đen, chi tiết vàng.")

t = lambda bg, k, c, name, use, sz=300: f'<div class="tile"><div style="background:{bg}"><img src="{svg(k, c)}" style="height:{sz}px"></div><b>{name}</b><span>{use}</span></div>'
page("2D đơn sắc", f'''<div class="tiles">{t("#fff", "logo", "dark", "Đen", "Nền sáng. Thùng carton, con dấu, hoá đơn, khắc laser trên vật liệu sáng.")}{t(BLACK, "logo", "white", "Trắng", "Nền tối. Áo, mica, ảnh tối, khắc laser trên nhôm đen.")}{t("#F1ECE1", "logo", "gold", "Vàng một màu", "Ép nhũ vàng, đồng, khắc mạ. Không dùng để in mực thường.")}</div>''',
     lead="Dùng khi chỉ in, khắc hoặc cắt được một màu. Hai mảnh vẫn tách nhau nhờ khe hở.")
page("2D có màu", f'''<div class="tiles big">{t("#fff", "logo", "color-light", "Nền sáng", "Mảnh trái và chữ VIPLA đen, mảnh phải vàng đậm. Tệp <code>color-light</code>.", 380)}{t(BLACK, "logo", "color-dark", "Nền tối", "Mảnh trái và chữ VIPLA trắng, mảnh phải vàng sáng. Tệp <code>color-dark</code>.", 380)}</div>''',
     lead="Bản ưu tiên khi in được từ hai màu trở lên: hộp, danh thiếp, trang web, bìa tài liệu.")

BG = [("Trắng", "#FFFFFF", "color-light"), ("Xám rất nhạt", "#F4F5F7", "color-light"), ("Carton nâu", "#B98D5B", "dark"), ("Vàng", BRIGHT, "dark"), ("Xám vừa", "#7D848E", "white"), ("Xanh hoặc đỏ đậm", "#1E3A5F", "white"), ("Xám đậm", "#2A2D34", "color-dark"), ("Đen", "#0B0C0F", "color-dark")]
NAME = {"color-light": "Có màu, nền sáng", "color-dark": "Có màu, nền tối", "dark": "Đen", "white": "Trắng"}
PARTS = {"color-light": (BLACK, GOLD), "dark": (BLACK,), "color-dark": (WHITE, BRIGHT), "white": (WHITE,)}
low = lambda h, c: min(con(h, x) for x in PARTS[c])                        # mảnh nào chìm hơn thì tính theo mảnh đó
cells = "".join(f'<div class="bg"><div style="background:{h}"><img src="{svg("mark", c)}"></div><b>{n}</b><span>{NAME[c]}, tương phản {vn(low(h, c))}</span></div>' for n, h, c in BG)
for n, h, c in BG:
    print("nền", n, c, round(low(h, c), 2))
    assert low(h, c) >= 3, n
page("Nền nào dùng bản nào", f'''<div class="bgs">{cells}</div>''', lead="Nền trắng, xám rất nhạt, xám đậm và đen thì dùng bản có màu. Nền khác dùng bản đơn sắc. Con số là tương phản ở mảnh chìm nhất so với nền, cần từ 3 trở lên.")

mm = lambda u: vn(u / W * 60, 1)
page("3D: ba lớp", f'''<div class="cols"><div class="stage dk" style="flex:1.25"><img src="{T3['layers']}" style="width:92%"></div>
<div class="txt"><p>Bản 3D xếp ba lớp như một chi tiết giáp thật. Hai mảnh trái và phải là hai khối rời, khe giữa chúng giữ đúng như bản phẳng.</p>
<table><tr><th>Lớp, từ sau ra trước</th><th>Dày so với<br>bề rộng chữ V</th><th>Khi chữ V<br>rộng 60 mm</th></tr>
<tr><td>Lõi, carbon đen</td><td>{vn(56 / W, 1)} %</td><td>{mm(0.56)} mm</td></tr><tr><td>Viền, vàng ánh kim</td><td>{vn(10 / W, 1)} %</td><td>{mm(0.10)} mm</td></tr><tr><td>Mặt, trái trắng bóng, phải carbon</td><td>{vn(24 / W, 1)} %</td><td>{mm(0.24)} mm</td></tr><tr><td><b>Cả khối</b></td><td><b>{vn(91 / W, 1)} %</b></td><td><b>{mm(0.91)} mm</b></td></tr></table>
<p class="note">Mặt trước vồng nhẹ và bo mép để bắt sáng. Tệp <code>vipla-logo_3d.glb</code> mở được bằng 3D Viewer trên Windows và Blender. Vân carbon trong tệp này được thay bằng màu trơn.</p></div></div>''')
o = lambda k, bg, n, use: f'<div class="tile"><div style="background:{bg}"><img src="{T3[k]}" style="height:200px"></div><b>{n}</b><span>{use}</span></div>'
page("3D: có màu và đơn sắc", f'''<div class="cols g3"><div class="stage dk" style="flex:1.1"><img src="{T3['angle']}" style="height:560px"></div>
<div class="txt"><p><b>Bản chính thức</b> là trắng, carbon và viền vàng. Dùng cho video, ảnh bìa, màn hình mở đầu. Các bản một chất liệu dành cho đồ vật thật: đúc, tiện, in 3D, mạ.</p>
<div class="tiles sm">{o("black", "#8b919a", "Đen", "Nhựa hoặc kim loại đen")}{o("white", "#4a4f58", "Trắng", "Resin, thạch cao")}{o("gold", "#1d1f25", "Vàng", "Mạ vàng, đồng")}</div>
<ul><li>Góc nhìn thẳng, hoặc xoay ngang tối đa khoảng 30 độ và nhìn từ trên xuống khoảng 15 độ.</li><li>Đèn chính từ trên bên trái, thêm một đèn viền phía sau để thấy mép vàng.</li><li>Dưới 200 px thì dùng bản 2D, vì viền và vân carbon không còn thấy rõ.</li></ul></div></div>''')

page("Chữ đi cùng logo", f'''<div class="cols"><div class="spec" style="flex:1.15"><div class="s1">Lắp ráp robot</div><div class="s2">Giáp, khung, khớp, ngà</div><div class="s3">Mỗi chi tiết bấm vào chi tiết kế bên. Không cần keo, không cần ốc vít, tháo ra lắp lại được.</div><div class="s4">ĂÂĐÊÔƠƯ ăâđêôơư áàảãạ ấầẩẫậ 0123456789</div></div>
<div class="txt"><p>Dùng <b>Be Vietnam Pro</b>, bộ chữ vẽ riêng cho tiếng Việt nên dấu không dính, không lệch. Miễn phí cho cả mục đích thương mại (giấy phép SIL OFL 1.1).</p>
<table><tr><th>Dùng cho</th><th>Độ đậm</th><th>Cỡ so với chữ thường</th></tr><tr><td>Tên sản phẩm, tiêu đề lớn</td><td>ExtraBold</td><td>3 lần trở lên</td></tr><tr><td>Tiêu đề nhỏ</td><td>SemiBold</td><td>1,5 lần</td></tr><tr><td>Nội dung</td><td>Regular</td><td>1 lần</td></tr></table>
<p class="note">Chữ VIPLA trong logo là hình vẽ riêng, không gõ lại bằng phông nào, kể cả Be Vietnam Pro.</p></div></div>''')

ml, mw = svg("logo", "color-light"), svg("mark", "color-light")
src = (F / "vipla-mark_color-light.svg").read_text(encoding="utf-8")
LP, RP = re.findall(r'<path fill="[^"]+"[^>]*d="([^"]+)"', src)
VB = re.search(r'viewBox="0 0 ([\d.]+)', src)[1]
own = lambda a, b, dx: f'<svg viewBox="0 0 {VB} {VB}" style="height:190px;overflow:visible"><path fill="{a}" d="{LP}"/><path fill="{b}" transform="translate({dx} 0)" d="{RP}"/></svg>'
bad = [("Kéo méo", f'<img src="{ml}" style="height:140px;transform:scaleX(1.65)">'), ("Xoay nghiêng", f'<img src="{ml}" style="height:150px;transform:rotate(-18deg)">'),
       ("Tự đổi màu", own("#2B6CB0", "#D64545", 0)), ("Đổ bóng, phát sáng", f'<img src="{ml}" style="height:160px;filter:drop-shadow(9px 11px 5px rgba(0,0,0,.55))">'),
       ("Tách hoặc bịt khe", own(BLACK, GOLD, 190)), ("Gõ lại chữ VIPLA", f'<span class="col"><img src="{mw}" style="height:112px"><span style="font:italic 700 34px Georgia">Vipla</span></span>'),
       ("Đặt trên ảnh rối", f'<span class="busy" style="background-image:url({mk("box")})"></span><img src="{ml}" style="height:140px;position:relative">'), ("Dùng bản đen trên nền tối", f'<span class="busy" style="background:#23262d"></span><img src="{svg("logo", "dark")}" style="height:150px;position:relative">')]
page("Không làm", '<div class="bads">' + "".join(f'<div><div class="bx">{h}</div><b>{n}</b></div>' for n, h in bad) + "</div>", lead="Lấy logo từ tệp có sẵn. Không vẽ lại và không sinh lại bằng AI.")

full = lambda n, title, a: P.append((title, f'<section class="full"><img src="{mk(n)}"><div class="cap"><h1>{title}</h1>{a}</div>@@FOOT@@</section>'))
full("box", "Hộp sản phẩm", "<p>In bốn màu, cán mờ. Logo có màu, bản nền tối, ở góc trên bên trái mặt trước và lặp lại ở cạnh hộp để nhận ra khi xếp chồng trên kệ.</p>")
fig = lambda n, h, d: f'<figure><div style="background-image:url({mk(n)})"></div><figcaption><b>{h}</b>{d}</figcaption></figure>'


def pair(title, *f):
    page(title, f'<div class="figs n{len(f)}">' + "".join(fig(*x) for x in f) + "</div>")


pair("Mockup: giấy và carton", ("carton", "Thùng vận chuyển", "Bản đen, in một màu lên carton nâu. Logo lớn ở mặt dài, chữ V ở mặt bên."), ("card", "Danh thiếp", "Giấy đen: chữ V ép nhũ vàng. Giấy trắng: logo có màu, bản nền sáng."))
pair("Mockup: kim loại và carbon", ("metal", "Nhôm và đồng", "Nhôm anốt đen: khắc laser, nét tự ra màu bạc. Đồng thau: khắc sâu rồi tô sơn đen vào lòng."), ("carbon", "Tấm carbon", "Bản nền tối, in trắng và vàng. Lót trắng dày để vân sợi không lộ qua."))
pair("Mockup: trên robot và nhựa in 3D", ("armor", "Giáp sơn trắng bóng", "Chữ V đen, decal nước. Đặt trên mặt phẳng nhất của mảnh giáp, tránh rãnh và mép ghép."), ("resin", "Resin", "Đắp nổi hoặc khắc chìm, cùng màu nhựa. Bo nhẹ mép nét để sơn bám đều."))
pair("Mockup: mica và vải", ("acrylic", "Mica trong", "In mặt sau, bản nền tối, đèn hắt từ đế trưng bày."), ("patch", "Miếng thêu trên vải", "Bản nền tối. Hướng chỉ hai mảnh ngược nhau để thấy chỗ khớp."))
page("Mockup: gỗ", '<div class="figs n2">' + fig("wood", "Gỗ", "Đốt laser, bản đơn sắc. Chọn gỗ sáng hoặc vân nhỏ để nét rõ.") + '''<div class="txt"><h2 style="margin-top:0">Trước khi đặt xưởng</h2><ul><li>Gửi tệp <code>.svg</code> và ghi rõ bề rộng logo bằng mm.</li><li>Hỏi khe và nét nhỏ nhất xưởng làm được, đối chiếu trang 3.</li><li>Nói rõ hai mảnh phải tách nhau, không nối, không lấp khe.</li><li>Với màu vàng, chọn theo bảng màu của xưởng rồi ghi mã lại vào trang 4.</li><li>Xin một mẫu thử đúng vật liệu, đúng cỡ. Đạt mới đặt số lượng.</li></ul></div></div>''')

TB = [("Hộp giấy", "Có màu, nền tối", "In offset, cán mờ", "20 mm"), ("Thùng carton", "Đen", "In lụa hoặc flexo một màu", "60 mm"), ("Giấy mỹ thuật, danh thiếp", "Vàng một màu, hoặc có màu", "Ép nhũ, in offset", "20 mm"), ("Nhôm anốt đen", "Trắng (nét ra màu bạc)", "Khắc laser", "20 mm"), ("Đồng, thép", "Đen", "Khắc sâu, tô sơn", "30 mm"),
      ("Tấm carbon", "Có màu, nền tối", "In UV có lót trắng", "20 mm"), ("Giáp đã sơn", "Chữ V đen trên giáp trắng, chữ V trắng trên giáp đen", "Decal nước, phủ bóng", "8 mm"), ("Resin", "Chữ V", "Vẽ sẵn trong file 3D, nổi hoặc chìm", "15 mm"), ("Mica trong", "Có màu, nền tối", "In UV mặt sau", "20 mm"), ("Vải", "Có màu, nền tối", "Thêu, in lụa", "50 mm"), ("Gỗ", "Đen", "Đốt laser", "30 mm")]
page("Vật liệu nào dùng bản nào", '<table class="big"><tr><th>Vật liệu</th><th>Bản logo</th><th>Cách làm</th><th>Bề rộng nhỏ nhất</th></tr>' + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in x) + "</tr>" for x in TB) + '</table><p class="note">Cách làm và bề rộng nhỏ nhất là đề xuất, chưa làm mẫu thật. Mockup chỉ minh hoạ, kích thước vật trong ảnh không phải kích thước sản phẩm.</p>')

page("Tệp trong bộ logo", '''<div class="cols"><div class="txt" style="flex:1.25"><table class="big"><tr><th>Cần gì</th><th>Tệp</th></tr>
<tr><td>Logo đầy đủ, 2D</td><td><code>vipla-logo_…</code></td></tr><tr><td>Chỉ chữ V, 2D</td><td><code>vipla-mark_…</code></td></tr>
<tr><td>Có màu</td><td><code>…color-light</code> nền sáng, <code>…color-dark</code> nền tối</td></tr><tr><td>Đơn sắc</td><td><code>…dark</code> đen, <code>…white</code> trắng, <code>…gold</code> vàng</td></tr>
<tr><td>Ảnh logo 3D, nền trong suốt</td><td>thư mục <code>3d</code>, tệp <code>.png</code></td></tr><tr><td>Mô hình 3D</td><td><code>vipla-logo_3d.glb</code></td></tr><tr><td>Mockup</td><td>thư mục <code>mockup</code></td></tr></table>
<p>Gửi nhà in, xưởng khắc: tệp <code>.svg</code>, phóng to không vỡ. Đăng mạng, chèn vào văn bản: tệp <code>.png</code>.</p></div>
<div class="txt"><h2>Còn để trống</h2><ul><li>Mã CMYK và Pantone cho hai màu vàng: <b>?</b></li><li>Tra cứu nhãn hiệu cho logo và tên VIPLA: <b>?</b></li><li>Khe và nét nhỏ nhất của từng xưởng: <b>?</b></li><li>Cỡ hộp thật: <b>?</b></li></ul></div></div>''')

CSS = '''
@font-face{font-family:B;font-weight:400;src:url(FONT/BeVietnamPro-Regular.ttf)}@font-face{font-family:B;font-weight:500;src:url(FONT/BeVietnamPro-Medium.ttf)}
@font-face{font-family:B;font-weight:600;src:url(FONT/BeVietnamPro-SemiBold.ttf)}@font-face{font-family:B;font-weight:800;src:url(FONT/BeVietnamPro-ExtraBold.ttf)}
@page{size:1600px 900px;margin:0}*{box-sizing:border-box;margin:0;padding:0}
body{font:400 20px/1.5 B;color:#131418;-webkit-print-color-adjust:exact;print-color-adjust:exact}
section{position:relative;width:1600px;height:900px;overflow:hidden;padding:64px 80px 70px;background:#fff;break-after:page;display:flex;flex-direction:column}
h1{font-weight:800;font-size:52px;line-height:1.12;letter-spacing:-1.4px;margin-bottom:14px}h2{font-weight:600;font-size:23px;line-height:1.3;margin:26px 0 8px}
.lead{font-size:23px;max-width:1160px;color:#3d424b;margin-bottom:26px}.note{font-size:17px;color:#565c66;margin-top:18px}
b{font-weight:600}code{font:500 .94em B;background:#eef0f3;border-radius:5px;padding:1px 7px}
.foot{position:absolute;left:80px;right:80px;bottom:26px;display:flex;justify-content:space-between;font-size:15px;color:#6b717b}
.cols{flex:1;display:flex;gap:64px;min-height:0;margin-top:16px}.txt{flex:1;align-self:center}.stage{background:#f3f4f6;display:flex;align-items:center;justify-content:center;border-radius:6px;min-width:0}
.stage.dk{background:#1b1d23}.stage img{display:block}
table{border-collapse:collapse;width:100%;font-size:19px}th{font-weight:600;text-align:left;font-size:16px;color:#565c66;vertical-align:bottom}th,td{padding:8px 14px 8px 0;border-bottom:1px solid #d9dce1}
table.big{font-size:20px}table.big td{padding:9.5px 18px 9.5px 0}ul{padding-left:22px}li{margin:7px 0}
.two{display:flex;gap:30px;margin-top:10px}.two>div{flex:1}.two span,.tile span,.bg span{display:block;font-size:18px;color:#3d424b;line-height:1.4}.chip{height:170px;background:#f3f4f6;border-radius:6px;display:flex;align-items:center;justify-content:center;margin-bottom:12px}.chip img{height:130px}
.clear{position:relative;width:560px;height:560px;--w:438px;--k:KNOBpx}.clear img{position:absolute;inset:0;width:100%;height:100%}
.clear i{position:absolute;background:rgba(217,166,63,.38);border:1.5px solid #B5832A}
.sws{display:flex;gap:0;height:360px;border-radius:6px;overflow:hidden;border:1px solid #d9dce1}.sw{flex:1;padding:28px;display:flex;flex-direction:column}.sw b{font-size:26px;margin-bottom:auto}.sw em{font-style:normal;font-size:18px;margin-top:12px;line-height:1.35;min-height:50px}
.three{display:flex;gap:56px;margin-top:8px}.three>div{flex:1}.three p{font-size:19px}
.tiles{display:flex;gap:32px;flex:1;min-height:0}.tile{flex:1;display:flex;flex-direction:column}.tile>div{flex:1;border-radius:6px;display:flex;align-items:center;justify-content:center;border:1px solid #e1e4e8;margin-bottom:14px;min-height:0}.tile b{font-size:22px}.tiles:not(.sm):not(.big) .tile span{min-height:52px}p+table{margin-top:18px}table+p{margin-top:18px}.tiles{margin-bottom:10px}
.tiles.sm{margin:20px 0 12px;gap:18px;flex:none}.tiles.sm .tile>div{flex:none;height:220px}.tiles.sm .tile b{font-size:19px}.tiles.sm .tile span{font-size:16px}
.bgs{display:grid;grid-template-columns:repeat(4,1fr);gap:22px 28px}.bg>div{height:206px;border-radius:6px;border:1px solid #e1e4e8;display:flex;align-items:center;justify-content:center;margin-bottom:10px}.bg img{height:170px}.bg b{font-size:20px}.bg span{font-size:17px}
.spec{background:#131418;color:#fff;border-radius:6px;padding:56px;display:flex;flex-direction:column;justify-content:center}.s1{font-weight:800;font-size:92px;line-height:1.08;letter-spacing:-3px}.s2{font-weight:600;font-size:38px;margin:22px 0 14px;color:#D9A63F}.s3{font-size:24px;max-width:600px}.s4{font-weight:500;font-size:22px;margin-top:40px;color:#b9bec7}
.bads{display:grid;grid-template-columns:repeat(4,1fr);gap:24px 28px}.bads .bx{position:relative;height:232px;border-radius:6px;border:1px solid #d9dce1;display:flex;align-items:center;justify-content:center;margin-bottom:10px;overflow:hidden}.bads .bx:after{content:"";position:absolute;left:0;right:0;bottom:0;height:7px;background:#C2362B}.bads b{font-size:20px}
.col{display:flex;flex-direction:column;align-items:center}.busy{position:absolute;inset:0;background-size:cover;background-position:22% 48%;background-size:330%}
.figs{flex:1;display:flex;gap:32px;min-height:0;margin:14px 0 8px}figure{flex:1;display:flex;flex-direction:column;min-width:0}figure>div{flex:1;background-size:cover;background-position:center;border-radius:6px;margin-bottom:16px}figcaption{font-size:20px;min-height:96px;color:#3d424b}figcaption b{display:block;font-size:24px;color:#131418}
.full{padding:0}.full>img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}.full .cap{position:absolute;right:64px;top:56px;width:520px}.full .cap h1{margin-bottom:10px}.full .foot{color:#2b2e35}
.dark{background:#131418;color:#fff}.cover .hero{position:absolute;right:70px;top:96px;height:708px}.cover .cl{position:absolute;left:70px;top:60px;height:190px}.cover .ct{position:absolute;left:80px;bottom:84px}.cover h1{font-size:104px;letter-spacing:-3.5px;line-height:1.04;margin-bottom:26px}.cover p{font-size:26px;color:#d7dae0;max-width:620px}.cover .d{margin-top:16px;font-size:20px;color:#D9A63F}
'''
# hình khoảng trống: khung vuông của tệp mark rộng 560 px, chữ V nằm giữa với lề 12 % mỗi bên của 1,24
s = 560 / 1.24
v0, vh = (560 - s) / 2, s * np.ptp(O["right"][:, 1]) / W
kp, y0 = KNOB * s, (560 - vh) / 2
CSS = CSS.replace("KNOBpx", f"{kp:.1f}px").replace("FONT", uri(G / "fonts"))
CSS += f".clear .a{{left:{v0 - kp:.1f}px;top:{y0:.1f}px;width:{kp:.1f}px;height:{vh:.1f}px}}.clear .b{{left:{560 - v0:.1f}px;top:{y0:.1f}px;width:{kp:.1f}px;height:{vh:.1f}px}}.clear .c{{left:{v0 - kp:.1f}px;top:{y0 - kp:.1f}px;width:{s + 2 * kp:.1f}px;height:{kp:.1f}px}}.clear .e{{left:{v0 - kp:.1f}px;top:{560 - y0:.1f}px;width:{s + 2 * kp:.1f}px;height:{kp:.1f}px}}"
foot = lambda i: f'<div class="foot"><span>Hướng dẫn dùng logo VIPLA</span><span>{i}</span></div>'
H = "".join(h.replace("@@FOOT@@", foot(i + 1)) for i, (_, h) in enumerate(P))
TMP.mkdir(parents=True, exist_ok=True)
(TMP / "guideline.html").write_text(f'<!doctype html><html lang="vi"><meta charset="utf-8"><title>VIPLA - Hướng dẫn dùng logo</title><style>{CSS}</style><body>{H}</body></html>', encoding="utf-8")
pdf = G / "VIPLA-logo-guideline.pdf"
pdf.unlink(missing_ok=True)
subprocess.run([CHROME, "--headless=new", "--disable-gpu", f"--user-data-dir={ROOT / 'env/cache/chrome-print'}", "--allow-file-access-from-files", "--virtual-time-budget=15000", "--no-pdf-header-footer", "--generate-pdf-document-outline", f"--print-to-pdf={pdf}", (TMP / "guideline.html").as_uri()], check=True, capture_output=True, timeout=110)
n = len(re.findall(rb"/Type\s*/Page[^s]", pdf.read_bytes()))
print(pdf.name, n, "trang,", round(pdf.stat().st_size / 1e6, 1), "MB")
assert n == len(P), (n, len(P))
