"""Strength of one part for the page. The calculation runs in a process of its own (stress.main): the page can follow it, cancel it, and it is stopped after SECONDS.

    GET /api/stress              material of the plan, limits
    POST /api/stress             {"part", "fixed", "load" or "move", "E", "nu", "h"}, see stress.solve; points in the saved coordinates of the part -> {"id"}
    GET /api/stress/<id>         {"state": running | done | failed | cancelled, "phase", "iteration", "cells", "seconds", "result" or "code" and "error"}
    GET /api/stress/<id>/field   uint32 vertices, uint32 triangles, float32 x y z, uint32 corners, float32 strain in % at every vertex
    DELETE /api/stress/<id>      cancel"""
import contextlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid

from . import load, stress
from .server import ApiError, Reply
from .vi import vi

SECONDS = 120.0                                              # longest calculation
_one = threading.Lock()


class Job:
    def __init__(self, folder, about, typed=False):
        self.typed = typed                                   # the size of the cubes came from the user
        self.id, self.folder, self.about, self.state, self.progress, self.answer = folder.name, folder, about, "running", {}, {}
        self.began, self.ended = time.monotonic(), None
        threads = dict.fromkeys(("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"), "1")                   # the products are small: a second thread mostly waits, worst on a busy machine
        low = dict(creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW) if sys.platform == "win32" else dict(preexec_fn=lambda: os.nice(5))
        python = sys.executable
        if sys.platform == "win32" and sys._base_executable != python:                       # python.exe of a venv only starts the real one, which stays behind if the first is killed at that moment.
            python, threads["__PYVENV_LAUNCHER__"] = sys._base_executable, python              # So start the real one, the way multiprocessing does
        with open(folder / "fault.txt", "wb") as fault:
            self.process = subprocess.Popen([python, "-m", "wb.stress", str(folder)], cwd=pathlib.Path(__file__).resolve().parents[1], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=fault,
                                            env={**os.environ, **threads, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}, **low)
        self.timer = threading.Timer(SECONDS, self.stop, ("failed", {}))
        self.timer.daemon = True
        self.timer.start()
        threading.Thread(target=self.follow, daemon=True).start()

    def too_long(self):
        """What to do next, with a number that can be typed"""
        h, first = self.progress.get("h"), self.progress.get("phase") == "first"
        text = f"phép tính chạy quá {SECONDS:g} giây nên đã dừng, không có kết quả. "
        if not h:
            return text + "Nó chưa kịp bắt đầu vì máy đang bận: thử lại sau."
        n = f"{h:.3f}".replace(".", ",")
        if self.typed:
            more = f"{1.25 * h:.3f}".replace(".", ",")
            return text + f"Thử ô lớn hơn, ví dụ {more} mm; nếu máy báo thành mỏng được quá ít ô thì mảnh này quá lớn cho phép tính. Máy đang bận thì thử lại sau."
        if first:
            return text + "Nó mới ở bước tìm thành mỏng nhất. Máy đang bận thì thử lại sau; nếu không, mảnh này quá lớn cho phép tính."
        return text + f"Máy đang tính với ô {n} mm. Gõ {n} vào Cỡ ô: phép tính bỏ qua các bước dò cỡ ô nên nhanh hơn. Vẫn quá giờ thì mảnh này quá lớn cho phép tính, hoặc máy đang bận."

    def stop(self, state, answer):
        if state == "failed":
            answer = dict(code="too_long", error=self.too_long())
        with _one:
            if self.state == "running":
                self.state, self.answer, self.ended = state, answer, time.monotonic()
        self.process.kill()

    def follow(self):
        for line in self.process.stdout:
            try:
                self.progress = json.loads(line)
            except ValueError:                               # not ours, e.g. a warning of a library
                pass
        code = self.process.wait()
        self.timer.cancel()
        try:
            answer = json.loads((self.folder / "result.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            text = ""
            with contextlib.suppress(OSError):               # the folder of a cancelled job may be gone
                text = (self.folder / "fault.txt").read_text(encoding="utf-8", errors="replace").strip()
            answer = dict(code="crashed", error=f"phép tính bị ngắt giữa chừng (mã {code}), không có kết quả. {text[-300:]}".strip())
        with _one:
            if self.state == "running":
                self.state, self.answer, self.ended = "done" if "result" in answer else "failed", answer, time.monotonic()

    def told(self):
        d = dict(id=self.id, state=self.state, seconds=round((self.ended or time.monotonic()) - self.began, 1), **self.progress, **{k: v for k, v in self.answer.items() if k != "result"})
        if d.get("code") == "wall_too_coarse" and not self.typed and "h" in d:           # its text ends with "or leave it empty", and it was empty
            got = float((re.search(r"chỉ được ([\d,]+) ô", d["error"]) or ["", "3,6"])[1].replace(",", "."))       # cubes through the wall; a little finer than what gives WALL of them
            n = f"{0.97 * d['h'] * got / stress.WALL:.3f}".replace(".", ",")
            d["error"] = d["error"].split(": đặt cỡ ô")[0] + f". Cỡ ô máy tự chọn chưa đủ nhỏ: gõ {n} vào Cỡ ô rồi tính lại. Ô nhỏ hơn thì lâu hơn, quá {SECONDS:.0f} giây thì phép tính dừng."
        if self.state == "done":
            d["result"] = {**self.answer["result"], **self.about}
            if self.about["other_material"]:                 # the limit is that of the resin
                d["result"]["verdict"] = "unclear"
        return d


def get_defaults(app, req):
    return dict(material=stress.RESIN, limit_pct=stress.STRAIN_LIMIT, seconds=SECONDS)


def post_job(app, req):
    d = req.json()
    if not isinstance(name := d.get("part"), str):
        raise ApiError(400, "thiếu tên mảnh")
    ask = {k: d[k] for k in ("E", "nu", "fixed", "load", "move", "h") if d.get(k) is not None}
    try:
        stress.question(ask.get("E", stress.RESIN["E"]), ask.get("nu", stress.RESIN["nu"]), *(ask.get(k) for k in ("fixed", "load", "move", "h")))
    except stress.StressError as e:
        raise ApiError(400, vi(str(e))) from None
    m = app.model
    if name not in m.parts:
        raise ApiError(404, f"không có mảnh {name}")
    p = m.parts[name]
    if not p.testable:
        raise ApiError(409, f"không tính được mảnh {name}: {vi(p.problem)}")
    material = {**stress.RESIN, **{k: ask[k] for k in ("E", "nu") if k in ask}}
    with _one:
        old = getattr(app, "stress", None)
        if old and old.state == "running":
            raise ApiError(409, "đang tính một mảnh khác, chờ nó xong hoặc bấm Dừng")
        for f in (m.cache / "stress").glob("*"):             # left behind by servers that have ended
            if time.time() - f.stat().st_mtime > 3600:
                shutil.rmtree(f, ignore_errors=True)
        folder = m.cache / "stress" / uuid.uuid4().hex[:12]
        folder.mkdir(parents=True)
        (folder / "job.json").write_text(json.dumps(dict(sha=p.sha, cache=str(m.cache), question=ask)), encoding="utf-8")
        app.stress = Job(folder, dict(part=name, sha=p.sha, material={**material, "assumed": True, "plan": material == stress.RESIN}, other_material=p.what if load.material(p.what) == "bought" else ""), "h" in ask)
        if old:                                              # only the last answer is kept
            shutil.rmtree(old.folder, ignore_errors=True)
        return dict(id=app.stress.id)


def _job(app, req):
    j = getattr(app, "stress", None)
    if not j or j.id != req.args["id"]:
        raise ApiError(404, "không có phép tính này, hoặc đã có phép tính mới hơn")
    return j


def get_job(app, req):
    return _job(app, req).told()


def get_field(app, req):
    j = _job(app, req)
    if j.state != "done":
        raise ApiError(409, "chưa có kết quả")
    return Reply((j.folder / "field.bin").read_bytes())


def delete_job(app, req):
    j = _job(app, req)
    j.stop("cancelled", dict(error="đã dừng, không có kết quả"))
    return dict(state=j.state)


ROUTES = [("GET", "/api/stress", get_defaults), ("POST", "/api/stress", post_job), ("GET", "/api/stress/<id>", get_job), ("GET", "/api/stress/<id>/field", get_field), ("DELETE", "/api/stress/<id>", delete_job)]
