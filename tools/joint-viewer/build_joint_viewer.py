"""Build a self-contained joint direction viewer (single HTML, no external library).

Reads the newest files straight from the submodule remotes (no checkout change):
  humanoid-controller origin/arti-h1 : config/arti_h1/robot.urdf, robot yaml, motor.yaml
  humanoid-sim        origin/arti-h1 : assets/meshes/arti_h1/*.STL (the URDF mesh paths point there)
Meshes are simplified by vertex clustering and embedded as base64.

Usage: python build_joint_viewer.py            (run `git fetch origin` in both submodules first)
       python build_joint_viewer.py --controller-dir <checkout>   (read the controller files from a working tree)
"""
import base64, io, json, re, struct, subprocess, sys
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
WS = HERE.parent.parent
REF = "origin/arti-h1"
CTRL = WS / "humanoid-controller"
SIM = WS / "humanoid-sim"
MESH_DIR = "source/humanoid_sim/humanoid_sim/assets/meshes/arti_h1/"
TARGET_TRIS = {"pelvis": 40000, "hip": 22000, "shin": 16000, "foot": 14000}
DEFAULT_TRIS = 9000
ROBOT_YAML_OLD_SUFFIX = ("".join(chr(c) for c in (111, 108, 97, 102)),)  # old file name suffix, before robot.yaml


CTRL_DIR = None  # set by --controller-dir: read controller files from this working tree instead of REF


def git_show(repo, path):
    if repo == CTRL and CTRL_DIR is not None:
        return (CTRL_DIR / path).read_bytes()
    return subprocess.run(["git", "-C", str(repo), "show", f"{REF}:{path}"], check=True, capture_output=True).stdout


