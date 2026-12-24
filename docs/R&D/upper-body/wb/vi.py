"""Vietnamese for the page of the English messages of the checks. The command line and report.json keep the English ones, other sessions read those.
A message nobody listed here is shown as it is. tests/test_params.py names a sample of every message and the piece of code that makes it."""
import re

NUMBER = r"-?[\d.]+(?:e-?\d+)?"
RULES = [(re.compile(p, re.DOTALL), t) for p, t in [         # whole text -> Vietnamese; <name> is translated in its turn, {name} is kept, {#name} gets a decimal comma, <+name> is a recorded volume, left out when the record gives none
    # model.py
    (rf"not watertight: (?P<n>\d+) open edges \((?P<s>.*)\)", "lưới không kín (not watertight), {n} cạnh hở ({s})"), ("STL file missing", "thiếu file STL"), ("no volume", "khối rỗng, không có thể tích"),
    ("inside-out mesh, turned outward for the tests", "lưới lộn trong ra ngoài, đã lật lại để thử"),
    (r"(?P<n>\d+) of (?P<m>\d+) surfaces of the mesh inside-out, turned outward for the tests", "{n} trong {m} mặt kín của lưới lộn trong ra ngoài, đã lật lại để thử"), ("not a complete binary STL", "file STL nhị phân không đủ dữ liệu"),
    ("empty STL or a corner that is not a number", "file STL trống hoặc có tọa độ không phải là số"), ("not listed under bodies of kinematics.json", "không có trong mục bodies của kinematics.json"),
    (r"(?P<a>not watertight: \d+ open edges \(.*?\)|no volume|inside-out mesh, turned outward for the tests|\d+ of \d+ surfaces of the mesh inside-out, turned outward for the tests|STL file missing|not a complete binary STL|empty STL or a corner that is not a number); (?P<b>.*)", "<a>; <b>"),
    # kin.py
    (rf"(?P<n>\w+): rod of (?P<l>{NUMBER}) mm cannot reach \(ratio .*\)", "thanh {n} dài {#l} mm không với tới"), (r"the wire of (?P<n>\w+) cannot reach", "dây kéo của {n} không với tới"),
    (rf"cơ cấu không khép được quá (?P<a>{NUMBER})°: (?P<why>.*)", "cơ cấu không khép được quá {#a}°: <why>"),
    # checks.py
    (r"part (?P<n>\S+): in kinematics\.json, but not in manifest\.json", "mảnh {n}: có trong kinematics.json nhưng không có trong manifest.json"), (r"part (?P<n>\S+): not testable, (?P<why>.*)", "mảnh {n} không kiểm tra được: <why>"),
    (r"part (?P<n>\S+): copies is (?P<c>.*), but 'sides' of kinematics\.json has it in the middle, once", "mảnh {n}: copies là {c}, nhưng mục sides của kinematics.json ghi mảnh này nằm giữa, chỉ có một"),
    (r"part (?P<n>\S+): copies is (?P<c>.*), so the right one is missing; 'sides' of kinematics\.json has it on both sides", "mảnh {n}: copies là {c} nên thiếu mảnh bên phải; mục sides của kinematics.json ghi có ở cả hai bên"),
    (r"part (?P<n>\S+): (?P<why>.*)", "mảnh {n}: <why>"), (r"walls: how thick they are is not measured \(0\.6 mm is wanted\)", "thành mảnh: chưa đo bề dày (cần ít nhất 0,6 mm)"),
    (rf"press fit on record has gone: (?P<p>.*) (?P<v>{NUMBER}) mm3, on record (?P<r>.*)", "mối ép chặt đã ghi nay không còn: {p}, {#v} mm³<+r>"), (rf"press fit on record has shrunk: (?P<p>.*) (?P<v>{NUMBER}) mm3, on record (?P<r>.*)", "mối ép chặt đã ghi nay lỏng đi: {p}, {#v} mm³<+r>"),
    (r"overlap on record: (?P<p>.*) (?P<r>\S+) mm3, not tested, a part has no usable solid", "chỗ chồng nhau đã ghi: {p}<+r>; chưa thử được vì có mảnh không dùng được khối"),
    (rf"overlap on record: (?P<p>.*) (?P<r>\S+) mm3, now (?P<v>{NUMBER}); if it was a press fit, it holds no more", "chỗ chồng nhau đã ghi: {p}<+r>; nay còn {#v} mm³, nếu đó là mối ép chặt thì không còn giữ được"),
    (rf"overlap at rest, not on record: (?P<p>.*) (?P<v>{NUMBER}) mm3", "chồng nhau khi đứng thẳng, chưa có trong hồ sơ: {p}, {#v} mm³"),
    (rf"overlap at rest, grown: (?P<p>.*) (?P<v>{NUMBER}) mm3", "chồng nhau khi đứng thẳng, nhiều hơn mức đã ghi: {p}, {#v} mm³"),
    (rf"contact in motion: (?P<p>.*) \+(?P<v>{NUMBER}) mm3 at (?P<q>.*) \((?P<n>\d+) poses\)", "chạm khi khớp chuyển động: {p}, thêm {#v} mm³ ở {q} ({n} tư thế)"), (r"no solution at (?P<q>\{.*\}): (?P<why>.*)", "cơ cấu không khép được ở {q}: <why>"),
    (rf"catch of joint (?P<j>\S+), (?P<p>.*?): declared up to (?P<d>{NUMBER}) deg, but the parts do not meet there, so nothing catches", "ngàm của khớp {j}, {p}: khai tới {#d}° nhưng hai mảnh không chạm nhau ở đó, nên chưa có gì giữ"),
    (r"catch of joint (?P<j>\S+), (?P<p>.*?): hook bends, but no strain_percent is given", "ngàm của khớp {j}, {p}: ngàm uốn nhưng chưa khai strain_percent"),
    (rf"catch of joint (?P<j>\S+), (?P<p>.*?): hook bends with (?P<s>{NUMBER}) % strain, limit (?P<l>{NUMBER}) %", "ngàm của khớp {j}, {p}: ngàm giãn {#s} %, quá mức cho phép {#l} %"),
    (r"forbidden word in (?P<w>.*) \(found by the word alone, read the text\)", "từ cấm ở {w} (chỉ dò theo chữ, hãy đọc lại câu)"), (r"loose: (?P<n>.*) can leave its place", "tuột được: {n} rời được khỏi chỗ"),
    (rf"loose: (?P<n>.*) can move (?P<v>{NUMBER}) mm without bending anything", "tuột được: {n} dời được {#v} mm mà không phải uốn gì"), (r"escape: (?P<n>\d+) groups of armour parts were not searched, the limit is (?P<l>\d+)", "mảnh tuột: {n} nhóm mảnh giáp chưa được tìm, giới hạn là {l}"),
    (r"escape: no armour part and no build order, nothing searched", "mảnh tuột: không có mảnh giáp và không có thứ tự lắp nên chưa tìm gì"),
    (r"escape: only shifts, in the straight pose; no turning, no bending(?P<a>; right parts are taken as mirror images of the left ones)?(?P<b>; \d+ frame parts were not searched)?", "mảnh tuột: chỉ thử dời, ở tư thế đứng thẳng; chưa thử xoay, chưa thử uốn<a><b>"),
    (r"; right parts are taken as mirror images of the left ones", "; bên phải coi như đối xứng với bên trái"), (r"; (?P<n>\d+) frame parts were not searched", "; {n} mảnh khung chưa được tìm"),
    (r"escape of (?P<p>.*): search not finished after (?P<n>\d+) positions", "đường tuột của {p}: đã thử {n} vị trí mà chưa tìm hết"), (r"(?P<n>.*): only the press fit in (?P<b>.*) holds it", "{n}: chỉ nhờ ép chặt vào {b}"),
    (r"order: no build-order\.json with steps", "thứ tự lắp: không có build-order.json, hoặc file không có bước nào"),
    (r"order: no step moves (?P<n>.*); taken as standing there from the start", "thứ tự lắp: không bước nào lắp {n}; coi như có sẵn từ đầu"),
    (r"order: every part has a step, nothing stands there from the start", "thứ tự lắp: mảnh nào cũng có bước lắp, không có gì đứng sẵn từ đầu"),
    (r"order: not updated for the parts edited by hand: (?P<n>.*)", "thứ tự lắp: chưa cập nhật cho các mảnh sửa tay {n}; bước lắp các mảnh này có thể báo vướng ở mối nối mới"),
    (r"order: (?P<r>step \d+ .*)", "thứ tự lắp: <r>"), (r"step (?P<i>\d+) '(?P<s>.*)' moves (?P<n>\S+), which is not in manifest\.json", "bước {i} '{s}' lắp {n}, mảnh này không có trong manifest.json"),
    (r"step (?P<i>\d+) '(?P<s>.*)': (?P<r>.*)", "bước {i} '{s}': <r>"), (rf"snag of (?P<v>{NUMBER}) mm3 between (?P<a>\S+) and (?P<b>\S+)", "vướng {#v} mm³ giữa {a} và {b}"),
    (rf"the file records a snag of (?P<v>{NUMBER}) mm3, not found here", "file ghi có vướng {#v} mm³, ở đây không thấy"),
    (r"strain of the hook on (?P<n>\S+) is not given", "chưa khai độ giãn của ngàm trên {n}"), (rf"hook on (?P<n>\S+) bends with (?P<s>{NUMBER}) % strain, limit (?P<l>{NUMBER}) %", "ngàm trên {n} giãn {#s} %, quá mức cho phép {#l} %"),
    (r"order: the file has no list of steps under 'order'", "thứ tự lắp: build-order.json không có danh sách bước ở mục 'order'"), (r"(?P<k>\w+) is missing or cannot be read", "thiếu mục '{k}' hoặc không đọc được"),
    (r"order: what stands there in step (?P<n>[\d, ]+) is not in the file, it was taken from the list of the old lower body \(order_against\.json\)", "thứ tự lắp: file không ghi mảnh nào đứng sẵn ở bước {n}, đã lấy theo danh sách của phần thân dưới cũ (order_against.json)"),
    (r"load: joints were moved one at a time; bent together they can load a servo more", "lực servo: mới xoay từng khớp một; gập nhiều khớp cùng lúc có thể làm servo nặng hơn"),
    (r"load: the text of (?P<n>\S+) names no servo that is known, so its load is not calculated", "lực servo: mô tả của {n} không ghi loại servo đã biết nên chưa tính lực"),
    (r"load: the text names no material, counted as resin: (?P<n>.*)", "lực servo: mô tả không ghi vật liệu, tạm tính như nhựa resin: {n}"),
    (r"load: no joints", "lực servo: không có khớp"), (rf"load: servo (?P<n>\S+) must hold (?P<v>{NUMBER}) kg cm at (?P<q>.*), rated (?P<r>{NUMBER})", "lực servo: {n} phải giữ {#v} kg cm ở {q}, mức cho phép {#r}"),
    (r"load: servo (?P<n>\S+) is not known to the torque calculation", "lực servo: phép tính chưa biết servo {n}"), (r"load: no servo of a known kind", "lực servo: không có servo thuộc loại đã biết"),
    (r"load: weight of this module only, pelvis fixed, legs hanging; standing and moving are not calculated", "lực servo: chỉ tính trọng lượng của cụm này, xương chậu cố định, chân treo; chưa tính lúc đứng và lúc cử động"),
    (r"(?P<f>\S+\.json) is missing", "thiếu {f}"), (r"motion: no kinematics\.json", "chuyển động: không có kinematics.json"),
    (r"motion: kinematics\.json gives no joint limits \(limits_deg\)", "chuyển động: kinematics.json không khai giới hạn khớp (limits_deg)"), (r"joint (?P<n>\S+): no limits given, not moved", "khớp {n}: chưa khai giới hạn nên không xoay thử"),
    (r"body (?P<n>\S+): not in kinematics\.json, treated as fixed", "khối {n}: không có trong kinematics.json, coi như đứng yên"), (r"joint (?P<n>\S+): moves no part of this module", "khớp {n}: không làm mảnh nào của cụm này chuyển động"),
    (r"motion: poses with both knees bent and less outward hip roll than the table both_knees_alike asks for are left out, the legs may meet there; for legs that bend unequally the table says nothing, the larger value of the two is taken",
     "chuyển động: bỏ qua các tư thế gập cả hai gối mà hông dang ra ít hơn bảng both_knees_alike yêu cầu, ở đó hai chân có thể chạm nhau; khi hai gối gập khác nhau thì bảng không nói gì, nên lấy số lớn hơn"),
    (r"motion: joints were moved one at a time, not in combination", "chuyển động: mới xoay từng khớp một, chưa xoay nhiều khớp cùng lúc"),
    # order.py
    (r"path not in the file", "đường đi không có trong file"), (r"pose of the step cannot be set: (?P<why>.*)", "không đặt được tư thế của bước này: <why>"), (r"no usable solid", "không có khối nào dùng được"),
    (r"cranks_deg, a crank turned while its rod is off, is not supported", "chưa thử được tay quay xoay lúc thanh kéo đã tháo (cranks_deg)"), (r"no kinematics\.json", "không có kinematics.json"),
    (r"hook bends", "ngàm uốn"), (r"parts without a usable solid", "có mảnh không dùng được khối"), (rf"the file records a snag of (?P<v>{NUMBER}) mm3 with the hook bent", "file ghi có vướng {#v} mm³ cả khi ngàm đã uốn"),
    (r"the path is not a list of 4x4 matrices that only turn and shift", "đường đi không phải là danh sách ma trận 4x4 chỉ xoay và dời"), (r"the path does not start at the mounted place", "đường đi không bắt đầu từ chỗ đã lắp"),
    (r"the path is too long to be tested", "đường đi quá dài, không thử được"), (r"the path ends before the parts are clear of the others", "đường đi dừng khi mảnh chưa ra khỏi các mảnh khác"),
    (rf"(?P<p>\S+ x \S+): overlap of (?P<v>{NUMBER}) mm3 on the way, and bend_mm of the hook is not given", "{p}: chồng {#v} mm³ trên đường đi mà chưa khai bend_mm của ngàm"),
    (r"(?P<a>hook bends|the file records a snag of [\d.]+ mm3 with the hook bent|the path ends before the parts are clear of the others|\S+ x \S+: overlap of [\d.]+ mm3 on the way, and bend_mm of the hook is not given); (?P<b>.*)", "<a>; <b>"),
    # load.py
    (r"no mass known for servo (?P<n>\S+)", "chưa biết khối lượng của servo {n}"),
]]


def vi(text):
    for pattern, out in RULES:
        if m := pattern.fullmatch(text):
            g = {k: v or "" for k, v in m.groupdict().items()}
            out = re.sub(r"<\+(\w+)>", lambda x: "" if g[x[1]] in ("", "None") else f", đã ghi {g[x[1]].replace('.', ',')} mm³", out)
            out = re.sub(r"<(\w+)>|\{(#?)(\w+)\}", lambda x: vi(g[x[1]]) if x[1] else g[x[3]].replace(".", ",") if x[2] else g[x[3]], out)
            return out
    return text


def report(r):
    """A report of checks.report with the texts the page shows in Vietnamese."""
    return {**r, "problems": [vi(t) for t in r["problems"]], "not_tested": [vi(t) for t in r["not_tested"]], "escape": {**r["escape"], "no_positive_catch": [vi(t) for t in r["escape"]["no_positive_catch"]]}}
