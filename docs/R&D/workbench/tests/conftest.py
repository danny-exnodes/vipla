import http.client
import importlib.util
import json
import pathlib
import sys

import manifold3d as mf
import numpy as np
import pytest

sys.dont_write_bytecode = True                               # the old folders are read-only
HERE = pathlib.Path(__file__).resolve().parent
RD = HERE.parent.parent                                      # docs/R&D
FIXTURES = HERE / "fixtures"
sys.path.insert(0, str(HERE.parent))

from wb.kin import Mechanism  # noqa: E402
from wb.model import Model  # noqa: E402

STL = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])


def write_stl(path, tri):
    """tri: n x 3 x 3 corner coordinates."""
    a = np.zeros(len(tri), STL)
    a["v"] = tri
    pathlib.Path(path).write_bytes(bytes(80) + np.uint32(len(a)).tobytes() + a.tobytes())


def cube_triangles(size=10.0):
    m = mf.Manifold.cube([size] * 3).to_mesh()
    return np.asarray(m.vert_properties)[:, :3][np.asarray(m.tri_verts)]


def make_folder(tmp_path, holes=False):
    """Smallest folder: manifest.json and one 10 mm cube, open if holes. No kinematics, no build order."""
    root = pathlib.Path(tmp_path)
    (root / "stl").mkdir(parents=True, exist_ok=True)
    write_stl(root / "stl/cube.stl", cube_triangles()[1 if holes else 0:])
    part = dict(file="cube.stl", name="cube", colour="white", link="box", kind="frame", module="test", what="test cube", copies=1, watertight=not holes)
    (root / "manifest.json").write_text(json.dumps(dict(parts=[part])), encoding="utf-8")
    return root


@pytest.fixture(scope="session")
def lower_root():
    """The lower body as it was on 23 Dec 2026 18:51: 133 parts. All known numbers in the tests belong to that state; the live folder lower-body/out was rebuilt at 21:17 with other parts.
    The copy is 100 MB, so it lies in the git-ignored cache. If it is missing, put a lower-body/out with these 133 parts there."""
    root = HERE.parents[3] / "env/cache/workbench/reference/lower-body-2026-12-23-1851/out"
    if not (root / "manifest.json").exists():
        pytest.fail(f"reference module missing: {root}")
    return root


@pytest.fixture(scope="session")
def lower(lower_root):
    return Model.load(lower_root)


@pytest.fixture(scope="session")
def mech(lower_root):
    return Mechanism(json.loads((lower_root / "kinematics.json").read_text(encoding="utf-8")))


@pytest.fixture(scope="session")
def old_sim(lower_root):
    """The old simulator of the left leg, on the same kinematics.json."""
    spec = importlib.util.spec_from_file_location("old_leg_sim", RD / "leg-snap/motion/sim.py")
    sim = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sim)
    return sim.Mechanism(json.loads((lower_root / "kinematics.json").read_text(encoding="utf-8")))


class Site:
    """A running server and a small client. site.app is the App the handlers get: use site.app.lock around its engine."""
    def __init__(self, server):
        self.server, self.app, self.port = server, server.app, server.server_port
        self.url = f"http://127.0.0.1:{self.port}"

    def ask(self, method, path, body=None, headers=None):
        """-> (status, headers, bytes). The path goes out exactly as written."""
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=300)
        try:
            data = body if body is None or isinstance(body, bytes) else json.dumps(body).encode()
            c.request(method, path, data, headers or {})
            r = c.getresponse()
            return r.status, dict(r.getheaders()), r.read()
        finally:
            c.close()

    def json(self, method, path, body=None, status=200):
        got, _, data = self.ask(method, path, body)
        assert got == status, data[:500]
        return json.loads(data)

    def get(self, path, status=200):
        return self.json("GET", path, None, status)

    def post(self, path, body=None, status=200):
        return self.json("POST", path, body or {}, status)


@pytest.fixture(scope="session")
def serve():
    """serve(folder) -> Site on a free port, one server per folder, all stopped at the end. serve(folder, fresh=True) starts another one."""
    from wb import server
    running = {}

    def start(folder, fresh=False, **more):
        key = (str(folder), len(running) if fresh else None)
        if key not in running:
            running[key] = Site(server.start(folder, port=0, jobs=2, **more))
        return running[key]

    yield start
    for s in running.values():
        s.server.stop()


@pytest.fixture(scope="session")
def site(serve, lower_root):
    """The server with the lower body open."""
    return serve(lower_root)
