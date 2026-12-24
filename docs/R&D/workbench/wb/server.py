"""HTTP server of the page: 127.0.0.1 only, standard library only.

More calls: a file wb/api_<name>.py with
    ROUTES = [("GET", "/api/steps", handler), ("PATCH", "/api/notes/<id>", other)]
is found by itself. handler(app, req) returns something JSON can hold, or Reply(bytes, type). Wrong input: raise ApiError(400, "câu tiếng Việt").
app: see App. req: see Request. Only one thread may use app.engine: `with app.lock:` around everything that touches it."""
import importlib
import importlib.util
import json
import math
import os
import pathlib
import re
import socket
import struct
import sys
import threading
import time
import traceback
from concurrent.futures import BrokenExecutor
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace
from urllib.parse import parse_qsl, unquote

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")           # before numpy, and for the workers: 24 threads reserve 1.5 GB in every process, and when the machine has none left OpenBLAS ends the server without a word on the page

import numpy as np  # noqa: E402

from . import checks, load as weight  # noqa: E402
from .kin import NoSolution  # noqa: E402
from .model import CACHE, Model, mesh_path, not_placed, read_mesh  # noqa: E402
from .pairs import Engine  # noqa: E402
from .vi import JOINTS, comma, fault, joint, vi  # noqa: E402

PORT = 8777
HERE = pathlib.Path(__file__).resolve().parent
WEB = HERE.parent / "web"
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".mjs": "text/javascript; charset=utf-8",
         ".json": "application/json", ".png": "image/png", ".jpg": "image/jpeg", ".svg": "image/svg+xml"}
BODY = 32 << 20                                              # bytes, largest request body (a note brings a picture)
UNREADABLE = (OSError, KeyError, ValueError, TypeError, AttributeError, IndexError)      # what a missing, half written or malformed module file raises


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def finite(v):
    """A number that can be used: not NaN, not infinite, not a whole number beyond every float."""
    try:
        return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
    except OverflowError:
        return False


@dataclass
class Reply:
    data: bytes
    type: str = "application/octet-stream"
    status: int = 200
    headers: dict = field(default_factory=dict)


@dataclass
class Request:
    method: str
    path: str
    args: dict                                               # the <parts> of the route
    query: dict
    raw: bytes

    def json(self):
        """The body, always an object."""
        try:
            d = json.loads(self.raw)
        except (ValueError, RecursionError):                 # the second one: nested too deeply
            raise ApiError(400, "nội dung gửi lên không phải là JSON") from None
        if not isinstance(d, dict):
            raise ApiError(400, "nội dung gửi lên phải là một đối tượng JSON")
        return d

    def pose(self):
        """Joint angles of the body: {"q": {joint: degrees}}, checked to be numbers; limits are for app.clamp."""
        q = self.json().get("q", {})
        if not isinstance(q, dict) or not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in q.values()):
            raise ApiError(400, "q phải là {tên khớp: số độ}")
        try:
            return {n: float(v) for n, v in q.items()}
        except OverflowError:
            raise ApiError(400, "góc quá lớn") from None


class App:
    """What every handler gets: the open model, its mechanism (None without kinematics.json), the engine and the lock."""
    def __init__(self, folder, jobs=6, cache=CACHE):
        self.engine, self.lock = Engine(Model.load(folder, cache), jobs), threading.RLock()
        self._weights = (None, None)

    model = property(lambda s: s.engine.model)
    mech = property(lambda s: s.engine.mech)
    folder = property(lambda s: s.engine.model.root)

    @property
    def name(self):
        """lower-body/out is called lower-body."""
        r = self.folder
        return r.parent.name if r.name == "out" else r.name

    def open(self, folder):
        """Show another folder, or the same one again. If it cannot be read the old model stays and the error is raised, one of UNREADABLE."""
        with self.lock:
            m = Model.load(folder, self.model.cache)
            if fault := order_fault(m.order):
                raise ValueError(fault)
            self.engine._use(m)

    def clamp(self, q):
        """-> (q inside the limits and solvable, reasons). Without the lock: the slider must not wait for the pair tests."""
        mech = self.mech
        if mech is None:
            if q:
                raise ApiError(400, "thiếu kinematics.json nên không xoay được khớp nào")
            return {}, {}
        try:
            q, why = mech.clamp(q)
            return q, {n: vi(t) for n, t in why.items()}
        except ValueError as e:
            raise ApiError(400, f"khớp không có trong cụm: {e}") from None

    def weights(self):
        """Mass and centre of every body, remembered for the open model. Call it with the lock held."""
        if self._weights[0] is not self.model:
            self._weights = self.model, weight.bodies(self.model)
        return self._weights[1]