def git_rev(repo):
    if repo == CTRL and CTRL_DIR is not None:
        d = subprocess.run(["git", "-C", str(CTRL_DIR), "status", "--porcelain"], capture_output=True, text=True).stdout
        b = subprocess.run(["git", "-C", str(CTRL_DIR), "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True).stdout.strip()
        h = subprocess.run(["git", "-C", str(CTRL_DIR), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
        return f"{h} (branch {b}{', uncommitted changes' if d.strip() else ''})"
    return subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", REF], check=True,
                          capture_output=True, text=True).stdout.strip()


def load_stl(data):
    n = struct.unpack_from("<I", data, 80)[0]
    if 84 + 50 * n != len(data):
        raise ValueError("not a binary STL")
    rec = np.frombuffer(data, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n, offset=84)
    return rec["v"].astype(np.float64)  # (n, 3, 3)


def cluster(tris, cell):
    """Vertex clustering: snap vertices to a grid, drop collapsed triangles."""
    lo = tris.reshape(-1, 3).min(axis=0)
    keys = np.floor((tris.reshape(-1, 3) - lo) / cell).astype(np.int64)
    uniq, inv = np.unique(keys, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    sums = np.zeros((len(uniq), 3))
    np.add.at(sums, inv, tris.reshape(-1, 3))
    verts = sums / np.bincount(inv, minlength=len(uniq))[:, None]
    idx = inv.reshape(-1, 3)
    keep = (idx[:, 0] != idx[:, 1]) & (idx[:, 1] != idx[:, 2]) & (idx[:, 0] != idx[:, 2])
    idx = idx[keep]
    idx = idx[np.unique(np.sort(idx, axis=1), axis=0, return_index=True)[1]]
    used = np.unique(idx)
    remap = np.full(len(verts), -1, dtype=np.int64)
    remap[used] = np.arange(len(used))
    return verts[used], remap[idx]


def simplify(tris, target):
    if len(tris) <= target:
        return cluster(tris, 1e-6)
    lo_c, hi_c = 0.05, 20.0  # mm
    best = None
    for _ in range(14):
        mid = (lo_c * hi_c) ** 0.5
        v, i = cluster(tris, mid)
        if len(i) > target or len(v) > 65535:
            lo_c = mid
        else:
            hi_c, best = mid, (v, i)
    return best


def pack_mesh(verts, idx, scale):
    v = (verts * scale).astype("<f4")
    return {"nv": len(v), "ni": int(idx.size),
            "v": base64.b64encode(v.tobytes()).decode(), "i": base64.b64encode(idx.astype("<u2").tobytes()).decode()}


def parse_urdf(text):
    root = ET.fromstring(text)
    links, joints = {}, []
    for l in root.findall("link"):
        vis = l.find("visual")
        mesh = None
        if vis is not None:
            m = vis.find("geometry/mesh")
            o = vis.find("origin")
            mesh = {"file": m.get("filename"), "scale": [float(x) for x in m.get("scale", "1 1 1").split()],
                    "xyz": [float(x) for x in o.get("xyz").split()], "rpy": [float(x) for x in o.get("rpy").split()]}
        links[l.get("name")] = mesh
    for j in root.findall("joint"):
        o, lim = j.find("origin"), j.find("limit")
        joints.append({"name": j.get("name"), "type": j.get("type"), "parent": j.find("parent").get("link"),
                       "child": j.find("child").get("link"), "xyz": [float(x) for x in o.get("xyz").split()],
                       "rpy": [float(x) for x in o.get("rpy").split()],
                       "axis": [float(x) for x in j.find("axis").get("xyz").split()],
                       "lower": float(lim.get("lower")) if lim is not None else None,
                       "upper": float(lim.get("upper")) if lim is not None else None})
    return links, joints


def parse_robot_yaml(text):
    """Minimal reader (no PyYAML needed): motors name/index, policy.default_pose, policy.jig_pose."""
    names = {}
    for m in re.finditer(r"- name: (\w+)\s*\n\s*index: (\d+)", text.split("sensors:")[0]):
        names[int(m.group(2))] = m.group(1)
    def arr(key):
        return [float(x) for x in re.search(rf"^\s*{key}: \[(.*?)\]", text, re.M).group(1).split(",")]
    return [names[i] for i in sorted(names)], arr("default_pose"), arr("jig_pose")


def parse_motor_yaml(text):
    """Minimal reader: per motor id -> min, max, axis (sign between motor and joint)."""
    out = {}
    for blk in re.split(r"\n\s*- id: ", "\n" + text)[1:]:
        mid = int(re.match(r"(\d+)", blk).group(1))
        mn, mx, ax = (re.search(rf"^\s*{k}:\s*(-?[\d.]+)", blk, re.M) for k in ("min", "max", "axis"))
        if mn and mx and "gear_ratio" in blk.split("motors:")[0]:
            out[mid] = {"min": float(mn.group(1)), "max": float(mx.group(1)), "axis": int(float(ax.group(1)))}
    return out


# ---------- forward kinematics (same maths as the viewer; used for the direction table) ----------
def rpy_mat(r, p, y):
    cr, sr, cp, sp, cy, sy = np.cos(r), np.sin(r), np.cos(p), np.sin(p), np.cos(y), np.sin(y)
    return (np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]]) @ np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
            @ np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]]))


def axis_mat(a, q):
    a = np.asarray(a) / np.linalg.norm(a)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(q) * k + (1 - np.cos(q)) * k @ k


def fk(joints, q):
    T = {"pelvis": (np.eye(3), np.zeros(3))}
    info = {}
    todo = list(joints)
    while todo:
        for j in list(todo):
            if j["parent"] in T:
                R, p = T[j["parent"]]
                Rj, pj = R @ rpy_mat(*j["rpy"]), p + R @ np.array(j["xyz"])
                if j["type"] != "fixed":
                    info[j["name"]] = (pj, Rj @ np.array(j["axis"]))
                    Rj = Rj @ axis_mat(j["axis"], q.get(j["name"], 0.0))
                T[j["child"]] = (Rj, pj)
                todo.remove(j)
    return T, info


def quat_mat(x, y, z, w):
    return np.array([[1 - 2*(y*y + z*z), 2*(x*y - z*w), 2*(x*z + y*w)],
                     [2*(x*y + z*w), 1 - 2*(x*x + z*z), 2*(y*z - x*w)],
                     [2*(x*z - y*w), 2*(y*z + x*w), 1 - 2*(x*x + y*y)]])


