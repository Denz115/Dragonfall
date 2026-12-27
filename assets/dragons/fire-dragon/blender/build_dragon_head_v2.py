"""
Dragonfall dragon-quality-test HEAD v2: badan ramping lama, kepala desain ulang.
Revisi dari v1 atas penilaian Vage: badan & sayap v1 terlalu kaku/kotak.
Teknik: tube bertaper mengikuti kurva tulang punggung (pose melengkung),
sayap membran custom berlekuk scallop + tulang jari menyebar.
Regenerasi:
  ~/workspace/tools/blender-4.2.9-linux-x64/blender -b --python build_western_dragon_v2.py
Kepala menghadap -X, ekor menyapu ke +X/+Y, tanah z=0.
"""
import bpy, math, os
from mathutils import Vector, Matrix

OUT = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------------- materials ----------------
def mat(name, rgb, rough=0.72, emit=None, emit_strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = False
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1.0)
        b.inputs["Emission Strength"].default_value = emit_strength
    return m

BODY   = mat("BodyRed",      (0.66, 0.14, 0.05))
BODY2  = mat("BodyDark",     (0.45, 0.08, 0.05))
ORANGE = mat("BodyOrange",   (0.85, 0.30, 0.07))
BELLY  = mat("BellyCream",   (0.96, 0.80, 0.50))
WING   = mat("WingMembrane", (0.52, 0.11, 0.14), rough=0.9)
IVORY  = mat("HornClaw",     (0.94, 0.88, 0.72), rough=0.45)
SPIKE  = mat("SpikeMaroon",  (0.30, 0.05, 0.08))
EYE    = mat("EyeGlow",      (1.0, 0.58, 0.05), emit=(1.0, 0.45, 0.02), emit_strength=3.5)
GROUND = mat("Ground",       (0.55, 0.68, 0.52), rough=1.0)

def proceduralize(material, col_a, col_b, scale, bump=0.25):
    """Noise prosedural -> ramp warna + bump, supaya permukaan tidak polos plastik."""
    nt = material.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.75
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.32
    ramp.color_ramp.elements[0].color = (*col_a, 1.0)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (*col_b, 1.0)
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = bump
    bmp.inputs["Distance"].default_value = 0.06
    nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

proceduralize(BODY, (0.45, 0.07, 0.03), (0.78, 0.22, 0.05), scale=6.0, bump=0.35)
proceduralize(WING, (0.34, 0.05, 0.09), (0.66, 0.18, 0.12), scale=3.2, bump=0.18)
proceduralize(BELLY, (0.88, 0.70, 0.40), (0.98, 0.85, 0.58), scale=5.0, bump=0.15)

dragon = []

def register(obj, material, smooth=True):
    if material:
        obj.data.materials.append(material)
    for p in obj.data.polygons:
        p.use_smooth = smooth
    dragon.append(obj)
    return obj

def mesh_obj(name, verts, faces, material, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    return register(o, material, smooth)

# ---------------- tube mengikuti kurva ----------------
def catmull(points, samples_per_seg=4):
    """Haluskan daftar titik kontrol jadi kurva Catmull-Rom."""
    pts = [Vector(p) for p in points]
    ext = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        for s in range(samples_per_seg):
            t = s / samples_per_seg
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t +
                              (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t +
                              (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t))
    out.append(pts[-1])
    return out

def lerp_radii(radii, n_ctrl, samples_per_seg=4):
    out = []
    for i in range(n_ctrl - 1):
        for s in range(samples_per_seg):
            t = s / samples_per_seg
            a, b = radii[i], radii[i + 1]
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    out.append(radii[-1])
    return out

def tube(name, ctrl_points, radii, material, radial=10, samples=4, cap=True):
    """Tube elips bertaper mengikuti kurva. radii = [(r_lateral, r_vertikal), ...]"""
    pts = catmull(ctrl_points, samples)
    rads = lerp_radii(radii, len(ctrl_points), samples)
    verts, faces = [], []
    # frame awal
    tan = (pts[1] - pts[0]).normalized()
    side = tan.cross(Vector((0, 0, 1)))
    if side.length < 0.01:
        side = Vector((0, 1, 0))
    side.normalize()
    for i, p in enumerate(pts):
        if i < len(pts) - 1:
            tan = (pts[i + 1] - p).normalized()
        # parallel transport kasar: proyeksikan side tegak lurus tangent
        side = (side - tan * side.dot(tan))
        if side.length < 0.01:
            side = tan.cross(Vector((0, 0, 1)))
        side.normalize()
        up = side.cross(tan).normalized()
        rl, rv = rads[i]
        for j in range(radial):
            a = 2 * math.pi * j / radial
            verts.append(p + side * (math.cos(a) * rl) + up * (math.sin(a) * rv))
    for i in range(len(pts) - 1):
        for j in range(radial):
            a = i * radial + j
            b = i * radial + (j + 1) % radial
            faces.append((a, b, b + radial, a + radial))
    if cap:
        c0 = len(verts); verts.append(pts[0])
        c1 = len(verts); verts.append(pts[-1])
        base = (len(pts) - 1) * radial
        for j in range(radial):
            faces.append((c0, (j + 1) % radial, j))
            faces.append((c1, base + j, base + (j + 1) % radial))
    return mesh_obj(name, verts, faces, material)

def apply_modifier(obj, mod):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.select_set(False)

def solidify(obj, thickness=0.016):
    """Membran tipis tapi punya ketebalan nyata (bukan papan, bukan kertas nol)."""
    mod = obj.modifiers.new("Solidify", 'SOLIDIFY')
    mod.thickness = thickness
    mod.offset = 0.0
    apply_modifier(obj, mod)
    return obj

def ellipsoid(name, loc, scale, material, rot=(0, 0, 0), seg=14, rings=10):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, location=loc)
    o = bpy.context.object; o.name = name
    o.scale = scale; o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return register(o, material)

