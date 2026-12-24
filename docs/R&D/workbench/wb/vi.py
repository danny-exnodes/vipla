"""Vietnamese for the page of the English messages of the checks. The command line and report.json keep the English ones, other sessions read those.
A message nobody listed here is shown as it is. tests/test_params.py names a sample of every message and the piece of code that makes it."""
import ast
import re
from concurrent.futures import BrokenExecutor

NUMBER = r"-?[\d.]+(?:e-?\d+)?"
RULES = [(re.compile(p, re.DOTALL), t) for p, t in [         # whole text -> Vietnamese; <name> is translated in its turn, {name} is kept, {#name} gets a decimal comma, {turn} and {by} are joints, <+name> is a recorded volume, left out when the record gives none
    # model.py
    (rf"not watertight: (?P<n>\d+) open edges \((?P<s>.*)\)", "lưới không kín (not watertight), {n} cạnh hở ({s})"), ("STL file missing", "thiếu file STL"), ("no volume", "khối rỗng, không có thể tích"),
    ("inside-out mesh, turned outward for the tests", "lưới lộn trong ra ngoài, đã lật lại để thử"),
    (r"(?P<n>\d+) of (?P<m>\d+) surfaces of the mesh inside-out, turned outward for the tests", "{n} trong {m} mặt kín của lưới lộn trong ra ngoài, đã lật lại để thử"), ("not a complete binary STL", "file STL nhị phân không đủ dữ liệu"),
    ("empty STL or a corner that is not a number", "file STL trống hoặc có tọa độ không phải là số"), ("not listed under bodies of kinematics.json", "không có trong mục bodies của kinematics.json"),
    (r"(?P<a>not watertight: \d+ open edges \(.*?\)|no volume|inside-out mesh, turned outward for the tests|\d+ of \d+ surfaces of the mesh inside-out, turned outward for the tests|STL file missing|not a complete binary STL|empty STL or a corner that is not a number); (?P<b>.*)", "<a>; <b>"),
    # kin.py
    (rf"(?P<n>\w+): rod of (?P<l>{NUMBER}) mm cannot reach \(ratio .*\)", "thanh {n} dài {#l} mm không với tới"), (r"the wire of (?P<n>\w+) cannot reach", "dây kéo của {n} không với tới"),
    (rf"cơ cấu không khép được quá (?P<a>{NUMBER})°: (?P<why>.*)", "cơ cấu không khép được quá {#a}°: <why>"),
    (rf"giới hạn phần mềm (?P<a>{NUMBER})° đến (?P<b>{NUMBER})°", "giới hạn phần mềm {#a}° đến {#b}°"),
    # edits.py, stress.py
    (rf"(?P<n>.*): cần một số từ (?P<a>{NUMBER}) đến (?P<b>{NUMBER}) mm", "{n}: cần một số từ {#a} đến {#b} mm"), (r"(?P<n>.*) phải là một số lớn hơn (?P<a>\S+) và nhỏ hơn (?P<b>\S+)", "{n} phải là một số lớn hơn {#a} và nhỏ hơn {#b}"),
    # checks.py
    (r"part (?P<n>\S+): in kinematics\.json, but not in manifest\.json", "mảnh {n}: có trong kinematics.json nhưng không có trong manifest.json"), (r"part (?P<n>\S+): not testable, (?P<why>.*)", "mảnh {n} không kiểm tra được: <why>"),
    (r"part (?P<n>\S+): copies is (?P<c>\d+), only one of them is tested, the one at the place of the file", "mảnh {n}: copies là {c}, chỉ thử một bản, bản nằm đúng chỗ ghi trong file"),
    (r"part (?P<n>\S+): copies is (?P<c>.*), but 'sides' of kinematics\.json has it in the middle, once", "mảnh {n}: copies là {c}, nhưng mục sides của kinematics.json ghi mảnh này nằm giữa, chỉ có một"),
    (r"part (?P<n>\S+): copies is (?P<c>.*), so the right one is missing; 'sides' of kinematics\.json has it on both sides", "mảnh {n}: copies là {c} nên thiếu mảnh bên phải; mục sides của kinematics.json ghi có ở cả hai bên"),
    (r"part (?P<n>\S+): (?P<why>.*)", "mảnh {n}: <why>"), (r"walls: how thick they are is not measured \(0\.6 mm is wanted\)", "thành mảnh: chưa đo bề dày (cần ít nhất 0,6 mm)"),
    (rf"press fit on record has gone: (?P<p>.*) (?P<v>{NUMBER}) mm3, on record (?P<r>.*)", "mối ép chặt đã ghi nay không còn: {p}, {#v} mm³<+r>"), (rf"press fit on record has shrunk: (?P<p>.*) (?P<v>{NUMBER}) mm3, on record (?P<r>.*)", "mối ép chặt đã ghi nay lỏng đi: {p}, {#v} mm³<+r>"),
    (r"overlap on record: (?P<p>.*) (?P<r>\S+) mm3, not tested, a part has no usable solid", "chỗ chồng nhau đã ghi: {p}<+r>; chưa thử được vì có mảnh không dùng được khối"),
    (rf"overlap on record: (?P<p>.*) (?P<r>\S+) mm3, now (?P<v>{NUMBER}); if it was a press fit, it holds no more", "chỗ chồng nhau đã ghi: {p}<+r>; nay còn {#v} mm³, nếu đó là mối ép chặt thì không còn giữ được"),
    (rf"overlap at rest, not on record: (?P<p>.*) (?P<v>{NUMBER}) mm3", "chồng nhau khi đứng thẳng, chưa có trong hồ sơ: {p}, {#v} mm³"),
    (rf"overlap at rest, grown: (?P<p>.*) (?P<v>{NUMBER}) mm3", "chồng nhau khi đứng thẳng, nhiều hơn mức đã ghi: {p}, {#v} mm³"),
    (rf"contact in motion: (?P<p>.*) \+(?P<v>{NUMBER}) mm3 at (?P<q>\{{.*?\}}) \(pose of step (?P<i>\d+) '(?P<s>.*)'\)", "chạm ở tư thế của bước lắp {i} '{s}': {p}, thêm {#v} mm³ ở {q}"),
    (r"gaps: how near moving parts come to each other was measured only in the straight pose", "khe hở: khoảng cách giữa các mảnh chuyển động mới đo ở tư thế thẳng, chưa đo ở tư thế khác"),
    (r"motion: angles between those tried in level (?P<l>\w+) are not tested; largest step in degrees, one joint alone: (?P<a>.*?)(?P<b>; two together, both sides alike: .*)?",
     "chuyển động: chưa thử các góc nằm giữa những góc đã thử ở mức {l}; bước lớn nhất khi gập một khớp: <a><b>"),
    (r"; two together, both sides alike: (?P<p>.*)", "; khi gập hai khớp cùng lúc, hai bên như nhau: <p>"),
    (r"motion: the straight pose lies outside the range of (?P<r>.*); overlaps at rest, gaps, build steps and the escape search were tested in it all the same, the angles on the way there were not",
     "chuyển động: tư thế thẳng nằm ngoài khoảng góc của khớp: <r>; chồng nhau, khe hở, các bước lắp và phần tìm mảnh tuột vẫn thử ở tư thế thẳng, chưa thử các góc nằm giữa"),
    (r"motion: right copies turned the same way as the left ones, not as their mirror image \(joint: parts\): (?P<r>.*)", "chuyển động: các bản bên phải sau xoay cùng chiều với bản trái chứ không đối xứng (khớp: mảnh): {r}"),
    (r"escape: held only by parts that move against them, so perhaps not in every pose \(part: what holds it\): (?P<n>.*)", "mảnh tuột: chỉ được giữ bởi mảnh của khối khác nên có thể tuột ở tư thế khác (mảnh: vật giữ): {n}"),
    (r"escape: right copies were not searched, but what stops the left one is not alike to both sides \(part: what stops it\): (?P<n>.*)", "mảnh tuột: chưa thử bản bên phải, mà vật chặn bản trái lại không đối xứng (mảnh: vật chặn): {n}"),
    (r"(?P<f>\S+\.json): nobody reads the key '(?P<k>.*?)'(?P<w> \(.*?\))?(?P<near>; near it: .*)?", "{f}: phép kiểm tra không đọc mục '{k}'{w}<near>"), (r"; near it: (?P<x>.*)", "; tên gần giống: {x}"),
    (r"manifest\.json: kind '(?P<k>.*?)' \((?P<w>.*?)\) is not known, only 'shell' counts as armour(?P<near>; near it: .*)?", "manifest.json: không biết loại '{k}' trong mục kind ({w}); chỉ 'shell' được coi là giáp<near>"),
    (r"(?P<n>\d+) ways? runs? into parts left out by 'against', see NOT TESTED", "{n} bước có đường lắp vướng vào mảnh mà mục against bỏ sót, xem phần Chưa kiểm tra"),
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
    (r"order: nothing stands there yet in (?P<s>step .*), so the way out proves nothing", "thứ tự lắp: chưa có mảnh nào đứng sẵn ở <s>, nên đường tháo ra không chứng minh được gì"),
    (r"step (?P<i>\d+) '(?P<s>[^']*)'(?P<more>(?:, step \d+ '[^']*')*)", "bước {i} '{s}'<more>"), (r", (?P<r>step \d+ '.*')", ", <r>"),
    (rf"order: the list 'against' of step (?P<n>[\d, ]+) leaves out parts mounted before it by the order of the steps; tried as well, none is in the way by more than (?P<v>{NUMBER}) mm3",
     "thứ tự lắp: mục against của bước {n} bỏ sót mảnh mà theo thứ tự đã được lắp trước đó; đã thử thêm, không mảnh nào vướng quá {#v} mm³"),
    (rf"its list 'against' leaves out (?P<a>\S+) or (?P<b>\S+), which meet in the pose of the step by (?P<v>{NUMBER}) mm3", "mục against bỏ sót {a} hoặc {b}, hai mảnh này chạm nhau {#v} mm³ ở tư thế của bước"),
    (rf"brings (?P<a>\S+) and (?P<b>\S+) at once, but \S+ lies in a closed hollow of \S+: nobody can put them together", "lắp {a} và {b} cùng lúc, nhưng {a} nằm trong khoang kín của {b}: không ai lắp được"),
    (r"brings (?P<n>.*) at once: no straight way was found that takes them apart, so it is not proven that they can be put together", "lắp cùng lúc {n}: không tìm được đường thẳng nào tách chúng ra, nên chưa chứng minh được là lắp được"),
    (rf"its list 'against' leaves out (?P<n>\S+), mounted before it by the order of the steps, and the way runs (?P<v>{NUMBER}) mm3 into it", "mục against bỏ sót {n}, mảnh này theo thứ tự đã được lắp trước đó và đường đi vướng vào nó {#v} mm³"),
    (r"order: (?P<r>step \d+ .*)", "thứ tự lắp: <r>"), (r"step (?P<i>\d+) '(?P<s>.*)' moves (?P<n>\S+), which is not in manifest\.json", "bước {i} '{s}' lắp {n}, mảnh này không có trong manifest.json"),
    (r"'against' names (?P<n>\S+), which is not in manifest\.json", "mục against ghi {n}, không có trong manifest.json"), (r"'against' names (?P<n>\S+), which this step moves itself", "mục against ghi {n}, nhưng chính bước này lắp nó"), (r"step (?P<i>\d+) '(?P<s>.*)': (?P<r>.*)", "bước {i} '{s}': <r>"), (rf"snag of (?P<v>{NUMBER}) mm3 between (?P<a>\S+) and (?P<b>\S+)", "vướng {#v} mm³ giữa {a} và {b}"),
    (rf"the file records a snag of (?P<v>{NUMBER}) mm3, not found here", "file ghi có vướng {#v} mm³, ở đây không thấy"),
    (r"strain of the hook on (?P<n>\S+) is not given", "chưa khai độ giãn của ngàm trên {n}"), (rf"hook on (?P<n>\S+) bends with (?P<s>{NUMBER}) % strain, limit (?P<l>{NUMBER}) %", "ngàm trên {n} giãn {#s} %, quá mức cho phép {#l} %"),
    (r"order: the file has no list of steps under 'order'", "thứ tự lắp: build-order.json không có danh sách bước ở mục 'order'"), (r"(?P<k>\w+) is missing or cannot be read", "thiếu mục '{k}' hoặc không đọc được"),
    (r"order: what stands there in step (?P<n>[\d, ]+) is not in the file, it was taken from the list of the old lower body \(order_against\.json\)", "thứ tự lắp: file không ghi mảnh nào đứng sẵn ở bước {n}, đã lấy theo danh sách của phần thân dưới cũ (order_against.json)"),
    (r"load: joints were moved one at a time; bent together they can load a servo more", "lực servo: mới xoay từng khớp một; gập nhiều khớp cùng lúc có thể làm servo nặng hơn"),
    (r"load: the text of (?P<n>\S+) names no servo that is known, so its load is not calculated", "lực servo: mô tả của {n} không ghi loại servo đã biết nên chưa tính lực"),
    (r"load: the text names no material, counted as resin: (?P<n>.*)", "lực servo: mô tả không ghi vật liệu, tạm tính như nhựa resin: {n}"),
    (r"load: no joints", "lực servo: không có khớp"), (rf"load: servo (?P<n>.+?) must hold (?P<v>{NUMBER}) kg cm at (?P<q>.*), rated (?P<r>{NUMBER})", "lực servo: {n} phải giữ {#v} kg cm ở {q}, mức cho phép {#r}"),
    (r"load: servo (?P<n>\S+) is not known to the torque calculation", "lực servo: phép tính chưa biết servo {n}"), (r"load: no servo of a known kind", "lực servo: không có servo thuộc loại đã biết"),
    (r"load: weight of this module only, pelvis fixed, legs hanging; standing and moving are not calculated", "lực servo: chỉ tính trọng lượng của cụm này, xương chậu cố định, chân treo; chưa tính lúc đứng và lúc cử động"),
    (r"(?P<f>\S+\.json) is missing", "thiếu {f}"), (r"motion: no kinematics\.json", "chuyển động: không có kinematics.json"),
    (r"motion: kinematics\.json gives no joint limits \(limits_deg\)", "chuyển động: kinematics.json không khai giới hạn khớp (limits_deg)"), (r"joint (?P<n>\S+): no limits given, not moved", "khớp {n}: chưa khai giới hạn nên không xoay thử"),
    (r"body (?P<n>\S+): not in kinematics\.json, treated as fixed", "khối {n}: không có trong kinematics.json, coi như đứng yên"), (r"joint (?P<n>\S+): moves no part of this module", "khớp {n}: không làm mảnh nào của cụm này chuyển động"),
    (r"motion: poses with both knees bent and less outward hip roll than the table both_knees_alike asks for are left out, the legs may meet there; for legs that bend unequally the table says nothing, the larger value of the two is taken",
     "chuyển động: bỏ qua các tư thế gập cả hai gối mà hông dang ra ít hơn bảng both_knees_alike yêu cầu, ở đó hai chân có thể chạm nhau; khi hai gối gập khác nhau thì bảng không nói gì, nên lấy số lớn hơn"),
    (r"motion: (?P<turn>.+): left and right were bent together only to the same angle and to opposite ends of the range", "chuyển động: {turn}: bên trái và bên phải chỉ được gập cùng lúc tới cùng một góc và tới hai đầu ngược nhau của khoảng góc"),
    (r"motion: each leg keeps to its own table own_side_smallest_roll: where its knee and hip pitch ask for more outward hip roll, the hip is rolled outward to it and the pose is tried like that; less than that was not tried",
     "chuyển động: mỗi chân theo bảng riêng own_side_smallest_roll: chỗ nào gối và hông gập cần hông dang ra nhiều hơn thì hông được dang tới mức đó rồi mới thử; chưa thử góc dang nhỏ hơn"),
    (r"motion: (?P<turn>\S+) is raised to the table least_angle wherever (?P<by>\S+) asks for it; less than that was not tried", "chuyển động: {turn} được nâng tới bảng least_angle ở những góc {by} cần; chưa thử góc nhỏ hơn"),
    (r"motion: not tried because 'avoid' forbids it: (?P<box>.*?); only the poses 1 degree beside that box were tried(?P<more>.*)", "chuyển động: không thử vùng góc mà mục avoid cấm: <box>; chỉ thử các tư thế ngoài vùng đó 1°<more>"),
    (rf"(?P<turn>\S+) (?P<a>{NUMBER}) to (?P<b>{NUMBER})(?P<more>(?:, \S+ {NUMBER} to {NUMBER})*)", "{turn} từ {#a}° đến {#b}°<more>"), (rf", (?P<r>\S+ {NUMBER} to {NUMBER}.*)", ", <r>"),
    (r"; (?P<turn>\S+) is no joint of this module and counts as straight(?P<more>.*)", "; {turn} không phải khớp của cụm này nên coi như thẳng<more>"),
    (r"avoid, box (?P<n>\d+): (?P<why>.*)", "vùng cấm thứ {n} trong mục avoid: <why>"), (r"it holds the straight pose", "vùng này chứa cả tư thế thẳng"), (r"low is above high", "góc dưới lớn hơn góc trên"),
    (r"manifest\.json lists no parts, nothing was tested", "manifest.json không có mảnh nào, chưa thử được gì"),
    (r"motion: (?P<n>[\w, ]+) counted against the right-hand turn about the axis, as in every leg with rods; 'sign' in limits_deg says it otherwise", "chuyển động: góc của {n} đếm ngược chiều quay thuận quanh trục, như mọi chân có thanh kéo; muốn khác thì ghi sign trong limits_deg"),
    (r"motion: (?P<n>[^:]+): bent together with one other joint at a time(?P<e> and only at the ends of the ranges)?, not in the combined poses", "chuyển động: <n> chỉ được gập cùng từng khớp khác một<e>, chưa có trong các tư thế nhiều khớp"),
    (r" and only at the ends of the ranges", ", ở hai đầu khoảng góc"),
    (rf"(?P<n>[^:']+) at (?P<a>{NUMBER})(?P<more>(?:, .*)?)", "<n> ở {#a}°<more>"),
    (r"motion: bent together with no other joint in the poses of level (?P<l>\w+): (?P<n>.*)", "chuyển động: ở mức {l} chưa được gập cùng khớp nào khác: <n>"),
    (r"motion: never bent at the same time in the poses of level (?P<l>\w+): (?P<n>.*)", "chuyển động: các cặp khớp chưa được gập cùng lúc ở mức {l}: <n>"),
    (r"(?P<a>[^\s,;:]+) and (?P<b>[^;:]+)(?P<more>(?:; .*)?)", "{a} với {b}<more>"), (r"; (?P<r>\S+ and .*)", "; <r>"),
    (r"motion: nothing moves the bodies (?P<n>.*): one is the root of the module, for the others a joint or a line of 'carried' may be missing", "chuyển động: không khớp nào làm các khối {n} chuyển động; một khối là gốc của cụm, các khối còn lại có thể thiếu khớp hoặc thiếu dòng trong mục carried"),
    (r"motion: (?P<n>.*): these bodies go along because of their names, as in every leg with rods; 'carried' says it otherwise", "chuyển động: các khối sau đi theo khối khác chỉ do tên gọi, như mọi chân có thanh kéo: <n>; muốn khác thì ghi carried"),
    (r"(?P<a>\S+) with (?P<b>[^\s,]+)(?P<more>(?:, .*)?)", "{a} theo {b}<more>"), (r", (?P<r>\S+ with .*)", ", <r>"),
    (r"motion: (?P<n>\S+) turns (?P<j>.*) because of its name, as in every leg with rods; 'drives' in limits_deg says it otherwise", "chuyển động: góc {n} xoay <j> chỉ do tên gọi, như mọi chân có thanh kéo; muốn khác thì ghi drives trong limits_deg"),
    (rf"(?P<a>\S+) by (?P<k>{NUMBER})(?P<more>(?:, .*)?)", "{a} theo tỉ lệ {#k}<more>"), (rf", (?P<r>\S+ by {NUMBER}.*)", ", <r>"),
    (rf"overlap at rest: (?P<p>.*) (?P<v>{NUMBER}) mm3 does not count, parts_not_placed leaves one of them off", "chồng nhau khi đứng thẳng: {p}, {#v} mm³; không tính là lỗi vì parts_not_placed để riêng một trong hai mảnh"),
    (r"(?P<r>R_\S+) is mounted by a step of its own, so it does not go along with (?P<n>\S+)", "{r} có bước lắp riêng nên không đi cùng {n}"),
    (r"order: step (?P<n>[\d, ]+): only the word \(bench\) in the text says that the group is put together apart from the module; 'against' says it otherwise", "thứ tự lắp: ở bước {n}, chỉ có chữ (bench) trong tên bước cho biết nhóm được ráp riêng ngoài cụm; muốn khác thì ghi against"),
    (r"load: (?P<n>.*): 'module' says stand, so they were not weighed", "lực servo: không cân {n} vì mục module ghi là giá đỡ (stand)"),
    (r"load: (?P<n>.*): no usable solid, so they were not weighed", "lực servo: không cân {n} vì không có khối dùng được"),
    (r"load: (?P<n>.*): taken as the servos of the legs and the waist because of their names, as in every leg with rods; 'servo' in the joint says it otherwise", "lực servo: {n} được coi là servo của chân và eo chỉ do tên gọi, như mọi chân có thanh kéo; muốn khác thì ghi servo trong khớp"),
    (r"load: limits_deg has no (?P<j>.*), so the load of (?P<n>\S+) is not calculated", "lực servo: limits_deg không có {j} nên chưa tính lực của {n}"),
    (r"load: joint (?P<j>\S+) names the servo (?P<n>\S+), but no angle of limits_deg turns it, so its load is not calculated", "lực servo: khớp {j} ghi servo {n} nhưng không góc nào trong limits_deg xoay khớp này nên chưa tính lực"),
    (r"load: servo (?P<n>\S+) is there twice, but joint (?P<j>\S+) once: one of the two is taken to hold all of it", "lực servo: có hai servo {n} nhưng khớp {j} chỉ có một; tính như một servo phải giữ tất cả"),
    (r"load: servo (?P<n>\S+) is named by (?P<j>.*), which one servo cannot turn as limits_deg and ratio have it; the loads of all of them were added up as if they pulled the same way", "lực servo: servo {n} được ghi ở {j}, nhưng theo limits_deg và ratio thì một servo không xoay được như vậy; đã cộng lực của tất cả như thể cùng kéo một phía"),
    (r"load: servo (?P<n>\S+) is named by (?P<j>.*): one servo cannot turn both, its load cannot be told", "lực servo: servo {n} được ghi ở <j>; một servo không xoay được cả hai nên không biết lực của nó"),
    (r"rod (?P<n>[^\s,]+)(?P<more>(?:, .*)?)", "thanh kéo {n}<more>"), (r"joint (?P<n>[^\s,:]+)(?P<more>(?:, joint .*)?)", "khớp {n}<more>"), (r", (?P<r>(?:joint|rod) .*)", ", <r>"),
    (r"load: rod (?P<r>\S+)(?P<old> \(by the names of the old legs\))? names the servo (?P<n>\S+), which is not in manifest\.json, so its load is not calculated", "lực servo: servo {n} của thanh kéo {r} không có trong manifest.json nên chưa tính lực"),
    (r"load: no servo is named for (?P<n>.*); what holds them is not calculated", "lực servo: chưa ghi servo cho khớp {n}, nên chưa tính vật giữ các khớp này"),
    (r"load: no servo load was calculated", "lực servo: chưa tính được lực của servo nào"),
    (r"motion: table least_angle: (?P<turn>\S+) is no joint of this module, so the table was not used", "chuyển động: bảng least_angle nói về {turn}, cụm này không có khớp đó nên không dùng bảng"),
    (r"motion: (?P<turn>\S+) is raised to the table least_angle wherever (?P<by>\S+) asks for it; less than that was not tried; \S+ is no joint of this module and counts as straight", "chuyển động: {turn} được nâng tới bảng least_angle theo góc {by}; chưa thử góc nhỏ hơn; {by} không phải khớp của cụm này nên coi như thẳng"),
    (rf"motion: the table least_angle asks for (?P<turn>\S+) (?P<a>{NUMBER}), but its range ends at (?P<b>{NUMBER})", "chuyển động: bảng least_angle cần {turn} {#a}° nhưng khớp chỉ tới {#b}°"),
    (rf"motion: the table (?P<t>\w+) asks for hip_roll (?P<a>{NUMBER}), but its range ends at (?P<b>{NUMBER}): poses that need more were not tried", "chuyển động: bảng {t} cần hông dang {#a}° nhưng khớp chỉ tới {#b}°; chưa thử các tư thế cần nhiều hơn"),
    (r"order: parts_not_placed leaves off (?P<n>.*?): not in the build steps, the escape search and the servo load, and their overlaps at rest are no problem", "thứ tự lắp: mục parts_not_placed để riêng {n}: không tính trong các bước lắp, phần tìm mảnh tuột và lực servo; chỗ chồng nhau của các mảnh này không bị coi là lỗi"),
    (r"order: parts_not_placed names (?P<n>\S+), which is not in manifest\.json", "thứ tự lắp: parts_not_placed ghi {n}, mảnh này không có trong manifest.json"),
    (r"order: parts_not_placed names (?P<n>\S+), but step (?P<i>\d+) mounts it; it is tested as mounted", "thứ tự lắp: parts_not_placed ghi {n} nhưng bước {i} lại lắp nó; đã thử như mảnh được lắp"),
    (r"order: (?P<n>limit_mm3|parts_not_placed) cannot be read", "thứ tự lắp: mục {n} không đọc được"),
    (rf"order: limit_mm3 of the file is (?P<v>{NUMBER}); more than (?P<l>{NUMBER}) mm3 is not accepted, {NUMBER} was used", "thứ tự lắp: file ghi limit_mm3 là {#v}; không nhận mức lớn hơn {#l} mm³, đã dùng {#l}"),
    (rf"load: joint (?P<j>\S+) names the servo (?P<n>\S+), which is not in manifest\.json, so its load is not calculated", "lực servo: khớp {j} ghi servo {n}, không có trong manifest.json nên chưa tính lực"),
    (r"load: servo (?P<n>\S+) on joint (?P<j>[^:]+): the same angle also turns a joint without a servo, and the file does not tell which servo holds that one, so its load is not calculated", "lực servo: servo {n} ở khớp {j}: cùng góc đó còn xoay một khớp không có servo, file không cho biết servo nào giữ khớp ấy nên chưa tính lực"),
    (r"load: (?P<n>\S+) was not searched together with (?P<a>.*), which can change its load too", "lực servo: {n} chưa được tìm cùng với {a}, các góc này cũng làm lực thay đổi"),
    # order.py
    (rf"pose_deg bends (?P<turn>\S+) to (?P<v>{NUMBER}), but its range is (?P<a>{NUMBER}) to (?P<b>{NUMBER})", "mục pose_deg gập {turn} tới {#v}°, nhưng khoảng góc của khớp chỉ từ {#a}° đến {#b}°"),
    (r"path not in the file", "đường đi không có trong file"), (r"pose of the step cannot be set: (?P<why>.*)", "không đặt được tư thế của bước này: <why>"), (r"no usable solid", "không có khối nào dùng được"),
    (r"cranks_deg, a crank turned while its rod is off, is not supported", "chưa thử được tay quay xoay lúc thanh kéo đã tháo (cranks_deg)"), (r"no kinematics\.json", "không có kinematics.json"),
    (r"hook bends", "ngàm uốn"), (r"parts without a usable solid", "có mảnh không dùng được khối"), (rf"the file records a snag of (?P<v>{NUMBER}) mm3 with the hook bent", "file ghi có vướng {#v} mm³ cả khi ngàm đã uốn"),
    (r"the path is not a list of 4x4 matrices that only turn and shift", "đường đi không phải là danh sách ma trận 4x4 chỉ xoay và dời"), (r"the path does not start at the mounted place", "đường đi không bắt đầu từ chỗ đã lắp"),
    (r"the path is too long to be tested", "đường đi quá dài, không thử được"), (r"the path ends before the parts are clear of the others", "đường đi dừng khi mảnh chưa ra khỏi các mảnh khác"),
    (rf"(?P<p>\S+ x \S+): overlap of (?P<v>{NUMBER}) mm3 on the way, and bend_mm of the hook is not given", "{p}: chồng {#v} mm³ trên đường đi mà chưa khai bend_mm của ngàm"),
    (r"(?P<a>hook bends|the file records a snag of [\d.]+ mm3 with the hook bent|the path ends before the parts are clear of the others|\S+ x \S+: overlap of [\d.]+ mm3 on the way, and bend_mm of the hook is not given); (?P<b>.*)", "<a>; <b>"),
    # demo/build.py
    (rf"(?P<n>[^;]+): (?P<v>{NUMBER}) mm is left, (?P<w>{NUMBER}) mm is wanted(?P<more>; .*)?", "<n>: chỉ còn {#v} mm, cần ít nhất {#w} mm<more>"), (r"; (?P<r>.* mm is wanted.*)", "; <r>"),
    (r"wall behind the hook of the lid \(.*\)", "thành sau ngàm của nắp (tùy bề dày thành, khe, độ ngoạm)"), (r"ear beside the hole of the cap \(.*\)", "tai bên cạnh lỗ của nắp chặn (tùy cỡ chốt xẻ)"),
    (r"front wall below the window of the hook \(.*\)", "thành trước dưới ô cửa của ngàm (tùy chiều cao hộp, khe, chiều dài và độ ngoạm của ngón bật)"),
    (r"ear at the end of the hole of the cap \(.*\)", "tai ở đáy lỗ của nắp chặn (tùy chiều dài chốt xẻ)"),
    # load.py
    (r"no mass known for servo (?P<n>\S+)", "chưa biết khối lượng của servo {n}"),
    # the lists of checks.between(), last because they fit much
    (r"all (?P<v>\d+) at most", "mọi góc nhiều nhất {v}°"), (r"others (?P<v>\d+) at most", "còn lại nhiều nhất {v}°"), (r", (?P<r>(?:others |[\w.]+ (?:\+ [\w.]+ )?)\d+.*)", ", <r>"),
    (r"(?P<turn>[\w.]+) \+ (?P<by>[\w.]+) (?P<v>\d+)(?P<more>(?:, .*)?)", "{turn} + {by} {v}°<more>"), (r"(?P<turn>[\w.]+) (?P<v>\d+)(?P<more>(?:, .*)?)", "{turn} {v}°<more>"),
]]


