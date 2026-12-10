# -*- coding: utf-8 -*-
# =============================================================================
#  CÂY THÔNG ƯỚC NGUYỆN  -  Blender 4.2+ (bpy)
#  Cảnh Giáng sinh bán chân thực cho website (Three.js / glTF 2.0 / GLB)
#
#  Cách dùng: Scripting -> New -> dán toàn bộ -> Alt + P
#  - Không cần add-on hay thư viện ngoài (chỉ dùng bpy, mathutils, thư viện chuẩn).
#  - Không xóa cảnh của bạn: script tạo một Scene mới "WishTree_Scene".
#    Chỉ cảnh do chính script này tạo ra (đánh dấu wt_generated) mới bị dọn khi chạy lại.
#  - Toàn bộ hình học tạo bằng toán học, không tải tài nguyên ngoài.
# =============================================================================
import bpy
import math
import os
import random
import time
from functools import lru_cache
from mathutils import Vector, Matrix, noise

# =============================================================================
#  CẤU HÌNH NGƯỜI DÙNG
# =============================================================================
QUALITY = "ULTRA"            # "ULTRA" | "HIGH" | "MEDIUM"
TIME_OF_DAY = "NIGHT"        # "DAY" | "DUSK" | "NIGHT"
RENDER_ENGINE = "EEVEE"      # "EEVEE" | "CYCLES"
EXPORT_GLB = True            # Xuất GLB sau khi dựng
EXPORT_ALL_QUALITIES = False # True: xuất cả 3 bản Ultra/High/Medium (mất thêm thời gian)
EXPORT_DIR = ""              # Rỗng = cạnh file .blend (nếu đã lưu) hoặc thư mục Home
EXPORT_LIGHTS = False        # True: xuất đèn (KHR_lights_punctual)
USE_DRACO = False            # True: nén Draco (Three.js cần DRACOLoader)
RANDOM_SEED = 2026
SCENE_NAME = "WishTree_Scene"
GEN_TAG = "wt_generated"

# Kích thước thế giới (đơn vị: mét)
TREE_H = 13.0
TREE_BASE = 1.3
TREE_R = 4.8
TRACK_R = 9.0
GROUND_R = 64.0

QUALITY_PRESETS = {
    "ULTRA": dict(
        tiers=16, br_min=10, br_max=16, twigs=7, needles=12, nlen=0.34, nw=0.055,
        card=True, trunk_seg=14, br_seg=5, caps=2, snow_u=6, orn_seg=20,
        n_orn=70, n_wish=36, n_deco=18, strings=2, string_pts=156, bulb_seg=8,
        forest_near=40, forest_far=60, forest_tiers=7, forest_seg=8, houses=8,
        logs=True, icicles=True, clouds=16, puffs=8, stars=260, flakes=900,
        ground_seg=128, ground_rings=46, mtn_seg=160, mtn_rings=20, track_seg=120,
        lamps=8, lamp_lights=8, gifts=12, candy=8, minitrees=4, fence_step=0.9,
        round_seg=16),
    "HIGH": dict(
        tiers=14, br_min=8, br_max=13, twigs=5, needles=9, nlen=0.40, nw=0.07,
        card=True, trunk_seg=10, br_seg=4, caps=2, snow_u=5, orn_seg=14,
        n_orn=48, n_wish=28, n_deco=12, strings=2, string_pts=112, bulb_seg=6,
        forest_near=28, forest_far=44, forest_tiers=6, forest_seg=7, houses=7,
        logs=True, icicles=False, clouds=12, puffs=6, stars=160, flakes=520,
        ground_seg=96, ground_rings=36, mtn_seg=120, mtn_rings=16, track_seg=96,
        lamps=7, lamp_lights=5, gifts=9, candy=6, minitrees=3, fence_step=1.1,
        round_seg=14),
    "MEDIUM": dict(
        tiers=11, br_min=7, br_max=10, twigs=3, needles=6, nlen=0.50, nw=0.10,
        card=True, trunk_seg=8, br_seg=3, caps=1, snow_u=5, orn_seg=10,
        n_orn=28, n_wish=20, n_deco=8, strings=1, string_pts=80, bulb_seg=6,
        forest_near=18, forest_far=26, forest_tiers=5, forest_seg=5, houses=6,
        logs=False, icicles=False, clouds=8, puffs=5, stars=80, flakes=260,
        ground_seg=64, ground_rings=24, mtn_seg=80, mtn_rings=12, track_seg=64,
        lamps=6, lamp_lights=3, gifts=6, candy=4, minitrees=2, fence_step=1.3,
        round_seg=12),
}

# Thông số ánh sáng theo thời điểm trong ngày
TIME_PRESETS = {
    "DAY": dict(elev=42.0, azim=235.0, sun_col=(1.0, 0.95, 0.85), sun_e=3.2,
                moon_e=0.0, world=1.0, fog=0.0025, exposure=0.0,
                window=0.6, lamp=0.4, bulb=1.5, star=3.0, moon=0.3,
                stars_a=0.0, halo_a=0.0, glow_a=0.0,
                tree_e=0.0, star_e=0.0, lamp_e=0.0),
    "DUSK": dict(elev=3.5, azim=250.0, sun_col=(1.0, 0.52, 0.28), sun_e=2.2,
                 moon_e=0.35, world=0.9, fog=0.006, exposure=0.3,
                 window=6.0, lamp=7.0, bulb=7.0, star=9.0, moon=1.5,
                 stars_a=0.35, halo_a=0.06, glow_a=0.08,
                 tree_e=260.0, star_e=300.0, lamp_e=60.0),
    "NIGHT": dict(elev=-14.0, azim=250.0, sun_col=(1.0, 0.6, 0.4), sun_e=0.0,
                  moon_e=1.6, world=0.55, fog=0.009, exposure=0.6,
                  window=12.0, lamp=14.0, bulb=16.0, star=28.0, moon=4.0,
                  stars_a=1.0, halo_a=0.12, glow_a=0.16,
                  tree_e=650.0, star_e=900.0, lamp_e=140.0),
}

# =============================================================================
#  TRẠNG THÁI TOÀN CỤC
# =============================================================================
G = {}
M = {}
STATS = {"tris": 0, "objects": 0}


def reset_state():
    G.clear()
    M.clear()
    STATS["tris"] = 0
    STATS["objects"] = 0
    G["smoke"] = []
    G["lamp_pos"] = []
    G["house_angles"] = []
    G["orn_templates"] = {}


# =============================================================================
#  TIỆN ÍCH TOÁN HỌC
# =============================================================================
def clamp(v, lo=0.0, hi=1.0):
    if v < lo:
        return lo
    if v > hi:
        return hi
    return v


def lerp(a, b, t):
    return a + (b - a) * t


def smooth01(t):
    t = clamp(t)
    return t * t * (3.0 - 2.0 * t)


def fbm(x, y, z, octaves=4):
    amp = 1.0
    freq = 1.0
    total = 0.0
    norm = 0.0
    for _ in range(octaves):
        total += noise.noise(Vector((x * freq, y * freq, z * freq))) * amp
        norm += amp
        amp *= 0.5
        freq *= 2.0
    return total / norm


def dir_from(elev_deg, az_deg, dist=1.0):
    e = math.radians(elev_deg)
    a = math.radians(az_deg)
    return Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))) * dist


def try_set(obj, attr, value):
    try:
        setattr(obj, attr, value)
        return True
    except Exception:
        return False


MOON_POS = dir_from(30.0, 125.0, 150.0)


def ground_h(x, y):
    r = math.hypot(x, y)
    t = smooth01((r - 14.0) / 24.0)
    small = noise.noise(Vector((x * 0.25, y * 0.25, 0.5))) * 0.04
    big = fbm(x * 0.035, y * 0.035, 2.0, 3) * 0.5 + 0.5
    return small + t * (0.6 + 4.2 * big)


def tree_radius_at(z):
    t = clamp((z - TREE_BASE) / (TREE_H - 0.4 - TREE_BASE))
    return TREE_R * (1.0 - t) ** 0.95 + 0.22 * (1.0 - t) + 0.12


# =============================================================================
#  HÌNH NGUYÊN THỦY (tạo bằng toán học, có cache)
# =============================================================================
@lru_cache(maxsize=None)
def prim_cyl(seg, ratio, cap_b, cap_t):
    """Trụ/nón cụt: bán kính 1 ở z=0, bán kính 'ratio' ở z=1."""
    verts = []
    faces = []
    for i in range(seg):
        a = 2.0 * math.pi * i / seg
        verts.append((math.cos(a), math.sin(a), 0.0))
    if ratio > 1e-4:
        for i in range(seg):
            a = 2.0 * math.pi * i / seg
            verts.append((math.cos(a) * ratio, math.sin(a) * ratio, 1.0))
        for i in range(seg):
            j = (i + 1) % seg
            faces.append((i, j, seg + j, seg + i))
        if cap_t:
            faces.append(tuple(range(seg, 2 * seg)))
    else:
        verts.append((0.0, 0.0, 1.0))
        for i in range(seg):
            faces.append((i, (i + 1) % seg, seg))
    if cap_b:
        faces.append(tuple(range(seg - 1, -1, -1)))
    return tuple(verts), tuple(faces)


@lru_cache(maxsize=None)
def prim_sphere(seg, rings):
    verts = [(0.0, 0.0, 1.0)]
    for r in range(1, rings):
        phi = math.pi * r / rings
        sp = math.sin(phi)
        cp = math.cos(phi)
        for i in range(seg):
            a = 2.0 * math.pi * i / seg
            verts.append((sp * math.cos(a), sp * math.sin(a), cp))
    verts.append((0.0, 0.0, -1.0))
    bottom = len(verts) - 1
    faces = []
    for i in range(seg):
        faces.append((0, 1 + i, 1 + (i + 1) % seg))
    for r in range(rings - 2):
        s0 = 1 + r * seg
        s1 = s0 + seg
        for i in range(seg):
            j = (i + 1) % seg
            faces.append((s0 + i, s1 + i, s1 + j, s0 + j))
    last = 1 + (rings - 2) * seg
    for i in range(seg):
        faces.append((bottom, last + (i + 1) % seg, last + i))
    return tuple(verts), tuple(faces)


@lru_cache(maxsize=None)
def prim_torus(seg, seg2, ratio):
    verts = []
    faces = []
    for i in range(seg):
        th = 2.0 * math.pi * i / seg
        for j in range(seg2):
            ph = 2.0 * math.pi * j / seg2
            rr = 1.0 + ratio * math.cos(ph)
            verts.append((rr * math.cos(th), rr * math.sin(th), ratio * math.sin(ph)))
    for i in range(seg):
        i2 = (i + 1) % seg
        for j in range(seg2):
            j2 = (j + 1) % seg2
            faces.append((i * seg2 + j, i2 * seg2 + j, i2 * seg2 + j2, i * seg2 + j2))
    return tuple(verts), tuple(faces)


PRIM_BOX = (
    ((-0.5, -0.5, -0.5), (0.5, -0.5, -0.5), (0.5, 0.5, -0.5), (-0.5, 0.5, -0.5),
     (-0.5, -0.5, 0.5), (0.5, -0.5, 0.5), (0.5, 0.5, 0.5), (-0.5, 0.5, 0.5)),
    ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)),
)

# Lăng trụ tam giác (đầu hồi mái): dọc trục X dài 1, đáy Y rộng 1, cao Z = 1
PRIM_PRISM = (
    ((-0.5, -0.5, 0.0), (-0.5, 0.5, 0.0), (-0.5, 0.0, 1.0),
     (0.5, -0.5, 0.0), (0.5, 0.5, 0.0), (0.5, 0.0, 1.0)),
    ((1, 0, 2), (3, 4, 5), (0, 1, 4, 3), (3, 5, 2, 0), (1, 2, 5, 4)),
)


def xform(loc, rot=None, scale=(1.0, 1.0, 1.0)):
    m = Matrix.Translation(loc)
    if rot is not None:
        m = m @ rot
    return m @ Matrix.Diagonal(Vector((scale[0], scale[1], scale[2], 1.0)))