def order_fault(d):
    """What is wrong with the content of build-order.json; "" if it can be used, or is not there."""
    if d is None:
        return ""
    names = lambda v: isinstance(v, list) and all(isinstance(n, str) for n in v)
    duo = lambda v: isinstance(v, list) and all(names(p) and len(p) == 2 for p in v)
    table = lambda v: isinstance(v, dict) and all(map(finite, v.values()))
    def places(v):
        return isinstance(v, list) and all(isinstance(M, list) and len(M) == 4 and all(isinstance(r, list) and len(r) == 4 and all(map(finite, r)) for r in M) for M in v)
    if not isinstance(d, dict) or not isinstance(d.get("order", []), list) or not names(d.get("parts_not_placed", [])):
        return "build-order.json sai: order phải là danh sách các bước, parts_not_placed là danh sách tên mảnh"
    may = dict(path=places, way_out_world=lambda v: isinstance(v, list) and len(v) == 3 and all(map(finite, v)) and any(v), pose_deg=table, cranks_deg=lambda v: isinstance(v, dict), against=names,
               press_fit=duo, snap=lambda v: isinstance(v, list) and all(isinstance(h, dict) and isinstance(h.get("part"), str) and all(h.get(k) is None or finite(h[k]) and h[k] >= 0 for k in ("bend_mm", "strain_percent"))
                                                                         and (h.get("overlap_between") is None or duo(h["overlap_between"])) for h in v), worst_overlap_mm3=finite)
    for i, s in enumerate(d.get("order", []), 1):
        if not isinstance(s, dict) or not isinstance(s.get("step"), str) or not names(s.get("parts")):
            return f"build-order.json sai ở bước {i}: phải có step là tên bước và parts là danh sách tên mảnh"
        for k, good in may.items():
            if s.get(k) and not good(s[k]):
                return f"build-order.json sai ở bước {i}: {k} không đọc được"
    return ""


# ------------------------------------------------------------------ calls of the basic page
def solids(model):
    """Every solid as it is shown, those that cannot be tested too."""
    out = []
    for n, p in model.parts.items():
        out.append(dict(name=n, part=n, body=p.body, mirrored=False))
        if p.copies == 2:
            out.append(dict(name="R_" + n, part=n, body=model.body_of("R_" + n), mirrored=True))
    return out


def presets(mech):
    """Named poses whose joints all exist. The bent knees are spread, and the arms kept clear, as far as the tables of the module ask for."""
    r = checks.smallest_roll(mech.kin, 90, 0) or 0 if mech else 0
    way = lambda j: -1 if mech and j in mech.joints and checks.bent(mech.joints[j]) < 0 else 1             # a knee may be counted downward
    legs = lambda **v: {f"{s}.{j}": x * way(f"{s}.{j}") for s in "LR" for j, x in v.items() if x}
    P = [("Thẳng", {}), ("Bước", {j: v * way(j) for j, v in {"L.hip_pitch": 35, "L.knee": 25, "R.hip_pitch": -10, "R.knee": 10}.items()}), ("Gập gối", legs(knee=90, hip_roll=r)), ("Dang chân", legs(hip_roll=20))]
    return [dict(label=t, q=checks.lifted(mech, q) if mech else q) for t, q in P if set(q) <= set(mech.joints if mech else ())]


def moving(model, mech):
    """{joint: does it move a part of this module?} A tenth of the way is tried: every linkage still closes there."""
    used, out = {s["body"] for s in solids(model)}, {}
    rest = mech.pose({}) if mech else {}
    for j, ends in (mech.joints if mech else {}).items():
        try:
            out[j] = any(np.abs(T - rest[b]).max() > 1e-9 for b, T in mech.pose({j: max(ends, key=abs) / 10}).items() if b in used)
        except NoSolution:
            out[j] = True
    return out


