#!/usr/bin/env python3
"""
Dragonfall vertical slice - Arena 01 (full Blender-built map).
Run: blender -b --python build_map.py -- [full|render]
Coordinate contract (Godot Y-up after glTF export):
  Blender (x, y, z_up) -> glTF/Godot (x, z_up, -y).  So Blender y = -Godot z.
  Zombie waypoints (Godot): portal (-18,0,-8) -> (-8,0,-8) -> (-8,0,4)
                             -> (6,0,4) -> (6,0,-6) -> base (18,0,-6)
  Island 40 x 28, top surface around height 0.
Everything (terrain, grass instancing realized to mesh, trees, portal, base,
pads, paving, bridge, fences, torches, detail scatter) is generated here.
Deterministic seed. Target < 150k triangles for phone.
"""
import bpy, bmesh, math, os, sys, json, random
from mathutils import Matrix, Vector, Euler

SEED = 20261227
rng = random.Random(SEED)
OUT = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- waypoints
# Godot (x, z) -> Blender (x, -z)
WP_GODOT = [(-18, -8), (-8, -8), (-8, 4), (6, 4), (6, -6), (18, -6)]
WP = [(x, -z) for (x, z) in WP_GODOT]              # Blender XY
PADS_GODOT = [(-13, -3), (-3, -3), (-13, 8), (1, 9), (11, 1), (11, -12)]
PADS = [(x, -z) for (x, z) in PADS_GODOT]          # Blender XY
PORTAL = WP[0]                                     # (-18, 8)
BASE = WP[-1]                                      # (18, 6)
# stream polyline (Blender XY), crosses path segment C (-8,-4)->(6,-4) near x=-0.6
STREAM = [(0.0, 13.4), (0.5, 10.5), (0.95, 7.2), (0.25, 4.0), (0.65, 1.0),
          (0.0, -1.6), (-0.6, -4.0), (-1.5, -6.6), (-2.45, -9.0), (-3.0, -10.6)]
POND = (-3.0, -11.0); POND_R = 2.05
BRIDGE_S = None  # arc-length of stream crossing along path, computed below