def spike(name, base, tip, radius, material, flat=0.45):
    """Duri/tanduk runcing pipih dari base ke tip (tube 2 titik)."""
    mid = Vector(base).lerp(Vector(tip), 0.55)
    return tube(name, [base, tuple(mid), tip],
                [(radius, radius), (radius * 0.55, radius * 0.55 * flat / 0.45), (0.012, 0.012)],
                material, radial=8, samples=2)

D = math.radians

# ============================================================
# BADAN: tulang punggung melengkung, dada besar -> pinggul ramping
# ============================================================
spine_ctrl = [
    (-1.65, -0.05, 1.78),   # dada depan
    (-0.95,  0.02, 1.95),   # dada berotot
    (-0.10,  0.14, 1.98),   # pinggang menyempit
    ( 0.80,  0.30, 1.90),   # pinggul
    ( 1.55,  0.42, 1.72),   # pangkal ekor
]
spine_radii = [(0.40, 0.52), (0.54, 0.68), (0.40, 0.50), (0.46, 0.55), (0.30, 0.36)]
tube("Body", spine_ctrl, spine_radii, BODY, radial=12, samples=5)

# otot bahu & paha menyatu ke badan
ellipsoid("ShoulderMuscleNear", (-1.00, -0.40, 1.72), (0.42, 0.24, 0.50), BODY, rot=(D(8), D(-10), 0))
ellipsoid("ShoulderMuscleFar",  (-0.92,  0.44, 1.75), (0.40, 0.23, 0.48), BODY, rot=(D(-6), D(-8), 0))
ellipsoid("ThighMuscleNear",    ( 0.84, -0.28, 1.66), (0.48, 0.22, 0.46), BODY, rot=(D(6), D(14), 0))
ellipsoid("ThighMuscleFar",     ( 1.00,  0.56, 1.68), (0.46, 0.21, 0.44), BODY, rot=(D(-8), D(12), 0))

# perut krem: tube pipih menempel di bawah badan mengikuti lengkung
belly_ctrl = [(-1.50, -0.05, 1.50), (-0.85, 0.02, 1.46), (0.0, 0.14, 1.58),
              (0.80, 0.30, 1.54), (1.45, 0.42, 1.50)]
belly_radii = [(0.26, 0.28), (0.38, 0.38), (0.30, 0.30), (0.32, 0.30), (0.18, 0.18)]
tube("Belly", belly_ctrl, belly_radii, BELLY, radial=10, samples=5)
# pelat perut: ruas-ruas krem melintang
for i, (x, y, z, s) in enumerate([(-1.20, -0.02, 1.40, 0.34), (-0.60, 0.06, 1.36, 0.40),
                                  (0.05, 0.16, 1.46, 0.34), (0.70, 0.30, 1.44, 0.34)]):
    ellipsoid(f"BellyPlate{i}", (x, y, z + 0.06), (0.22, s * 0.88, 0.20), BELLY, rot=(0, D(6), D(-4)))

# ============================================================
# LEHER kurva S + KEPALA menoleh & menunduk mengancam
# ============================================================
neck_ctrl = [(-1.55, -0.05, 2.02), (-2.10, -0.20, 2.48), (-2.52, -0.42, 2.82),
             (-2.86, -0.58, 2.86)]
neck_radii = [(0.34, 0.42), (0.28, 0.34), (0.23, 0.28), (0.20, 0.24)]
tube("Neck", neck_ctrl, neck_radii, BODY, radial=12, samples=5)
# tenggorokan krem
throat_ctrl = [(-1.82, -0.12, 1.90), (-2.30, -0.30, 2.32), (-2.68, -0.50, 2.62)]
tube("Throat", throat_ctrl, [(0.22, 0.26), (0.18, 0.21), (0.14, 0.16)], BELLY, radial=10, samples=4)