def rules(mech, q):
    """What the module's own rules say against this pose, in Vietnamese: hips not rolled out enough, least_angle, the boxes of avoid. The checks leave such poses out, so "no contact" elsewhere says nothing about them.
    The reasons are the words of the file."""
    out, held, tell = [], lambda j: comma(round(q.get(j, 0), 2)), lambda t: f". File ghi: {t['why']}" if t.get("why") else ""
    for j, r in checks.needed_rolls(mech.kin, q).items():
        if q.get(j, 0) < r - 1e-9:
            out.append(f"{joint(j)} cần ít nhất {comma(np.ceil(10 * r - 1e-6) / 10)}° ở tư thế này, đang {held(j)}°: hai chân có thể chạm nhau")
    for t in mech.kin.get("least_angle", []):
        need = checks.lifted(SimpleNamespace(kin=dict(least_angle=[t]), joints=mech.joints, names=mech.names), q)          # one table by itself, to say which one
        out += [f"{joint(j)} cần ít nhất {comma(v)}° ở góc {JOINTS.get(t['against'], t['against'])} này, đang {held(j)}°{tell(t)}" for j, v in need.items() if v > q.get(j, 0)]
    for a in mech.kin.get("avoid", []):
        for box in {tuple(checks.box_of(mech, a, s).items()): 0 for s in ("L.", "R.")}:
            if all(lo <= q.get(j, 0) <= hi for j, (lo, hi) in box):
                out.append(f"vùng góc phần mềm phải tránh: {', '.join(f'{joint(j)} từ {comma(lo)}° đến {comma(hi)}°' for j, (lo, hi) in box)}{tell(a)}")
    return [t[:1].upper() + t[1:] for t in out]


def get_model(app, req):
    with app.lock:
        m, mech = app.model, app.mech
        S, B = solids(m), {}
        for s in S:
            B.setdefault(s["body"], []).append(s["name"])
        lim = (m.kin or {}).get("limits_deg") or {}
        off, moves = not_placed(m.order), moving(m, mech)
        return dict(name=app.name, parts=[dict(name=p.name, body=p.body, copies=p.copies, sha=p.sha, colour=p.colour, kind=p.kind, module=p.module, what=p.what, testable=p.testable,
                                               problem=vi(p.problem), mounted=p.name not in off) for p in m.parts.values()],
                    solids=S, bodies=B, hashes=hashes(m), missing=m.missing, presets=presets(mech), note="ước tính trên máy, " + checks.NOTE,
                    joints={n: dict(range=list(r), moves=moves[n], plus=lim[mech.names[n][0]].get("plus", "")) for n, r in (mech.joints if mech else {}).items()})


def hashes(model):
    return {n: p.sha for n, p in model.parts.items()}


def get_mesh(app, req):
    """uint32 vertices, uint32 triangles, float32 x y z, uint32 corners. The name is the content, so a browser may keep it for ever."""
    sha = req.args["sha"]
    if not re.fullmatch(r"[0-9a-f]{64}", sha) or not mesh_path(sha, app.model.cache).exists():
        raise ApiError(404, "không có hình này trong bộ nhớ đệm")
    V, T, _ = read_mesh(sha, app.model.cache)
    return Reply(struct.pack("<II", len(V), len(T)) + V.astype("<f4").tobytes() + T.astype("<u4").tobytes(), headers={"Cache-Control": "private, max-age=31536000, immutable"})


def post_pose(app, req):
    m, mech = app.model, app.mech
    q, why = app.clamp(req.pose())
    T = mech.pose(q) if mech else {}
    T = {**{b: np.eye(4) for b in {s["body"] for s in solids(m)}}, **T}
    return dict(q=q, reasons=why, matrices={b: M.tolist() for b, M in T.items()})