def sensor_frames(joints, sim_joints, robot_yaml):
    """Sensor frames relative to a link of the controller URDF.

    Sources: fixed frames of the controller URDF (other than trunk and the sole frames), robot yaml `sensors:`, and
    fixed frames that only the training URDF has (pelvis children shifted by the pelvis height difference, if any).
    """
    def mat16(R, p):
        m = np.eye(4); m[:3, :3] = R; m[:3, 3] = p
        return [round(float(v), 7) + 0.0 for v in m.T.reshape(-1)]
    out = []
    blk = robot_yaml.split("sensors:")[1].split("foots:")[0]
    for m in re.finditer(r"- name: (\w+).*?frame: (\w+).*?translation: \[(.*?)\].*?orientation: \[(.*?)\]", blk, re.S):
        t = [float(x) for x in m.group(3).split(",")]
        out.append({"name": m.group(1), "source": "controller robot yaml", "parent": m.group(2),
                    "xyz": t, "mat": mat16(quat_mat(*[float(x) for x in m.group(4).split(",")]), t)})
    for j in joints:
        if j["type"] == "fixed" and j["child"] not in ("trunk", "left_foot", "right_foot"):
            out.append({"name": j["child"], "source": "controller robot.urdf", "parent": j["child"],
                        "xyz": j["xyz"], "mat": mat16(np.eye(3), np.zeros(3)), "joint_parent": j["parent"]})
    links = {j["child"] for j in joints} | {"pelvis"}
    z = lambda js: next(j for j in js if j["name"] == "left_hip_yaw")["xyz"][2]
    dz = z(joints) - z(sim_joints)
    by_child = {j["child"]: j for j in sim_joints}
    for j in sim_joints:
        if j["type"] != "fixed" or j["child"] in links:
            continue
        R, p, cur = np.eye(3), np.zeros(3), j
        while True:
            Rc = rpy_mat(*cur["rpy"])
            R, p = Rc @ R, Rc @ p + np.array(cur["xyz"])
            if cur["parent"] in links:
                break
            cur = by_child[cur["parent"]]
        if cur["parent"] == "pelvis":
            p[2] += dz
        out.append({"name": j["child"], "source": "training arti_h1.urdf", "parent": cur["parent"],
                    "xyz": [round(float(v), 5) + 0.0 for v in p], "mat": mat16(R, p)})
    # Keep one frame per real sensor, the one its data comes in: drop a body-convention frame that only carries an
    # optical frame (camera_link, camera_color_frame) and a yaml entry that repeats a URDF frame at the same place.
    optical_parents = {j["parent"] for j in joints + sim_joints if j["type"] == "fixed" and "optical" in j["child"]}
    T, _ = fk(joints, {})
    def world(x):
        R, p = T[x["parent"]] if x["parent"] in T else (np.eye(3), np.zeros(3))
        return p + R @ (np.array(x["mat"]).reshape(4, 4).T[:3, 3])
    urdf_pos = [world(x) for x in out if x["source"].endswith("urdf")]
    kept = []
    for x in out:
        if x["name"] in optical_parents:
            continue
        if not x["source"].endswith("urdf") and any(np.linalg.norm(world(x) - q) < 1e-3 for q in urdf_pos):
            continue
        kept.append(x)
    return kept, dz


REF_DIR = "source/humanoid_sim/humanoid_sim/assets/reference/"
WALK_SCALE = 1e-4  # int16 units: rad, m, quaternion component


