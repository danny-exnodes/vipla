"""GET /api/steps: the replay of the build order, worked out once in the background; every answer says how far it is.

{state: "none" | "running" | "done" | "failed", error, done, total, steps}. A step has the fields of order.replay_step, and
  path      first = mounted, last = out; a straight way is only its two ends. None: not in the file, or not worked out yet (ready false)
  present   parts that stand there while the step is done, without the moved ones
  pose      joint angles of the step, {} = straight
  state     "clear", "known" = a small snag that the build order itself records, "snag", "untested"; the same split as in the report of wb.py check
  forgotten what 'left_out' of the replay holds above checks.SNAG: {solid the step's own 'against' does not name although it stands there: overlap, mm3}
  why       note in Vietnamese"""
import hashlib
import json
import os
import pathlib
import threading
import weakref
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait

import numpy as np

from . import checks, order
from .escape import load
from .model import not_placed
from .pairs import low_priority
from .server import order_fault
from .vi import fault, vi

WORKERS = 3
CODE = hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()
JOBS, GUARD = weakref.WeakKeyDictionary(), threading.Lock()  # app -> Replay


class Changed(Exception):
    pass


def shorten(path):
    """The two ends of a straight way with even places, any other path as it is."""
    P = np.asarray(path, float)
    t = np.linspace(0, 1, len(P))[:, None, None]
    return P[[0, -1]] if len(P) > 2 and np.abs(P[0] * (1 - t) + P[-1] * t - P).max() < 1e-9 else P


def fingerprint(model):
    """Everything the result depends on."""
    d = [model.order, model.kin, [[n, p.sha, p.body, p.copies] for n, p in model.parts.items()], order._version(), CODE]
    return hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()


def one(job, print_):
    """In a worker: the model is read from the folder again, so make sure it is still the same."""
    src, shas, i = job
    m = load(src, shas)
    if fingerprint(m) != print_:
        raise Changed
    return plain(order.replay_step(m, i))


def plain(r):
    return {**r, "path": None if r["path"] is None else shorten(r["path"]).tolist(), "ready": True}


def state_of(r):
    """The rule of checks.assembly for one step of the replay."""
    known = r["recorded_mm3"] if r["recorded_ok"] is False else None
    if r["ok"] is None:
        return "untested"
    if r["ok"] is False:
        return "known" if known is not None and r["worst_mm3"] <= min(checks.SNAG, known * 1.02 + 0.01) else "snag"
    return "clear" if known is None else "known" if known <= checks.SNAG else "snag"


def outline(model):
    """What is known without calculating."""
    rows, S = [], model.order["order"]
    joints = {n for n in ((model.kin or {}).get("limits_deg") or {})}
    skip = not_placed(model.order)
    for i, s in enumerate(S):
        there = s.get("against") or order.listed(s, model.parts) or order._standing(S, i, model.parts)[0]
        left = {n.removeprefix("R_") if n not in model.parts else n for n in there}
        rows.append(dict(step=s["step"], group=s.get("group", ""), parts=s["parts"], ok=None, path=None, note="", why="", state="untested", ready=False,
                         present=sorted(n for n in left if n in model.parts and n not in skip and n not in s["parts"]),
                         pose={j: v for j, v in (s.get("pose_deg") or {}).items() if v and (j in joints or j[:2] in ("L.", "R.") and j[2:] in joints)}))
    return rows


class Replay:
    def __init__(self, model, jobs=WORKERS):
        self.model, self.key, self.workers = model, fingerprint(model), min(WORKERS, jobs)
        self.steps, self.state, self.error, self.done, self.stop = outline(model), "running", "", 0, False
        self.told = False                                    # the page has been given the failure; its next question starts anew
        self.file = model.cache / "steps" / f"{self.key}.json"
        threading.Thread(target=self.run, daemon=True).start()

    def put(self, i, r):
        self.steps[i] = {**self.steps[i], **r, "state": state_of(r), "why": vi(r["note"]), "forgotten": {n: v for n, v in r["left_out"].items() if v > checks.SNAG}}
        self.done += 1

    def run(self):
        try:
            if not self.remembered():
                self.calculate()
                self.keep()
            self.state = "done"
        except Changed:
            self.state, self.error = "failed", "Thư mục cụm vừa đổi so với hình đang xem. Bấm Nạp lại."
        except Exception as e:                               # shown on the page
            self.state, self.error = "failed", f"Không thử được đường lắp: {fault(e)}. Mở lại bảng này để thử lần nữa."

    def remembered(self):
        try:
            rows = json.loads(self.file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
        if len(rows) != len(self.steps):
            return False
        for i, r in enumerate(rows):
            self.put(i, r)
        return True

    def calculate(self):
        todo, running = iter(range(len(self.steps))), {}
        with ProcessPoolExecutor(min(self.workers, max(1, len(self.steps))), initializer=low_priority) as pool:
            try:
                while not self.stop:
                    while len(running) < 2 * self.workers and (i := next(todo, None)) is not None:      # few at a time, so that stopping does not wait for all
                        running[pool.submit(one, order.job(self.model, i), self.key)] = i
                    if not running:
                        return
                    for f in wait(running, return_when=FIRST_COMPLETED).done:
                        self.put(running.pop(f), f.result())
            finally:
                pool.shutdown(wait=False, cancel_futures=True)
        raise Changed

    def keep(self):
        self.file.parent.mkdir(parents=True, exist_ok=True)
        rows = [{k: v for k, v in s.items() if k not in ("present", "pose", "state", "why", "forgotten")} for s in self.steps]
        tmp = self.file.with_suffix(f".{os.getpid()}-{threading.get_ident()}.tmp")
        tmp.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
        try:
            os.replace(tmp, self.file)
        except PermissionError:                              # another server is reading the same result
            tmp.unlink()


def get_steps(app, req):
    m = app.model
    if fault := order_fault(m.order):
        return dict(state="none", error=fault, done=0, total=0, steps=[])
    if not (m.order or {}).get("order"):
        return dict(state="none", error="Thư mục thiếu build-order.json, hoặc file đó không có bước nào.", done=0, total=0, steps=[])
    with GUARD:
        r = JOBS.get(app)
        if r is None or r.model is not m or r.told:          # a reload makes a new model; the same content is found in the cache
            if r:
                r.stop = True
            r = JOBS[app] = Replay(m, app.engine.jobs)
        r.told = r.state == "failed"
    if req.query.get("brief"):                               # for the progress line: without the steps
        return dict(state=r.state, error=r.error, done=r.done, total=len(r.steps), steps=[])
    return dict(state=r.state, error=r.error, done=r.done, total=len(r.steps), steps=list(r.steps))


ROUTES = [("GET", "/api/steps", get_steps)]