# =============================================================================
#  MeshBuilder: gom nhiều hình thành một mesh (giảm draw call)
# =============================================================================
class MeshBuilder(object):
    def __init__(self):
        self.verts = []
        self.faces = []
        self.fmat = []
        self.mats = []
        self._mi_map = {}
        self.base = Matrix.Identity(4)
        self.ident = True
        self._stack = []

    def _mi(self, mat):
        key = mat.name
        idx = self._mi_map.get(key)
        if idx is None:
            idx = len(self.mats)
            self.mats.append(mat)
            self._mi_map[key] = idx
        return idx

    def set_base(self, m):
        self.base = m.copy()
        self.ident = False

    def push(self, m):
        self._stack.append((self.base, self.ident))
        self.base = self.base @ m
        self.ident = False

    def pop(self):
        self.base, self.ident = self._stack.pop()

    def vert(self, p):
        if self.ident:
            self.verts.append((float(p[0]), float(p[1]), float(p[2])))
        else:
            q = self.base @ Vector((p[0], p[1], p[2]))
            self.verts.append((q.x, q.y, q.z))
        return len(self.verts) - 1

    def face(self, ids, mat):
        self.faces.append(tuple(ids))
        self.fmat.append(self._mi(mat))

    def tri(self, a, b, c, mat):
        self.face((self.vert(a), self.vert(b), self.vert(c)), mat)

    def quad(self, a, b, c, d, mat):
        self.face((self.vert(a), self.vert(b), self.vert(c), self.vert(d)), mat)

    def poly(self, pts, mat):
        self.face([self.vert(p) for p in pts], mat)

    def add(self, prim, matrix, mat):
        verts, faces = prim
        m = self.base @ matrix
        off = len(self.verts)
        mi = self._mi(mat)
        for v in verts:
            q = m @ Vector(v)
            self.verts.append((q.x, q.y, q.z))
        for f in faces:
            self.faces.append(tuple(off + i for i in f))
        self.fmat.extend([mi] * len(faces))

    def box(self, c, size, mat, rz=0.0, rot=None):
        r = rot
        if r is None and rz:
            r = Matrix.Rotation(rz, 4, 'Z')
        self.add(PRIM_BOX, xform(c, r, size), mat)

    def sphere(self, c, rad, mat, seg=8, rings=6, scale=(1.0, 1.0, 1.0), rot=None):
        s = (rad * scale[0], rad * scale[1], rad * scale[2])
        self.add(prim_sphere(seg, max(2, rings)), xform(c, rot, s), mat)

    def cyl(self, p0, p1, r0, r1, mat, seg=8, caps=True):
        p0 = Vector(p0)
        p1 = Vector(p1)
        d = p1 - p0
        length = d.length
        if length < 1e-6 or r0 < 1e-6:
            return
        rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        ratio = round(r1 / r0, 4)
        self.add(prim_cyl(seg, ratio, caps, caps), xform(p0, rot, (r0, r0, length)), mat)

    def torus(self, c, big_r, small_r, mat, seg=20, seg2=8, rot=None):
        self.add(prim_torus(seg, seg2, round(small_r / big_r, 4)),
                 xform(c, rot, (big_r, big_r, big_r)), mat)

    def prism(self, c, length, span, height, mat, rot=None):
        self.add(PRIM_PRISM, xform(c, rot, (length, span, height)), mat)

    def extrude_xz(self, pts, y0, y1, mat):
        """Đùn đa giác lồi (CCW trong mặt phẳng XZ) từ y0 đến y1."""
        n = len(pts)
        mi = self._mi(mat)
        f = [self.vert((x, y0, z)) for (x, z) in pts]
        bk = [self.vert((x, y1, z)) for (x, z) in pts]
        self.faces.append(tuple(f))
        self.fmat.append(mi)
        self.faces.append(tuple(reversed(bk)))
        self.fmat.append(mi)
        for i in range(n):
            j = (i + 1) % n
            self.faces.append((f[i], bk[i], bk[j], f[j]))
            self.fmat.append(mi)

    def tube(self, pts, radii, mat, seg=6, cap_start=True, cap_end=True):
        pts = [Vector(p) for p in pts]
        n = len(pts)
        if n < 2:
            return
        mi = self._mi(mat)
        tans = []
        for i in range(n):
            if i == 0:
                t = pts[1] - pts[0]
            elif i == n - 1:
                t = pts[n - 1] - pts[n - 2]
            else:
                t = pts[i + 1] - pts[i - 1]
            if t.length < 1e-9:
                t = Vector((0.0, 0.0, 1.0))
            tans.append(t.normalized())
        ref = Vector((0.0, 0.0, 1.0)) if abs(tans[0].z) < 0.9 else Vector((1.0, 0.0, 0.0))
        nrm = tans[0].cross(ref).normalized()
        rings = []
        for i in range(n):
            t = tans[i]
            nrm = nrm - t * nrm.dot(t)
            if nrm.length < 1e-6:
                alt = Vector((0.0, 1.0, 0.0)) if abs(t.y) < 0.9 else Vector((1.0, 0.0, 0.0))
                nrm = t.cross(alt)
            nrm = nrm.normalized()
            bn = t.cross(nrm)
            rad = max(radii[i], 0.003)
            ring = []
            for k in range(seg):
                a = 2.0 * math.pi * k / seg
                ring.append(self.vert(pts[i] + (nrm * math.cos(a) + bn * math.sin(a)) * rad))
            rings.append(ring)
        for i in range(n - 1):
            A = rings[i]
            B = rings[i + 1]
            for k in range(seg):
                k2 = (k + 1) % seg
                self.faces.append((A[k], A[k2], B[k2], B[k]))
                self.fmat.append(mi)
        if cap_start:
            self.faces.append(tuple(reversed(rings[0])))
            self.fmat.append(mi)
        if cap_end:
            self.faces.append(tuple(rings[-1]))
            self.fmat.append(mi)

    def to_mesh(self, name, smooth=False, origin=None):
        if not self.faces:
            return None
        mesh = bpy.data.meshes.new(name)
        if origin is not None:
            o = Vector(origin)
            verts = [(v[0] - o.x, v[1] - o.y, v[2] - o.z) for v in self.verts]
        else:
            verts = self.verts
        mesh.from_pydata(verts, [], self.faces)
        mesh.update(calc_edges=True)
        for m in self.mats:
            mesh.materials.append(m)
        mesh.polygons.foreach_set("material_index", self.fmat)
        if smooth:
            mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        mesh.update()
        STATS["tris"] += sum(len(f) - 2 for f in self.faces)
        return mesh

    def finish(self, name, key, smooth=False, origin=None):
        mesh = self.to_mesh(name, smooth, origin)
        if mesh is None:
            return None
        obj = bpy.data.objects.new(name, mesh)
        if origin is not None:
            obj.location = Vector(origin)
        link_obj(obj, key)
        return obj


def polar_grid(b, radii, seg, hfn, matfn):
    """Lưới cực: hfn(k, r, a) -> z ; matfn(zavg, rmid, amid) -> material."""
    rings = []
    for k, r in enumerate(radii):
        if r < 1e-6:
            rings.append([b.vert((0.0, 0.0, hfn(k, 0.0, 0.0)))])
        else:
            ids = []
            for i in range(seg):
                a = 2.0 * math.pi * i / seg
                ids.append(b.vert((r * math.cos(a), r * math.sin(a), hfn(k, r, a))))
            rings.append(ids)
    for k in range(len(rings) - 1):
        A = rings[k]
        B = rings[k + 1]
        rm = 0.5 * (radii[k] + radii[k + 1])
        for i in range(seg):
            j = (i + 1) % seg
            am = 2.0 * math.pi * (i + 0.5) / seg
            if len(A) == 1:
                ids = (A[0], B[i], B[j])
            else:
                ids = (A[i], B[i], B[j], A[j])
            z = sum(b.verts[v][2] for v in ids) / len(ids)
            b.face(ids, matfn(z, rm, am))


# =============================================================================
#  LIÊN KẾT ĐỐI TƯỢNG / EMPTY / DỌN DẸP
# =============================================================================
def link_obj(obj, key):
    G["cols"][key].objects.link(obj)
    grp = G["groups"].get(key)
    if grp is not None:
        obj.parent = grp
    STATS["objects"] += 1