# ---------------------------------------------------------------- helpers
def srgb(hexstr):
    h = hexstr.lstrip('#')
    rgb = [int(h[i:i+2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92 for c in rgb]
    return (*lin, 1.0)

MATS = {}
def mat(name, color, rough=0.85, metallic=0.0, emission=None, e_strength=0.0,
        alpha=1.0, bump=0.0, bump_scale=6.0, cull=True):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = cull
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = srgb(color)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Alpha"].default_value = alpha
    if emission:
        key = "Emission Color" if "Emission Color" in bsdf.inputs else "Emission"
        bsdf.inputs[key].default_value = srgb(emission)
        bsdf.inputs["Emission Strength"].default_value = e_strength
    if bump > 0:  # procedural noise bump (visible in .blend render; GLB keeps flat color)
        nt = m.node_tree
        tex = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 4.0
        noise.inputs["Roughness"].default_value = 0.75
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = bump
        bmp.inputs["Distance"].default_value = 0.35
        nt.links.new(tex.outputs["Generated"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    MATS[name] = m
    return m

def dist_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    cx, cy = ax + t * dx, ay + t * dy
    return math.hypot(px - cx, py - cy), t

def dist_polyline(px, py, line):
    return min(dist_seg(px, py, *line[i], *line[i + 1])[0] for i in range(len(line) - 1))

def dist_path(x, y):   return dist_polyline(x, y, WP)
def dist_stream(x, y): return dist_polyline(x, y, STREAM)
def dist_pads(x, y):   return min(math.hypot(x - px, y - py) for px, py in PADS)

def smoothstep(a, b, v):
    t = max(0.0, min(1.0, (v - a) / (b - a)))
    return t * t * (3 - 2 * t)

def vnoise(x, y):
    xi, yi = math.floor(x), math.floor(y)
    xf, yf = x - xi, y - yi
    def h(i, j):
        s = math.sin(i * 127.1 + j * 311.7) * 43758.5453
        return s - math.floor(s)
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    return (h(xi, yi) * (1 - u) * (1 - v) + h(xi + 1, yi) * u * (1 - v) +
            h(xi, yi + 1) * (1 - u) * v + h(xi + 1, yi + 1) * u * v)

def ground_h(x, y):
    """Terrain height: gentle undulation, flattened near path/pads/portal/base,
    carved stream+pond, rocky falloff at island edge."""
    h = (0.16 * math.sin(x * 0.52 + 1.7) * math.sin(y * 0.47 - 0.6)
         + 0.09 * math.sin(x * 1.25 + 0.4) * math.cos(y * 1.05)
         + 0.14 * (vnoise(x * 0.35 + 9, y * 0.35 + 3) - 0.5))
    f = smoothstep(1.7, 4.6, dist_path(x, y))
    f *= smoothstep(2.0, 3.6, dist_pads(x, y))
    f *= smoothstep(2.6, 4.4, math.hypot(x - PORTAL[0], y - PORTAL[1]))
    f *= smoothstep(2.8, 4.6, math.hypot(x - BASE[0], y - BASE[1]))
    h *= f
    # stream channel + pond basin (carve after flatten so bridge spans it)
    ds = dist_stream(x, y)
    if ds < 1.45:
        target = -0.46 + 0.46 * (ds / 1.45) ** 2
        h = min(h, target)
    dp = math.hypot(x - POND[0], y - POND[1])
    if dp < POND_R + 0.7:
        t = max(0.0, (dp - POND_R * 0.55) / (POND_R * 0.45 + 0.7))
        h = min(h, -0.5 + 0.55 * t * t)
    # island edge falloff (rocky rim)
    de = min(20.0 - abs(x), 14.0 - abs(y))
    if de < 2.3:
        h -= (2.3 - de) ** 2 * 0.20
    return h

# path arc-length table
SEG_LENS = [math.hypot(WP[i+1][0]-WP[i][0], WP[i+1][1]-WP[i][1]) for i in range(len(WP)-1)]
PATH_LEN = sum(SEG_LENS)
def path_point(s):
    s = max(0.0, min(PATH_LEN, s))
    for i, L in enumerate(SEG_LENS):
        if s <= L or i == len(SEG_LENS) - 1:
            t = 0.0 if L == 0 else s / L
            x = WP[i][0] + (WP[i+1][0] - WP[i][0]) * t
            y = WP[i][1] + (WP[i+1][1] - WP[i][1]) * t
            d = Vector((WP[i+1][0] - WP[i][0], WP[i+1][1] - WP[i][1])).normalized()
            return (x, y), d
        s -= L
# bridge crossing: segment C is index 2, from (-8,-4) to (6,-4); crossing x=-0.6
BRIDGE_S = SEG_LENS[0] + SEG_LENS[1] + (-0.6 - WP[2][0])
def bridge_arch(s):
    d = s - BRIDGE_S
    if abs(d) < 2.5:
        return 0.52 * (math.cos(math.pi * d / 5.0) ** 2)
    return 0.0

# ---------------------------------------------------------------- templates
def t_box():
    v = [(-.5,-.5,-.5),(.5,-.5,-.5),(.5,.5,-.5),(-.5,.5,-.5),
         (-.5,-.5,.5),(.5,-.5,.5),(.5,.5,.5),(-.5,.5,.5)]
    f = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(3,7,6,2),(0,4,7,3),(1,2,6,5)]
    return v, f

def t_cyl(sides=8, r_top=1.0, capped=True):
    v, f = [], []
    for i in range(sides):
        a = 2 * math.pi * i / sides
        v.append((math.cos(a), math.sin(a), -0.5))
    for i in range(sides):
        a = 2 * math.pi * i / sides
        v.append((r_top * math.cos(a), r_top * math.sin(a), 0.5))
    for i in range(sides):
        j = (i + 1) % sides
        f.append((i, j, sides + j, sides + i))
    if capped:
        cb, ct = len(v), len(v) + 1
        v += [(0, 0, -0.5), (0, 0, 0.5)]
        for i in range(sides):
            j = (i + 1) % sides
            f.append((cb, j, i))
            f.append((ct, sides + i, sides + j))
    return v, f

def t_ico(subdiv=1):
    t = (1 + math.sqrt(5)) / 2
    v = [(-1,t,0),(1,t,0),(-1,-t,0),(1,-t,0),(0,-1,t),(0,1,t),
         (0,-1,-t),(0,1,-t),(t,0,-1),(t,0,1),(-t,0,-1),(-t,0,1)]
    f = [(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),
         (11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),
         (3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
    v = [tuple(Vector(p).normalized()) for p in v]
    for _ in range(subdiv):
        cache, nf = {}, []
        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache:
                m = (Vector(v[a]) + Vector(v[b])).normalized()
                cache[k] = len(v); v.append(tuple(m))
            return cache[k]
        for a, b, c in f:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            nf += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        f = nf
    return v, f

def t_octa(sides=6, waist=0.42):
    v = [(0, 0, 1.0), (0, 0, -1.0)]
    for i in range(sides):
        a = 2 * math.pi * i / sides
        v.append((waist * math.cos(a), waist * math.sin(a), 0.0))
    f = []
    for i in range(sides):
        j = (i + 1) % sides
        f.append((0, 2 + i, 2 + j))
        f.append((1, 2 + j, 2 + i))
    return v, f

def t_disc(seg=20):
    v = [(0, 0, 0)] + [(math.cos(2*math.pi*i/seg), math.sin(2*math.pi*i/seg), 0)
                       for i in range(seg)]
    f = [(0, 1 + i, 1 + (i + 1) % seg) for i in range(seg)]
    return v, f

def t_ring(seg=24, r_in=0.8):
    v, f = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        v.append((r_in * math.cos(a), r_in * math.sin(a), 0))
        v.append((math.cos(a), math.sin(a), 0))
    for i in range(seg):
        j = (i + 1) % seg
        f.append((2*i, 2*j, 2*j + 1, 2*i + 1))
    return v, f

def t_torus(R=1.0, r=0.12, seg=24, ring=8):
    v, f = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for j in range(ring):
            b = 2 * math.pi * j / ring
            v.append(((R + r * math.cos(b)) * math.cos(a),
                      (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
    for i in range(seg):
        for j in range(ring):
            i2, j2 = (i + 1) % seg, (j + 1) % ring
            f.append((i*ring+j, i2*ring+j, i2*ring+j2, i*ring+j2))
    return v, f

BOX = t_box(); ICO0 = t_ico(0); ICO1 = t_ico(1); OCTA = t_octa()

def M(loc=(0,0,0), rot=(0,0,0), scale=(1,1,1)):
    return (Matrix.Translation(loc) @ Euler(rot).to_matrix().to_4x4()
            @ Matrix.Diagonal((*scale, 1.0)))

class Acc:
    """Accumulates stamped template geometry into one named object (instancing, realized)."""
    def __init__(self, name):
        self.name = name; self.verts = []; self.faces = []
        self.face_mats = []; self.mats = []
    def _mi(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)
    def add(self, template, material, matrix=None, jitter=0.0, face_mats=None):
        tv, tf = template
        base = len(self.verts)
        if jitter > 0:
            tv = [tuple(Vector(p) * (1.0 + rng.uniform(-jitter, jitter))) for p in tv]
        if matrix is not None:
            tv = [tuple(matrix @ Vector(p)) for p in tv]
        self.verts.extend(tv)
        for i, fc in enumerate(tf):
            self.faces.append(tuple(base + k for k in fc))
            self.face_mats.append(self._mi(face_mats[i] if face_mats else material))
        return self
    def add_raw(self, verts, faces, material, face_mats=None):
        base = len(self.verts)
        self.verts.extend(verts)
        for i, fc in enumerate(faces):
            self.faces.append(tuple(base + k for k in fc))
            self.face_mats.append(self._mi(face_mats[i] if face_mats else material))
        return self
    def build(self):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(self.verts, [], self.faces)
        me.update()
        for m in self.mats:
            me.materials.append(m)
        for poly, mi in zip(me.polygons, self.face_mats):
            poly.material_index = mi
            poly.use_smooth = False
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.collection.objects.link(ob)
        return ob

# ---------------------------------------------------------------- palette
def palette():
    P = {}
    P['grass'] = [mat(f"Grass{i}", c, 0.92, bump=0.25, bump_scale=9)
                  for i, c in enumerate(["#5dbb63", "#4da857", "#6fce6e", "#45a34f"])]
    P['meadow'] = mat("Meadow", "#8fd45e", 0.92, bump=0.25, bump_scale=9)
    P['dirt'] = mat("Dirt", "#9a6b48", 0.95, bump=0.4, bump_scale=7)
    P['dirt_dark'] = mat("DirtDark", "#7d5439", 0.95, bump=0.4, bump_scale=7)
    P['sand'] = mat("Sand", "#e0c184", 0.9, bump=0.3, bump_scale=10)
    P['mud'] = mat("Mud", "#6e5138", 0.85, bump=0.35, bump_scale=8)
    P['path'] = [mat(f"PathStone{i}", c, 0.88, bump=0.35, bump_scale=6)
                 for i, c in enumerate(["#b8ab98", "#a89a86", "#c6bba6"])]
    P['path_edge'] = mat("PathEdge", "#8a6248", 0.95, bump=0.4, bump_scale=7)
    P['crack'] = mat("Crack", "#4c4238", 0.95)
    P['rock'] = [mat(f"Rock{i}", c, 0.95, bump=0.5, bump_scale=5)
                 for i, c in enumerate(["#8d94a0", "#7a8190", "#9aa1ad"])]
    P['rock_dark'] = mat("RockDark", "#5d6472", 0.95, bump=0.5, bump_scale=5)
    P['moss'] = mat("Moss", "#5da85a", 0.95, bump=0.4, bump_scale=8)
    P['snow'] = mat("Snow", "#f4f8ff", 0.65)
    P['trunk'] = mat("Trunk", "#7a4a2b", 0.95, bump=0.55, bump_scale=4)
    P['trunk_dark'] = mat("TrunkDark", "#5f3a22", 0.95, bump=0.55, bump_scale=4)
    P['leaf'] = [mat(f"Leaf{i}", c, 0.9) for i, c in
                 enumerate(["#3fa34d", "#57b84f", "#2f8f46", "#79c94f"])]
    P['pine'] = mat("Pine", "#2e7d5b", 0.9)
    P['pine2'] = mat("Pine2", "#35936a", 0.9)
    P['blossom'] = mat("Blossom", "#f2a7c3", 0.9)
    P['blossom2'] = mat("Blossom2", "#f7c3d6", 0.9)
    P['wood'] = mat("Wood", "#a9743f", 0.82, bump=0.35, bump_scale=5)
    P['wood_dark'] = mat("WoodDark", "#7d5228", 0.85, bump=0.35, bump_scale=5)
    P['plank'] = [mat(f"Plank{i}", c, 0.82, bump=0.3, bump_scale=5)
                  for i, c in enumerate(["#b98a52", "#a97a44"])]
    P['portal_stone'] = [mat(f"PortalStone{i}", c, 0.9, bump=0.5, bump_scale=4)
                         for i, c in enumerate(["#565d6e", "#454b5c", "#646c80"])]
    P['crystal_purple'] = mat("CrystalPurple", "#b45cff", 0.25,
                              emission="#9b30ff", e_strength=1.6)
    P['portal_glow'] = mat("PortalGlow", "#7a2fe0", 0.4, emission="#8a3ffc",
                           e_strength=2.2, cull=False)
    P['portal_ring'] = mat("PortalRing", "#d9a6ff", 0.3, emission="#c06bff",
                           e_strength=2.6)
    P['base_stone'] = mat("BaseStone", "#d6c29e", 0.88, bump=0.4, bump_scale=5)
    P['base_stone2'] = mat("BaseStone2", "#c4ad84", 0.88, bump=0.4, bump_scale=5)
    P['roof'] = mat("Roof", "#c65b3f", 0.8, bump=0.3, bump_scale=6)
    P['flag'] = mat("Flag", "#d63c4e", 0.75, cull=False)
    P['banner'] = mat("Banner", "#2f6fd0", 0.8, cull=False)
    P['gold'] = mat("Gold", "#f2b63c", 0.35, metallic=0.65)
    P['crystal_blue'] = mat("CrystalBlue", "#4fc3ff", 0.22,
                            emission="#2fa8ff", e_strength=1.5)
    P['crystal_teal'] = mat("CrystalTeal", "#35e0d0", 0.25,
                            emission="#1fc8b8", e_strength=1.1)
    P['crystal_violet'] = mat("CrystalViolet", "#a06bff", 0.25,
                              emission="#8a4fff", e_strength=1.1)
    P['pad_stone'] = mat("PadStone", "#e6ddc8", 0.85, bump=0.3, bump_scale=6)
    P['pad_inner'] = mat("PadInner", "#cfc3a8", 0.85, bump=0.3, bump_scale=6)
    P['rune'] = mat("RuneTeal", "#2fe0c8", 0.35, emission="#18d8bc", e_strength=1.4)
    P['water'] = mat("Water", "#3fa7d6", 0.12, alpha=0.88, cull=False)
    P['foam'] = mat("Foam", "#eaf7ff", 0.5, cull=False)
    P['iron'] = mat("Iron", "#3c414c", 0.5, metallic=0.6)
    P['flame'] = mat("Flame", "#ff8a2a", 0.6, emission="#ff7a14", e_strength=3.2)
    P['flame_core'] = mat("FlameCore", "#ffd23f", 0.6, emission="#ffc61a", e_strength=4.0)
    P['lantern_glow'] = mat("LanternGlow", "#ffb84d", 0.5, emission="#ffaa2e", e_strength=2.4)
    P['window'] = mat("WindowGlow", "#ffca6a", 0.5, emission="#ffb84d", e_strength=1.8)
    P['door'] = mat("Door", "#4a3220", 0.9, bump=0.4, bump_scale=5)
    P['blade'] = [mat(f"Blade{i}", c, 0.92, cull=False)
                  for i, c in enumerate(["#4cb050", "#63c95e", "#3d9c48", "#7ed957"])]
    P['flower'] = [mat(f"Flower{i}", c, 0.8, cull=False)
                   for i, c in enumerate(["#ff7eb0", "#ffd93f", "#ffffff", "#b388ff", "#ff9a5c"])]
    P['stem'] = mat("Stem", "#3d8f45", 0.92, cull=False)
    P['leaf_litter'] = [mat(f"Litter{i}", c, 0.95, cull=False)
                        for i, c in enumerate(["#c98a3c", "#a8c256", "#8fbf4d"])]
    P['mush_cap'] = [mat("MushRed", "#e0483e", 0.75), mat("MushTeal", "#35b5a8", 0.75)]
    P['mush_stem'] = mat("MushStem", "#f2e6cf", 0.9)
    P['pebble'] = [mat(f"Pebble{i}", c, 0.95) for i, c in enumerate(["#a9a294", "#8f8a7c", "#bdb4a0"])]
    P['barrel'] = mat("Barrel", "#96683a", 0.85, bump=0.35, bump_scale=5)
    return P

P = None  # filled in main after scene clear

# ---------------------------------------------------------------- terrain
def build_ground():
    step = 0.5
    nx, ny = int(40 / step), int(28 / step)      # 80 x 56 cells
    verts = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = -20 + i * step, -14 + j * step
            verts.append((x, y, ground_h(x, y)))
    faces, fmats = [], []
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i; b = a + 1; c = a + nx + 2; d = a + nx + 1
            faces.append((a, b, c, d))
            cx, cy = -20 + (i + 0.5) * step, -14 + (j + 0.5) * step
            n = vnoise(cx * 0.55 + 4, cy * 0.55 + 8)
            n2 = vnoise(cx * 0.16 + 20, cy * 0.16 + 2)
            de = min(20 - abs(cx), 14 - abs(cy))
            if dist_stream(cx, cy) < 0.95 or math.hypot(cx-POND[0], cy-POND[1]) < POND_R:
                m = P['mud'] if n > 0.35 else P['sand']
            elif dist_stream(cx, cy) < 1.6 or math.hypot(cx-POND[0], cy-POND[1]) < POND_R + 0.8:
                m = P['sand'] if n > 0.45 else P['meadow']
            elif de < 0.85:
                m = P['rock'][1] if n > 0.4 else P['moss']
            elif dist_path(cx, cy) < 1.95:
                m = P['dirt'] if n > 0.3 else P['dirt_dark']
            elif dist_pads(cx, cy) < 2.15:
                m = P['sand'] if n > 0.5 else P['dirt']
            elif n2 > 0.72:
                m = P['meadow']
            else:
                m = P['grass'][min(3, int(n * 4.4))]
            fmats.append(m)
    # rocky island underside: boundary rings tapering to a bottom point
    boundary = []
    for i in range(nx + 1): boundary.append(i)                          # y=-14
    for j in range(1, ny + 1): boundary.append(j * (nx + 1) + nx)       # x=+20
    for i in range(nx - 1, -1, -1): boundary.append(ny * (nx + 1) + i)  # y=+14
    for j in range(ny - 1, 0, -1): boundary.append(j * (nx + 1))        # x=-20
    rings = [(0.985, -1.15), (0.90, -2.5), (0.72, -3.8), (0.42, -4.9)]
    ring_start = []
    for scale, z in rings:
        ring_start.append(len(verts))
        for idx in boundary:
            x, y, _ = verts[idx]
            jx = (vnoise(x * 0.8 + z, y * 0.8) - 0.5) * 0.55
            jy = (vnoise(x * 0.8, y * 0.8 - z) - 0.5) * 0.55
            verts.append((x * scale + jx * scale, y * scale + jy * scale,
                          z + (vnoise(x + z, y) - 0.5) * 0.35))
    nb = len(boundary)
    prev = boundary
    for r, start in enumerate(ring_start):
        cur = list(range(start, start + nb))
        for k in range(nb):
            k2 = (k + 1) % nb
            faces.append((prev[k], cur[k], cur[k2], prev[k2]))
            n = vnoise(k * 0.37, r * 3.1)
            fmats.append(P['moss'] if (r == 0 and n > 0.62)
                         else P['rock'][min(2, int(n * 3.3))])
        prev = cur
    bottom = len(verts); verts.append((0, 0, -6.1))
    for k in range(nb):
        k2 = (k + 1) % nb
        faces.append((prev[k], bottom, prev[k2]))
        fmats.append(P['rock_dark'])
    acc = Acc("Ground")
    acc.add_raw(verts, faces, P['grass'][0], face_mats=fmats)
    return acc.build()

# ---------------------------------------------------------------- path
def path_sections():
    """Cross-sections along the exact waypoint polyline (mitered corners)."""
    secs = []  # (x, y, dirx, diry, s, halfwidth)
    s_acc = 0.0
    # extended start/end so paving runs under portal gate / into base steps
    line = [(-19.3, 8.0)] + WP[1:-1] + [(17.15, 6.0)]
    # note: WP[0]=portal, WP[-1]=base replaced by extensions on same axis
    lens = [math.hypot(line[i+1][0]-line[i][0], line[i+1][1]-line[i][1])
            for i in range(len(line) - 1)]
    # arc-length offset: extended start is 1.3 before portal waypoint
    s_off = -1.3
    for i, L in enumerate(lens):
        ax, ay = line[i]; bx, by = line[i + 1]
        d = Vector((bx - ax, by - ay)).normalized()
        steps = max(1, int(round(L / 0.55)))
        for k in range(steps + 1):
            if i > 0 and k == 0:
                continue  # joint handled below
            t = k / steps
            secs.append([ax + (bx - ax) * t, ay + (by - ay) * t,
                         d.x, d.y, s_off + s_acc + L * t, 1.35])
        s_acc += L
        if i < len(lens) - 1:
            d2 = Vector((line[i+2][0] - bx, line[i+2][1] - by)).normalized()
            bis = (d + d2).normalized()
            cos_half = max(0.55, math.sqrt((1 + d.dot(d2)) / 2))
            secs.append([bx, by, bis.x, bis.y, s_off + s_acc, 1.35 / cos_half])
    secs.sort(key=lambda s: s[4])
    return secs

def build_path():
    secs = path_sections()
    across = [-1.0, -0.5, 0.0, 0.5, 1.0]
    crown = [0.0, 0.03, 0.05, 0.03, 0.0]
    verts, faces, fmats = [], [], []
    for (x, y, dx, dy, s, hw) in secs:
        px, py = -dy, dx
        zbase = 0.035 + bridge_arch(s)
        for a, c in zip(across, crown):
            verts.append((x + px * a * hw, y + py * a * hw, zbase + c))
        # skirt verts (edges dropped)
        drop = 0.34 if bridge_arch(s) > 0.02 else 0.17
        verts.append((x - px * hw, y - py * hw, zbase - drop))
        verts.append((x + px * hw, y + py * hw, zbase - drop))
    nv = 7
    for i in range(len(secs) - 1):
        s_mid = (secs[i][4] + secs[i + 1][4]) / 2
        on_bridge = bridge_arch(s_mid) > 0.03
        slab = int(s_mid // 1.1) % 3
        plank = int((s_mid - (BRIDGE_S - 2.5)) // 0.5) % 2
        a0, b0 = i * nv, (i + 1) * nv
        for c in range(4):
            faces.append((a0 + c, b0 + c, b0 + c + 1, a0 + c + 1))
            if on_bridge:
                fmats.append(P['plank'][plank])
            elif c in (0, 3):
                fmats.append(P['path_edge'])
            else:
                fmats.append(P['path'][(slab + (c == 2)) % 3])
        faces.append((a0 + 5, b0 + 5, b0 + 0, a0 + 0))   # left skirt
        fmats.append(P['wood_dark'] if on_bridge else P['dirt_dark'])
        faces.append((a0 + 4, b0 + 4, b0 + 6, a0 + 6))   # right skirt
        fmats.append(P['wood_dark'] if on_bridge else P['dirt_dark'])
    acc = Acc("Path")
    acc.add_raw(verts, faces, P['path'][0], face_mats=fmats)
    acc.build()
    # cracks + worn dark patches on paving (not on bridge)
    cr = Acc("PathCracks")
    placed = 0; tries = 0
    while placed < 52 and tries < 400:
        tries += 1
        s = rng.uniform(0.5, PATH_LEN - 1.0)
        if abs(s - BRIDGE_S) < 2.8:
            continue
        (x, y), d = path_point(s)
        off = rng.uniform(-0.95, 0.95)
        cx, cy = x - d.y * off, y + d.x * off
        yaw = math.atan2(d.y, d.x) + rng.uniform(-0.9, 0.9)
        cr.add(BOX, P['crack'], M((cx, cy, 0.095), (0, 0, yaw),
               (rng.uniform(0.35, 0.8), 0.045, 0.012)))
        placed += 1
    cr.build()
    # border stones along both edges
    bs = Acc("BorderStones")
    s = 0.4
    while s < PATH_LEN - 0.4:
        (x, y), d = path_point(s)
        for side in (-1, 1):
            if abs(s - BRIDGE_S) < 2.7:
                continue
            cx = x - d.y * side * 1.58 + rng.uniform(-0.08, 0.08)
            cy = y + d.x * side * 1.58 + rng.uniform(-0.08, 0.08)
            if dist_pads(cx, cy) < 2.0 or dist_stream(cx, cy) < 0.9:
                continue
            r = rng.uniform(0.13, 0.24)
            bs.add(ICO0, rng.choice(P['pebble'] + [P['rock'][0]]),
                   M((cx, cy, ground_h(cx, cy) + r * 0.45),
                     (rng.uniform(0, 3), rng.uniform(0, 3), rng.uniform(0, 3)),
                     (r, r * rng.uniform(0.8, 1.15), r * 0.75)), jitter=0.18)
        s += rng.uniform(1.0, 1.35)
    bs.build()

# ---------------------------------------------------------------- water + bridge
def build_water():
    acc = Acc("Water")
    # stream ribbon
    verts, faces = [], []
    pts = STREAM
    for i, (x, y) in enumerate(pts):
        if i == 0:
            d = Vector((pts[1][0] - x, pts[1][1] - y)).normalized()
        elif i == len(pts) - 1:
            d = Vector((x - pts[-2][0], y - pts[-2][1])).normalized()
        else:
            d = Vector((pts[i+1][0] - pts[i-1][0], pts[i+1][1] - pts[i-1][1])).normalized()
        w = 0.78
        verts.append((x + d.y * w, y - d.x * w, -0.15))
        verts.append((x - d.y * w, y + d.x * w, -0.15))
    for i in range(len(pts) - 1):
        a = 2 * i
        faces.append((a, a + 2, a + 3, a + 1))
    acc.add_raw(verts, faces, P['water'])
    acc.add(t_disc(26), P['water'], M((POND[0], POND[1], -0.15), scale=(POND_R, POND_R, 1)))
    acc.add(t_disc(18), P['water'], M((0.1, 12.9, -0.13), scale=(1.15, 1.15, 1)))  # source pool
    # foam flecks + lily pads on pond
    for _ in range(10):
        a = rng.uniform(0, 6.28); r = rng.uniform(0.2, POND_R - 0.35)
        acc.add(t_disc(8), P['foam'], M((POND[0] + r * math.cos(a),
                POND[1] + r * math.sin(a), -0.125), scale=(rng.uniform(0.07, 0.17),) * 2 + (1,)))
    for _ in range(7):
        a = rng.uniform(0, 6.28); r = rng.uniform(0.5, POND_R - 0.45)
        acc.add(t_disc(9), P['leaf'][1], M((POND[0] + r * math.cos(a),
                POND[1] + r * math.sin(a), -0.12), scale=(rng.uniform(0.2, 0.34),) * 2 + (1,)))
    acc.build()
    # bridge rails / beams / legs (deck itself is the arched Path section)
    br = Acc("Bridge")
    (cx, cy), d = path_point(BRIDGE_S)     # crossing (-0.6,-4), dir +x
    for side in (-1, 1):
        post_tops = []
        for k in range(9):
            s = BRIDGE_S - 2.2 + k * 0.55
            (x, y), dd = path_point(s)
            px, py = x - dd.y * side * 1.52, y + dd.x * side * 1.52
            z = 0.09 + bridge_arch(s)
            br.add(BOX, P['wood_dark'], M((px, py, z + 0.36),
                   (rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), 0),
                   (0.13, 0.13, 0.78)))
            br.add(BOX, P['wood'], M((px, py, z + 0.78), scale=(0.19, 0.19, 0.09)))
            post_tops.append((px, py, z + 0.72))
        for i in range(len(post_tops) - 1):
            p0, p1 = Vector(post_tops[i]), Vector(post_tops[i + 1])
            mid = (p0 + p1) / 2
            seg = p1 - p0
            pitch = -math.atan2(seg.z, math.hypot(seg.x, seg.y))
            yaw = math.atan2(seg.y, seg.x)
            br.add(BOX, P['wood'], M(tuple(mid), (0, pitch, yaw),
                   (seg.length + 0.1, 0.09, 0.11)))
            mid2 = mid.copy(); mid2.z -= 0.34
            br.add(BOX, P['wood_dark'], M(tuple(mid2), (0, pitch, yaw),
                   (seg.length + 0.05, 0.07, 0.08)))
        # support beam + legs into the channel
        br.add(BOX, P['wood_dark'], M((cx, cy + side * 1.25, 0.18), scale=(5.2, 0.18, 0.22)))
        for lx in (-1.7, 1.7):
            br.add(BOX, P['wood_dark'], M((cx + lx, cy + side * 1.25, -0.25),
                   scale=(0.2, 0.2, 0.95)))
    # plank gap lines
    for k in range(10):
        s = BRIDGE_S - 2.25 + k * 0.5
        (x, y), dd = path_point(s)
        br.add(BOX, P['crack'], M((x, y, 0.10 + bridge_arch(s)), scale=(0.05, 2.66, 0.014)))
    br.build()

# ---------------------------------------------------------------- pads
def build_pads():
    for idx, (x, y) in enumerate(PADS, 1):
        acc = Acc(f"Pad{idx}")
        z = ground_h(x, y)
        acc.add(t_cyl(24, 0.94), P['pad_stone'], M((x, y, z + 0.11), scale=(1.68, 1.68, 0.22)))
        acc.add(t_torus(1.52, 0.09, 28, 7), P['pad_inner'], M((x, y, z + 0.22)))
        acc.add(t_cyl(24, 1.0), P['pad_inner'], M((x, y, z + 0.235), scale=(1.28, 1.28, 0.05)))
        acc.add(t_ring(28, 0.86), P['rune'], M((x, y, z + 0.265), scale=(1.12, 1.12, 1)))
        for k in range(12):  # rune blocks
            a = 2 * math.pi * k / 12
            acc.add(BOX, P['rune'], M((x + 1.42 * math.cos(a), y + 1.42 * math.sin(a), z + 0.25),
                    (0, 0, a), (0.2, 0.09, 0.045)))
        acc.add(OCTA, P['gold'], M((x, y, z + 0.30), scale=(0.34, 0.34, 0.10)))
        for k in range(10):  # border stones
            a = 2 * math.pi * k / 10 + 0.31
            sx, sy = x + 1.88 * math.cos(a), y + 1.88 * math.sin(a)
            r = rng.uniform(0.15, 0.22)
            acc.add(ICO0, rng.choice(P['pebble']), M((sx, sy, ground_h(sx, sy) + r * 0.5),
                    (rng.uniform(0, 3),) * 3, (r, r, r * 0.8)), jitter=0.15)
        acc.build()

# ---------------------------------------------------------------- portal
def build_portal():
    acc = Acc("Portal")
    gx, gy = -18.45, 8.0     # gate plane, path runs +x through it
    # stepped stone platform
    acc.add(BOX, P['portal_stone'][1], M((-18.2, gy, 0.07), scale=(3.4, 6.4, 0.14)))
    acc.add(BOX, P['portal_stone'][0], M((-18.35, gy, 0.18), scale=(2.6, 5.6, 0.12)))
    # pillars of stacked rough blocks
    for side in (-1, 1):
        py = gy + side * 2.05
        z = 0.24
        for k in range(6):
            h = rng.uniform(0.52, 0.66)
            w = 1.15 - k * 0.045
            acc.add(BOX, P['portal_stone'][k % 3],
                    M((gx + rng.uniform(-0.05, 0.05), py + rng.uniform(-0.04, 0.04), z + h / 2),
                      (rng.uniform(-0.02, 0.02), rng.uniform(-0.02, 0.02), rng.uniform(-0.035, 0.035)),
                      (w, w, h)))
            z += h
        acc.add(BOX, P['portal_stone'][2], M((gx, py, z + 0.14), scale=(1.35, 1.35, 0.28)))
        # glowing rune strip on pillar front
        for k in range(4):
            acc.add(BOX, P['portal_ring'], M((gx + 0.58, py, 0.85 + k * 0.78),
                    (0, 0, rng.uniform(-0.2, 0.2)), (0.05, 0.16, 0.4)))
        # crystal shard crowning each pillar
        acc.add(OCTA, P['crystal_purple'],
                M((gx, py, z + 0.95), (rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), 0),
                  (0.55, 0.55, 1.15)))
        acc.add(OCTA, P['crystal_violet'],
                M((gx + 0.45, py - side * 0.5, z + 0.55), (0.3 * side, -0.25, 0),
                  (0.3, 0.3, 0.65)))
    top_z = 0.24 + 6 * 0.59 + 0.28
    # arch of wedge blocks
    for k in range(9):
        a = math.pi * (k + 0.5) / 9
        ay = gy + 2.05 * math.cos(a)
        az = top_z - 0.15 + 1.05 * math.sin(a)
        acc.add(BOX, P['portal_stone'][k % 3],
                M((gx, ay, az), (a - math.pi / 2, 0, 0), (1.05, 0.85, 0.62)))
    acc.add(OCTA, P['crystal_purple'], M((gx, gy, top_z + 1.55), scale=(0.5, 0.5, 1.05)))
    # energy membrane + swirl rings (vertical, facing +x)
    acc.add(t_disc(28), P['portal_glow'], M((gx - 0.12, gy, 2.05), (0, math.pi / 2, 0),
            (1.78, 1.78, 1)))
    acc.add(t_torus(1.55, 0.07, 32, 7), P['portal_ring'],
            M((gx + 0.06, gy, 2.05), (0, math.pi / 2, 0)))
    acc.add(t_torus(1.05, 0.05, 28, 7), P['portal_ring'],
            M((gx + 0.16, gy, 2.05), (0.35, math.pi / 2, 0.2)))
    acc.add(t_torus(0.55, 0.045, 22, 7), P['portal_glow'],
            M((gx + 0.24, gy, 2.05), (-0.3, math.pi / 2, -0.15)))
    # fallen / broken stones + crystal cluster at feet
    for _ in range(9):
        sx = gx + rng.uniform(-0.9, 1.7); sy = gy + rng.uniform(-3.1, 3.1)
        if abs(sy - gy) < 1.55 and sx > gx:
            continue
        r = rng.uniform(0.16, 0.4)
        acc.add(ICO1, rng.choice(P['portal_stone']),
                M((sx, sy, ground_h(sx, sy) + r * 0.45), (rng.uniform(0, 3),) * 3,
                  (r, r * 0.9, r * 0.75)), jitter=0.22)
    for side in (-1, 1):
        for k in range(4):
            acc.add(OCTA, P['crystal_purple'] if k % 2 else P['crystal_violet'],
                    M((gx + rng.uniform(0.5, 1.1), gy + side * rng.uniform(2.6, 3.15),
                       0.42), (rng.uniform(-0.45, 0.45), rng.uniform(-0.45, 0.45), 0),
                      (0.26, 0.26, rng.uniform(0.55, 0.95))))
    acc.build()

# ---------------------------------------------------------------- base
def build_base():
    acc = Acc("Base")
    tx, ty = 18.25, 6.0
    acc.add(t_cyl(20, 1.0), P['base_stone2'], M((tx, ty, 0.10), scale=(2.25, 2.25, 0.2)))
    acc.add(t_cyl(18, 0.86), P['base_stone'], M((tx, ty, 1.95), scale=(1.78, 1.78, 3.7)))
    acc.add(t_torus(1.62, 0.13, 24, 7), P['base_stone2'], M((tx, ty, 3.55)))
    acc.add(t_cyl(18, 1.0), P['base_stone2'], M((tx, ty, 3.95), scale=(1.72, 1.72, 0.34)))
    for k in range(11):  # merlons
        a = 2 * math.pi * k / 11
        acc.add(BOX, P['base_stone'],
                M((tx + 1.58 * math.cos(a), ty + 1.58 * math.sin(a), 4.32),
                  (0, 0, a), (0.34, 0.52, 0.42)))
    # inner keep + terracotta cone roof + flag
    acc.add(t_cyl(12, 0.9), P['base_stone'], M((tx + 0.25, ty, 4.65), scale=(0.95, 0.95, 1.15)))
    acc.add(t_cyl(12, 0.03), P['roof'], M((tx + 0.25, ty, 5.85), scale=(1.28, 1.28, 1.35)))
    acc.add(t_cyl(6, 1.0), P['wood_dark'], M((tx + 0.25, ty, 7.05), scale=(0.045, 0.045, 1.5)))
    acc.add(OCTA, P['gold'], M((tx + 0.25, ty, 7.88), scale=(0.16, 0.16, 0.22)))
    # waving flag (subdivided plane, flies toward -x over the path)
    fv, ff = [], []
    for j in range(4):
        for i in range(7):
            u = i / 6; v = j / 3
            fv.append((tx + 0.22 - u * 1.55, ty + 0.16 * math.sin(u * 5.2) * (0.3 + u),
                       7.62 - v * 0.62 + 0.07 * math.sin(u * 4.0 + v)))
    for j in range(3):
        for i in range(6):
            a = j * 7 + i
            ff.append((a, a + 1, a + 8, a + 7))
    acc.add_raw(fv, ff, P['flag'])
    acc.add(t_disc(14), P['gold'], M((tx - 0.55, ty + 0.10, 7.32), (math.pi / 2, 0, 0),
            (0.19, 0.19, 1)))
    # door (west face, toward path) + frame + steps
    acc.add(BOX, P['door'], M((tx - 1.72, ty, 1.05), scale=(0.22, 1.05, 1.95)))
    acc.add(t_cyl(12, 1.0), P['door'], M((tx - 1.72, ty, 2.02), (0, math.pi / 2, 0),
            (0.53, 0.53, 0.22)))
    for side in (-1, 1):
        acc.add(BOX, P['base_stone2'], M((tx - 1.78, ty + side * 0.68, 1.15),
                scale=(0.3, 0.3, 2.3)))
        # banner beside door
        bv, bf = [], []
        for j in range(5):
            for i in range(3):
                u = i / 2; v = j / 4
                bv.append((tx - 1.86 + 0.05 * math.sin(v * 4 + u * 2),
                           ty + side * 1.18 + (u - 0.5) * 0.52, 3.15 - v * 1.5))
        for j in range(4):
            for i in range(2):
                a = j * 3 + i
                bf.append((a, a + 1, a + 4, a + 3))
        acc.add_raw(bv, bf, P['banner'])
        acc.add(BOX, P['gold'], M((tx - 1.88, ty + side * 1.18, 3.22), scale=(0.06, 0.62, 0.07)))
    acc.add(BOX, P['base_stone2'], M((tx - 1.85, ty, 2.42), scale=(0.34, 1.75, 0.3)))
    for k in range(3):
        acc.add(BOX, P['base_stone2'], M((tx - 2.05 - k * 0.34, ty, 0.30 - k * 0.11),
                scale=(0.42, 1.7 - k * 0.1, 0.16)))
    # glowing windows around tower
    for a_deg, wz in [(140, 2.7), (200, 2.7), (95, 3.1), (265, 3.1), (180, 1.6)]:
        a = math.radians(a_deg)
        wx, wy = tx + 1.62 * math.cos(a), ty + 1.62 * math.sin(a)
        acc.add(BOX, P['window'], M((wx, wy, wz), (0, 0, a), (0.14, 0.34, 0.52)))
        acc.add(BOX, P['base_stone2'], M((wx, wy, wz + 0.33), (0, 0, a), (0.18, 0.46, 0.12)))
    # blue crystal on pedestal + floating shard over battlement
    px, py = tx - 2.5, ty + 2.35
    acc.add(t_cyl(8, 0.8), P['base_stone2'], M((px, py, 0.42), scale=(0.5, 0.5, 0.85)))
    acc.add(OCTA, P['crystal_blue'], M((px, py, 1.45), (0.12, -0.1, 0), (0.42, 0.42, 0.85)))
    acc.add(OCTA, P['crystal_blue'], M((tx - 1.15, ty - 1.15, 5.15), (0.2, 0.15, 0),
            (0.34, 0.34, 0.72)))
    # wall stubs north/south with merlons
    for side in (-1, 1):
        wy = ty + side * 3.05
        acc.add(BOX, P['base_stone'], M((tx + 0.55, wy, 0.95), scale=(2.6, 0.55, 1.9)))
        for k in range(4):
            acc.add(BOX, P['base_stone2'],
                    M((tx - 0.45 + k * 0.68, wy, 2.08), scale=(0.4, 0.6, 0.36)))
    # barrels + crates by the wall
    for bx, by in [(tx - 2.3, ty - 2.6), (tx - 1.75, ty - 2.95)]:
        acc.add(t_cyl(10, 0.88), P['barrel'], M((bx, by, 0.42), scale=(0.34, 0.34, 0.84)))
        acc.add(t_torus(0.335, 0.028, 14, 5), P['iron'], M((bx, by, 0.68)))
        acc.add(t_torus(0.345, 0.028, 14, 5), P['iron'], M((bx, by, 0.2)))
    acc.add(BOX, P['wood'], M((tx - 2.15, ty - 1.85, 0.33), (0, 0, 0.4), (0.66, 0.66, 0.66)))
    acc.add(BOX, P['wood_dark'], M((tx - 2.05, ty - 1.8, 0.92), (0, 0, 0.15), (0.5, 0.5, 0.5)))
    acc.build()

# ---------------------------------------------------------------- vegetation & detail
COUNTS = {}
TREE_POS = []

def clear_of(x, y, path_d=1.6, pad_d=1.9, stream_d=1.05, margin_x=19.4, margin_y=13.4):
    return (abs(x) < margin_x and abs(y) < margin_y
            and dist_path(x, y) > path_d and dist_pads(x, y) > pad_d
            and dist_stream(x, y) > stream_d
            and math.hypot(x - POND[0], y - POND[1]) > POND_R + 0.25
            and math.hypot(x - PORTAL[0], y - PORTAL[1]) > 2.8
            and math.hypot(x - BASE[0], y - BASE[1]) > 3.0
            and ground_h(x, y) > -0.22)

def scatter(n, **kw):
    pts, tries = [], 0
    while len(pts) < n and tries < n * 60:
        tries += 1
        x, y = rng.uniform(-19.4, 19.4), rng.uniform(-13.4, 13.4)
        if clear_of(x, y, **kw):
            pts.append((x, y))
    return pts

def grass_clump_template():
    verts, faces = [], []
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.4
        tilt = 0.16 if k else 0.03
        h = rng.uniform(0.34, 0.52)
        w = 0.055
        ca, sa = math.cos(a), math.sin(a)
        # blade in local XZ, bent toward +y, then rotated by a, offset slightly
        blade = [(-w, 0, 0), (w, 0, 0), (w * 0.65, tilt * 0.4, h * 0.55),
                 (-w * 0.65, tilt * 0.4, h * 0.55), (0, tilt, h)]
        base = len(verts)
        ox, oy = 0.07 * ca, 0.07 * sa
        for (bx, by, bz) in blade:
            verts.append((ox + bx * ca - by * sa, oy + bx * sa + by * ca, bz))
        faces += [(base, base + 1, base + 2, base + 3), (base + 3, base + 2, base + 4)]
    return verts, faces

def build_grass_and_ground_detail():
    clump = grass_clump_template()
    acc = Acc("Grass")
    pts, tries = [], 0
    while len(pts) < 2600 and tries < 90000:
        tries += 1
        x, y = rng.uniform(-19.4, 19.4), rng.uniform(-13.4, 13.4)
        if not clear_of(x, y, path_d=1.52, pad_d=1.88, stream_d=1.0):
            continue
        if vnoise(x * 0.30 + 7, y * 0.30 + 1) < 0.28 and rng.random() < 0.72:
            continue  # patchy meadows
        pts.append((x, y))
    for (x, y) in pts:
        s = rng.uniform(0.8, 1.45)
        acc.add(clump, rng.choice(P['blade']),
                M((x, y, ground_h(x, y) - 0.02), (0, 0, rng.uniform(0, 6.28)),
                  (s, s, s * rng.uniform(0.85, 1.3))))
    COUNTS['grass_clumps'] = len(pts)
    COUNTS['grass_blades'] = len(pts) * 5
    acc.build()
    # flowers: stem quad + petal disc + center
    fl = Acc("Flowers")
    fpts = scatter(300, path_d=1.5, pad_d=1.9, stream_d=1.05)
    for (x, y) in fpts:
        z = ground_h(x, y); h = rng.uniform(0.22, 0.38)
        yaw = rng.uniform(0, 6.28)
        dx, dy = math.cos(yaw) * 0.035, math.sin(yaw) * 0.035
        fl.add_raw([(x - dx, y - dy, z), (x + dx, y + dy, z),
                    (x + dx * 0.5, y + dy * 0.5, z + h), (x - dx * 0.5, y - dy * 0.5, z + h)],
                   [(0, 1, 2, 3)], P['stem'])
        r = rng.uniform(0.09, 0.15)
        fl.add(t_disc(7), rng.choice(P['flower']),
               M((x, y, z + h + 0.02), (rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), yaw),
                 (r, r, 1)))
        fl.add(ICO0, P['gold'], M((x, y, z + h + 0.045), scale=(0.04, 0.04, 0.03)))
    COUNTS['flowers'] = len(fpts)
    fl.build()
    # pebbles
    pb = Acc("Pebbles")
    ppts = scatter(260, path_d=1.45, pad_d=1.85, stream_d=0.95)
    for (x, y) in ppts:
        r = rng.uniform(0.07, 0.19)
        pb.add(ICO0, rng.choice(P['pebble']),
               M((x, y, ground_h(x, y) + r * 0.4), (rng.uniform(0, 3),) * 3,
                 (r, r * rng.uniform(0.75, 1.2), r * 0.65)), jitter=0.16)
    COUNTS['pebbles'] = len(ppts)
    pb.build()
    # fallen leaves (mostly under trees)
    lf = Acc("FallenLeaves")
    leaf_quad = ([(-0.5, -0.32, 0), (0.5, -0.32, 0), (0.42, 0.32, 0.06), (-0.42, 0.32, 0.06)],
                 [(0, 1, 2, 3)])
    n_leaf = 0
    for _ in range(240):
        if TREE_POS and rng.random() < 0.62:
            tx, ty = rng.choice(TREE_POS)
            a = rng.uniform(0, 6.28); r = rng.uniform(0.4, 2.3)
            x, y = tx + r * math.cos(a), ty + r * math.sin(a)
        else:
            x, y = rng.uniform(-19, 19), rng.uniform(-13, 13)
        if dist_pads(x, y) < 1.8 or abs(x) > 19.4 or abs(y) > 13.4:
            continue
        z = 0.105 if dist_path(x, y) < 1.32 else ground_h(x, y) + 0.03
        if ground_h(x, y) < -0.25:
            continue
        s = rng.uniform(0.16, 0.3)
        lf.add(leaf_quad, rng.choice(P['leaf_litter']),
               M((x, y, z), (0, 0, rng.uniform(0, 6.28)), (s, s, 1)))
        n_leaf += 1
    COUNTS['fallen_leaves'] = n_leaf
    lf.build()
    # mushrooms near trees
    mu = Acc("Mushrooms")
    n_mu = 0; tries = 0
    while n_mu < 52 and tries < 600 and TREE_POS:
        tries += 1
        tx, ty = rng.choice(TREE_POS)
        a = rng.uniform(0, 6.28); r = rng.uniform(0.85, 1.8)
        x, y = tx + r * math.cos(a), ty + r * math.sin(a)
        if not clear_of(x, y, path_d=1.65, pad_d=1.95, stream_d=1.05):
            continue
        z = ground_h(x, y); s = rng.uniform(0.7, 1.5)
        mu.add(t_cyl(6, 0.75), P['mush_stem'], M((x, y, z + 0.09 * s), scale=(0.055*s, 0.055*s, 0.18*s)))
        mu.add(t_cyl(8, 0.08), rng.choice(P['mush_cap']),
               M((x, y, z + 0.24 * s), scale=(0.16*s, 0.16*s, 0.15*s)))
        n_mu += 1
    COUNTS['mushrooms'] = n_mu
    mu.build()

def build_trees():
    global TREE_POS
    pts, tries = [], 0
    while len(pts) < 26 and tries < 4000:
        tries += 1
        x, y = rng.uniform(-18.6, 18.6), rng.uniform(-12.6, 12.6)
        if not clear_of(x, y, path_d=2.9, pad_d=3.45, stream_d=2.15,
                        margin_x=18.7, margin_y=12.7):
            continue
        if math.hypot(x - PORTAL[0], y - PORTAL[1]) < 4.4: continue
        if math.hypot(x - BASE[0], y - BASE[1]) < 4.6: continue
        if math.hypot(x - POND[0], y - POND[1]) < POND_R + 1.7: continue
        if any(math.hypot(x - px, y - py) < 2.35 for px, py in pts): continue
        pts.append((x, y))
    TREE_POS = pts
    acc = Acc("Trees")
    n_pine = n_blossom = 0
    for (x, y) in pts:
        z = ground_h(x, y)
        is_pine = (abs(y) > 10.8 and rng.random() < 0.75) or rng.random() < 0.16
        is_blossom = (not is_pine and n_blossom < 3
                      and (math.hypot(x - POND[0], y - POND[1]) < 6.5 or rng.random() < 0.14))
        s = rng.uniform(0.95, 1.45) if is_pine else rng.uniform(0.85, 1.32)
        tree_m = M((x, y, z - 0.05), (rng.uniform(-0.035, 0.035),
                   rng.uniform(-0.035, 0.035), rng.uniform(0, 6.28)), (s, s, s))
        def stamp(tpl, material, loc, rot=(0, 0, 0), scale=(1, 1, 1), jitter=0.0):
            acc.add(tpl, material, tree_m @ M(loc, rot, scale), jitter=jitter)
        # roots
        for k in range(4):
            a = k * math.pi / 2 + rng.uniform(-0.3, 0.3)
            stamp(ICO1, P['trunk_dark'], (0.34 * math.cos(a), 0.34 * math.sin(a), 0.10),
                  (0, 0, a), (0.46, 0.2, 0.17), jitter=0.12)
        if is_pine:
            n_pine += 1
            stamp(t_cyl(7, 0.55), P['trunk'], (0, 0, 0.85), scale=(0.24, 0.24, 1.8))
            layers = [(1.55, 1.18), (2.3, 0.95), (3.0, 0.72), (3.65, 0.46)]
            for i, (lz, lr) in enumerate(layers):
                stamp(t_cyl(9, 0.05), P['pine'] if i % 2 else P['pine2'],
                      (rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), lz),
                      (0, 0, rng.uniform(0, 3)), (lr, lr, 1.15), jitter=0.04)
        else:
            stamp(t_cyl(7, 0.58), P['trunk'], (0, 0, 0.95), scale=(0.31, 0.31, 2.0))
            for k in range(3):  # branches
                a = k * 2.1 + rng.uniform(-0.4, 0.4)
                stamp(t_cyl(6, 0.35), P['trunk_dark'],
                      (0.42 * math.cos(a), 0.42 * math.sin(a), 2.15),
                      (math.sin(a) * 0.85, -math.cos(a) * 0.85, 0), (0.11, 0.11, 1.05))
            blobs = [(0, 0, 3.0, 1.28), (0.78, 0.28, 2.52, 0.92), (-0.72, 0.36, 2.62, 0.87),
                     (0.18, -0.78, 2.56, 0.9), (-0.28, -0.18, 3.5, 0.82)]
            mats = [P['blossom'], P['blossom2']] if is_blossom else P['leaf']
            if is_blossom: n_blossom += 1
            for (bx, by, bz, br) in blobs:
                stamp(ICO1, rng.choice(mats),
                      (bx + rng.uniform(-0.09, 0.09), by + rng.uniform(-0.09, 0.09),
                       bz + rng.uniform(-0.07, 0.07)),
                      (rng.uniform(0, 3),) * 3, (br, br, br * 0.84), jitter=0.10)
            if not is_blossom and rng.random() < 0.55:  # fruit dots
                for _ in range(7):
                    a = rng.uniform(0, 6.28); e = rng.uniform(-0.2, 1.1)
                    r = 1.24
                    stamp(ICO0, rng.choice([P['flower'][0], P['flower'][4]]),
                          (r * math.cos(e) * math.cos(a), r * math.cos(e) * math.sin(a),
                           3.0 + r * 0.84 * math.sin(e)), scale=(0.09, 0.09, 0.09))
    COUNTS['trees'] = len(pts); COUNTS['pines'] = n_pine; COUNTS['blossom_trees'] = n_blossom
    acc.build()
    # bushes
    bu = Acc("Bushes")
    bpts = scatter(40, path_d=2.25, pad_d=2.45, stream_d=1.55)
    for (x, y) in bpts:
        z = ground_h(x, y); r = rng.uniform(0.42, 0.78)
        bu.add(ICO1, rng.choice(P['leaf']), M((x, y, z + r * 0.55),
               (rng.uniform(0, 3),) * 3, (r, r * rng.uniform(0.8, 1.1), r * 0.72)), jitter=0.13)
        if rng.random() < 0.6:
            bu.add(ICO1, rng.choice(P['leaf']), M((x + r * 0.65, y + rng.uniform(-0.3, 0.3),
                   z + r * 0.4), (rng.uniform(0, 3),) * 3, (r * 0.62,) * 2 + (r * 0.5,)), jitter=0.13)
    COUNTS['bushes'] = len(bpts)
    bu.build()

def build_rocks_mountains():
    rk = Acc("Rocks")
    rpts = scatter(30, path_d=2.35, pad_d=2.55, stream_d=1.25)
    # a few boulders hugging the stream banks / source pool
    for (x, y) in [(1.55, 11.6), (-1.5, 12.2), (1.9, 5.6), (-1.35, 2.2),
                   (1.75, -2.6), (-5.6, -8.6), (-0.9, -12.6)]:
        rpts.append((x, y))
    for (x, y) in rpts:
        r = rng.uniform(0.32, 0.92)
        fm = []
        for fc in ICO1[1]:
            cz = sum(ICO1[0][k][2] for k in fc) / 3
            fm.append(P['moss'] if (cz > 0.42 and rng.random() < 0.7)
                      else rng.choice(P['rock']))
        rk.add(ICO1, P['rock'][0], M((x, y, ground_h(x, y) + r * 0.42),
               (rng.uniform(0, 3),) * 3, (r, r * rng.uniform(0.8, 1.15), r * 0.78)),
               jitter=0.24, face_mats=fm)
    COUNTS['rocks'] = len(rpts)
    rk.build()
    # mountains / hills on the rim
    mo = Acc("Mountains")
    mounts = [(-17.8, -11.3, 3.4, 4.6), (17.6, -11.6, 3.6, 5.0), (17.9, 11.8, 3.0, 4.0),
              (-18.2, 12.3, 2.6, 3.4), (8.5, -12.7, 2.4, 2.8), (-11.0, -12.8, 2.2, 2.4)]
    for (mx, my, mr, mh) in mounts:
        sides = 9
        rings = [(0.0, 1.0), (0.30, 0.78), (0.55, 0.55), (0.78, 0.34), (0.92, 0.16), (1.0, 0.02)]
        verts, faces, fm = [], [], []
        phase = rng.uniform(0, 6.28)
        for (tz, tr) in rings:
            for i in range(sides):
                a = phase + 2 * math.pi * i / sides + rng.uniform(-0.06, 0.06)
                rr = mr * tr * rng.uniform(0.88, 1.12)
                verts.append((mx + rr * math.cos(a), my + rr * math.sin(a),
                              -0.45 + mh * tz + rng.uniform(-0.05, 0.05) * mh * 0.1))
        for r in range(len(rings) - 1):
            for i in range(sides):
                j = (i + 1) % sides
                a0 = r * sides + i; b0 = r * sides + j
                faces.append((a0, b0, b0 + sides, a0 + sides))
                tz = rings[r][0]
                if tz > 0.72:
                    fm.append(P['snow'])
                elif tz < 0.3 and rng.random() < 0.45:
                    fm.append(P['moss'])
                else:
                    fm.append(rng.choice(P['rock']))
        mo.add_raw(verts, faces, P['rock'][0], face_mats=fm)
        # pines clinging to the foothills
        for _ in range(3):
            a = rng.uniform(0, 6.28)
            px, py = mx + (mr + 0.5) * math.cos(a), my + (mr + 0.5) * math.sin(a)
            if abs(px) > 19.2 or abs(py) > 13.2 or dist_path(px, py) < 2.4 or dist_pads(px, py) < 2.6:
                continue
            s = rng.uniform(0.55, 0.8); z = ground_h(px, py)
            mo.add(t_cyl(6, 0.55), P['trunk'], M((px, py, z + 0.5 * s), scale=(0.2*s, 0.2*s, 1.1*s)))
            for i, (lz, lr) in enumerate([(1.15, 0.95), (1.8, 0.7), (2.4, 0.45)]):
                mo.add(t_cyl(8, 0.05), P['pine'] if i % 2 else P['pine2'],
                       M((px, py, z + lz * s), (0, 0, rng.uniform(0, 3)), (lr*s, lr*s, 1.0*s)),
                       jitter=0.04)
    COUNTS['mountains'] = len(mounts)
    mo.build()
    # crystal clusters scattered (teal / violet)
    cr = Acc("Crystals")
    clusters = [(-16.0, -6.0, 'crystal_teal'), (15.0, -9.0, 'crystal_teal'),
                (-4.0, 11.6, 'crystal_violet'), (13.2, 10.2, 'crystal_teal'),
                (-15.5, 12.0, 'crystal_violet'), (4.5, 11.8, 'crystal_teal')]
    for (cx, cy, mk) in clusters:
        z = ground_h(cx, cy)
        cr.add(ICO1, P['rock'][1], M((cx, cy, z + 0.12), (rng.uniform(0, 3),) * 3,
               (0.55, 0.55, 0.34)), jitter=0.2)
        for k in range(rng.randint(3, 5)):
            a = rng.uniform(0, 6.28); r = rng.uniform(0, 0.38)
            cr.add(OCTA, P[mk], M((cx + r * math.cos(a), cy + r * math.sin(a),
                   z + rng.uniform(0.35, 0.6)),
                   (rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), 0),
                   (0.2, 0.2, rng.uniform(0.45, 0.85))))
    COUNTS['crystal_clusters'] = len(clusters)
    cr.build()

TORCH_POS = [(-15.5, 9.95), (-15.5, 6.05), (-9.95, 1.5), (-6.05, -1.5),
             (-4.0, -5.95), (3.5, -2.05), (4.05, 1.0), (9.0, 7.95), (14.0, 7.95)]

def build_torches_fences_lanterns():
    to = Acc("Torches")
    for (x, y) in TORCH_POS:
        z = ground_h(x, y)
        tilt = (rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), 0)
        to.add(t_cyl(6, 0.8), P['wood_dark'], M((x, y, z + 0.72), tilt, (0.075, 0.075, 1.5)))
        to.add(t_cyl(7, 1.25), P['iron'], M((x, y, z + 1.52), tilt, (0.16, 0.16, 0.2)))
        to.add(t_cyl(7, 0.04), P['flame'], M((x, y, z + 1.88), tilt, (0.185, 0.185, 0.58)),
               jitter=0.10)
        to.add(t_cyl(6, 0.04), P['flame_core'], M((x, y, z + 1.80), tilt, (0.105, 0.105, 0.4)),
               jitter=0.08)
        for _ in range(3):
            to.add(ICO0, P['flame_core'], M((x + rng.uniform(-0.14, 0.14),
                   y + rng.uniform(-0.14, 0.14), z + rng.uniform(2.15, 2.45)),
                   scale=(0.035,) * 3))
    COUNTS['torches'] = len(TORCH_POS)
    to.build()
    # wooden fences
    fe = Acc("Fence")
    runs = [((-16.2, 5.9), (-10.2, 5.9)), ((8.0, 4.15), (15.2, 4.15)),
            ((8.3, -2.2), (8.3, 3.4)), ((-6.4, -2.15), (-1.9, -2.15))]
    n_posts = 0
    for (x0, y0), (x1, y1) in runs:
        L = math.hypot(x1 - x0, y1 - y0)
        n = max(2, int(L / 1.35))
        posts = []
        for k in range(n + 1):
            t = k / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            z = ground_h(x, y)
            fe.add(BOX, P['wood_dark'], M((x, y, z + 0.48),
                   (rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04),
                    math.atan2(y1 - y0, x1 - x0)), (0.15, 0.15, 1.02)))
            fe.add(t_cyl(4, 0.05), P['wood'], M((x, y, z + 1.06),
                   (0, 0, math.atan2(y1 - y0, x1 - x0) + math.pi / 4), (0.13, 0.13, 0.16)))
            posts.append((x, y, z))
            n_posts += 1
        for i in range(len(posts) - 1):
            (ax, ay, az), (bx, by, bz) = posts[i], posts[i + 1]
            seg = Vector((bx - ax, by - ay, bz - az))
            yaw = math.atan2(seg.y, seg.x)
            pitch = -math.atan2(seg.z, math.hypot(seg.x, seg.y))
            for hz in (0.82, 0.45):
                fe.add(BOX, P['wood'], M(((ax + bx) / 2, (ay + by) / 2, (az + bz) / 2 + hz),
                       (0, pitch, yaw), (seg.length + 0.12, 0.07, 0.13)))
    COUNTS['fence_posts'] = n_posts
    fe.build()
    # lanterns: one by each pad (away from path) + two at base door
    la = Acc("Lanterns")
    spots = []
    for (px, py) in PADS:
        # direction away from nearest path point
        best = min(((dist_seg(px, py, *WP[i], *WP[i+1])[0], i) for i in range(len(WP) - 1)))
        i = best[1]
        _, t = dist_seg(px, py, *WP[i], *WP[i + 1])
        nx = WP[i][0] + (WP[i+1][0] - WP[i][0]) * t
        ny = WP[i][1] + (WP[i+1][1] - WP[i][1]) * t
        base_a = math.atan2(py - ny, px - nx)
        for da in (0, 0.6, -0.6, 1.2, -1.2, 1.9, -1.9):
            x = px + 2.4 * math.cos(base_a + da)
            y = py + 2.4 * math.sin(base_a + da)
            if clear_of(x, y, path_d=1.7, pad_d=2.1, stream_d=1.2):
                spots.append((x, y)); break
    spots += [(15.35, 4.35), (15.35, 7.65)]
    for (x, y) in spots:
        z = ground_h(x, y)
        la.add(t_cyl(6, 0.85), P['wood_dark'], M((x, y, z + 0.95), scale=(0.07, 0.07, 1.95)))
        la.add(BOX, P['wood_dark'], M((x, y, z + 1.98), scale=(0.42, 0.09, 0.09)))
        la.add(t_cyl(4, 0.05), P['roof'], M((x + 0.17, y, z + 1.86),
               (0, 0, math.pi / 4), (0.21, 0.21, 0.18)))
        la.add(BOX, P['iron'], M((x + 0.17, y, z + 1.62), scale=(0.24, 0.24, 0.34)))
        la.add(BOX, P['lantern_glow'], M((x + 0.17, y, z + 1.62), scale=(0.17, 0.17, 0.26)))
    COUNTS['lanterns'] = len(spots)
    la.build()

# ---------------------------------------------------------------- scene setup
def look_at(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

def build_markers_lights_cameras():
    def empty(name, x, y, z=0.0):
        ob = bpy.data.objects.new(name, None)
        ob.empty_display_type = 'PLAIN_AXES'
        ob.empty_display_size = 0.7
        ob.location = (x, y, z)
        bpy.context.collection.objects.link(ob)
        return ob
    empty("Marker_Portal", *PORTAL)
    empty("Marker_Base", *BASE)
    for i, (x, y) in enumerate(PADS, 1):
        empty(f"Marker_Pad{i}", x, y, 0.26)
    for i, (x, y) in enumerate(WP, 1):
        empty(f"Marker_WP{i}", x, y)
    (bx, by), _ = path_point(BRIDGE_S)
    empty("Marker_Bridge", bx, by, bridge_arch(BRIDGE_S))
    # sun + world
    sun_data = bpy.data.lights.new("Sun", 'SUN')
    sun_data.energy = 3.4
    sun_data.angle = 0.06
    sun = bpy.data.objects.new("Sun", sun_data)
    bpy.context.collection.objects.link(sun)
    sun.rotation_euler = Vector((0.45, 0.6, -1.0)).normalized().to_track_quat('-Z', 'Y').to_euler()
    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = srgb("#bfe3f7")
    bg.inputs[1].default_value = 0.65
    def point(name, loc, color, energy):
        d = bpy.data.lights.new(name, 'POINT')
        d.energy = energy
        d.color = srgb(color)[:3]
        d.shadow_soft_size = 0.4
        ob = bpy.data.objects.new(name, d)
        ob.location = loc
        bpy.context.collection.objects.link(ob)
    point("Light_Portal", (-17.6, 8.0, 2.4), "#a855ff", 130)
    point("Light_BaseCrystal", (15.7, 8.35, 1.9), "#4fc3ff", 45)
    for i in (0, 3, 5, 8):
        x, y = TORCH_POS[i]
        point(f"Light_Torch{i}", (x, y, ground_h(x, y) + 2.1), "#ff9a3c", 26)
    # cameras
    iso_data = bpy.data.cameras.new("Cam_Iso")
    iso_data.lens = 40; iso_data.clip_end = 250
    iso = bpy.data.objects.new("Cam_Iso", iso_data)
    iso.location = (30, -41, 34)
    bpy.context.collection.objects.link(iso)
    look_at(iso, (0, 0.3, 0))
    top_data = bpy.data.cameras.new("Cam_Top")
    top_data.type = 'ORTHO'; top_data.ortho_scale = 54; top_data.clip_end = 250
    top = bpy.data.objects.new("Cam_Top", top_data)
    top.location = (0, 0, 60); top.rotation_euler = (0, 0, 0)
    bpy.context.collection.objects.link(top)
    return iso, top

def setup_render(scene):
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 12
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.05
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 2
    scene.cycles.transparent_max_bounces = 4
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 3
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0.0

def stats(scene):
    dg = bpy.context.evaluated_depsgraph_get()
    total_tris = 0; per_obj = {}
    mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
    for ob in scene.objects:
        if ob.type != 'MESH':
            continue
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        per_obj[ob.name] = len(me.loop_triangles)
        total_tris += len(me.loop_triangles)
        for corner in ob.bound_box:
            w = ob.matrix_world @ Vector(corner)
            for i in range(3):
                mn[i] = min(mn[i], w[i]); mx[i] = max(mx[i], w[i])
        ev.to_mesh_clear()
    return {"objects": len(scene.objects),
            "mesh_objects": len(per_obj),
            "total_triangles": total_tris,
            "per_object_triangles": dict(sorted(per_obj.items(), key=lambda kv: -kv[1])),
            "bounds_blender_min": [round(v, 2) for v in mn],
            "bounds_blender_max": [round(v, 2) for v in mx],
            "bounds_godot_min": [round(mn.x, 2), round(mn.z, 2), round(-mx.y, 2)],
            "bounds_godot_max": [round(mx.x, 2), round(mx.z, 2), round(-mn.y, 2)],
            "counts": COUNTS,
            "waypoints_godot": WP_GODOT, "pads_godot": PADS_GODOT}

def main():
    global P
    mode = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'full'
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for item in list(block):
            if item.users == 0:
                block.remove(item)
    MATS.clear()
    P = palette()
    build_ground()
    build_path()
    build_water()
    build_pads()
    build_portal()
    build_base()
    build_trees()                       # before ground detail (leaves/mushrooms use TREE_POS)
    build_grass_and_ground_detail()
    build_rocks_mountains()
    build_torches_fences_lanterns()
    iso, top = build_markers_lights_cameras()
    scene = bpy.context.scene
    setup_render(scene)
    blend_path = os.path.join(OUT, "arena-01.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    glb_path = os.path.join(OUT, "arena-01.glb")
    try:
        bpy.ops.export_scene.gltf(filepath=glb_path, export_format='GLB',
                                  export_yup=True, export_apply=True,
                                  export_cameras=False, export_lights=False,
                                  export_animations=False)
    except TypeError:
        bpy.ops.export_scene.gltf(filepath=glb_path, export_format='GLB', export_yup=True)
    st = stats(scene)
    st['glb_bytes'] = os.path.getsize(glb_path)
    st['blend_bytes'] = os.path.getsize(blend_path)
    print("STATS_JSON " + json.dumps(st))
    if mode in ('full', 'render'):
        scene.camera = iso
        scene.render.filepath = os.path.join(OUT, "render-iso.png")
        bpy.ops.render.render(write_still=True)
        print("RENDERED render-iso.png")
        scene.camera = top
        scene.render.filepath = os.path.join(OUT, "render-top.png")
        bpy.ops.render.render(write_still=True)
        print("RENDERED render-top.png")
    print("DONE mode=" + mode)

main()