# ============================================================
# KEPALA v2: desain ulang total (penilaian Vage: kepala lama
# "masih ga seperti naga" - moncong sempit, taring walrus,
# tanduk+frill bertumpuk, mata kecil, rahang kurang tegas).
# Badan/sayap/kaki/ekor TIDAK diubah. Kepala dibangun sebagai
# loft custom mesh dalam frame kepala sendiri (F=maju, S=samping,
# U=atas) supaya simetris rapi: tengkorak lebar, moncong panjang
# lebar bertaper, batang hidung, rahang bawah kuat terpisah,
# gigi proporsional, mata besar beralis, tanduk melengkung
# simetris, frill pipi kipas rapi.
# ============================================================
TONGUE = mat("Tongue", (0.72, 0.16, 0.22), rough=0.35)
MOUTH  = mat("MouthDark", (0.16, 0.03, 0.05), rough=0.9)
PUPIL  = mat("Pupil", (0.02, 0.01, 0.01), rough=0.25)

HO = Vector((-2.74, -0.58, 2.90))                      # pangkal tengkorak, menyatu leher
HF = Vector((-0.94, -0.30, -0.10)).normalized()        # arah hadap kepala
HS = HF.cross(Vector((0, 0, 1))).normalized()          # samping
HU = HS.cross(HF).normalized()                         # atas kepala

def hp(dist, side=0.0, up=0.0):
    """Titik dalam frame kepala -> dunia."""
    return HO + HF * dist + HS * side + HU * up