def post_contacts(app, req):
    """Overlaps the pose adds to the straight one. `standing`: those of the straight pose that are not on record, e.g. after an edit; the pose does not add them, so they would go unsaid. `allowed`: a declared hook on its way, or a round seat drawn with corners; the report does not count them either."""
    with app.lock:
        e, mech = app.engine, app.mech
        q, why = app.clamp(req.pose())
        out = dict(q=q, reasons=why, contacts=[], standing=[dict(a=r["a"], b=r["b"], mm3=r["mm3"]) for r in checks.static(e) if r["state"] in ("not on record", "grown")], allowed=[], torques={}, forbidden=bool(mech and checks.forbidden(mech.kin, q)), rules=rules(mech, q) if mech else [], not_testable=[n for n, p in app.model.parts.items() if not p.testable])
        if not mech:
            return out
        hooks = [p for c in checks.catches(mech) if c["until"] and 0 < q.get(c["joint"], 0) / c["until"] <= 1 + 1e-9 for p in checks.catch_pairs(app.model, mech, c)]
        for c, more in checks.excess(e, [q]):
            row = dict(a=c.a, b=c.b, mm3=round(more, 3))
            if {c.a, c.b} in hooks:
                out["allowed"].append({**row, "why": "ngàm đang uốn, đã khai trong kinematics.json"})
            elif checks.round_seat(e, c):
                out["allowed"].append({**row, "why": "ổ tròn vẽ bằng đa giác"})
            else:
                out["contacts"].append(row)
        out["contacts"].sort(key=lambda r: -r["mm3"])
        try:
            out["torques"] = weight.torques(app.model, mech, q, app.weights())
        except (KeyError, ValueError) as x:                  # a servo the table does not know
            out["torques_problem"] = f"không tính được lực servo: {fault(x) if isinstance(x, KeyError) else vi(str(x))}"
        return out


def post_reload(app, req):
    try:
        app.open(app.folder)
    except UNREADABLE as e:
        raise ApiError(409, f"chưa đọc được thư mục, giữ mô hình cũ: {fault(e)}") from None
    return dict(hashes=hashes(app.model))


def get_tools(app, req):
    """Which scripts exist (the page loads only those), and which api files failed."""
    return dict(files=sorted(f.name for f in (WEB / "js").glob("*.js")), broken_api=req.server.broken)


ROUTES = [("GET", "/api/model", get_model), ("GET", "/api/mesh/<sha>", get_mesh), ("POST", "/api/pose", post_pose), ("POST", "/api/contacts", post_contacts), ("POST", "/api/reload", post_reload),
          ("GET", "/api/tools", get_tools)]


# ------------------------------------------------------------------ registry
def collect(folder=HERE):
    """-> ([(method, pattern, handler)], {module: what is wrong with it}) of this file and every api_*.py in the folder"""
    table, taken, broken = [], set(), {}

    def add(rows):
        keys = [(m, re.sub(r"<\w+>", "<>", path)) for m, path, _ in rows]
        if clash := [k for k in keys if k in taken or keys.count(k) > 1]:
            raise ValueError(f"route already taken: {clash[0][0]} {clash[0][1]}")
        taken.update(keys)
        table.extend((m, re.compile("".join(f"(?P<{x[1:-1]}>[^/]+)" if x[:1] == "<" else re.escape(x) for x in re.split(r"(<\w+>)", path))), f) for m, path, f in rows)

    add(ROUTES)
    for f in sorted(pathlib.Path(folder).glob("api_*.py")):
        try:
            if f.parent == HERE:
                module = importlib.import_module("." + f.stem, __package__)
            else:
                spec = importlib.util.spec_from_file_location(f.stem, f)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
            add(module.ROUTES)
        except Exception as e:
            broken[f.stem] = f"{type(e).__name__}: {e}"
            print(f"{f.name} left out: {broken[f.stem]}", file=sys.stderr)
    return table, broken


# ------------------------------------------------------------------ HTTP
def written(d, **how):
    """JSON as bytes. Half a surrogate pair has no UTF-8; as \\udXXX it is good JSON."""
    return json.dumps(d, ensure_ascii=False, **how).encode("utf-8", "backslashreplace")