def walk_reference(joints, rows):
    """Reference walk clips of the training repo: joint angles (absolute, URDF zero), contact, pelvis pose per phase bin.

    Columns kept per bin: q 12 (file joint order), contact 2, pelvis offset xyz 3 (path frame, ground z = 0), quat xyzw 4.
    """
    names = subprocess.run(["git", "-C", str(SIM), "ls-tree", "--name-only", REF, REF_DIR], check=True,
                           capture_output=True, text=True).stdout.split()
    path = next(n for n in names if n.endswith("kb_reference.npz"))
    d = np.load(io.BytesIO(git_show(SIM, path)))
    lay = {k: (int(a), int(b)) for k, a, b in (x.split(":") for x in d["layout"])}
    t = d["walk_table"]
    cols = np.concatenate([t[..., slice(*lay[k])] for k in ("q", "contact", "off", "quat")], axis=-1)
    jn = [str(x) for x in d["joints"]]
    # checks: soles on the ground with this URDF, joint angles inside the motor limits
    lim = {r["name"]: (r["motor_min"], r["motor_max"]) for r in rows}
    over = {}
    for i, n in enumerate(jn):
        lo, hi = float(t[..., i].min()), float(t[..., i].max())
        if lo < lim[n][0] or hi > lim[n][1]:
            over[n] = [round(lo, 4), round(hi, 4), lim[n][0], lim[n][1]]
    zmin = []
    for c in range(0, len(t), 25):
        for f in range(t.shape[1]):
            row = t[c, f]
            T, _ = fk(joints, dict(zip(jn, row[:12])))
            R, p = quat_mat(*row[slice(*lay["quat"])]), row[slice(*lay["off"])]
            zmin.append(min((p + R @ T[f"{s}_foot"][1])[2] for s in ("left", "right")))
    print(f"walk reference {path.split('/')[-1][-16:]}: {len(t)} clips x {t.shape[1]} bins, period {float(d['walk_period'])} s; "
          f"lowest sole z over sampled clips {min(zmin)*1000:.2f} .. {max(zmin)*1000:.2f} mm; "
          f"joints outside motor limits: {over or 'none'}", file=sys.stderr)
    return {"period": float(d["walk_period"]), "clips": int(t.shape[0]), "bins": int(t.shape[1]), "cols": int(cols.shape[-1]),
            "joints": jn, "keys": [[round(float(v), 5) for v in k] for k in d["walk_keys"]], "scale": WALK_SCALE,
            "over_motor_limit": over, "sole_z_mm": [round(min(zmin) * 1000, 3), round(max(zmin) * 1000, 3)],
            "data": base64.b64encode(np.round(cols / WALK_SCALE).astype("<i2").tobytes()).decode()}


def describe(name, axis_w, d_sole, d_len):
    """English description of the + direction from the world axis and the sole displacement (x fwd, y left, z up)."""
    side = name.split("_")[0]
    kind = name[len(side) + 1:]
    ax = "xyz"[int(np.argmax(np.abs(axis_w)))]
    sgn = "+" if axis_w[int(np.argmax(np.abs(axis_w)))] > 0 else "-"
    fb = "forward" if d_sole[0] > 0 else "backward"
    lr = "left" if d_sole[1] > 0 else "right"
    io = "outward" if (d_sole[1] > 0) == (side == "left") else "inward"
    if kind == "hip_yaw":
        turn = "clockwise" if sgn == "-" else "counter-clockwise"
        text = f"leg turns {turn} seen from above"
    elif kind == "hip_roll":
        text = f"leg swings {io} (foot to the {lr})"
    elif kind == "hip_pitch":
        text = f"thigh swings {fb} (foot goes {fb})"
    elif kind == "knee":
        text = f"knee {'straightens, leg gets longer' if d_len > 0 else 'bends, leg gets shorter'} (foot goes {fb})"
    elif kind == "ankle_pitch":
        # rotation about +y world = pitch down of the +x end
        front_down = axis_w[1] > 0
        text = f"front (+x) edge of the foot goes {'down' if front_down else 'up'}"
    else:
        # rotation about +x world = left edge up
        left_up = axis_w[0] > 0
        outer_up = left_up == (side == "left")
        text = f"{'outer' if outer_up else 'inner'} edge of the foot goes up (sole faces {'outward' if outer_up else 'inward'})"
    return f"{sgn}{ax}", text