JOINTS = dict(hip_pitch="hông gập", hip_roll="hông dang", knee="gối", ankle_pitch="cổ chân gập", ankle_roll="cổ chân lật", waist_yaw="eo xoay", waist="eo xoay",
              crunch="bụng gập", neck_yaw="cổ xoay", neck_pitch="cổ gập", shoulder_pitch="vai gập", shoulder_roll="vai dang", arm_twist="bắp tay xoay", elbow="khuỷu tay", wrist="cổ tay xoay")


def fault(e):
    """An error nobody foresaw, for the page. A machine without memory is the one a user can do something about."""
    if isinstance(e, MemoryError):
        return "máy hết bộ nhớ, đóng bớt chương trình khác rồi thử lại"
    if isinstance(e, BrokenExecutor):
        return "một tiến trình tính bị tắt giữa chừng, thường vì máy hết bộ nhớ. Đóng bớt chương trình khác rồi thử lại"
    if isinstance(e, KeyError):                              # bare it is only the name in quotes
        return f"thiếu mục {e} trong một file của cụm"
    return f"{type(e).__name__}: {e}"


def comma(v):
    """2.5 -> 2,5; 90.0 -> 90"""
    return f"{v:.10g}".replace(".", ",")


def joint(n):
    """L.knee -> gối trái"""
    side, j = (n[0], n[2:]) if n[:2] in ("L.", "R.") else ("", n)              # a name may have a dot of its own
    return JOINTS.get(j, j) + dict(L=" trái", R=" phải").get(side, "")