class Handler(BaseHTTPRequestHandler):
    protocol_version, server_version, sys_version = "HTTP/1.1", "workbench", ""
    timeout = 120                                            # seconds an idle connection may stay

    def log_message(self, *_):
        pass

    def answer(self, r):
        self.send_response(r.status)
        for k, v in {"Content-Type": r.type, "Content-Length": str(len(r.data)), "X-Content-Type-Options": "nosniff", "Cache-Control": "no-cache", **r.headers}.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(r.data)

    def go(self):
        try:
            try:
                r = self.reply()
                if not isinstance(r, Reply):                 # a bare NaN would make the whole answer unreadable for a browser: rather an error that says so
                    r = Reply(written(r, allow_nan=False), "application/json")
            except ApiError as e:
                r = e
            except ConnectionError:
                raise
            except Exception as e:
                traceback.print_exc()
                if isinstance(e, BrokenExecutor):            # a pool that has lost a worker refuses everything from then on; the next question gets a new one
                    with self.server.app.lock:
                        self.server.app.engine._pool = None
                r = ApiError(500, f"lỗi trong máy chủ: {fault(e)}")
            if isinstance(r, ApiError):
                r = Reply(written(dict(error=str(r))), "application/json", r.status)
            self.answer(r)
            if self.unread:
                self.drain()
        except (ConnectionError, TimeoutError):              # the browser has gone
            self.close_connection = True

    do_GET = do_POST = do_PATCH = do_PUT = do_DELETE = go

    unread = False

    def drain(self):
        """Windows resets a connection that is closed with unread data, and the client then loses the answer: end our side, then read what is still coming, for a short time."""
        self.connection.shutdown(socket.SHUT_WR)
        self.connection.settimeout(1)
        end = time.monotonic() + 2
        while time.monotonic() < end and self.rfile.read1(65536):
            pass

    def refuse(self, status, message):
        self.close_connection = self.unread = True                         # the body was not read, so the connection cannot be used again
        raise ApiError(status, message)

    def reply(self):
        port, host = self.server.server_port, self.headers.get_all("Host") or []
        if len(host) != 1 or host[0] not in (f"127.0.0.1:{port}", f"localhost:{port}"):
            self.refuse(403, "chỉ trả lời địa chỉ trên máy này")
        if self.command != "GET" and (o := self.headers.get("Origin")) is not None and o != f"http://{host[0]}":
            self.refuse(403, "yêu cầu đến từ một trang khác")
        try:
            size = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            size = -1
        if size < 0 or "Transfer-Encoding" in self.headers:
            self.refuse(400, "thiếu Content-Length")
        if size > BODY:
            self.refuse(413, f"nội dung gửi lên quá {BODY >> 20} MB")
        raw = self.rfile.read(size)
        if len(raw) < size:
            raise ConnectionResetError
        path, _, query = self.path.partition("?")
        path = unquote(path)
        if not path.startswith("/api/"):
            if self.command != "GET":
                raise ApiError(405, "chỉ đọc được")
            return self.file(path)
        methods = set()
        for method, pattern, f in self.server.routes:
            if hit := pattern.fullmatch(path):
                methods.add(method)
                if method == self.command:
                    req = Request(method, path, hit.groupdict(), dict(parse_qsl(query)), raw)
                    req.server = self.server
                    return f(self.server.app, req)
        raise ApiError(405, f"chỉ dùng được với {', '.join(sorted(methods))}") if methods else ApiError(404, "không có lệnh này")

    @staticmethod
    def file(path):
        """A file of web/, by a plain relative name only."""
        names = (path[1:] or "index.html").split("/")
        f = WEB.joinpath(*names) if all(re.fullmatch(r"[\w-][\w.-]*", n, re.ASCII) for n in names) else None
        if f is None or f.suffix not in TYPES or not f.is_file() or not f.resolve().is_relative_to(WEB):
            raise ApiError(404, "không có file này")
        return Reply(f.read_bytes(), TYPES[f.suffix])


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False                              # on Windows True would let two servers share one port

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def stop(self):
        self.shutdown()
        self.server_close()
        with self.app.lock:
            self.app.engine.close()


def make(folder, port=PORT, jobs=6, extensions=HERE):
    """A server that is bound but does not answer yet. Port 0 = any free one, see server.server_port."""
    s = Server(("127.0.0.1", port), Handler)                 # first: a taken port is found before the model is read
    try:
        s.app = App(folder, jobs)
    except BaseException:
        s.server_close()
        raise
    s.routes, s.broken = collect(extensions)
    return s


def start(folder, port=PORT, jobs=6, extensions=HERE):
    """A server that runs in a thread of its own; end it with .stop()."""
    s = make(folder, port, jobs, extensions)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s