def main():
    global CTRL_DIR
    if "--controller-dir" in sys.argv:
        CTRL_DIR = Path(sys.argv[sys.argv.index("--controller-dir") + 1]).resolve()
    urdf_text = git_show(CTRL, "config/arti_h1/robot.urdf").decode()
    links, joints = parse_urdf(urdf_text)
    robot_yaml = None
    for name in ("robot.yaml", *sorted(f"robot_{x}.yaml" for x in ROBOT_YAML_OLD_SUFFIX)):
        try:
            robot_yaml = git_show(CTRL, "config/arti_h1/" + name).decode()
            break
        except (subprocess.CalledProcessError, FileNotFoundError):
            continue
    order, default_pose, jig_pose = parse_robot_yaml(robot_yaml)
    _, sim_joints = parse_urdf(git_show(SIM, "source/humanoid_sim/humanoid_sim/assets/models/arti_h1/arti_h1.urdf").decode())
    sensors, pelvis_dz = sensor_frames(joints, sim_joints, robot_yaml)
    motors = parse_motor_yaml(git_show(CTRL, "config/arti_h1/motor.yaml").decode())

    T0, info0 = fk(joints, {})
    rows = []
    for i, name in enumerate(order):
        j = next(x for x in joints if x["name"] == name)
        side = name.split("_")[0]
        T1, _ = fk(joints, {name: 0.2})
        d = T1[f"{side}_foot"][1] - T0[f"{side}_foot"][1]
        hip = info0[f"{side}_hip_pitch"][0]
        d_len = np.linalg.norm(T1[f"{side}_foot"][1] - hip) - np.linalg.norm(T0[f"{side}_foot"][1] - hip)
        ax_label, text = describe(name, info0[name][1], d, d_len)
        m = motors[i + 1]  # motor id = policy index + 1
        rows.append({"name": name, "index": i, "motor_id": i + 1, "lower": j["lower"], "upper": j["upper"],
                     "motor_min": m["min"], "motor_max": m["max"], "motor_axis": m["axis"],
                     "axis_local": j["axis"], "axis_world": [round(float(x), 4) + 0.0 for x in info0[name][1]],
                     "axis_label": ax_label, "plus": text, "d_sole_mm": [round(float(x) * 1000, 1) + 0.0 for x in d],
                     "default": default_pose[i], "jig": jig_pose[i]})

    meshes = {}
    for link, mesh in links.items():
        if mesh is None:
            continue
        fname = mesh["file"].split("/")[-1]
        tris = load_stl(git_show(SIM, MESH_DIR + fname))
        target = next((v for k, v in TARGET_TRIS.items() if fname.lower().replace(".stl", "").endswith(k)), DEFAULT_TRIS)
        v, idx = simplify(tris, target)
        meshes[link] = pack_mesh(v, idx, mesh["scale"][0])
        meshes[link].update({"xyz": mesh["xyz"], "rpy": mesh["rpy"], "file": mesh["file"], "src_tris": len(tris)})
        print(f"{fname:26s} {len(tris):7d} -> {len(idx):6d} tris, {len(v):6d} verts", file=sys.stderr)

    data = {"source": {"controller": git_rev(CTRL), "sim": git_rev(SIM), "ref": REF},
            "joints": joints, "rows": rows, "sensors": sensors, "pelvis_dz": round(pelvis_dz, 5), "walk": walk_reference(joints, rows), "meshes": meshes}
    html = (HERE / "viewer_template.html").read_text(encoding="utf-8").replace("/*__DATA__*/null", json.dumps(data))
    out = HERE / "arti_h1_joint_viewer.html"
    out.write_text(html, encoding="utf-8")
    (HERE / "joint_directions.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size / 1e6:.1f} MB)", file=sys.stderr)
    for x in sensors:
        print(f"sensor {x['name']:28s} {x['source']:28s} parent {x['parent']:16s} xyz {x['xyz']}")
    for r in rows:
        print(f"{r['name']:18s} id{r['motor_id']:2d} axis_w {r['axis_label']} d_sole {r['d_sole_mm']}  + : {r['plus']}")


if __name__ == "__main__":
    main()