def pose(text):
    """{'L.knee': 45, 'lid': 4.75} -> gối trái 45°, lid 4,75°"""
    try:
        q = ast.literal_eval(text)
        return ", ".join(f"{joint(n)} {v:g}°".replace(".", ",") for n, v in q.items()) or "tư thế thẳng"
    except (ValueError, SyntaxError, AttributeError, TypeError):
        return text


def vi(text):
    for pattern, out in RULES:
        if m := pattern.fullmatch(text):
            g = {k: v or "" for k, v in m.groupdict().items()}
            out = re.sub(r"<\+(\w+)>", lambda x: "" if g[x[1]] in ("", "None") else f", đã ghi {g[x[1]].replace('.', ',')} mm³", out)
            out = re.sub(r"<(\w+)>|\{(#?)(\w+)\}", lambda x: vi(g[x[1]]) if x[1] else g[x[3]].replace(".", ",") if x[2] else pose(g[x[3]]) if x[3] == "q" else joint(g[x[3]]) if x[3] in ("turn", "by") else g[x[3]], out)
            return out
    return text


def report(r):
    """A report of checks.report with the texts the page shows in Vietnamese."""
    return {**r, "but": vi(r.get("but", "")), "problems": [vi(t) for t in r["problems"]], "not_tested": [vi(t) for t in r["not_tested"]], "escape": {**r["escape"], "no_positive_catch": [vi(t) for t in r["escape"]["no_positive_catch"]]}}