def make_empty(name, key, loc, rot_z=0.0, display='PLAIN_AXES', size=0.3, props=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = display
    e.empty_display_size = size
    e.location = loc
    e.rotation_euler = (0.0, 0.0, rot_z)
    if props:
        for k, v in props.items():
            e[k] = v
    link_obj(e, key)
    return e


def cleanup_previous():
    """Chỉ xóa cảnh do script này tạo trước đó. Cảnh của người dùng được giữ nguyên."""
    olds = [s for s in bpy.data.scenes if s.get(GEN_TAG)]
    if not olds:
        return
    keep = [s for s in bpy.data.scenes if not s.get(GEN_TAG)]
    if not keep:
        keep = [bpy.data.scenes.new("Scene")]
    win = bpy.context.window
    if win is not None:
        try:
            win.scene = keep[0]
        except Exception:
            pass
    for sc in olds:
        objs = list(sc.collection.all_objects)
        meshes = set()
        lights = set()
        cams = set()
        acts = set()
        mats = set()
        for o in objs:
            if o.type == 'MESH' and o.data:
                meshes.add(o.data)
            elif o.type == 'LIGHT' and o.data:
                lights.add(o.data)
            elif o.type == 'CAMERA' and o.data:
                cams.add(o.data)
            if o.animation_data and o.animation_data.action:
                acts.add(o.animation_data.action)
        for m in meshes:
            for mt in m.materials:
                if mt:
                    mats.add(mt)
        for o in objs:
            bpy.data.objects.remove(o, do_unlink=True)
        for coll, items in ((bpy.data.meshes, meshes), (bpy.data.lights, lights),
                            (bpy.data.cameras, cams), (bpy.data.actions, acts),
                            (bpy.data.materials, mats)):
            for d in items:
                try:
                    if d.users == 0:
                        coll.remove(d)
                except Exception:
                    pass
        for c in list(sc.collection.children_recursive):
            try:
                bpy.data.collections.remove(c)
            except Exception:
                pass
        w = sc.world
        bpy.data.scenes.remove(sc)
        if w is not None and w.users == 0:
            bpy.data.worlds.remove(w)


# =============================================================================
#  VẬT LIỆU (tương thích glTF 2.0: Principled BSDF)
# =============================================================================
def set_in(node, names, value):
    if isinstance(names, str):
        names = (names,)
    for n in names:
        sock = node.inputs.get(n)
        if sock is not None:
            try:
                sock.default_value = value
                return True
            except Exception:
                pass
    return False


def make_material(name, color, metallic=0.0, rough=0.6, emit=None, strength=0.0,
                  alpha=1.0, trans=0.0, ior=1.45, double=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_in(bsdf, "Base Color", (color[0], color[1], color[2], 1.0))
    set_in(bsdf, "Metallic", metallic)
    set_in(bsdf, "Roughness", rough)
    set_in(bsdf, "IOR", ior)
    if trans > 0.0:
        set_in(bsdf, ("Transmission Weight", "Transmission"), trans)
    if emit is not None:
        set_in(bsdf, ("Emission Color", "Emission"), (emit[0], emit[1], emit[2], 1.0))
        set_in(bsdf, "Emission Strength", strength)
    set_in(bsdf, "Alpha", alpha)
    if alpha < 0.999:
        try_set(mat, "surface_render_method", 'BLENDED')
        try_set(mat, "blend_method", 'BLEND')
        try_set(mat, "show_transparent_back", False)
    mat.use_backface_culling = not double
    mat.diffuse_color = (color[0], color[1], color[2], 1.0)
    try_set(mat, "metallic", metallic)
    try_set(mat, "roughness", rough)
    return mat


def build_materials():
    M.clear()

    def mk(key, col, met=0.0, rough=0.6, **kw):
        M[key] = make_material("M_" + key, col, met, rough, **kw)

    # Lá thông / tuyết / băng
    mk("PineDark", (0.012, 0.12, 0.045), 0, 0.85, double=True)
    mk("PineMid", (0.025, 0.19, 0.065), 0, 0.80, double=True)
    mk("PineLight", (0.06, 0.29, 0.09), 0, 0.75, double=True)
    mk("ForestPine", (0.01, 0.09, 0.05), 0, 0.90, double=True)
    mk("Bark", (0.11, 0.06, 0.03), 0, 0.95)
    mk("Snow", (0.92, 0.95, 1.0), 0, 0.55)
    mk("SnowGround", (0.82, 0.88, 1.0), 0, 0.65)
    mk("SnowMtn", (0.88, 0.92, 1.0), 0, 0.70)
    mk("Ice", (0.55, 0.80, 1.0), 0, 0.12)
    # Gỗ, mái, đá
    mk("WoodWarm", (0.26, 0.12, 0.055), 0, 0.85)
    mk("WoodRed", (0.25, 0.075, 0.04), 0, 0.85)
    mk("WoodDark", (0.13, 0.07, 0.04), 0, 0.85)
    mk("WoodLog", (0.18, 0.09, 0.045), 0, 0.90)
    mk("WoodLight", (0.38, 0.22, 0.10), 0, 0.85)
    mk("RoofBrown", (0.09, 0.045, 0.03), 0, 0.80)
    mk("RoofSlate", (0.07, 0.085, 0.12), 0, 0.75)
    mk("RoofRed", (0.30, 0.05, 0.04), 0, 0.75)
    mk("Stone", (0.22, 0.22, 0.25), 0, 0.92)
    mk("Brick", (0.30, 0.07, 0.045), 0, 0.90)
    mk("Frame", (0.70, 0.62, 0.48), 0, 0.70)
    mk("DoorRed", (0.35, 0.03, 0.025), 0, 0.60)
    mk("DoorGreen", (0.03, 0.20, 0.07), 0, 0.60)
    # Kim loại và thủy tinh (quả châu)
    mk("Gold", (1.0, 0.52, 0.10), 1.0, 0.20)
    mk("Silver", (0.80, 0.82, 0.90), 1.0, 0.12)
    mk("RedMetal", (0.60, 0.01, 0.02), 1.0, 0.18)
    mk("BlueMetal", (0.03, 0.08, 0.70), 1.0, 0.20)
    mk("GreenMetal", (0.02, 0.35, 0.10), 1.0, 0.20)
    mk("Copper", (0.75, 0.22, 0.10), 1.0, 0.28)
    mk("GlassClear", (0.95, 0.97, 1.0), 0.0, 0.03, trans=1.0)
    mk("GlassRose", (1.0, 0.35, 0.50), 0.0, 0.04, trans=0.95)
    mk("GlassBlue", (0.25, 0.50, 1.0), 0.0, 0.04, trans=0.95)
    # Vật liệu phát sáng (Three.js điều khiển emissiveIntensity)
    mk("WindowGlow", (1.0, 0.50, 0.14), 0, 0.5, emit=(1.0, 0.48, 0.12), strength=1.0)
    mk("LampGlow", (1.0, 0.75, 0.35), 0, 0.5, emit=(1.0, 0.72, 0.32), strength=1.0)
    mk("LocoLamp", (1.0, 0.90, 0.60), 0, 0.5, emit=(1.0, 0.90, 0.55), strength=1.0)
    mk("StarGold", (1.0, 0.70, 0.15), 0.4, 0.30, emit=(1.0, 0.72, 0.20), strength=3.0)
    mk("StarGlow", (1.0, 0.80, 0.30), 0, 1.0, emit=(1.0, 0.75, 0.25), strength=3.0, alpha=0.1)
    mk("Moon", (0.90, 0.92, 0.95), 0, 0.9, emit=(0.90, 0.93, 1.0), strength=2.0)
    mk("MoonHalo", (0.80, 0.88, 1.0), 0, 1.0, emit=(0.70, 0.82, 1.0), strength=2.0, alpha=0.1)
    mk("Stars", (1.0, 1.0, 1.0), 0, 1.0, emit=(1.0, 0.97, 0.90), strength=3.0, alpha=1.0)
    mk("Smoke", (0.70, 0.72, 0.78), 0, 1.0, alpha=0.35)
    mk("Snowflake", (1.0, 1.0, 1.0), 0, 1.0, emit=(0.90, 0.95, 1.0), strength=0.8, double=True)
    mk("BulbRed", (1.0, 0.05, 0.04), 0, 0.3, emit=(1.0, 0.05, 0.04), strength=2.0)
    mk("BulbGold", (1.0, 0.55, 0.08), 0, 0.3, emit=(1.0, 0.55, 0.08), strength=2.0)
    mk("BulbGreen", (0.10, 1.0, 0.20), 0, 0.3, emit=(0.10, 1.0, 0.20), strength=2.0)
    mk("BulbBlue", (0.10, 0.30, 1.0), 0, 0.3, emit=(0.10, 0.30, 1.0), strength=2.0)
    mk("BulbPink", (1.0, 0.12, 0.50), 0, 0.3, emit=(1.0, 0.12, 0.50), strength=2.0)
    mk("BulbWhite", (1.0, 0.85, 0.60), 0, 0.3, emit=(1.0, 0.85, 0.60), strength=2.0)
    # Sơn mờ, vải
    mk("Wire", (0.02, 0.12, 0.04), 0, 0.5)
    mk("RedMatte", (0.60, 0.05, 0.07), 0, 0.60)
    mk("GreenMatte", (0.05, 0.35, 0.15), 0, 0.60)
    mk("BlueMatte", (0.10, 0.20, 0.60), 0, 0.60)
    mk("PurpleMatte", (0.35, 0.12, 0.50), 0, 0.60)
    mk("WhiteMatte", (0.92, 0.92, 0.95), 0, 0.60)
    mk("Fur", (0.95, 0.95, 0.98), 0, 0.95)
    mk("SkirtRed", (0.55, 0.04, 0.06), 0, 0.90)
    mk("Sack", (0.35, 0.22, 0.12), 0, 0.95)
    mk("Coal", (0.02, 0.02, 0.02), 0, 0.70)
    mk("Carrot", (1.0, 0.40, 0.05), 0, 0.60)
    # Tàu hỏa và đường ray
    mk("TrainRed", (0.65, 0.03, 0.04), 0.2, 0.40)
    mk("TrainGreen", (0.04, 0.35, 0.12), 0.2, 0.40)
    mk("TrainBlue", (0.06, 0.15, 0.60), 0.2, 0.40)
    mk("TrainYellow", (0.90, 0.60, 0.08), 0.2, 0.40)
    mk("TrainBlack", (0.03, 0.03, 0.035), 0.6, 0.40)
    mk("Rail", (0.60, 0.60, 0.65), 1.0, 0.30)
    mk("Sleeper", (0.14, 0.09, 0.06), 0, 0.90)
    mk("TrackBed", (0.55, 0.57, 0.63), 0, 0.85)
    # Bối cảnh
    mk("Road", (0.70, 0.75, 0.85), 0, 0.75)
    mk("RockNear", (0.20, 0.22, 0.30), 0, 0.90)
    mk("RockFar", (0.32, 0.38, 0.52), 0, 0.90)
    mk("Cloud", (0.95, 0.96, 1.0), 0, 1.0)
    mk("LampIron", (0.04, 0.05, 0.06), 0.8, 0.45)
    mk("SleighRed", (0.60, 0.04, 0.05), 0.3, 0.30)


# =============================================================================
#  CẢNH / COLLECTION / CAMERA / WORLD / ĐÈN
# =============================================================================
def setup_scene(quality):
    scene = bpy.data.scenes.new(SCENE_NAME)
    scene[GEN_TAG] = True
    G["scene"] = scene
    win = bpy.context.window
    if win is not None:
        try:
            win.scene = scene
        except Exception:
            pass
    scene.frame_start = 1
    scene.frame_end = 600
    scene.render.fps = 30

    root_col = bpy.data.collections.new("WishTree")
    scene.collection.children.link(root_col)
    names = {"tree": "WT_Tree", "env": "WT_Environment", "decor": "WT_Decor",
             "anim": "WT_Animated", "anchors": "WT_Anchors", "rig": "WT_LightsCamera"}
    cols = {}
    for k, n in names.items():
        c = bpy.data.collections.new(n)
        root_col.children.link(c)
        cols[k] = c
    G["cols"] = cols

    root = bpy.data.objects.new("WishTree_Root", None)
    root.empty_display_type = 'PLAIN_AXES'
    root.empty_display_size = 1.5
    root_col.objects.link(root)
    G["root"] = root
    groups = {}
    for k, n in (("tree", "Group_Tree"), ("env", "Group_Environment"), ("decor", "Group_Decor"),
                 ("anim", "Group_Animated"), ("anchors", "Group_Anchors")):
        e = bpy.data.objects.new(n, None)
        e.empty_display_size = 0.5
        cols[k].objects.link(e)
        e.parent = root
        groups[k] = e
    G["groups"] = groups
    root["quality"] = quality
    root["tree_height"] = TREE_H
    root["track_radius"] = TRACK_R
    return scene


def configure_render(scene):
    r = scene.render
    r.resolution_x = 1920
    r.resolution_y = 1080
    r.resolution_percentage = 100
    if RENDER_ENGINE.upper() == "CYCLES":
        try_set(r, "engine", 'CYCLES')
        try_set(scene.cycles, "samples", 128)
        try_set(scene.cycles, "use_denoising", True)
    else:
        for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
            if try_set(r, "engine", eng):
                break
        ev = scene.eevee
        try_set(ev, "taa_render_samples", 96)
        try_set(ev, "taa_samples", 32)
        try_set(ev, "use_raytracing", True)
        try_set(ev, "use_shadows", True)
        try_set(ev, "use_volumetric_shadows", True)
        try_set(ev, "volumetric_samples", 64)
        try_set(ev, "use_gtao", True)
        try_set(ev, "use_bloom", True)
    vs = scene.view_settings
    for t in ("AgX", "Filmic", "Standard"):
        if try_set(vs, "view_transform", t):
            break
    try_set(vs, "look", "AgX - Medium High Contrast")
    try:
        scene.use_nodes = True
        nt = scene.node_tree
        nt.nodes.clear()
        rl = nt.nodes.new("CompositorNodeRLayers")
        gl = nt.nodes.new("CompositorNodeGlare")
        cp = nt.nodes.new("CompositorNodeComposite")
        gl.glare_type = 'FOG_GLOW'
        gl.quality = 'HIGH'
        gl.threshold = 1.0
        gl.size = 7
        gl.mix = -0.55
        nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
        nt.links.new(gl.outputs["Image"], cp.inputs["Image"])
    except Exception:
        pass


def build_world(scene):
    world = bpy.data.worlds.new("WT_World")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    try:
        sky.sky_type = 'NISHITA'
        sky.sun_disc = False
        sky.air_density = 1.0
        sky.dust_density = 1.2
        sky.altitude = 0.0
    except Exception:
        pass
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    try:
        vol = nt.nodes.new("ShaderNodeVolumeScatter")
        vol.inputs["Color"].default_value = (0.75, 0.85, 1.0, 1.0)
        vol.inputs["Anisotropy"].default_value = 0.35
        nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
        G["vol"] = vol
    except Exception:
        G["vol"] = None
    G["sky"] = sky
    G["bg"] = bg
    scene.world = world
    G["world"] = world
    return world


# =============================================================================
#  PHẦN 2: BẢN VÁ, TIỆN ÍCH, HOẠT ẢNH
# =============================================================================
import json
import traceback


def log(msg):
    print("[WishTree] " + str(msg))


def _safe_cyl(self, p0, p1, r0, r1, mat, seg=8, caps=True):
    """Thay thế MeshBuilder.cyl: định hướng bằng rotation_difference (an toàn mọi hướng)."""
    p0 = Vector(p0)
    p1 = Vector(p1)
    d = p1 - p0
    length = d.length
    if length < 1e-6 or r0 < 1e-6:
        return
    rot = Vector((0.0, 0.0, 1.0)).rotation_difference(d).to_matrix().to_4x4()
    ratio = round(r1 / r0, 4)
    self.add(prim_cyl(seg, ratio, caps, caps), xform(p0, rot, (r0, r0, length)), mat)


MeshBuilder.cyl = _safe_cyl


def get_fcurves(obj):
    ad = obj.animation_data
    if ad is None or ad.action is None:
        return []
    act = ad.action
    try:
        return list(act.fcurves)
    except Exception:
        pass
    out = []
    try:
        slot = ad.action_slot
        for layer in act.layers:
            for strip in layer.strips:
                cb = strip.channelbag(slot)
                if cb is not None:
                    out.extend(cb.fcurves)
    except Exception:
        pass
    return out


def anim_prop(obj, path, idx, frames, values, interp='LINEAR', cycle=True):
    """Chèn keyframe cho thuộc tính; idx < 0 nghĩa là cả vector."""
    for f, v in zip(frames, values):
        if idx < 0:
            setattr(obj, path, v)
        else:
            getattr(obj, path)[idx] = v
        obj.keyframe_insert(data_path=path, index=idx, frame=f)
    first = values[0]
    if idx < 0:
        setattr(obj, path, first)
    else:
        getattr(obj, path)[idx] = first
    for fc in get_fcurves(obj):
        if fc.data_path != path:
            continue
        if idx >= 0 and fc.array_index != idx:
            continue
        for kp in fc.keyframe_points:
            kp.interpolation = interp
        if cycle and len(fc.modifiers) == 0:
            fc.modifiers.new('CYCLES')


def branch_point(info, s):
    L = info["L"]
    a = info["a"]
    rad = L * s
    dz = L * (0.10 * s - 0.34 * s * s)
    return Vector((math.cos(a) * rad, math.sin(a) * rad, info["z"] + dz))


def add_twig(b, p0, d, length, nneed, nlen, nw, mats, rnd, droop=0.18):
    """Cành nhỏ với các kim thông (tam giác) hai bên."""
    d = Vector(d).normalized()
    lat = d.cross(Vector((0.0, 0.0, 1.0)))
    if lat.length < 0.2:
        lat = d.cross(Vector((1.0, 0.0, 0.0)))
    lat.normalize()
    up = lat.cross(d).normalized()
    if up.z < 0.0:
        up = -up
    for j in range(nneed):
        t = (j + 0.5) / float(nneed)
        q = p0 + d * (length * t) + Vector((0.0, 0.0, -droop * length * t * t))
        nl = nlen * (1.0 - 0.55 * t) * rnd.uniform(0.85, 1.15)
        mat = mats[rnd.randrange(len(mats))]
        for sg in (-1.0, 1.0):
            nd = (lat * sg * 0.80 + d * 0.55 + up * 0.30).normalized()
            tip = q + nd * nl
            b.tri(q - up * nw * 0.5, q + up * nw * 0.5, tip, mat)


def add_card(b, p0, d, length, width, mat):
    """Thẻ lá phẳng (lấp đầy khoảng trống giữa các kim)."""
    d = Vector(d).normalized()
    lat = d.cross(Vector((0.0, 0.0, 1.0)))
    if lat.length < 0.2:
        lat = d.cross(Vector((1.0, 0.0, 0.0)))
    lat.normalize()
    droop = Vector((0.0, 0.0, -0.18 * length))
    pm = p0 + d * (length * 0.5) + droop * 0.25
    pt = p0 + d * length + droop
    hw = width * 0.5
    b.quad(p0 - lat * 0.03, p0 + lat * 0.03, pm + lat * hw, pm - lat * hw, mat)
    b.quad(pm - lat * hw, pm + lat * hw, pt + lat * 0.02, pt - lat * 0.02, mat)


def add_pine(b, x, y, z0, h, r, tiers, seg, mat, snow, rnd):
    """Cây thông rừng: các tầng nón răng cưa (không dùng cho cây chính)."""
    b.cyl((x, y, z0), (x, y, z0 + h * 0.3), r * 0.09, r * 0.06, M["Bark"], seg=5)
    n2 = 2 * seg
    for i in range(tiers):
        f = i / float(tiers)
        zb = z0 + h * (0.13 + 0.70 * f)
        th = h * (0.30 - 0.08 * f)
        rr = r * (1.0 - 0.88 * f) + 0.08
        ring = []
        for k in range(n2):
            ang = math.pi * k / seg
            rad = rr * (1.0 if k % 2 == 0 else 0.66) * rnd.uniform(0.9, 1.08)
            zz = zb - (0.10 * th if k % 2 else 0.0)
            ring.append(b.vert((x + rad * math.cos(ang), y + rad * math.sin(ang), zz)))
        apex = b.vert((x, y, zb + th))
        for k in range(n2):
            b.face((ring[k], ring[(k + 1) % n2], apex), mat)
        if snow:
            ring2 = []
            for k in range(n2):
                ang = math.pi * k / seg
                rad = rr * (0.50 if k % 2 == 0 else 0.34)
                ring2.append(b.vert((x + rad * math.cos(ang), y + rad * math.sin(ang),
                                     zb + th * 0.5 + 0.02)))
            ap2 = b.vert((x, y, zb + th + 0.04))
            for k in range(n2):
                b.face((ring2[k], ring2[(k + 1) % n2], ap2), M["Snow"])


def set_emit(key, strength):
    m = M.get(key)
    if m is None or m.node_tree is None:
        return
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        set_in(bsdf, "Emission Strength", strength)


def set_alpha(key, alpha):
    m = M.get(key)
    if m is None or m.node_tree is None:
        return
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        set_in(bsdf, "Alpha", alpha)


def set_color(key, col):
    m = M.get(key)
    if m is None or m.node_tree is None:
        return
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        set_in(bsdf, "Base Color", (col[0], col[1], col[2], 1.0))


def build_materials_extra():
    M["WishPaper"] = make_material("M_WishPaper", (1.0, 0.92, 0.72), 0.0, 0.7,
                                   emit=(1.0, 0.72, 0.38), strength=0.4, double=True)
    st = M.get("Stars")
    if st is not None:
        try_set(st, "surface_render_method", 'BLENDED')
        try_set(st, "blend_method", 'BLEND')
        try_set(st, "show_transparent_back", False)


# =============================================================================
#  ĐÈN VÀ CAMERA
# =============================================================================
def make_point_light(name, loc, color, energy, size=0.4, shadow=True):
    ld = bpy.data.lights.new(name, 'POINT')
    ld.color = color
    ld.energy = energy
    ld.shadow_soft_size = size
    try_set(ld, "use_shadow", shadow)
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    G["cols"]["rig"].objects.link(obj)
    STATS["objects"] += 1
    return ld, obj


def build_lights(scene):
    sun_d = bpy.data.lights.new("Sun_Light", 'SUN')
    try_set(sun_d, "angle", math.radians(1.6))
    sun = bpy.data.objects.new("Sun_Light", sun_d)
    G["cols"]["rig"].objects.link(sun)
    moon_d = bpy.data.lights.new("Moon_Light", 'SUN')
    moon_d.color = (0.62, 0.74, 1.0)
    try_set(moon_d, "angle", math.radians(2.5))
    moon = bpy.data.objects.new("Moon_Light", moon_d)
    moon.rotation_euler = (-MOON_POS).to_track_quat('-Z', 'Y').to_euler()
    G["cols"]["rig"].objects.link(moon)
    G["sun_d"] = sun_d
    G["sun_o"] = sun
    G["moon_d"] = moon_d
    G["tree_lights"] = []
    for z in (3.2, 6.8, 10.2):
        ld, o = make_point_light("TreeGlow_%02d" % int(z), (0.0, 0.0, z),
                                 (1.0, 0.62, 0.30), 100.0, 0.8, shadow=False)
        G["tree_lights"].append(ld)
    ld, o = make_point_light("TreeStar_Light", (0.0, 0.0, TREE_H + 0.7),
                             (1.0, 0.75, 0.35), 100.0, 0.5, shadow=False)
    G["star_light"] = ld
    G["warm_lights"] = []


def build_camera(scene):
    cd = bpy.data.cameras.new("Camera_Main")
    cd.lens = 32.0
    cd.sensor_width = 36.0
    cd.clip_start = 0.1
    cd.clip_end = 1500.0
    cam = bpy.data.objects.new("Camera_Main", cd)
    pivot = bpy.data.objects.new("Camera_Pivot", None)
    pivot.empty_display_type = 'CIRCLE'
    pivot.empty_display_size = 2.0
    target = bpy.data.objects.new("Camera_Target", None)
    target.empty_display_type = 'PLAIN_AXES'
    target.location = (0.0, 0.0, TREE_H * 0.5)
    col = G["cols"]["rig"]
    col.objects.link(pivot)
    col.objects.link(target)
    col.objects.link(cam)
    cam.parent = pivot
    cam.location = (0.0, -27.0, 8.5)
    con = cam.constraints.new('TRACK_TO')
    con.target = target
    con.track_axis = 'TRACK_NEGATIVE_Z'
    con.up_axis = 'UP_Y'
    try_set(cd.dof, "use_dof", True)
    try_set(cd.dof, "focus_object", target)
    try_set(cd.dof, "aperture_fstop", 5.6)
    scene.camera = cam
    anim_prop(pivot, "rotation_euler", 2, [1, 601], [0.0, 2.0 * math.pi])
    G["cam"] = cam


# =============================================================================
#  ĐỊA HÌNH: MẶT ĐẤT, NÚI, RỪNG, BẦU TRỜI
# =============================================================================
def terrain_h(x, y):
    r = math.hypot(x, y)
    base = ground_h(x, y)
    if r < GROUND_R - 0.5:
        return base
    ridge = 1.0 - abs(fbm(x * 0.011, y * 0.011, 7.0, 4) * 2.0)
    ridge = clamp(ridge) ** 2.0
    big = fbm(x * 0.004, y * 0.004, 11.0, 2) * 0.5 + 0.5
    ang = math.atan2(y, x)
    clear = 1.0 - 0.65 * math.exp(-((ang - 2.18) / 0.35) ** 2)   # chừa chỗ cho mặt trăng
    amp = (22.0 + 46.0 * big + 10.0 * math.sin(ang * 3.0 + 1.0)) * clear
    rise = smooth01((r - GROUND_R) / 55.0)
    fall = 1.0 - smooth01((r - 175.0) / 90.0)
    hills = 6.0 * (0.5 + 0.5 * fbm(x * 0.02, y * 0.02, 3.0, 3))
    return base + (amp * ridge + hills) * rise * fall


def build_ground(P):
    b = MeshBuilder()
    N = P["ground_rings"]
    radii = [0.0] + [GROUND_R * (k / float(N)) ** 1.7 for k in range(1, N + 1)]

    def hfn(k, r, a):
        return ground_h(r * math.cos(a), r * math.sin(a))

    def mfn(z, rm, am):
        if rm < 13.0:
            n = noise.noise(Vector((rm * math.cos(am) * 0.4, rm * math.sin(am) * 0.4, 3.0)))
            if n > 0.25:
                return M["Road"]
        return M["SnowGround"]

    polar_grid(b, radii, P["ground_seg"], hfn, mfn)
    b.finish("Ground_Snow", "env", smooth=True)


def build_mountains(P):
    b = MeshBuilder()
    N = P["mtn_rings"]
    outer = 265.0
    radii = [GROUND_R + (outer - GROUND_R) * (k / float(N)) ** 1.25 for k in range(N + 1)]

    def hfn(k, r, a):
        return terrain_h(r * math.cos(a), r * math.sin(a))

    def mfn(z, rm, am):
        n = noise.noise(Vector((rm * math.cos(am) * 0.04, rm * math.sin(am) * 0.04, 1.5)))
        if z + n * 7.0 > 24.0:
            return M["SnowMtn"]
        if z < 7.0:
            return M["SnowGround"]
        return M["RockFar"] if rm > 130.0 else M["RockNear"]

    polar_grid(b, radii, P["mtn_seg"], hfn, mfn)
    b.finish("Mountains", "env", smooth=True)


def build_forest(P):
    rnd = random.Random(RANDOM_SEED + 41)
    specs = (("Forest_Near", P["forest_near"], 26.0, 44.0, 6.5, 10.5),
             ("Forest_Far", P["forest_far"], 44.0, 62.0, 9.0, 15.0))
    for label, count, r0, r1, hmin, hmax in specs:
        b = MeshBuilder()
        placed = 0
        tries = 0
        while placed < count and tries < count * 20:
            tries += 1
            a = rnd.uniform(0.0, 2.0 * math.pi)
            r = rnd.uniform(r0, r1)
            if r < 40.0 and abs((math.degrees(a) % 360.0) - 270.0) < 24.0:
                continue
            x = r * math.cos(a)
            y = r * math.sin(a)
            h = rnd.uniform(hmin, hmax)
            mat = M["ForestPine"] if rnd.random() < 0.6 else M["PineDark"]
            add_pine(b, x, y, ground_h(x, y) - 0.2, h, h * rnd.uniform(0.26, 0.34),
                     P["forest_tiers"], P["forest_seg"], mat, True, rnd)
            placed += 1
        b.finish(label, "env", smooth=False)


def build_sky(P):
    rnd = random.Random(RANDOM_SEED + 7)
    # Sao
    b = MeshBuilder()
    for i in range(P["stars"]):
        z = rnd.uniform(0.05, 1.0)
        a = rnd.uniform(0.0, 2.0 * math.pi)
        rr = math.sqrt(max(0.0, 1.0 - z * z))
        d = Vector((rr * math.cos(a), rr * math.sin(a), z))
        pos = d * 420.0
        s = rnd.uniform(0.5, 1.6)
        n = -d
        t1 = n.cross(Vector((0.0, 0.0, 1.0)))
        if t1.length < 1e-4:
            t1 = Vector((1.0, 0.0, 0.0))
        t1.normalize()
        t2 = n.cross(t1)
        b.tri(pos + t1 * s, pos - t1 * s * 0.5 + t2 * s * 0.87,
              pos - t1 * s * 0.5 - t2 * s * 0.87, M["Stars"])
    b.finish("Sky_Stars", "env")
    # Mặt trăng và quầng sáng
    b = MeshBuilder()
    b.sphere(MOON_POS, 7.0, M["Moon"], seg=24, rings=12)
    b.finish("Sky_Moon", "env", smooth=True, origin=MOON_POS)
    b = MeshBuilder()
    b.sphere(MOON_POS, 16.0, M["MoonHalo"], seg=16, rings=8)
    b.finish("Sky_MoonHalo", "env", smooth=True, origin=MOON_POS)
    # Mây
    for i in range(P["clouds"]):
        a = rnd.uniform(0.0, 2.0 * math.pi)
        dist = rnd.uniform(90.0, 230.0)
        alt = rnd.uniform(70.0, 130.0)
        cx = dist * math.cos(a)
        cy = dist * math.sin(a)
        b = MeshBuilder()
        for p in range(P["puffs"]):
            ox = rnd.uniform(-14.0, 14.0)
            oy = rnd.uniform(-8.0, 8.0)
            rad = rnd.uniform(7.0, 13.0) * (1.0 - 0.15 * abs(ox) / 14.0)
            b.sphere((cx + ox, cy + oy, alt + rnd.uniform(-2.0, 2.0)), rad, M["Cloud"],
                     seg=10, rings=6, scale=(1.4, 1.0, 0.5))
        b.finish("Cloud_%02d" % (i + 1), "env", smooth=True, origin=(cx, cy, alt))


# =============================================================================
#  LÀNG GIÁNG SINH
# =============================================================================
def add_window(b, cx, cy, cz, theta, shutter, ice_ok):
    b.push(Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Rotation(theta, 4, 'Z'))
    b.box((0.0, -0.03, 0.0), (0.62, 0.05, 0.70), M["WindowGlow"])
    for sx in (-0.34, 0.34):
        b.box((sx, -0.05, 0.0), (0.07, 0.08, 0.84), M["Frame"])
    b.box((0.0, -0.05, 0.38), (0.75, 0.08, 0.07), M["Frame"])
    b.box((0.0, -0.05, -0.38), (0.75, 0.08, 0.07), M["Frame"])
    b.box((0.0, -0.05, 0.0), (0.05, 0.06, 0.70), M["Frame"])
    b.box((0.0, -0.05, 0.0), (0.62, 0.06, 0.05), M["Frame"])
    b.box((0.0, -0.12, -0.43), (0.90, 0.20, 0.06), M["Stone"])
    b.box((0.0, -0.12, -0.39), (0.86, 0.17, 0.05), M["Snow"])
    for sx in (-0.52, 0.52):
        b.box((sx, -0.05, 0.0), (0.22, 0.05, 0.76), shutter)
    b.pop()


def build_house(i, a, rr, rnd, P):
    x = rr * math.cos(a)
    y = rr * math.sin(a)
    gz = ground_h(x, y)
    rot_z = a - math.pi / 2.0
    W = rnd.uniform(3.4, 4.8)
    D = rnd.uniform(3.0, 4.0)
    H = rnd.uniform(2.3, 2.8)
    rh = rnd.uniform(1.3, 1.9)
    base0 = 0.45
    wood = rnd.choice([M["WoodWarm"], M["WoodRed"], M["WoodLight"]])
    roofm = rnd.choice([M["RoofBrown"], M["RoofSlate"], M["RoofRed"]])
    doorm = rnd.choice([M["DoorRed"], M["DoorGreen"]])
    k = 0.115 if P["logs"] else -0.06
    ox = W / 2.0 + k
    oy = D / 2.0 + k
    b = MeshBuilder()
    # Móng và tường
    b.box((0.0, 0.0, 0.15), (W + 0.25, D + 0.25, 0.9), M["Stone"])
    b.box((0.0, 0.0, base0 + H / 2.0), (W - 0.12, D - 0.12, H), wood)
    if P["logs"]:
        nlog = int(H / 0.26)
        for j in range(nlog):
            z = base0 + 0.13 + j * 0.26
            for sy in (-1.0, 1.0):
                b.cyl((-W / 2.0 - 0.08, sy * (D / 2.0 - 0.02), z),
                      (W / 2.0 + 0.08, sy * (D / 2.0 - 0.02), z), 0.135, 0.135,
                      M["WoodLog"], seg=6)
            for sx in (-1.0, 1.0):
                b.cyl((sx * (W / 2.0 - 0.02), -D / 2.0 - 0.08, z),
                      (sx * (W / 2.0 - 0.02), D / 2.0 + 0.08, z), 0.135, 0.135,
                      M["WoodLog"], seg=6)
    # Mái, đầu hồi và tuyết mái
    zt = base0 + H
    b.prism((0.0, 0.0, zt), W + 0.9, D + 0.9, rh, roofm)
    b.prism((0.0, 0.0, zt), W + 0.92, D, rh - 0.02, wood)
    b.prism((0.0, 0.0, zt + 0.04), W + 0.8, D + 0.55, rh + 0.16, M["Snow"])
    eave = D / 2.0 + 0.45
    if P["tiers"] >= 14:
        nl = max(3, int(W / 0.8))
        for j in range(nl):
            lx = -W / 2.0 + (j + 0.5) * W / nl
            for sy in (-1.0, 1.0):
                b.sphere((lx, sy * (eave - 0.05), zt + 0.02), 0.32, M["Snow"], seg=6, rings=3,
                         scale=(1.3, 0.8, 0.35))
    if P["icicles"]:
        for j in range(int(W / 0.32)):
            lx = -W / 2.0 - 0.3 + j * 0.34 + rnd.uniform(0.0, 0.1)
            ln = rnd.uniform(0.12, 0.35)
            b.cyl((lx, -eave, zt + 0.01), (lx, -eave, zt - ln), 0.035, 0.0, M["Ice"], seg=4)
    # Ống khói
    cx = W * 0.22 * rnd.choice([-1.0, 1.0])
    zb = zt + 0.2
    ztop = zt + rh + 0.9
    b.box((cx, 0.15, (zb + ztop) / 2.0), (0.52, 0.52, ztop - zb), M["Brick"])
    b.box((cx, 0.15, ztop + 0.05), (0.66, 0.66, 0.10), M["Stone"])
    b.box((cx, 0.15, ztop + 0.12), (0.60, 0.60, 0.06), M["Snow"])
    local_smoke = Vector((cx, 0.15, ztop + 0.25))
    # Cửa chính
    b.push(Matrix.Translation(Vector((0.0, -oy + 0.02, base0))))
    b.box((0.0, -0.02, 0.80), (0.88, 0.08, 1.60), doorm)
    for sx in (-0.50, 0.50):
        b.box((sx, -0.03, 0.85), (0.10, 0.09, 1.70), M["Frame"])
    b.box((0.0, -0.03, 1.72), (1.10, 0.09, 0.10), M["Frame"])
    b.sphere((0.30, -0.09, 0.82), 0.04, M["Gold"], seg=6, rings=4)
    b.torus((0.0, -0.10, 1.25), 0.18, 0.045, M["GreenMatte"], seg=12, seg2=5,
            rot=Matrix.Rotation(math.pi / 2.0, 4, 'X'))
    b.sphere((0.0, -0.11, 1.06), 0.05, M["RedMatte"], seg=6, rings=4)
    b.box((0.0, -0.38, 0.02), (1.30, 0.70, 0.16), M["Stone"])
    b.box((0.0, -0.38, 0.12), (1.25, 0.65, 0.05), M["Snow"])
    b.pop()
    # Cửa sổ
    zw = base0 + 1.35
    add_window(b, -W * 0.28, -oy + 0.02, zw, 0.0, doorm, True)
    add_window(b, W * 0.28, -oy + 0.02, zw, 0.0, doorm, True)
    add_window(b, 0.0, oy - 0.02, zw, math.pi, doorm, False)
    add_window(b, ox - 0.02, 0.0, zw, math.pi / 2.0, doorm, False)
    add_window(b, -ox + 0.02, 0.0, zw, -math.pi / 2.0, doorm, False)
    obj = b.finish("House_%02d" % (i + 1), "env", smooth=False, origin=(x, y, gz))
    obj.rotation_euler = (0.0, 0.0, rot_z)
    obj["wt_role"] = "house"
    world_smoke = Matrix.Rotation(rot_z, 3, 'Z') @ local_smoke + Vector((x, y, gz))
    G["smoke"].append(world_smoke)
    G["house_angles"].append(a)
    # Ánh sáng ấm trước nhà
    if i < max(2, P["lamp_lights"] // 2):
        front = Vector((-math.cos(a), -math.sin(a), 0.0))
        lp = Vector((x, y, gz + 1.6)) + front * 3.4
        ld, o = make_point_light("HouseLight_%02d" % (i + 1), lp, (1.0, 0.62, 0.30), 40.0, 0.5)
        G["warm_lights"].append((ld, 0.7))


def build_village(P):
    rnd = random.Random(RANDOM_SEED + 31)
    n = P["houses"]
    for i in range(n):
        t = i / float(max(1, n - 1))
        a = math.radians(-50.0 + 280.0 * t) + rnd.uniform(-0.04, 0.04)
        rr = 17.0 + (2.5 if i % 2 else 0.0) + rnd.uniform(0.0, 1.2)
        build_house(i, a, rr, rnd, P)


def build_fence(P):
    b = MeshBuilder()
    step = P["fence_step"]
    R = 14.2
    a0 = math.radians(-65.0)
    a1 = math.radians(245.0)
    n = max(4, int((a1 - a0) * R / step))
    prev = None
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / float(n)
        x = R * math.cos(a)
        y = R * math.sin(a)
        gz = ground_h(x, y)
        h = 0.9
        b.box((x, y, gz + h / 2.0 - 0.05), (0.10, 0.10, h), M["WoodDark"], rz=a)
        b.box((x, y, gz + h), (0.14, 0.14, 0.05), M["Snow"], rz=a)
        if prev is not None:
            px, py, pz = prev
            mx = (x + px) / 2.0
            my = (y + py) / 2.0
            ln = math.hypot(x - px, y - py)
            ang = math.atan2(y - py, x - px)
            zbase = (gz + pz) / 2.0
            for hz in (0.32, 0.66):
                b.box((mx, my, zbase + hz), (ln, 0.05, 0.07), M["WoodWarm"], rz=ang)
                b.box((mx, my, zbase + hz + 0.05), (ln * 0.9, 0.06, 0.03), M["Snow"], rz=ang)
        prev = (x, y, gz)
    b.finish("Fence_Ring", "env")


def build_lamps(P):
    b = MeshBuilder()
    n = P["lamps"]
    R = 11.6
    rs = max(5, P["round_seg"] // 2)
    for i in range(n):
        a = math.radians(-70.0 + i * (300.0 / float(max(1, n - 1))))
        x = R * math.cos(a)
        y = R * math.sin(a)
        gz = ground_h(x, y)
        top = gz + 2.9
        b.cyl((x, y, gz - 0.05), (x, y, top), 0.06, 0.04, M["LampIron"], seg=rs)
        b.cyl((x, y, gz - 0.05), (x, y, gz + 0.4), 0.12, 0.07, M["LampIron"], seg=rs)
        b.box((x, y, top + 0.22), (0.30, 0.30, 0.44), M["LampGlow"])
        b.box((x, y, top + 0.02), (0.38, 0.38, 0.05), M["LampIron"])
        b.cyl((x, y, top + 0.46), (x, y, top + 0.72), 0.28, 0.0, M["LampIron"], seg=4)
        b.sphere((x, y, top + 0.74), 0.12, M["Snow"], seg=6, rings=3, scale=(1.3, 1.3, 0.7))
        b.sphere((x, y, gz + 0.02), 0.5, M["Snow"], seg=6, rings=3, scale=(1.3, 1.3, 0.3))
        pos = Vector((x, y, top + 0.22))
        G["lamp_pos"].append(pos)
        if i < P["lamp_lights"]:
            ld, o = make_point_light("LampLight_%02d" % (i + 1), pos + Vector((0.0, 0.0, 0.1)),
                                     (1.0, 0.70, 0.32), 60.0, 0.15)
            G["warm_lights"].append((ld, 1.0))
    obj = b.finish("StreetLamps", "env")
    if obj is not None:
        obj["wt_role"] = "street_lamps"


# =============================================================================
#  ĐƯỜNG RAY VÀ ĐOÀN TÀU
# =============================================================================
def build_track(P):
    b = MeshBuilder()
    R = TRACK_R
    seg = P["track_seg"]
    polar_grid(b, [R - 0.75, R + 0.75], seg, lambda k, r, a: 0.10,
               lambda z, rm, am: M["TrackBed"])
    ns = int(2.0 * math.pi * R / 0.42)
    for i in range(ns):
        a = 2.0 * math.pi * i / ns
        b.box((R * math.cos(a), R * math.sin(a), 0.15), (1.0, 0.14, 0.10), M["Sleeper"], rz=a)
    for off, mat, rad, z in ((R - 0.27, M["Rail"], 0.03, 0.23), (R + 0.27, M["Rail"], 0.03, 0.23),
                              (R - 0.80, M["Snow"], 0.10, 0.10), (R + 0.80, M["Snow"], 0.10, 0.10)):
        pts = []
        for i in range(seg + 1):
            a = 2.0 * math.pi * i / seg
            pts.append(Vector((off * math.cos(a), off * math.sin(a), z)))
        b.tube(pts, [rad] * (seg + 1), mat, seg=4, cap_start=False, cap_end=False)
    b.finish("Train_Track", "env")


def add_wheel(b, x, y, z, r, rs):
    b.cyl((x - 0.03, y, z), (x + 0.03, y, z), r, r, M["TrainBlack"], seg=rs)
    b.cyl((x - 0.04, y, z), (x + 0.04, y, z), r * 0.35, r * 0.35, M["Gold"], seg=6)


def make_loco(P):
    rs = P["round_seg"]
    b = MeshBuilder()
    b.box((0.0, 0.0, 0.18), (0.64, 1.9, 0.10), M["TrainBlack"])
    b.cyl((0.0, -0.15, 0.55), (0.0, 0.75, 0.55), 0.27, 0.27, M["TrainGreen"], seg=rs)
    b.cyl((0.0, 0.75, 0.55), (0.0, 0.88, 0.55), 0.29, 0.29, M["TrainBlack"], seg=rs)
    b.cyl((0.0, 0.66, 0.76), (0.0, 0.66, 1.04), 0.07, 0.11, M["TrainBlack"], seg=rs)
    b.cyl((0.0, 0.66, 1.04), (0.0, 0.66, 1.09), 0.13, 0.13, M["Gold"], seg=rs)
    b.sphere((0.0, 0.22, 0.84), 0.10, M["Gold"], seg=rs, rings=max(3, rs // 2))
    b.box((0.0, -0.55, 0.62), (0.62, 0.62, 0.70), M["TrainRed"])
    b.box((0.0, -0.55, 1.0), (0.74, 0.74, 0.06), M["TrainBlack"])
    for sx in (-1.0, 1.0):
        b.box((sx * 0.32, -0.55, 0.70), (0.03, 0.24, 0.24), M["WindowGlow"])
    b.sphere((0.0, 0.91, 0.55), 0.07, M["LocoLamp"], seg=8, rings=4)
    b.box((0.0, 0.98, 0.22), (0.50, 0.14, 0.12), M["TrainYellow"])
    for y in (-0.55, 0.0, 0.55):
        for sx in (-1.0, 1.0):
            add_wheel(b, sx * 0.31, y, 0.15, 0.15, rs)
    return b


def make_car(P, i, kind):
    rs = P["round_seg"]
    b = MeshBuilder()
    colors = [M["TrainRed"], M["TrainBlue"], M["TrainYellow"], M["TrainGreen"]]
    col = colors[i % len(colors)]
    b.box((0.0, 0.0, 0.18), (0.62, 1.15, 0.08), M["TrainBlack"])
    if kind == "tender":
        b.box((0.0, 0.0, 0.45), (0.58, 0.95, 0.40), M["TrainBlack"])
        b.sphere((0.0, 0.0, 0.66), 0.30, M["Coal"], seg=8, rings=4, scale=(1.0, 1.4, 0.55))
    else:
        gm = [M["RedMatte"], M["GreenMatte"], M["BlueMatte"], M["PurpleMatte"]]
        b.box((0.0, 0.0, 0.26), (0.60, 1.10, 0.06), col)
        for sx in (-1.0, 1.0):
            b.box((sx * 0.29, 0.0, 0.44), (0.04, 1.10, 0.32), col)
        for sy in (-1.0, 1.0):
            b.box((0.0, sy * 0.53, 0.44), (0.54, 0.04, 0.32), col)
        b.box((-0.08, -0.20, 0.50), (0.24, 0.24, 0.24), gm[i % 4])
        b.box((-0.08, -0.20, 0.50), (0.26, 0.05, 0.26), M["Gold"])
        b.box((0.10, 0.25, 0.48), (0.20, 0.20, 0.20), gm[(i + 2) % 4])
        b.box((0.10, 0.25, 0.48), (0.05, 0.22, 0.22), M["Silver"])
    for y in (-0.35, 0.35):
        for sx in (-1.0, 1.0):
            add_wheel(b, sx * 0.31, y, 0.12, 0.12, rs)
    b.box((0.0, 0.62, 0.20), (0.05, 0.14, 0.04), M["TrainBlack"])
    b.box((0.0, -0.62, 0.20), (0.05, 0.14, 0.04), M["TrainBlack"])
    return b


def make_puff(name, pos, k, n, period, rise, parent):
    o = bpy.data.objects.new(name, G["puff_mesh"])
    o.location = pos
    link_obj(o, "anim")
    if parent is not None:
        o.parent = parent
    ph = int(period * k / float(max(1, n)))
    fr = [1 + ph, 1 + ph + period]
    anim_prop(o, "location", 2, fr, [pos.z, pos.z + rise])
    anim_prop(o, "location", 0, fr, [pos.x, pos.x + 1.4 * (rise / 3.2)])
    anim_prop(o, "scale", -1, fr, [(0.12, 0.12, 0.12), (0.55, 0.55, 0.55)])
    return o


def build_smoke_template():
    b = MeshBuilder()
    b.sphere((0.0, 0.0, 0.0), 1.0, M["Smoke"], seg=8, rings=5)
    G["puff_mesh"] = b.to_mesh("Mesh_SmokePuff", smooth=True)


def build_train(P):
    R = TRACK_R
    pivot = bpy.data.objects.new("Train_Pivot", None)
    pivot.empty_display_type = 'CIRCLE'
    pivot.empty_display_size = R
    link_obj(pivot, "anim")
    anim_prop(pivot, "rotation_euler", 2, [1, 601], [0.0, 2.0 * math.pi])
    ncar = 4 if P["tiers"] >= 14 else 3
    items = [("Train_Loco", make_loco(P), 2.0), ("Train_Tender", make_car(P, 0, "tender"), 1.2)]
    for i in range(ncar):
        items.append(("Train_Car_%02d" % (i + 1), make_car(P, i, "cargo"), 1.25))
    gap = 0.12
    cum = items[0][2] / 2.0
    loco_obj = None
    for idx, (name, b, ln) in enumerate(items):
        if idx == 0:
            s = 0.0
        else:
            cum += gap + ln / 2.0
            s = -cum
            cum += ln / 2.0
        th = s / R
        obj = b.finish(name, "anim", smooth=False, origin=(0.0, 0.0, 0.0))
        obj.parent = pivot
        obj.location = (R * math.cos(th), R * math.sin(th), 0.26)
        obj.rotation_euler = (0.0, 0.0, th)
        obj["wt_role"] = "train"
        if idx == 0:
            loco_obj = obj
    if loco_obj is not None:
        ld, lo = make_point_light("Train_Headlight", (0.0, 1.2, 0.7), (1.0, 0.85, 0.5), 10.0, 0.1)
        lo.parent = loco_obj
        G["warm_lights"].append((ld, 0.12))
        npuff = 3 if P["tiers"] >= 16 else (2 if P["tiers"] >= 14 else 1)
        for k in range(npuff):
            make_puff("Train_Steam_%d" % (k + 1), Vector((0.0, 0.66, 1.15)), k, npuff, 90, 1.3, loco_obj)
    G["pivot"] = pivot


# =============================================================================
#  CÂY THÔNG CHÍNH
# =============================================================================
def build_tree(P):
    rnd = random.Random(RANDOM_SEED)
    bark = MeshBuilder()
    fol = MeshBuilder()
    snow = MeshBuilder()
    G["branches"] = []
    fm = [M["PineDark"], M["PineMid"], M["PineLight"]]
    # Thân cây
    n = 14
    tp = []
    tr = []
    for i in range(n + 1):
        t = i / float(n)
        wob = 0.04 * math.sin(t * 8.0)
        tp.append(Vector((wob, wob * 0.5, -0.35 + (TREE_H - 0.1) * t)))
        tr.append(lerp(0.55, 0.09, t ** 0.75))
    bark.tube(tp, tr, M["Bark"], seg=P["trunk_seg"])
    for i in range(6):
        a = 2.0 * math.pi * i / 6.0 + 0.3
        ca = math.cos(a)
        sa = math.sin(a)
        bark.tube([Vector((0.2 * ca, 0.2 * sa, 0.55)), Vector((0.8 * ca, 0.8 * sa, 0.20)),
                   Vector((1.35 * ca, 1.35 * sa, -0.02))], [0.20, 0.14, 0.07], M["Bark"], seg=5)
    # Các tầng cành
    tiers = P["tiers"]
    z_lo = TREE_BASE
    z_hi = TREE_H - 1.1
    golden = 2.39996323
    for ti in range(tiers):
        f = ti / float(max(1, tiers - 1))
        z = lerp(z_lo, z_hi, f)
        nb = int(round(lerp(P["br_max"], P["br_min"], f)))
        rt = tree_radius_at(z)
        for bi in range(nb):
            a = 2.0 * math.pi * bi / nb + ti * golden * 0.5 + rnd.uniform(-0.18, 0.18)
            L = rt * rnd.uniform(0.86, 1.08)
            zz = z + rnd.uniform(-0.12, 0.12)
            info = {"z": zz, "a": a, "L": L, "ti": ti}
            G["branches"].append(info)
            dirv = Vector((math.cos(a), math.sin(a), 0.0))
            side = Vector((-math.sin(a), math.cos(a), 0.0))
            bseg = P["br_seg"]
            pts = [branch_point(info, i / float(bseg)) for i in range(bseg + 1)]
            kk = clamp(L / 4.0, 0.35, 1.0)
            radii = [0.085 * (1.0 - 0.85 * (i / float(bseg))) * kk for i in range(bseg + 1)]
            bark.tube(pts, radii, M["Bark"], seg=max(3, min(5, bseg)), cap_start=False)
            # Lớp lá nền (dải cong)
            left = []
            right = []
            for i in range(bseg + 1):
                s = i / float(bseg)
                w = (0.14 * L + 0.08) * math.sin(math.pi * s * 0.9 + 0.15)
                p = pts[i]
                left.append(p + side * w + Vector((0.0, 0.0, -0.15 * w)))
                right.append(p - side * w + Vector((0.0, 0.0, -0.15 * w)))
            for i in range(bseg):
                fol.quad(left[i], left[i + 1], right[i + 1], right[i], M["PineDark"])
            # Cành con hai bên
            nt = P["twigs"]
            for k in range(nt):
                s = 0.18 + 0.78 * (k + rnd.random() * 0.7) / nt
                base = branch_point(info, s)
                for sgn in (-1.0, 1.0):
                    ang = a + sgn * rnd.uniform(0.75, 1.15)
                    tdir = Vector((math.cos(ang), math.sin(ang), -rnd.uniform(0.05, 0.35)))
                    tdir = (tdir + dirv * 0.45).normalized()
                    tl = (L * 0.30 * (1.0 - 0.5 * s) + 0.25) * rnd.uniform(0.85, 1.15)
                    add_twig(fol, base, tdir, tl, P["needles"], P["nlen"], P["nw"], fm, rnd)
                    if P["card"]:
                        add_card(fol, base, tdir, tl, tl * 0.55, M["PineMid"])
            # Cành ở đầu mút
            tipp = branch_point(info, 1.0)
            for c in range(P["caps"]):
                ang = a + rnd.uniform(-0.35, 0.35)
                tdir = Vector((math.cos(ang), math.sin(ang), -0.2)).normalized()
                tl = L * 0.28 + 0.25
                add_twig(fol, tipp, tdir, tl, P["needles"], P["nlen"], P["nw"], fm, rnd)
                if P["card"]:
                    add_card(fol, tipp, tdir, tl, tl * 0.5, M["PineLight"])
            # Tuyết trên cành
            su = P["snow_u"]
            for u in range(su):
                s = 0.28 + 0.68 * (u + rnd.random() * 0.8) / su
                p = branch_point(info, s) + Vector((0.0, 0.0, 0.09))
                rad = 0.20 + 0.22 * (1.0 - s)
                snow.sphere(p, rad, M["Snow"], seg=6, rings=3, scale=(1.3, 0.9, 0.3),
                            rot=Matrix.Rotation(a, 4, 'Z'))
    # Ngọn cây
    top = Vector((0.0, 0.0, TREE_H - 1.5))
    for i in range(8):
        a = 2.0 * math.pi * i / 8.0 + 0.2
        d = Vector((math.cos(a) * 0.55, math.sin(a) * 0.55, 1.0))
        L2 = rnd.uniform(0.9, 1.3)
        p0 = top + Vector((0.0, 0.0, rnd.uniform(0.0, 0.4)))
        add_twig(fol, p0, d, L2, max(5, P["needles"]), P["nlen"] * 0.9, P["nw"], fm, rnd, droop=0.05)
        add_card(fol, p0, d, L2, L2 * 0.4, M["PineMid"])
    bark.cyl((0.0, 0.0, TREE_H - 1.4), (0.0, 0.0, TREE_H + 0.1), 0.09, 0.0, M["PineMid"], seg=5)
    snow.sphere((0.0, 0.0, TREE_H - 1.0), 0.4, M["Snow"], seg=6, rings=3, scale=(1.0, 1.0, 0.5))
    bark.finish("Tree_Trunk_Branches", "tree", smooth=False)
    fol.finish("Tree_Foliage", "tree", smooth=False)
    snow.finish("Tree_Snow", "tree", smooth=True)


def build_garland(P):
    wire = MeshBuilder()
    bulbs = MeshBuilder()
    bm = [M["BulbRed"], M["BulbGold"], M["BulbGreen"], M["BulbBlue"], M["BulbPink"], M["BulbWhite"]]
    cnt = 0
    for si in range(P["strings"]):
        N = P["string_pts"]
        turns = 7.5 + si * 1.5
        pts = []
        for i in range(N + 1):
            t = i / float(N)
            z = lerp(TREE_H - 1.3, 1.9, t)
            ang = turns * 2.0 * math.pi * t + si * math.pi
            r = tree_radius_at(z + 0.35) * 0.93 + 0.05
            pts.append(Vector((r * math.cos(ang), r * math.sin(ang), z)))
        wire.tube(pts, [0.012] * (N + 1), M["Wire"], seg=4)
        for i in range(1, N, 3):
            c = pts[i] + Vector((0.0, 0.0, -0.06))
            bulbs.sphere(c, 0.055, bm[cnt % len(bm)], seg=P["bulb_seg"],
                         rings=max(3, P["bulb_seg"] // 2))
            cnt += 1
    wire.finish("TreeLights_Wire", "decor")
    bulbs.finish("TreeLights_Bulbs", "decor", smooth=True)


def build_star(P):
    c = Vector((0.0, 0.0, TREE_H + 0.42))
    R = 0.62
    r = 0.27
    depth = 0.16
    pts = []
    for k in range(10):
        ang = math.pi / 2.0 + k * math.pi / 5.0
        rad = R if k % 2 == 0 else r
        pts.append((c.x + rad * math.cos(ang), c.y, c.z + rad * math.sin(ang)))
    F = (c.x, c.y - depth, c.z)
    B = (c.x, c.y + depth, c.z)
    b = MeshBuilder()
    for k in range(10):
        p = pts[k]
        q = pts[(k + 1) % 10]
        b.tri(F, p, q, M["StarGold"])
        b.tri(B, q, p, M["StarGold"])
    star = b.finish("TreeStar", "decor", smooth=False, origin=c)
    b = MeshBuilder()
    b.sphere(c, 1.1, M["StarGlow"], seg=12, rings=6)
    glow = b.finish("TreeStar_Glow", "decor", smooth=True, origin=c)
    if star is not None:
        anim_prop(star, "scale", -1, [1, 61, 121],
                  [(1.0, 1.0, 1.0), (1.08, 1.08, 1.08), (1.0, 1.0, 1.0)], interp='BEZIER')
        star["wt_role"] = "star"
    if glow is not None:
        anim_prop(glow, "scale", -1, [1, 91, 181],
                  [(1.0, 1.0, 1.0), (1.25, 1.25, 1.25), (1.0, 1.0, 1.0)], interp='BEZIER')


ORN_VARIANTS = [("MetalRed", "RedMetal"), ("MetalGold", "Gold"), ("MetalSilver", "Silver"),
                ("MetalBlue", "BlueMetal"), ("MetalGreen", "GreenMetal"), ("MetalCopper", "Copper"),
                ("GlassClear", "GlassClear"), ("GlassRose", "GlassRose"), ("GlassBlue", "GlassBlue")]


def build_ornaments(P):
    rnd = random.Random(RANDOM_SEED + 5)
    seg = P["orn_seg"]
    for key, mk in ORN_VARIANTS:
        b = MeshBuilder()
        b.sphere((0.0, 0.0, 0.0), 1.0, M[mk], seg=seg, rings=max(4, seg // 2))
        b.cyl((0.0, 0.0, 0.90), (0.0, 0.0, 1.22), 0.26, 0.26, M["Gold"], seg=8)
        b.torus((0.0, 0.0, 1.36), 0.13, 0.03, M["Gold"], seg=10, seg2=5,
                rot=Matrix.Rotation(math.pi / 2.0, 4, 'X'))
        G["orn_templates"][key] = b.to_mesh("Mesh_Orn_" + key, smooth=True)
    br = G["branches"]
    nbr = len(br)
    for i in range(P["n_orn"]):
        key = ORN_VARIANTS[i % len(ORN_VARIANTS)][0]
        info = br[int(((i * 0.6180339887) % 1.0) * nbr)]
        s = rnd.uniform(0.55, 0.95)
        size = rnd.choice([0.11, 0.14, 0.17, 0.20])
        p = branch_point(info, s) + Vector((0.0, 0.0, -0.10 - size * 1.05))
        o = bpy.data.objects.new("Ornament_%s_%02d" % (key, i + 1), G["orn_templates"][key])
        o.location = p
        o.scale = (size, size, size)
        o.rotation_euler = (0.0, 0.0, rnd.uniform(0.0, 6.283))
        o["ornament_type"] = key
        o["ornament_size"] = size
        link_obj(o, "decor")


def build_wishes(P):
    rnd = random.Random(RANDOM_SEED + 9)
    b = MeshBuilder()
    b.box((0.0, 0.0, -0.16), (0.24, 0.012, 0.32), M["WishPaper"])
    b.torus((0.0, 0.0, 0.01), 0.04, 0.01, M["Gold"], seg=8, seg2=4,
            rot=Matrix.Rotation(math.pi / 2.0, 4, 'X'))
    tag_mesh = b.to_mesh("Mesh_WishTag", smooth=False)
    n = P["n_wish"]
    for i in range(n):
        t = (i + 0.5) / float(n)
        z = lerp(2.4, TREE_H - 2.6, t)
        a = i * 2.39996323
        r = tree_radius_at(z) * 0.95
        pos = Vector((r * math.cos(a), r * math.sin(a), z))
        rz = a - math.pi / 2.0
        e = make_empty("WishAnchor_%02d" % (i + 1), "anchors", pos, rot_z=rz, display='ARROWS',
                       size=0.25, props={"type": "wish_anchor", "wish_index": i,
                                         "outward_angle": a})
        tag = bpy.data.objects.new("WishTag_%02d" % (i + 1), tag_mesh)
        tag.location = pos
        tag.rotation_euler = (0.0, 0.0, rz)
        tag["anchor"] = e.name
        tag["wish_index"] = i
        link_obj(tag, "decor")
    nd = P["n_deco"]
    for i in range(nd):
        t = (i + 0.5) / float(nd)
        z = lerp(2.0, TREE_H - 2.0, t)
        a = i * 2.39996323 + 1.1
        r = tree_radius_at(z) * 0.97
        pos = Vector((r * math.cos(a), r * math.sin(a), z))
        make_empty("DecorSlot_%02d" % (i + 1), "anchors", pos, rot_z=a - math.pi / 2.0,
                   display='SPHERE', size=0.18,
                   props={"type": "decor_slot", "slot_index": i, "outward_angle": a})


def build_candy(P):
    rnd = random.Random(RANDOM_SEED + 51)
    pts = []
    for i in range(7):
        pts.append(Vector((0.0, 0.0, -0.62 + 0.62 * i / 6.0)))
    for i in range(1, 9):
        t = math.pi - math.pi * i / 8.0
        pts.append(Vector((0.14 + 0.14 * math.cos(t), 0.0, 0.14 * math.sin(t))))
    pts.append(Vector((0.28, 0.0, -0.05)))
    pts.append(Vector((0.28, 0.0, -0.12)))
    b = MeshBuilder()
    nseg = len(pts) - 1
    s = 0
    k = 0
    while s < nseg:
        e = min(s + 2, nseg)
        mat = M["RedMatte"] if k % 2 == 0 else M["WhiteMatte"]
        sub = pts[s:e + 1]
        b.tube(sub, [0.028] * len(sub), mat, seg=6, cap_start=(s == 0), cap_end=(e == nseg))
        s = e
        k += 1
    mesh = b.to_mesh("Mesh_CandyCane", smooth=True)
    br = G["branches"]
    for i in range(P["candy"]):
        info = br[int((((i + 0.37) * 0.6180339887) % 1.0) * len(br))]
        p = branch_point(info, rnd.uniform(0.55, 0.92))
        o = bpy.data.objects.new("CandyCane_%02d" % (i + 1), mesh)
        o.location = p + Vector((0.0, 0.0, -0.05))
        o.rotation_euler = (0.0, 0.0, rnd.uniform(0.0, 6.283))
        sc = rnd.uniform(1.0, 1.4)
        o.scale = (sc, sc, sc)
        link_obj(o, "decor")


# =============================================================================
#  NGƯỜI TUYẾT, XE TRƯỢT, QUÀ, CÂY NHỎ, TUYẾT
# =============================================================================
def build_snowman(P):
    rs = max(10, P["round_seg"])
    rg = max(4, rs // 2)
    b = MeshBuilder()
    b.sphere((0.0, 0.0, 0.55), 0.60, M["Snow"], seg=rs, rings=rg)
    b.sphere((0.0, 0.0, 1.40), 0.45, M["Snow"], seg=rs, rings=rg)
    b.sphere((0.0, 0.0, 2.10), 0.33, M["Snow"], seg=rs, rings=rg)
    for sx in (-0.11, 0.11):
        b.sphere((sx, -0.29, 2.18), 0.04, M["Coal"], seg=6, rings=4)
    b.cyl((0.0, -0.30, 2.10), (0.0, -0.62, 2.10), 0.055, 0.0, M["Carrot"], seg=6)
    for j in range(5):
        ang = math.radians(-60.0 + 30.0 * j)
        b.sphere((0.14 * math.sin(ang), -0.30, 2.00 - 0.03 * math.cos(ang)), 0.025,
                 M["Coal"], seg=5, rings=3)
    for dz in (-0.15, 0.0, 0.15):
        b.sphere((0.0, -0.43, 1.40 + dz), 0.045, M["Coal"], seg=6, rings=4)
    b.cyl((0.0, 0.0, 2.36), (0.0, 0.0, 2.40), 0.40, 0.40, M["Coal"], seg=12)
    b.cyl((0.0, 0.0, 2.40), (0.0, 0.0, 2.74), 0.24, 0.24, M["Coal"], seg=12)
    b.cyl((0.0, 0.0, 2.40), (0.0, 0.0, 2.50), 0.25, 0.25, M["RedMatte"], seg=12)
    b.torus((0.0, 0.0, 1.78), 0.30, 0.07, M["RedMatte"], seg=16, seg2=6)
    b.box((0.15, -0.30, 1.55), (0.12, 0.06, 0.45), M["RedMatte"])
    b.tube([Vector((0.40, 0.0, 1.55)), Vector((0.70, 0.03, 1.80)), Vector((0.98, 0.06, 1.98))],
           [0.03, 0.025, 0.015], M["Bark"], seg=5)
    b.tube([Vector((-0.40, 0.0, 1.55)), Vector((-0.70, 0.03, 1.70)), Vector((-0.98, 0.06, 1.62))],
           [0.03, 0.025, 0.015], M["Bark"], seg=5)
    a = math.radians(-30.0)
    x = 6.6 * math.cos(a)
    y = 6.6 * math.sin(a)
    obj = b.finish("Snowman", "decor", smooth=True, origin=(x, y, ground_h(x, y) - 0.1))
    obj.rotation_euler = (0.0, 0.0, 0.35)
    obj["wt_role"] = "snowman"


def build_sleigh(P):
    b = MeshBuilder()
    for sy in (-0.42, 0.42):
        pts = []
        for i in range(13):
            t = i / 12.0
            z = 0.10
            if t > 0.8:
                z += ((t - 0.8) / 0.2) ** 2.0 * 0.55
            pts.append(Vector((lerp(-1.1, 1.15, t), sy, z)))
        b.tube(pts, [0.035] * 13, M["Gold"], seg=6)
        for sx in (-0.7, 0.1, 0.8):
            b.box((sx, sy, 0.22), (0.06, 0.06, 0.25), M["Gold"])
    b.box((0.0, 0.0, 0.38), (2.0, 1.0, 0.08), M["SleighRed"])
    side = [(-1.0, 0.0), (1.05, 0.0), (1.35, 0.55), (1.2, 0.8), (-0.8, 0.8), (-1.0, 0.7)]
    side = [(px, pz + 0.42) for (px, pz) in side]
    b.extrude_xz(side, 0.46, 0.52, M["SleighRed"])
    b.extrude_xz(side, -0.52, -0.46, M["SleighRed"])
    b.box((-0.30, 0.0, 0.50), (0.70, 0.80, 0.12), M["SkirtRed"])
    b.box((-0.85, 0.0, 0.85), (0.12, 0.90, 0.50), M["SleighRed"])
    b.sphere((0.40, 0.0, 0.80), 0.38, M["Sack"], seg=10, rings=6, scale=(1.0, 1.0, 1.1))
    b.torus((0.40, 0.0, 1.12), 0.12, 0.03, M["Gold"], seg=10, seg2=5)
    b.box((0.75, 0.25, 0.55), (0.25, 0.25, 0.25), M["BlueMatte"])
    b.box((0.75, 0.25, 0.55), (0.27, 0.05, 0.27), M["Gold"])
    a = math.radians(-150.0)
    x = 6.8 * math.cos(a)
    y = 6.8 * math.sin(a)
    obj = b.finish("Sleigh", "decor", smooth=False, origin=(x, y, ground_h(x, y)))
    obj.rotation_euler = (0.0, 0.0, math.radians(-25.0))
    obj["wt_role"] = "sleigh"


def build_gifts(P):
    rnd = random.Random(RANDOM_SEED + 21)
    wraps = [M["RedMatte"], M["GreenMatte"], M["BlueMatte"], M["PurpleMatte"], M["WhiteMatte"]]
    ribs = [M["Gold"], M["Silver"], M["RedMetal"]]
    for i in range(P["gifts"]):
        a = 2.39996323 * i + 0.3
        r = rnd.uniform(1.9, 4.3)
        x = r * math.cos(a)
        y = r * math.sin(a)
        s = rnd.uniform(0.35, 0.85)
        w = s * rnd.uniform(0.9, 1.4)
        d = s * rnd.uniform(0.9, 1.3)
        wrap = wraps[i % len(wraps)]
        rib = ribs[(i // 2) % len(ribs)]
        b = MeshBuilder()
        b.box((0.0, 0.0, s / 2.0), (w, d, s), wrap)
        b.box((0.0, 0.0, s / 2.0), (0.09, d + 0.02, s + 0.02), rib)
        b.box((0.0, 0.0, s / 2.0), (w + 0.02, 0.09, s + 0.02), rib)
        b.sphere((0.07, 0.0, s + 0.05), 0.07, rib, seg=6, rings=4, scale=(1.2, 0.6, 0.8))
        b.sphere((-0.07, 0.0, s + 0.05), 0.07, rib, seg=6, rings=4, scale=(1.2, 0.6, 0.8))
        obj = b.finish("Gift_%02d" % (i + 1), "decor", smooth=False,
                       origin=(x, y, ground_h(x, y)))
        obj.rotation_euler = (0.0, 0.0, rnd.uniform(0.0, 6.283))
        obj["wt_role"] = "gift"


def build_minipines(P):
    rnd = random.Random(RANDOM_SEED + 71)
    bm = [M["BulbRed"], M["BulbGold"], M["BulbBlue"], M["BulbPink"]]
    angles = [25.0, 85.0, 145.0, 205.0, 320.0]
    for i in range(P["minitrees"]):
        a = math.radians(angles[i % len(angles)])
        x = 7.0 * math.cos(a)
        y = 7.0 * math.sin(a)
        h = rnd.uniform(2.2, 3.0)
        r = rnd.uniform(0.9, 1.15)
        b = MeshBuilder()
        add_pine(b, 0.0, 0.0, 0.0, h, r, 5, 7, M["PineMid"], True, rnd)
        for k in range(14):
            t = k / 14.0
            z = h * (0.2 + 0.65 * t)
            rad = r * (1.0 - 0.9 * t) * 0.8
            ang = k * 2.4
            b.sphere((rad * math.cos(ang), rad * math.sin(ang), z), 0.05, bm[k % len(bm)],
                     seg=5, rings=3)
        b.sphere((0.0, 0.0, h * 0.98), 0.09, M["StarGold"], seg=6, rings=4)
        obj = b.finish("MiniPine_%02d" % (i + 1), "decor", smooth=False,
                       origin=(x, y, ground_h(x, y)))
        obj["wt_role"] = "mini_pine"


def build_drifts(P):
    rnd = random.Random(RANDOM_SEED + 61)
    b = MeshBuilder()
    for i in range(18 if P["tiers"] >= 14 else 10):
        a = rnd.uniform(0.0, 2.0 * math.pi)
        r = rnd.uniform(4.6, 7.0)
        x = r * math.cos(a)
        y = r * math.sin(a)
        b.sphere((x, y, ground_h(x, y) - 0.02), rnd.uniform(0.5, 1.0), M["Snow"], seg=8, rings=4,
                 scale=(1.6, 1.0, 0.22), rot=Matrix.Rotation(a, 4, 'Z'))
    b.finish("Snow_Drifts", "env", smooth=True)


def build_props(P):
    build_snowman(P)
    build_sleigh(P)
    build_gifts(P)
    build_minipines(P)
    build_drifts(P)


def build_snowfall(P):
    rnd = random.Random(RANDOM_SEED + 81)
    base = max(60, P["flakes"] // 3)
    b = MeshBuilder()
    for i in range(base):
        rr = 40.0 * math.sqrt(rnd.random())
        a = rnd.uniform(0.0, 2.0 * math.pi)
        x = rr * math.cos(a)
        y = rr * math.sin(a)
        z = rnd.uniform(0.0, 12.0)
        s = rnd.uniform(0.04, 0.09)
        u = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))
        if u.length < 0.1:
            u = Vector((1.0, 0.0, 0.0))
        u.normalize()
        v = u.cross(Vector((0.0, 0.0, 1.0)))
        if v.length < 0.1:
            v = u.cross(Vector((1.0, 0.0, 0.0)))
        v.normalize()
        for k in range(3):
            c = Vector((x, y, z + 12.0 * k))
            b.quad(c + (u + v) * s, c + (u - v) * s, c - (u + v) * s, c - (u - v) * s, M["Snowflake"])
    obj = b.finish("Snowfall_Flakes", "anim", smooth=False)
    if obj is not None:
        anim_prop(obj, "location", 2, [1, 201], [0.0, -12.0])
        obj["wt_role"] = "snowfall"


def build_smoke(P):
    build_smoke_template()
    npuff = 3 if P["tiers"] >= 16 else (2 if P["tiers"] >= 14 else 1)
    for ci, pos in enumerate(G["smoke"]):
        for k in range(npuff):
            make_puff("Smoke_%02d_%d" % (ci + 1, k + 1), pos, k, npuff, 150, 3.2, None)


def build_anchors_misc(P):
    make_empty("Anchor_TreeTop", "anchors", (0.0, 0.0, TREE_H + 0.4), display='SPHERE', size=0.3,
               props={"type": "tree_top"})
    make_empty("Anchor_TreeCenter", "anchors", (0.0, 0.0, TREE_H * 0.5), display='PLAIN_AXES',
               size=0.5, props={"type": "tree_center", "tree_height": TREE_H})
    make_empty("Anchor_GroundCenter", "anchors", (0.0, 0.0, 0.0), display='PLAIN_AXES', size=0.5,
               props={"type": "ground_center", "track_radius": TRACK_R})


# =============================================================================
#  THỜI ĐIỂM TRONG NGÀY
# =============================================================================
CLOUD_COLORS = {"DAY": (0.95, 0.96, 1.0), "DUSK": (0.95, 0.60, 0.48), "NIGHT": (0.09, 0.12, 0.22)}


def apply_time_of_day(name):
    name = name.upper()
    if name not in TIME_PRESETS:
        name = "NIGHT"
    T = TIME_PRESETS[name]
    scene = G["scene"]
    sv = dir_from(T["elev"], T["azim"])
    G["sun_o"].rotation_euler = (-sv).to_track_quat('-Z', 'Y').to_euler()
    G["sun_d"].color = T["sun_col"]
    G["sun_d"].energy = T["sun_e"]
    G["moon_d"].energy = T["moon_e"] * 0.5      # hệ số 0.5 để ánh trăng dịu hơn
    sky = G.get("sky")
    if sky is not None:
        if not try_set(sky, "sun_elevation", math.radians(T["elev"])):
            try_set(sky, "sun_elevation", 0.0)
        try_set(sky, "sun_rotation", math.radians(T["azim"]))
    if G.get("bg") is not None:
        set_in(G["bg"], "Strength", T["world"])
    if G.get("vol") is not None:
        set_in(G["vol"], "Density", T["fog"])
    try_set(scene.view_settings, "exposure", T["exposure"])
    set_emit("WindowGlow", T["window"])
    set_emit("LampGlow", T["lamp"])
    set_emit("LocoLamp", T["lamp"])
    for k in ("BulbRed", "BulbGold", "BulbGreen", "BulbBlue", "BulbPink", "BulbWhite"):
        set_emit(k, T["bulb"])
    set_emit("WishPaper", T["bulb"] * 0.05)
    set_emit("StarGold", T["star"])
    set_emit("StarGlow", T["star"])
    set_alpha("StarGlow", max(0.0, T["glow_a"]))
    set_emit("Moon", T["moon"])
    set_emit("MoonHalo", T["moon"] * 0.5)
    set_alpha("MoonHalo", max(0.0, T["halo_a"]))
    set_emit("Stars", 4.0 * T["stars_a"])
    set_alpha("Stars", max(0.0, T["stars_a"]))
    set_emit("Snowflake", 0.15 + 0.8 * T["stars_a"])
    set_color("Cloud", CLOUD_COLORS[name])
    for ld in G.get("tree_lights", []):
        ld.energy = T["tree_e"] / 3.0
    if G.get("star_light") is not None:
        G["star_light"].energy = T["star_e"]
    for ld, f in G.get("warm_lights", []):
        ld.energy = T["lamp_e"] * f
    G["tod"] = name


# =============================================================================
#  HOÀN THIỆN, XUẤT GLB, ĐIỀU PHỐI
# =============================================================================
def finalize(scene, quality, tod):
    for key, col in G["cols"].items():
        for o in col.objects:
            o["wt_group"] = key
    root = G["root"]
    root["time_of_day"] = tod
    root["time_presets_json"] = json.dumps(TIME_PRESETS)
    root["triangles_estimate"] = STATS["tris"]
    root["note"] = "Ban do ap dung emissive/anh sang theo time_presets_json trong Three.js"
    for k in list(M.keys()):
        m = M[k]
        if m.users == 0:
            bpy.data.materials.remove(m)
            del M[k]
    for me in list(G["orn_templates"].values()):
        if me.users == 0:
            bpy.data.meshes.remove(me)
    try:
        scene.frame_set(1)
    except Exception:
        pass


def get_export_dir():
    if EXPORT_DIR:
        d = bpy.path.abspath(EXPORT_DIR)
    elif bpy.data.filepath:
        d = os.path.dirname(bpy.data.filepath)
    else:
        d = os.path.expanduser("~")
    try:
        os.makedirs(d, exist_ok=True)
    except Exception:
        pass
    return d


def export_glb(scene, quality):
    try:
        import addon_utils
        addon_utils.enable("io_scene_gltf2", default_set=False, persistent=False)
    except Exception:
        pass
    path = os.path.join(get_export_dir(), "wishtree_%s.glb" % quality.lower())
    kw = dict(filepath=path, export_format='GLB', use_active_scene=True, export_apply=True,
              export_cameras=False, export_lights=EXPORT_LIGHTS, export_extras=True,
              export_yup=True, export_materials='EXPORT', export_animations=True,
              export_animation_mode='ACTIONS', export_force_sampling=True,
              export_optimize_animation_size=True, export_frame_step=2, export_normals=True,
              export_draco_mesh_compression_enable=USE_DRACO,
              export_draco_mesh_compression_level=6)
    try:
        props = set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
        kw = dict((k, v) for k, v in kw.items() if k in props)
    except Exception:
        pass
    try:
        ctx = None
        try:
            ctx = bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0])
        except Exception:
            ctx = None
        if ctx is not None:
            with ctx:
                bpy.ops.export_scene.gltf(**kw)
        else:
            bpy.ops.export_scene.gltf(**kw)
        size = os.path.getsize(path) / 1048576.0 if os.path.exists(path) else 0.0
        log("Da xuat GLB: %s (%.2f MB)" % (path, size))
    except Exception as ex:
        log("Xuat GLB that bai: %s" % ex)
        traceback.print_exc()


def setup_viewport(scene):
    try:
        for win in bpy.context.window_manager.windows:
            for area in win.screen.areas:
                if area.type == 'VIEW_3D':
                    sp = area.spaces.active
                    sp.shading.type = 'MATERIAL'
                    sp.clip_end = 2000.0
                    sp.region_3d.view_perspective = 'CAMERA'
    except Exception:
        pass


def build_scene(quality, tod):
    t0 = time.time()
    cleanup_previous()
    reset_state()
    random.seed(RANDOM_SEED)
    P = QUALITY_PRESETS[quality]
    G["P"] = P
    scene = setup_scene(quality)
    configure_render(scene)
    build_materials()
    build_materials_extra()
    build_world(scene)
    build_lights(scene)
    build_camera(scene)
    steps = [("mat dat", build_ground), ("nui", build_mountains), ("rung", build_forest),
             ("bau troi", build_sky), ("lang", build_village), ("hang rao", build_fence),
             ("den duong", build_lamps), ("duong ray", build_track), ("tau", build_train),
             ("cay thong", build_tree), ("day den", build_garland), ("ngoi sao", build_star),
             ("qua chau", build_ornaments), ("loi chuc", build_wishes), ("keo gay", build_candy),
             ("vat trang tri", build_props), ("tuyet roi", build_snowfall),
             ("khoi", build_smoke), ("diem gan", build_anchors_misc)]
    for label, fn in steps:
        try:
            fn(P)
            log("Xong: " + label)
        except Exception as ex:
            log("LOI o buoc '%s': %s" % (label, ex))
            traceback.print_exc()
    apply_time_of_day(tod)
    finalize(scene, quality, tod)
    log("%s | %s | ~%d tam giac | %d doi tuong | %d vat lieu | %.1f giay" % (
        quality, G.get("tod", tod), STATS["tris"], STATS["objects"], len(M), time.time() - t0))
    return scene


def main():
    quality = QUALITY.upper()
    tod = TIME_OF_DAY.upper()
    if quality not in QUALITY_PRESETS:
        raise ValueError("QUALITY phai la ULTRA, HIGH hoac MEDIUM")
    if tod not in TIME_PRESETS:
        raise ValueError("TIME_OF_DAY phai la DAY, DUSK hoac NIGHT")
    order = [quality]
    if EXPORT_GLB and EXPORT_ALL_QUALITIES:
        order = [q for q in ("MEDIUM", "HIGH", "ULTRA") if q != quality] + [quality]
    scene = None
    for q in order:
        scene = build_scene(q, tod)
        if EXPORT_GLB:
            export_glb(scene, q)
    if scene is not None:
        setup_viewport(scene)
    log("Hoan tat. Canh '%s' dang hien thi (chat luong %s, %s)." % (SCENE_NAME, quality, tod))


main()