def loft(name, sections, material, radial=14, shape="skull"):
    """Loft custom mesh: sections=[(dist, half_w, half_h, up_off)].
    Penampang superellipse: atas rata, pipi lebar, bawah rata (garis mulut)."""
    verts, faces = [], []
    for dist, hw, hh, uoff in sections:
        for j in range(radial):
            a = 2 * math.pi * j / radial
            cx, sz = math.cos(a), math.sin(a)
            # superellipse: penampang lebih kotak/berisi, bukan elips kurus
            px = math.copysign(abs(cx) ** 0.72, cx)
            pz = math.copysign(abs(sz) ** 0.80, sz)
            if shape == "skull":
                if pz > 0.55:
                    pz = 0.55 + (pz - 0.55) * 0.62          # dahi rata
                if pz < -0.45:
                    pz = -0.45 + (pz + 0.45) * 0.45         # bawah rata = garis mulut
                px *= 1.0 + 0.16 * math.exp(-((sz + 0.15) ** 2) / 0.08)  # pipi lebar
            elif shape == "jaw":
                if pz > 0.3:
                    pz = 0.3 + (pz - 0.3) * 0.4             # atas rahang rata
            verts.append(tuple(hp(dist, px * hw, uoff + pz * hh)))
    for i in range(len(sections) - 1):
        for j in range(radial):
            a = i * radial + j
            b = i * radial + (j + 1) % radial
            faces.append((a, b, b + radial, a + radial))
    c0 = len(verts); verts.append(tuple(hp(sections[0][0] - 0.06, 0, sections[0][3])))
    c1 = len(verts); verts.append(tuple(hp(sections[-1][0] + 0.05, 0, sections[-1][3])))
    base = (len(sections) - 1) * radial
    for j in range(radial):
        faces.append((c0, (j + 1) % radial, j))
        faces.append((c1, base + j, base + (j + 1) % radial))
    obj = mesh_obj(name, verts, faces, material)
    sub = obj.modifiers.new("Subdiv", 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    apply_modifier(obj, sub)
    return obj

# --- tengkorak + moncong: lebar, panjang, bertaper tegas ---
skull_sections = [
    (0.00, 0.235, 0.270, 0.000),
    (0.18, 0.300, 0.310, 0.020),
    (0.38, 0.295, 0.295, 0.030),
    (0.58, 0.240, 0.245, 0.010),
    (0.82, 0.190, 0.200, -0.010),
    (1.05, 0.150, 0.165, -0.020),
    (1.24, 0.115, 0.135, -0.030),
    (1.36, 0.075, 0.095, -0.038),
]
loft("SkullSnout", skull_sections, BODY)

def skull_hw(dist):
    for i in range(len(skull_sections) - 1):
        d0, w0 = skull_sections[i][0], skull_sections[i][1]
        d1, w1 = skull_sections[i + 1][0], skull_sections[i + 1][1]
        if d0 <= dist <= d1:
            return w0 + (w1 - w0) * (dist - d0) / (d1 - d0)
    return skull_sections[-1][1]

# --- rahang bawah kuat, terpisah jelas, sedikit terbuka ---
jaw_sections = [
    (0.02, 0.215, 0.160, -0.265),
    (0.30, 0.210, 0.145, -0.295),
    (0.60, 0.175, 0.125, -0.320),
    (0.90, 0.140, 0.105, -0.345),
    (1.14, 0.105, 0.085, -0.360),
    (1.28, 0.070, 0.062, -0.365),
]
loft("LowerJaw", jaw_sections, BODY2, shape="jaw")
# otot rahang di pangkal
for sy in (-1, 1):
    ellipsoid(f"JawMuscle{'Near' if sy<0 else 'Far'}", tuple(hp(0.16, sy * 0.22, -0.20)),
              (0.20, 0.11, 0.16), BODY, rot=(D(6), D(10), D(-14)))
# rongga mulut gelap + lidah
loft("MouthCavity", [(0.30, 0.150, 0.050, -0.215), (0.70, 0.125, 0.045, -0.240),
                     (1.10, 0.090, 0.038, -0.265), (1.28, 0.055, 0.028, -0.280)],
     MOUTH, radial=10, shape="jaw")
tube("Tongue", [tuple(hp(0.45, 0, -0.255)), tuple(hp(0.85, 0, -0.285)),
                tuple(hp(1.18, 0, -0.305))],
     [(0.085, 0.028), (0.075, 0.024), (0.045, 0.016)], TONGUE, radial=8, samples=3)

# --- batang hidung tegas + lubang hidung jelas ---
tube("NoseBridge", [tuple(hp(0.42, 0, 0.285)), tuple(hp(0.80, 0, 0.205)),
                    tuple(hp(1.12, 0, 0.150)), tuple(hp(1.32, 0, 0.085))],
     [(0.075, 0.055), (0.060, 0.045), (0.048, 0.038), (0.030, 0.026)], BODY2,
     radial=8, samples=3)
for sy in (-1, 1):
    ellipsoid(f"Nostril{'Near' if sy<0 else 'Far'}", tuple(hp(1.24, sy * 0.062, 0.085)),
              (0.045, 0.032, 0.030), MOUTH, seg=10, rings=8)

# --- mata besar tajam + alis menonjol mengancam + kelopak ---
for sy in (-1, 1):
    nm = 'Near' if sy < 0 else 'Far'
    ellipsoid(f"Eye{nm}", tuple(hp(0.42, sy * 0.265, 0.105)),
              (0.095, 0.062, 0.095), EYE, seg=14, rings=10)
    ellipsoid(f"Pupil{nm}", tuple(hp(0.475, sy * 0.315, 0.105)),
              (0.030, 0.020, 0.062), PUPIL, seg=10, rings=8)
    # tulang alis: tube miring turun ke depan (tatapan mengancam)
    tube(f"Brow{nm}", [tuple(hp(0.20, sy * 0.24, 0.255)),
                       tuple(hp(0.42, sy * 0.295, 0.235)),
                       tuple(hp(0.62, sy * 0.235, 0.185))],
         [(0.055, 0.045), (0.068, 0.052), (0.042, 0.036)], BODY2, radial=8, samples=3)
    # kelopak bawah
    tube(f"Eyelid{nm}", [tuple(hp(0.30, sy * 0.285, 0.015)),
                         tuple(hp(0.48, sy * 0.300, 0.005)),
                         tuple(hp(0.60, sy * 0.250, 0.030))],
         [(0.030, 0.024), (0.034, 0.026), (0.024, 0.020)], BODY2, radial=6, samples=3)

# --- gigi proporsional: taring depan sedang, gigi kecil berurutan ---
upper_teeth = [(1.22, 0.115), (1.07, 0.075), (0.92, 0.068), (0.78, 0.064),
               (0.65, 0.058)]
lower_teeth = [(1.14, 0.065), (0.98, 0.052), (0.83, 0.048), (0.69, 0.044)]
for sy in (-1, 1):
    nm = 'Near' if sy < 0 else 'Far'
    for i, (dist, ln) in enumerate(upper_teeth):
        base = hp(dist, sy * skull_hw(dist) * 0.80, -0.155)
        tip = hp(dist + 0.015, sy * skull_hw(dist) * 0.80, -0.155 - ln)
        spike(f"UpperTooth{nm}{i}", tuple(base), tuple(tip), 0.030 if i == 0 else 0.024,
              IVORY, flat=0.85)
    for i, (dist, ln) in enumerate(lower_teeth):
        base = hp(dist, sy * skull_hw(dist) * 0.72, -0.300)
        tip = hp(dist, sy * skull_hw(dist) * 0.72, -0.300 + ln)
        spike(f"LowerTooth{nm}{i}", tuple(base), tuple(tip), 0.022, IVORY, flat=0.85)
# gigi depan tengah kecil
for i, so in enumerate((-0.040, 0.040)):
    spike(f"FrontTooth{i}", tuple(hp(1.30, so, -0.150)), tuple(hp(1.315, so, -0.205)),
          0.020, IVORY, flat=0.85)

# --- dua tanduk utama melengkung ke belakang, simetris rapi ---
for sy in (-1, 1):
    nm = 'Near' if sy < 0 else 'Far'
    tube(f"Horn{nm}",
         [tuple(hp(0.16, sy * 0.165, 0.270)), tuple(hp(-0.18, sy * 0.240, 0.430)),
          tuple(hp(-0.58, sy * 0.300, 0.500)), tuple(hp(-0.98, sy * 0.335, 0.475))],
         [(0.092, 0.092), (0.068, 0.068), (0.042, 0.042), (0.010, 0.010)],
         IVORY, radial=10, samples=4)
    # tanduk kecil kedua di bawah tanduk utama, sejajar rapi
    tube(f"HornSmall{nm}",
         [tuple(hp(0.10, sy * 0.235, 0.150)), tuple(hp(-0.22, sy * 0.320, 0.240)),
          tuple(hp(-0.52, sy * 0.370, 0.255))],
         [(0.048, 0.048), (0.032, 0.032), (0.008, 0.008)], IVORY, radial=8, samples=3)

# --- duri kepala tengah berurutan mengecil ke moncong ---
for i, (dist, h) in enumerate([(0.02, 0.20), (0.22, 0.17), (0.44, 0.13), (0.66, 0.095)]):
    top = 0.30 - dist * 0.16
    spike(f"HeadSpike{i}", tuple(hp(dist, 0, top)), tuple(hp(dist - 0.13, 0, top + h)),
          0.045 - i * 0.007, SPIKE)

# --- frill pipi kipas simetris: membran + duri tepi rapi ---
for sy in (-1, 1):
    nm = 'Near' if sy < 0 else 'Far'
    root = hp(0.06, sy * 0.26, -0.02)
    tips = [hp(-0.26, sy * 0.46, 0.26), hp(-0.38, sy * 0.52, 0.04),
            hp(-0.34, sy * 0.48, -0.20), hp(-0.18, sy * 0.40, -0.36)]
    fv = [tuple(root)] + [tuple(t) for t in tips]
    solidify(mesh_obj(f"CheekFrill{nm}", fv,
                      [(0, 1, 2), (0, 2, 3), (0, 3, 4)], WING, smooth=False), 0.010)
    for i, t in enumerate(tips):
        spike(f"FrillSpike{nm}{i}", tuple(root), tuple(t), 0.024, SPIKE)
    # duri pipi tunggal mengarah belakang-bawah
    spike(f"CheekSpike{nm}", tuple(hp(0.28, sy * 0.27, -0.16)),
          tuple(hp(0.02, sy * 0.42, -0.34)), 0.038, IVORY)

# --- sisik pelat di atas tengkorak & pipi ---
def head_scales():
    verts, faces = [], []
    rows = [(0.10, 0.13, 0.285), (0.30, 0.16, 0.295), (0.52, 0.13, 0.250),
            (0.20, 0.24, 0.170), (0.42, 0.25, 0.150)]
    for dist, soff, uoff in rows:
        for sy in (-1, 1):
            c = hp(dist, sy * soff, uoff)
            sz = 0.055
            base = len(verts)
            verts += [tuple(c - HF * sz), tuple(c + HS * sy * sz * 0.8 + HU * 0.012),
                      tuple(c + HF * sz * 1.3), tuple(c - HS * sy * sz * 0.8 + HU * 0.012),
                      tuple(c + HU * 0.030)]
            for a, b in [(0, 1), (1, 2), (2, 3), (3, 0)]:
                faces.append((base + a, base + b, base + 4))
    return mesh_obj("HeadScales", verts, faces, BODY2, smooth=True)
head_scales()

# duri dagu kecil
spike("ChinSpike", tuple(hp(1.05, 0, -0.420)), tuple(hp(0.99, 0, -0.540)), 0.034, IVORY)


# ============================================================
# EKOR melengkung menyapu tanah ke samping
# ============================================================
tail_ctrl = [(1.55, 0.42, 1.72), (2.40, 0.38, 1.38), (3.15, 0.02, 0.98),
             (3.68, -0.58, 0.66), (3.92, -1.38, 0.44), (3.82, -2.18, 0.40)]
tail_radii = [(0.30, 0.36), (0.24, 0.28), (0.18, 0.20), (0.13, 0.14), (0.09, 0.10), (0.045, 0.05)]
tube("Tail", tail_ctrl, tail_radii, BODY, radial=10, samples=5)
# ujung ekor spade pipih
spade = [(3.82, -2.18, 0.40), (3.66, -2.58, 0.66), (3.88, -2.94, 0.40), (4.02, -2.56, 0.16)]
solidify(mesh_obj("TailSpade", spade, [(0, 1, 2), (0, 2, 3)], SPIKE, smooth=False), 0.03)

# duri punggung: Geometry Nodes instancing cone di titik-titik tulang punggung
spine_top = [(-2.65, -0.50, 3.02, 0.17), (-2.30, -0.30, 2.82, 0.20),
             (-1.90, -0.12, 2.56, 0.26), (-1.35, -0.02, 2.60, 0.34),
             (-0.70, 0.06, 2.66, 0.40), (0.0, 0.16, 2.50, 0.34),
             (0.70, 0.30, 2.46, 0.32), (1.30, 0.40, 2.10, 0.26),
             (1.95, 0.40, 1.74, 0.22), (2.70, 0.18, 1.28, 0.18),
             (3.35, -0.30, 0.90, 0.14), (3.80, -0.98, 0.60, 0.11)]
spike_pts = [(x, y, z) for x, y, z, h in spine_top]
spike_me = bpy.data.meshes.new("BackSpikesGN")
spike_me.from_pydata(spike_pts, [], [])
spike_me.update()
# atribut skala per titik dari tinggi duri
attr = spike_me.attributes.new("spike_scale", 'FLOAT', 'POINT')
for i, (_, _, _, h) in enumerate(spine_top):
    attr.data[i].value = h
spike_obj = bpy.data.objects.new("BackSpikesGN", spike_me)
scene.collection.objects.link(spike_obj)
gn_tree = bpy.data.node_groups.new("BackSpikesNodes", 'GeometryNodeTree')
gn_tree.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
gn_tree.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
g_in = gn_tree.nodes.new('NodeGroupInput')
g_out = gn_tree.nodes.new('NodeGroupOutput')
cone_node = gn_tree.nodes.new('GeometryNodeMeshCone')
cone_node.inputs["Vertices"].default_value = 7
cone_node.inputs["Radius Bottom"].default_value = 0.34
cone_node.inputs["Radius Top"].default_value = 0.0
cone_node.inputs["Depth"].default_value = 1.0
# geser cone supaya pangkalnya di titik instance, miring ke belakang
xform = gn_tree.nodes.new('GeometryNodeTransform')
xform.inputs["Translation"].default_value = (0.0, 0.0, 0.42)
xform.inputs["Rotation"].default_value = (0.0, math.radians(24), 0.0)
xform.inputs["Scale"].default_value = (1.0, 0.45, 1.0)
named = gn_tree.nodes.new('GeometryNodeInputNamedAttribute')
named.data_type = 'FLOAT'
named.inputs["Name"].default_value = "spike_scale"
inst = gn_tree.nodes.new('GeometryNodeInstanceOnPoints')
setmat = gn_tree.nodes.new('GeometryNodeSetMaterial')
setmat.inputs["Material"].default_value = SPIKE
realize = gn_tree.nodes.new('GeometryNodeRealizeInstances')
gn_tree.links.new(cone_node.outputs["Mesh"], xform.inputs["Geometry"])
gn_tree.links.new(g_in.outputs["Geometry"], inst.inputs["Points"])
gn_tree.links.new(xform.outputs["Geometry"], inst.inputs["Instance"])
gn_tree.links.new(named.outputs["Attribute"], inst.inputs["Scale"])
gn_tree.links.new(inst.outputs["Instances"], setmat.inputs["Geometry"])
gn_tree.links.new(setmat.outputs["Geometry"], realize.inputs["Geometry"])
gn_tree.links.new(realize.outputs["Geometry"], g_out.inputs["Geometry"])
gn_mod = spike_obj.modifiers.new("BackSpikesGN", 'NODES')
gn_mod.node_group = gn_tree
apply_modifier(spike_obj, gn_mod)
register(spike_obj, None, smooth=True)

# ============================================================
# KAKI pose melangkah, cakar menapak tanah
# ============================================================
def leg(name, hip, knee, ankle, foot, r_hip, toes_dir=-1):
    tube(name, [hip, knee, ankle, foot],
         [(r_hip, r_hip * 1.15), (r_hip * 0.62, r_hip * 0.68),
          (r_hip * 0.45, r_hip * 0.48), (r_hip * 0.52, r_hip * 0.34)],
         BODY, radial=10, samples=4)
    fx, fy, _ = foot
    for i, dy in enumerate((-0.17, 0.0, 0.17)):
        spike(f"{name}Claw{i}", (fx + toes_dir * 0.10, fy + dy, 0.10),
              (fx + toes_dir * 0.46, fy + dy * 1.7, 0.03), 0.065, IVORY, flat=0.55)

# depan dekat (kamera): melangkah maju mencengkeram
leg("LegFrontNear", (-1.05, -0.42, 1.62), (-1.45, -0.66, 0.92),
    (-1.28, -0.74, 0.32), (-1.56, -0.78, 0.13), 0.25)
# depan jauh: menapak ke belakang
leg("LegFrontFar", (-0.88, 0.46, 1.62), (-0.58, 0.72, 0.90),
    (-0.76, 0.80, 0.32), (-0.64, 0.84, 0.13), 0.24)
# belakang dekat: menekuk siap menerkam
leg("LegHindNear", (0.85, -0.32, 1.58), (1.38, -0.62, 0.95),
    (0.98, -0.72, 0.34), (0.76, -0.76, 0.13), 0.30)
# belakang jauh: melangkah maju
leg("LegHindFar", (1.00, 0.60, 1.58), (0.62, 0.92, 0.92),
    (0.90, 1.00, 0.34), (0.66, 1.04, 0.13), 0.28)

# ============================================================
# SAYAP kelelawar: lengan melengkung, jari menyebar,
# membran berlekuk scallop, kiri-kanan tidak identik
# ============================================================
def wing(name, s, lift, spread, sweep):
    """s=-1 sayap dekat kamera, s=+1 sayap jauh. Membran = panel melengkung
    (sag) di antara tulang jari, tepi belakang berlekuk scallop."""
    shoulder = Vector((-0.60, s * 0.38, 2.42))
    elbow    = Vector((-0.95, s * (1.55 * spread), 2.42 + 0.78 * lift))
    wrist    = Vector((-0.05, s * (2.85 * spread), 2.62 + 0.95 * lift))
    fingers = [
        Vector((1.70 * sweep, s * (3.60 * spread), 2.45 + 0.88 * lift)),
        Vector((2.35 * sweep, s * (2.80 * spread), 2.08 + 0.64 * lift)),
        Vector((2.50 * sweep, s * (1.90 * spread), 1.85 + 0.42 * lift)),
        Vector((2.10 * sweep, s * (1.08 * spread), 1.72 + 0.24 * lift)),
    ]
    attach = Vector((1.15, s * 0.36, 1.86))

    def panel(pname, root_a, tip_a, root_b, tip_b, sag=0.20, scallop=0.38):
        """Panel membran melengkung antara dua tulang (root->tip)."""
        NT, NU = 6, 5
        verts, faces = [], []
        for i in range(NT + 1):
            t = i / NT
            for j in range(NU + 1):
                u = j / NU
                pa = root_a.lerp(tip_a, t)
                pb = root_b.lerp(tip_b, t)
                p = pa.lerp(pb, u)
                # lengkung/sag membran di tengah panel
                p.z -= sag * math.sin(math.pi * u) * math.sin(math.pi * min(t * 1.15, 1.0))
                # lekuk scallop: tepi belakang tertarik masuk di antara ujung jari
                if t > 0.55:
                    pull = scallop * math.sin(math.pi * u) * ((t - 0.55) / 0.45) ** 2
                    p = p.lerp(root_a.lerp(root_b, u), pull * 0.45)
                verts.append(tuple(p))
        for i in range(NT):
            for j in range(NU):
                a = i * (NU + 1) + j
                faces.append((a, a + 1, a + NU + 2, a + NU + 1))
        solidify(mesh_obj(pname, verts, faces, WING, smooth=True))

    # panel depan: lengan sayap -> jari pertama
    panel(name + "MembraneLead", elbow, wrist, wrist, fingers[0], sag=0.10, scallop=0.15)
    # panel antar-jari
    for i in range(len(fingers) - 1):
        panel(f"{name}Membrane{i}", wrist, fingers[i], wrist, fingers[i + 1])
    # panel belakang: jari terakhir -> pinggul
    panel(name + "MembraneRear", wrist, fingers[-1], shoulder, attach, sag=0.16, scallop=0.25)

    # tulang lengan melengkung, ramping
    tube(name + "Arm", [tuple(shoulder), tuple(elbow), tuple(wrist)],
         [(0.105, 0.12), (0.08, 0.09), (0.055, 0.065)], BODY, radial=8, samples=5)
    spike(name + "Claw", tuple(wrist), tuple(wrist + Vector((-0.40, s * 0.10, 0.24))),
          0.06, IVORY)
    # tulang jari tipis mengikuti permukaan membran
    for i, f in enumerate(fingers):
        mid = wrist.lerp(f, 0.5) + Vector((0, 0, 0.075))
        tube(f"{name}Finger{i}", [tuple(wrist), tuple(mid), tuple(f)],
             [(0.052, 0.052), (0.038, 0.038), (0.013, 0.013)], BODY2, radial=6, samples=3)

# sayap dekat: terangkat sebagian seperti mau mengepak, membentang lebar
wing("WingNear", s=-1, lift=1.00, spread=1.00, sweep=1.00)
# sayap jauh: lebih terangkat & sedikit terlipat (tidak identik)
wing("WingFar",  s=+1, lift=1.35, spread=0.82, sweep=0.88)


# ============================================================
# SISIK: custom mesh pelat berlian berundak di sisi leher/badan/ekor
# ============================================================
def scale_plates():
    verts, faces = [], []
    # jalur sisik mengikuti lengkung badan: (x, y_pusat, z, lebar_badan)
    path = [(-2.55, -0.46, 2.72, 0.20), (-2.15, -0.28, 2.52, 0.25),
            (-1.75, -0.12, 2.34, 0.33), (-1.30, -0.02, 2.34, 0.46),
            (-0.75, 0.05, 2.42, 0.50), (-0.15, 0.14, 2.34, 0.38),
            (0.45, 0.24, 2.32, 0.40), (1.00, 0.34, 2.14, 0.36),
            (1.55, 0.42, 1.92, 0.28)]
    for side in (-1, 1):
        for row, (dz, shrink) in enumerate([(0.16, 0.82), (-0.10, 1.0), (-0.36, 0.88)]):
            for i, (x, yc, z, w) in enumerate(path):
                if row == 2 and i < 3:
                    continue
                y = yc + side * w * shrink
                zz = z + dz * (w / 0.45)
                sz = 0.085 * (w / 0.45) + 0.03
                base = len(verts)
                # pelat berlian cembung: 4 sudut + puncak tengah keluar
                verts += [(x - sz, y, zz), (x, y + side * 0.035, zz + sz * 0.85),
                          (x + sz * 1.25, y, zz), (x, y + side * 0.035, zz - sz * 0.85),
                          (x + sz * 0.1, y + side * 0.04, zz)]
                for a, b in [(0, 1), (1, 2), (2, 3), (3, 0)]:
                    faces.append((base + a, base + b, base + 4))
    return mesh_obj("ScalePlates", verts, faces, BODY2, smooth=True)
scale_plates()

# modifier akhir: subdivision 1x pada tube utama + displace halus (apply semua)
for _name in ("Body", "Neck", "Tail"):
    _o = bpy.data.objects[_name]
    _sub = _o.modifiers.new("Subdiv", 'SUBSURF')
    _sub.levels = 1
    _sub.render_levels = 1
    apply_modifier(_o, _sub)
_tex = bpy.data.textures.new("ScaleDisplace", type='CLOUDS')
_tex.noise_scale = 0.16
for _name in ("Body", "Neck"):
    _o = bpy.data.objects[_name]
    _dis = _o.modifiers.new("ScaleDisplace", 'DISPLACE')
    _dis.texture = _tex
    _dis.strength = 0.035
    _dis.mid_level = 0.5
    apply_modifier(_o, _dis)

# ============================================================
# panggung render (tidak ikut ekspor)
# ============================================================
bpy.ops.mesh.primitive_circle_add(vertices=48, radius=7.5, fill_type='NGON', location=(0.2, 0.4, 0))
ground = bpy.context.object; ground.name = "Ground"
ground.data.materials.append(GROUND)

world = bpy.data.worlds.new("World"); scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.74, 0.86, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.55

bpy.ops.object.light_add(type='SUN', location=(-4, -6, 9))
sun = bpy.context.object
sun.data.energy = 3.2
sun.rotation_euler = (D(48), D(12), D(-32))
bpy.ops.object.light_add(type='SUN', location=(6, 5, 6))
fill = bpy.context.object
fill.data.energy = 0.9
fill.rotation_euler = (D(60), D(-20), D(140))

bpy.ops.object.camera_add(location=(-6.8, -10.6, 4.2))
cam = bpy.context.object
target = Vector((0.25, -0.1, 1.70))
cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.lens = 40
scene.camera = cam

scene.view_settings.view_transform = 'Standard'
scene.render.engine = 'CYCLES'
scene.cycles.samples = 20
scene.cycles.use_denoising = True
scene.cycles.device = 'CPU'
scene.render.resolution_x = 1024
scene.render.resolution_y = 768
scene.render.filepath = os.path.join(OUT, "preview.png")

# ---------------- ekspor hanya naga ----------------
for o in bpy.data.objects:
    o.select_set(o in dragon)
bpy.context.view_layer.objects.active = dragon[0]
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "dragon-head-v2.glb"),
                          export_format='GLB', use_selection=True)
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "dragon-head-v2.fbx"),
                         use_selection=True, apply_unit_scale=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "dragon-head-v2.blend"))
