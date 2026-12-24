"""Strength of one part for the page. The calculation runs in a process of its own (stress.main): the page can follow it, cancel it, and it is stopped after SECONDS.

    GET /api/stress              material of the plan, limits
    POST /api/stress             {"part", "fixed", "load" or "move", "E", "nu", "h"}, see stress.solve; points in the saved coordinates of the part -> {"id"}
    GET /api/stress/<id>         {"state": running | done | failed | cancelled, "phase", "iteration", "cells", "seconds", "result" or "code" and "error"}
    GET /api/stress/<id>/field   uint32 vertices, uint32 triangles, float32 x y z, uint32 corners, float32 strain in % at every vertex
    DELETE /api/stress/<id>      cancel"""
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

from . import stress
from .server import ApiError, Reply
from .vi import vi

SECONDS = 120.0                                              # longest calculation
NOT_RESIN = re.compile(r"\b(steel|brass|metal|bought)\b", re.IGNORECASE)      # words of manifest.json for parts that are not printed
_one = threading.Lock()


class Job:
    def __init__(self, folder, about):
        self.id, self.folder, self.about, self.state, self.progress, self.answer = folder.name, folder, about, "running", {}, {}
        self.began, self.ended = time.monotonic(), None
        threads = dict.fromkeys(("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"), "1")                   # the products are small: a second thread mostly waits, worst on a busy machine
        low = dict(creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW) if sys.platform == "win32" else dict(preexec_fn=lambda: os.nice(5))
        with open(folder / "fault.txt", "wb") as fault:
            self.process = subprocess.Popen([sys.executable, "-m", "wb.stress", str(folder)], cwd=pathlib.Path(__file__).resolve().parents[1], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=fault,
                                            env={**os.environ, **threads, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}, **low)
        self.timer = threading.Timer(SECONDS, self.stop, ("failed", dict(code="too_long", error=f"phép tính chạy quá {SECONDS:g} giây nên đã dừng, không có kết quả. Máy đang bận thì thử lại sau; nếu không, đặt cỡ ô lớn hơn, hoặc mảnh này quá lớn cho phép tính.")))
        self.timer.daemon = True
        self.timer.start()
        threading.Thread(target=self.follow, daemon=True).start()

    def stop(self, state, answer):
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
            text = (self.folder / "fault.txt").read_text(encoding="utf-8", errors="replace").strip()
            answer = dict(code="crashed", error=f"phép tính bị ngắt giữa chừng (mã {code}), không có kết quả. {text[-300:]}".strip())
        with _one:
            if self.state == "running":
                self.state, self.answer, self.ended = "done" if "result" in answer else "failed", answer, time.monotonic()

    def told(self):
        d = dict(id=self.id, state=self.state, seconds=round((self.ended or time.monotonic()) - self.began, 1), **self.progress, **{k: v for k, v in self.answer.items() if k != "result"})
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
        raise ApiError(400, str(e)) from None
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
        app.stress = Job(folder, dict(part=name, sha=p.sha, material={**material, "assumed": True, "plan": material == stress.RESIN}, other_material=p.what if NOT_RESIN.search(p.what) and "resin" not in p.what else ""))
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