VIEWS = {
    "render-34":       ((-6.8, -10.6, 4.2), (0.25, -0.1, 1.70)),
    "render-depan":    ((-11.5, -3.0, 3.4), (-0.6, 0.0, 1.85)),
    "render-samping":  ((-0.4, -13.0, 2.8), (0.2, 0.0, 1.75)),
    "render-belakang": ((10.5, 5.5, 5.0),   (0.4, 0.0, 1.80)),
    "render-kepala-closeup": ((-6.4, -4.6, 3.9), (-3.55, -0.85, 2.85)),
}
for vname, (cloc, tgt) in VIEWS.items():
    cam.location = cloc
    cam.rotation_euler = (Vector(tgt) - Vector(cloc)).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(OUT, vname + ".png")
    bpy.ops.render.render(write_still=True)
    print(f"DRAGON_QT rendered {vname}")

# ---------------- statistik ----------------
tris = 0; verts_n = 0
for o in dragon:
    me = o.data
    me.calc_loop_triangles()
    tris += len(me.loop_triangles)
    verts_n += len(me.vertices)
print(f"DRAGON_QT objects={len(dragon)} vertices={verts_n} triangles={tris}")
for f in ("dragon-head-v2.blend", "dragon-head-v2.glb", "dragon-head-v2.fbx",
          "render-34.png", "render-depan.png", "render-samping.png",
          "render-belakang.png", "render-kepala-closeup.png"):
    p = os.path.join(OUT, f)
    print(f"DRAGON_QT file {f} {os.path.getsize(p)} bytes")
