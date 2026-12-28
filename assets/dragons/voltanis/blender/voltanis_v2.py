"""Voltanis - naga elemen PETIR Dragonfall. BEDA TOTAL dari Cryoxis:
serpentine timur MELAYANG melingkar S, MODEL SAJA bersih (aset game v2):
tanpa awan/arc/partikel/aura/glow; VFX elemen ditambah Ganmo di game,
badan tebal ungu tua-hitam retakan energi kuning, kepala angular sangar
tanduk PETIR zigzag emas + surai listrik + kumis panjang, sayap BILAH
energi petir (bukan membran), 4 kaki menggantung x 4 jari berkuku,
ekor melingkar berujung bola petir (geometri).
Blender 4.0.2 headless. Animasi tubuh loop 120f @24fps."""
import bpy, math, os, random
from mathutils import Vector

random.seed(23)
OUT = os.path.expanduser("~/workspace/blender-assets/voltanis")
RENDER = os.path.join(OUT, "render-v2")
os.makedirs(RENDER, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, 120
scene.render.fps = 24

# ---------------------------------------------------------------- materials
def principled(mat):
    return mat.node_tree.nodes["Principled BSDF"]

def make_material(name, base, accent, rough=0.42, emission=None,
                  emission_strength=0.0, alpha=1.0, voronoi=0.0, crack=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bsdf = principled(m)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Alpha"].default_value = alpha
    if alpha < 1.0:
        m.blend_method = 'BLEND'; m.shadow_method = 'NONE'
    tex = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.0
    noise.inputs["Detail"].default_value = 5.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = (*base, 1)
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = (*accent, 1)
    nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    if voronoi:
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.feature = 'DISTANCE_TO_EDGE'
        vor.inputs["Scale"].default_value = voronoi
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.30
        bump.inputs["Distance"].default_value = 0.06
        nt.links.new(tex.outputs["Object"], vor.inputs["Vector"])
        nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        if crack:
            # retakan energi: garis tepi voronoi menyala kuning listrik
            cramp = nt.nodes.new("ShaderNodeValToRGB")
            cramp.color_ramp.elements[0].position = 0.0
            cramp.color_ramp.elements[0].color = (1.0, 0.72, 0.08, 1)
            cramp.color_ramp.elements[1].position = 0.026
            cramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1)
            nt.links.new(vor.outputs["Distance"], cramp.inputs["Fac"])
            nt.links.new(cramp.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = 1.0
            m["emission_base"] = 1.0
    if emission and not crack:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
        m["emission_base"] = emission_strength
    return m

MAT_BODY = make_material("SisikPetir", (0.030, 0.012, 0.075), (0.16, 0.05, 0.34),
                         rough=0.40, voronoi=2.3, crack=True)
MAT_BELLY = make_material("PelatPerutEmas", (0.72, 0.58, 0.34), (0.96, 0.87, 0.62),
                          rough=0.38, voronoi=9.0)
MAT_CRYSTAL = make_material("KristalPetir", (0.85, 0.55, 0.05), (1.0, 0.85, 0.25),
                            rough=0.18, emission=(1.0, 0.72, 0.10),
                            emission_strength=0.45, alpha=0.58)
MAT_GOLD = make_material("EmasPetir", (0.62, 0.40, 0.06), (1.0, 0.78, 0.22),
                         rough=0.28, emission=(1.0, 0.68, 0.08),
                         emission_strength=0.85)
MAT_DARK = make_material("TulangGelap", (0.025, 0.015, 0.06), (0.13, 0.07, 0.28),
                         rough=0.45, voronoi=11.0)
MAT_CLAW = make_material("KukuEmas", (0.78, 0.62, 0.30), (1.0, 0.92, 0.70), rough=0.25)
MAT_EYE = make_material("MataKuning", (0.55, 0.35, 0.0), (1.0, 0.85, 0.2),
                        rough=0.15, emission=(1.0, 0.78, 0.10), emission_strength=3.0)



# ---------------------------------------------------------------- geometry
def catmull(p0, p1, p2, p3, t):
    return 0.5 * ((2 * p1) + (-p0 + p2) * t +
                  (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t +
                  (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t)

def sample_controls(controls, per=4):
    pts = [c[0] for c in controls]
    ext = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    for i in range(len(controls) - 1):
        for j in range(per):
            t = j / per
            pos = catmull(ext[i], ext[i + 1], ext[i + 2], ext[i + 3], t)
            rx = controls[i][1] * (1 - t) + controls[i + 1][1] * t
            rz = controls[i][2] * (1 - t) + controls[i + 1][2] * t
            out.append((pos, rx, rz))
    out.append(controls[-1])
    return out

def C(x, y, z, rx, rz=None):
    return (Vector((x, y, z)), rx, rx if rz is None else rz)

def loft(name, controls, material, radial=18, per=4, shape='body', subdiv=2, cap=True):
    rings = sample_controls(controls, per)
    verts, faces, uvs = [], [], []
    total = len(rings)
    for ri, (pos, rx, rz) in enumerate(rings):
        if ri == 0: tang = rings[1][0] - pos
        elif ri == total - 1: tang = pos - rings[ri - 1][0]
        else: tang = rings[ri + 1][0] - rings[ri - 1][0]
        tang.normalize()
        ref = Vector((0, 0, 1)) if abs(tang.z) < 0.88 else Vector((0, 1, 0))
        side = ref.cross(tang).normalized()
        up = tang.cross(side).normalized()
        for k in range(radial):
            th = 2 * math.pi * k / radial
            cx, sy = math.cos(th), math.sin(th)
            w, h = rx, rz
            if shape == 'body':
                if sy > 0: w *= 1 - 0.34 * sy * sy; h *= 1 + 0.14 * sy
                else: w *= 1 + 0.16 * abs(sy); h *= 0.96
            if shape == 'angular':
                cx = math.copysign(abs(cx) ** 0.60, cx)
                sy = math.copysign(abs(sy) ** 0.60, sy)
                if sy > 0.55 and abs(cx) < 0.45: h *= 1.12
                elif sy > 0: h *= 0.92
                if sy < 0: h *= 0.80
            verts.append(tuple(pos + side * (cx * w) + up * (sy * h)))
            uvs.append((k / radial, ri / max(1, total - 1) * 6))
    for ri in range(total - 1):
        for k in range(radial):
            a = ri * radial + k; b = ri * radial + (k + 1) % radial
            faces.append((a, b, b + radial, a + radial))
    if cap:
        for end, flip in ((0, True), (total - 1, False)):
            pos = rings[end][0]
            tang = (rings[1][0] - rings[0][0]) if end == 0 else (rings[-1][0] - rings[-2][0])
            tang.normalize(); r = max(rings[end][1], rings[end][2])
            center = pos - tang * r * 0.9 if end == 0 else pos + tang * r * 0.9
            ci = len(verts); verts.append(tuple(center)); uvs.append((0.5, 0.5))
            base = end * radial
            for k in range(radial):
                a = base + k; b = base + (k + 1) % radial
                faces.append((ci, b, a) if flip else (ci, a, b))
    mesh = bpy.data.meshes.new(name); mesh.from_pydata(verts, [], faces); mesh.update()
    uv = mesh.uv_layers.new(name="UVMap")
    for loop in mesh.loops:
        uv.data[loop.index].uv = uvs[loop.vertex_index]
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if material: mesh.materials.append(material)
    for p in mesh.polygons: p.use_smooth = True
    if subdiv and subdiv > 1:
        mod = obj.modifiers.new("Subdiv", 'SUBSURF')
        mod.levels = 1; mod.render_levels = 1
    return obj

def tube(name, pts, material, radial=12, per=5, subdiv=2, shape='round'):
    """pts: (x,y,z,r) ; per=1 menjaga zigzag petir tetap tajam."""
    return loft(name, [C(*p[:3], p[3]) for p in pts], material,
                radial=radial, per=per, shape=shape, subdiv=subdiv)

def ellipsoid(name, loc, scale, material, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, location=loc)
    o = bpy.context.object; o.name = name
    o.scale = scale; o.rotation_euler = rot
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    o.data.materials.append(material)
    for p in o.data.polygons: p.use_smooth = True
    return o

def shard(name, base, direction, length, width, material=MAT_CRYSTAL,
          flatten=0.55, bend=0.10, kink=0.0):
    base = Vector(base); direction = Vector(direction).normalized()
    ref = Vector((0, 0, 1)) if abs(direction.z) < 0.85 else Vector((0, 1, 0))
    side = ref.cross(direction).normalized()
    up = direction.cross(side).normalized()
    profile = [(0.0, 0.55), (0.18, 1.0), (0.45, 0.82), (0.72, 0.5), (0.92, 0.22)]
    radial = 6; verts, faces = [], []
    jitter = [1.0, 0.78, 1.12, 0.85, 1.05, 0.72]
    for t, wr in profile:
        center = base + direction * (length * t) + up * (bend * length * t * t)
        if kink and t >= 0.45:
            center = center + up * (kink * length)  # patahan zigzag petir
        for k in range(radial):
            th = 2 * math.pi * k / radial + 0.35 * t
            off = (side * (math.cos(th) * width * wr * jitter[k] * flatten) +
                   up * (math.sin(th) * width * wr * jitter[k]))
            verts.append(tuple(center + off))
    tip = base + direction * length + up * (bend * length + (kink * length if kink else 0))
    verts.append(tuple(tip))
    rows = len(profile)
    for r in range(rows - 1):
        for k in range(radial):
            a = r * radial + k; b = r * radial + (k + 1) % radial
            faces.append((a, b, b + radial, a + radial))
    last = (rows - 1) * radial
    for k in range(radial):
        faces.append((last + k, last + (k + 1) % radial, len(verts) - 1))
    faces.append(tuple(range(radial - 1, -1, -1)))
    mesh = bpy.data.meshes.new(name); mesh.from_pydata(verts, [], faces); mesh.update()
    uv = mesh.uv_layers.new(name="UVMap")
    for loop in mesh.loops:
        v = verts[loop.vertex_index]; uv.data[loop.index].uv = (v[0] * 0.3, v[2] * 0.3)
    o = bpy.data.objects.new(name, mesh); bpy.context.collection.objects.link(o)
    mesh.materials.append(material)
    bev = o.modifiers.new("Bevel", 'BEVEL')
    bev.width = width * 0.10; bev.segments = 2; bev.limit_method = 'ANGLE'
    return o


# ---------------------------------------------------------------- badan S
# Serpentine melayang: ekor melingkar di belakang-bawah, badan naik ke
# dada tebal, leher tegak ke kepala. TANPA podium.
SPINE = [C(2.35, -1.85, 3.35, 0.13), C(1.00, -2.00, 3.35, 0.20),
         C(-0.20, -2.65, 2.85, 0.28), C(-1.60, -2.30, 2.60, 0.37, 0.40),
         C(-2.55, -1.15, 3.00, 0.47, 0.51), C(-2.05, 0.15, 2.65, 0.57, 0.62),
         C(-0.70, 0.55, 2.90, 0.65, 0.71), C(0.70, 0.35, 3.20, 0.73, 0.80),
         C(1.95, 0.10, 3.45, 0.68, 0.75), C(2.90, 0.0, 3.72, 0.50, 0.56),
         C(3.40, 0.0, 3.95, 0.42, 0.48)]
loft("Badan", SPINE, MAT_BODY, radial=22, per=5)

# pelat perut krem/emas bersegmen mengikuti lengkung S
for i in range(2, len(SPINE)):
    p, rx, rz = SPINE[i]
    q = SPINE[min(i + 1, len(SPINE) - 1)][0]
    yaw = math.atan2(q.y - p.y, q.x - p.x)
    ellipsoid(f"PelatPerut{i}", (p.x, p.y, p.z - rz * 0.74),
              (0.38, rx * 0.78, 0.19), MAT_BELLY, rot=(0, 0, yaw))
    if i < len(SPINE) - 1:  # pelat sisipan antar segmen
        m = p.lerp(q, 0.5)
        ellipsoid(f"PelatPerutSisip{i}", (m.x, m.y, m.z - rz * 0.76),
                  (0.32, rx * 0.72, 0.17), MAT_BELLY, rot=(0, 0, yaw))

# duri punggung gelap berujung kristal kuning + titik arc
spike_tips = []
for i in range(1, len(SPINE) - 1):
    p, rx, rz = SPINE[i]
    q = SPINE[i + 1][0]
    back = (p - q); back.z = 0
    back = back.normalized() if back.length > 0.01 else Vector((-1, 0, 0))
    direction = (back * 0.55 + Vector((0, 0, 1))).normalized()
    base = p + Vector((0, 0, rz * 0.78))
    ln = 0.38 + rx * 0.55
    shard(f"DuriPunggung{i}", tuple(base), tuple(direction), ln, 0.13,
          material=MAT_DARK, flatten=0.5)
    tip = base + direction * ln
    shard(f"DuriPunggungUjung{i}", tuple(base + direction * ln * 0.72),
          tuple(direction), ln * 0.42, 0.065, material=MAT_CRYSTAL, flatten=0.5)
    spike_tips.append(tuple(tip))

# bola petir ujung ekor: inti kristal + cabang petir + cincin emas
ORB = Vector((2.78, -1.98, 3.58))
orb = ellipsoid("BolaPetirEkor", tuple(ORB), (0.30, 0.30, 0.30), MAT_CRYSTAL)
for i in range(8):
    a = i / 8 * 2 * math.pi
    shard(f"CabangBolaPetir{i}", tuple(ORB),
          (math.cos(a) * 0.8, math.sin(a) * 0.8, 0.55 if i % 2 else -0.2),
          random.uniform(0.42, 0.62), 0.07, kink=0.18)
bpy.ops.mesh.primitive_torus_add(major_radius=0.46, minor_radius=0.035,
                                 major_segments=40, minor_segments=8,
                                 location=tuple(ORB))
ring = bpy.context.object; ring.name = "CincinBolaPetir"
ring.rotation_euler = (math.radians(65), math.radians(20), 0)
ring.data.materials.append(MAT_GOLD)

# ---------------------------------------------------------------- kepala
# Angular sangar ala Pyroxis: tengkorak memanjang bersudut, dahi miring,
# moncong runcing tegas, alis marah, rahang panjang kuat. Bukan cicak.
HEAD = [C(3.30, 0, 3.92, 0.40, 0.46), C(3.68, 0, 4.08, 0.44, 0.50),
        C(4.05, 0, 4.16, 0.40, 0.44), C(4.42, 0, 4.10, 0.34, 0.38),
        C(4.74, 0, 4.00, 0.27, 0.31), C(5.02, 0, 3.94, 0.18, 0.22),
        C(5.24, 0, 3.92, 0.11, 0.15)]
loft("Kepala", HEAD, MAT_BODY, radial=20, per=3, shape='angular', subdiv=1)
tube("PunggungHidung", [(4.05, 0, 4.52, 0.085), (4.42, 0, 4.42, 0.07),
                        (4.76, 0, 4.28, 0.055), (5.06, 0, 4.12, 0.04)],
     MAT_BODY, radial=10, shape='angular', subdiv=1)
shard("DuriHidung", (5.08, 0, 4.06), (0.5, 0, 0.85), 0.40, 0.085,
      material=MAT_CRYSTAL, kink=0.15)
loft("Rahang", [C(3.45, 0, 3.58, 0.34, 0.24), C(3.95, 0, 3.50, 0.30, 0.20),
                C(4.45, 0, 3.48, 0.24, 0.16), C(4.90, 0, 3.54, 0.17, 0.12),
                C(5.18, 0, 3.64, 0.10, 0.09)],
     MAT_BODY, radial=18, per=3, shape='angular', subdiv=1)
shard("DuriDagu", (5.02, 0, 3.52), (0.55, 0, -1), 0.46, 0.095,
      material=MAT_CRYSTAL, kink=0.12)

for s in (1, -1):
    side = 'Kiri' if s > 0 else 'Kanan'
    # otot rahang pipih bersudut (pipi TIDAK membulat)
    shard(f"Pipi{side}", (3.95, s * 0.38, 3.82), (-0.85, s * 0.35, -0.35),
          0.58, 0.14, material=MAT_BODY, flatten=0.42)
    # alis marah besar: depan turun tajam menaungi mata kuning
    tube(f"Alis{side}", [(4.02, s * 0.20, 4.50, 0.08), (4.40, s * 0.31, 4.40, 0.10),
                         (4.72, s * 0.31, 4.24, 0.06), (4.90, s * 0.27, 4.14, 0.03)],
         MAT_BODY, radial=10, shape='angular', subdiv=1)
    shard(f"AlisKristal{side}", (4.04, s * 0.30, 4.50), (-0.7, s * 0.25, 1),
          0.44, 0.075, kink=0.2)
    tube(f"Bibir{side}", [(4.05, s * 0.35, 3.78, 0.07), (4.48, s * 0.30, 3.74, 0.075),
                          (4.86, s * 0.22, 3.74, 0.06), (5.16, s * 0.13, 3.80, 0.04)],
         MAT_BODY, radial=10, shape='angular', subdiv=1)
    ellipsoid(f"Mata{side}", (4.52, s * 0.35, 4.16), (0.13, 0.032, 0.045),
              MAT_EYE, rot=(s * 0.45, -0.40, s * -0.40))
    ellipsoid(f"Hidung{side}", (5.28, s * 0.09, 3.96), (0.06, 0.045, 0.045), MAT_DARK)
    # TANDUK PETIR zigzag emas menyala (pembeda utama) + cabang kecil
    tube(f"TandukPetir{side}",
         [(3.82, s * 0.27, 4.42, 0.155), (3.48, s * 0.42, 4.92, 0.11),
          (3.82, s * 0.50, 5.14, 0.085), (3.20, s * 0.58, 5.52, 0.058),
          (3.42, s * 0.63, 5.74, 0.04), (2.88, s * 0.70, 6.08, 0.014)],
         MAT_GOLD, radial=8, per=1, subdiv=1, shape='angular')
    tube(f"TandukPetirCabang{side}",
         [(3.82, s * 0.50, 5.14, 0.05), (4.14, s * 0.66, 5.42, 0.032),
          (3.98, s * 0.80, 5.72, 0.012)],
         MAT_GOLD, radial=7, per=1, subdiv=1, shape='angular')
    shard(f"DuriPipi{side}", (3.85, s * 0.44, 3.94), (-1, s * 0.42, -0.08),
          0.74, 0.10, kink=0.15)
    # kumis naga timur panjang melayang berujung percikan
    tube(f"Kumis{side}",
         [(5.08, s * 0.20, 3.86, 0.038), (5.62, s * 0.78, 3.96, 0.030),
          (5.42, s * 1.50, 4.28, 0.022), (4.62, s * 2.02, 4.60, 0.012)],
         MAT_GOLD, radial=8, per=5, subdiv=2)
    shard(f"KumisPercik{side}", (4.62, s * 2.02, 4.60), (-0.7, s * 0.5, 0.5),
          0.34, 0.055, kink=0.25)
    # gigi: taring besar + deret gigi
    shard(f"Taring{side}", (5.00, s * 0.17, 3.74), (0.18, 0, -1), 0.46, 0.072,
          material=MAT_CLAW, flatten=0.8, bend=-0.22)
    shard(f"TaringBawah{side}", (4.84, s * 0.15, 3.56), (0.12, 0, 1), 0.35, 0.056,
          material=MAT_CLAW, flatten=0.8, bend=-0.18)
    for i, x in enumerate((4.20, 4.37, 4.54, 4.71)):
        shard(f"GigiAtas{side}{i}", (x, s * (0.31 - i * 0.025), 3.72),
              (0.10, 0, -1), 0.25 - i * 0.015, 0.046, material=MAT_CLAW, flatten=0.8)
        shard(f"GigiBawah{side}{i}", (x + 0.05, s * (0.26 - i * 0.02), 3.58),
              (0.10, 0, 1), 0.19, 0.041, material=MAT_CLAW, flatten=0.8)

# surai rambut listrik tegak menyapu: kepala + leher, kuning/ungu bergantian
for i in range(11):
    t = i / 10
    x = 3.95 - t * 1.55
    z = 4.52 - t * 0.55 + math.sin(t * math.pi) * 0.18
    mat = MAT_CRYSTAL if i % 2 == 0 else MAT_DARK
    shard(f"SuraiListrik{i}", (x, random.uniform(-0.10, 0.10), z),
          (-0.75 - t * 0.3, random.uniform(-0.18, 0.18), 1.0),
          0.80 - abs(t - 0.35) * 0.45, 0.09, material=mat, flatten=0.45, kink=0.22)
for s in (1, -1):
    side = 'Kiri' if s > 0 else 'Kanan'
    for i in range(5):
        a = -0.55 + i * 0.36
        shard(f"SuraiPipi{side}{i}", (3.72, s * 0.40, 4.12),
              (-math.cos(a), s * 0.55, math.sin(a)),
              0.80 - abs(i - 2) * 0.08, 0.09,
              material=MAT_CRYSTAL if i % 2 else MAT_DARK, kink=0.18)

# ---------------------------------------------------------------- kaki
def paw(name, ankle, s, scale=1.0):
    ax, ay, az = ankle
    ellipsoid(f"{name}Telapak", (ax + 0.06 * scale, ay, az - 0.04),
              (0.29 * scale, 0.29 * scale, 0.17 * scale), MAT_BODY)
    # TEPAT 4 jari: 3 depan menyebar + 1 belakang-dalam, semua berkuku
    toe_defs = [(0.50, -0.31), (0.59, 0.0), (0.50, 0.31), (-0.30, -s * 0.35)]
    for i, (dx, dy) in enumerate(toe_defs):
        bx, by = ax + 0.15 * scale, ay + dy * 0.55 * scale
        mx, my = ax + dx * 0.62 * scale, ay + dy * scale
        tx, ty = ax + dx * scale, ay + dy * 1.28 * scale
        tube(f"{name}Jari{i}",
             [(bx, by, az - 0.05, 0.095 * scale),
              (mx, my, az - 0.16, 0.074 * scale),
              (tx, ty, az - 0.27, 0.052 * scale)], MAT_BODY, radial=10, per=4)
        cdir = Vector((dx, dy * 0.8, -0.62)).normalized()
        shard(f"{name}Kuku{i}", (tx, ty, az - 0.27), tuple(cdir),
              0.32 * scale, 0.06 * scale, material=MAT_CLAW, flatten=0.75)

def leg(name, hip, knee, ankle, s, paw_scale=1.0, thigh=0.34):
    ellipsoid(f"{name}Otot", ((hip[0] + knee[0]) / 2, (hip[1] + knee[1]) / 2,
                              (hip[2] + knee[2]) / 2),
              (thigh, thigh * 0.88, thigh * 1.45), MAT_BODY)
    tube(f"{name}Atas", [(*hip, 0.36), (*knee, 0.23)], MAT_BODY, radial=14)
    tube(f"{name}Bawah", [(*knee, 0.22), (*ankle, 0.15)], MAT_BODY, radial=14)
    shard(f"{name}DuriSiku", knee, (-0.7, s * 0.35, 0.55), 0.42, 0.08, kink=0.15)
    paw(name, ankle, s, paw_scale)

# kaki pendek berotot MENGGANTUNG di bawah badan melayang
for s, side in ((1, "Kiri"), (-1, "Kanan")):
    leg(f"KakiDepan{side}", (1.70, 0.10 + s * 0.52, 3.05),
        (1.95, 0.10 + s * 0.80, 2.28), (1.74, 0.10 + s * 0.86, 1.66),
        s, paw_scale=1.05, thigh=0.36)
    leg(f"KakiBelakang{side}", (-1.75, 0.30 + s * 0.50, 2.45),
        (-1.42, 0.30 + s * 0.84, 1.78), (-1.84, 0.30 + s * 0.90, 1.30),
        s, paw_scale=1.18, thigh=0.43)

# ---------------------------------------------------------------- sayap bilah
# BUKAN membran: rangka tulang gelap + bilah kristal petir berlapis
# menyapu ke belakang seperti pisau petir.
WING_PTS = {}
for s, side in ((1, "Kiri"), (-1, "Kanan")):
    shoulder = Vector((1.15, s * 0.42, 3.88))
    elbow = Vector((0.05, s * 1.95, 4.92))
    wrist = Vector((-1.25, s * 3.15, 5.32))
    WING_PTS[side] = (shoulder, elbow, wrist)
    tube(f"Sayap{side}Lengan", [(*shoulder, 0.175), (*elbow, 0.125),
                                (*wrist, 0.09)], MAT_DARK, radial=12)
    shard(f"Sayap{side}CakarPergelangan", tuple(wrist), (-0.45, s * 0.3, 0.85),
          0.58, 0.09, kink=0.2)
    blade_tips = [Vector((-2.50, s * 4.35, 5.45)), Vector((-3.45, s * 4.00, 4.50)),
                  Vector((-3.90, s * 3.30, 3.60)), Vector((-3.85, s * 2.45, 2.85)),
                  Vector((-3.25, s * 1.65, 2.45))]
    blade_bases = [wrist, wrist, wrist.lerp(elbow, 0.35),
                   elbow.lerp(shoulder, 0.25), shoulder.lerp(elbow, 0.3)]
    for i, (base, tip) in enumerate(zip(blade_bases, blade_tips)):
        d = tip - base
        tube(f"Sayap{side}RangkaBilah{i}",
             [(*base, 0.055), (*base.lerp(tip, 0.55), 0.04), (*tip, 0.018)],
             MAT_DARK, radial=9)
        shard(f"Sayap{side}BilahPetir{i}", tuple(base), tuple(d.normalized()),
              d.length * 0.99, 0.185 - i * 0.013, material=MAT_CRYSTAL,
              flatten=0.20, bend=0.05, kink=0.10)
    for i in range(5):  # kristal kecil sepanjang lengan
        p = shoulder.lerp(elbow, i / 4) if i < 3 else elbow.lerp(wrist, (i - 2) / 3)
        shard(f"Sayap{side}KristalLengan{i}", tuple(p), (-0.4, s * 0.2, 1),
              0.36, 0.07, kink=0.18)

# v2 MODEL SAJA: tanpa arc listrik, partikel, aura, awan, kilat latar.
# VFX partikel elemen akan ditambah Ganmo di game.

# ---------------------------------------------------------------- rig
BONES = {
    "pinggul": ((-2.05, 0.15, 2.65), (-0.70, 0.55, 2.90), None),
    "spine1": ((-0.70, 0.55, 2.90), (0.70, 0.35, 3.20), "pinggul"),
    "dada": ((0.70, 0.35, 3.20), (1.95, 0.10, 3.45), "spine1"),
    "leher": ((1.95, 0.10, 3.45), (3.40, 0.0, 3.95), "dada"),
    "head": ((3.40, 0.0, 3.95), (5.20, 0.0, 3.92), "leher"),
    "jaw": ((3.60, 0.0, 3.62), (5.15, 0.0, 3.66), "head"),
    "tail1": ((-2.05, 0.15, 2.65), (-2.55, -1.15, 3.00), "pinggul"),
    "tail2": ((-2.55, -1.15, 3.00), (-1.60, -2.30, 2.60), "tail1"),
    "tail3": ((-1.60, -2.30, 2.60), (-0.20, -2.65, 2.85), "tail2"),
    "tail4": ((-0.20, -2.65, 2.85), (1.00, -2.00, 3.35), "tail3"),
    "tail5": ((1.00, -2.00, 3.35), (2.70, -1.95, 3.55), "tail4"),
}
for s, side in ((1, "Kiri"), (-1, "Kanan")):
    sh, el, wr = WING_PTS[side]
    BONES[f"wing{side}Upper"] = (tuple(sh), tuple(el), "dada")
    BONES[f"wing{side}Fore"] = (tuple(el), tuple(wr), f"wing{side}Upper")
    BONES[f"kumis{side}"] = ((5.08, s * 0.20, 3.86), (5.42, s * 1.50, 4.28), "head")
    BONES[f"legDepan{side}Upper"] = ((1.70, 0.10 + s * .52, 3.05),
                                     (1.95, 0.10 + s * .80, 2.28), "dada")
    BONES[f"legDepan{side}Lower"] = ((1.95, 0.10 + s * .80, 2.28),
                                     (1.74, 0.10 + s * .86, 1.66), f"legDepan{side}Upper")
    BONES[f"legDepan{side}Foot"] = ((1.74, 0.10 + s * .86, 1.66),
                                    (2.28, 0.10 + s * .86, 1.38), f"legDepan{side}Lower")
    BONES[f"legBelakang{side}Upper"] = ((-1.75, 0.30 + s * .50, 2.45),
                                        (-1.42, 0.30 + s * .84, 1.78), "pinggul")
    BONES[f"legBelakang{side}Lower"] = ((-1.42, 0.30 + s * .84, 1.78),
                                        (-1.84, 0.30 + s * .90, 1.30), f"legBelakang{side}Upper")
    BONES[f"legBelakang{side}Foot"] = ((-1.84, 0.30 + s * .90, 1.30),
                                       (-1.30, 0.30 + s * .90, 1.02), f"legBelakang{side}Lower")

arm_data = bpy.data.armatures.new("RigVoltanis")
arm = bpy.data.objects.new("RigVoltanis", arm_data)
bpy.context.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')
for name, (head, tail, parent) in BONES.items():
    b = arm_data.edit_bones.new(name)
    b.head, b.tail = head, tail
    if parent: b.parent = arm_data.edit_bones[parent]
bpy.ops.object.mode_set(mode='OBJECT')

def seg_dist(p, a, b):
    a, b = Vector(a), Vector(b)
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
    return (p - (a + ab * t)).length

def weights_for(obj_name, p):
    n = obj_name
    if n.startswith("Kumis"):
        return [("kumisKiri" if "Kiri" in n else "kumisKanan", 1.0)]
    if n.startswith(("Kepala", "TandukPetir", "Alis", "Mata", "Hidung",
                     "SuraiPipi", "GigiAtas", "PunggungHidung",
                     "DuriHidung", "Pipi", "DuriPipi", "Bibir")) or \
            (n.startswith("Taring") and not n.startswith("TaringBawah")):
        return [("head", 1.0)]
    if n.startswith(("Rahang", "GigiBawah", "TaringBawah", "DuriDagu")):
        return [("jaw", 1.0)]
    if n.startswith(("BolaPetir", "CabangBolaPetir", "CincinBolaPetir")):
        return [("tail5", 1.0)]
    if n.startswith("SuraiListrik"):
        return [("head" if p.x > 3.35 else "leher", 1.0)]
    cand = None
    for side in ("Kiri", "Kanan"):
        if n.startswith(f"Sayap{side}"):
            cand = [f"wing{side}Upper", f"wing{side}Fore", "dada"]
        elif n.startswith(f"KakiDepan{side}"):
            cand = [f"legDepan{side}Upper", f"legDepan{side}Lower", f"legDepan{side}Foot"]
        elif n.startswith(f"KakiBelakang{side}"):
            cand = [f"legBelakang{side}Upper", f"legBelakang{side}Lower",
                    f"legBelakang{side}Foot"]
    if cand is None:
        cand = ["pinggul", "spine1", "dada", "leher",
                "tail1", "tail2", "tail3", "tail4", "tail5"]
    dists = sorted(((seg_dist(p, BONES[c][0], BONES[c][1]), c) for c in cand))
    (d1, c1), (d2, c2) = dists[0], dists[1]
    w2 = 0.5 * math.exp(-((d2 - d1) / 0.35) ** 2) if d2 - d1 < 0.8 else 0.0
    return [(c1, 1 - w2), (c2, w2)] if w2 > 0.01 else [(c1, 1.0)]

SKIP = ("RigVoltanis",)
skinned = 0
for obj in list(bpy.data.objects):
    if obj.type != 'MESH' or obj.name.startswith(SKIP):
        continue
    groups = {}
    for v in obj.data.vertices:
        for bone, w in weights_for(obj.name, v.co):
            if bone not in groups:
                groups[bone] = obj.vertex_groups.new(name=bone)
            groups[bone].add([v.index], w, 'REPLACE')
    mod = obj.modifiers.new("Armature", 'ARMATURE')
    mod.object = arm
    obj.parent = arm
    skinned += 1
print(f"SKINNED {skinned} objek, {len(BONES)} tulang")

# ---------------------------------------------------------------- animasi tubuh
for pb in arm.pose.bones:
    pb.rotation_mode = 'XYZ'
def key_bone(name, frame, rot=None, loc=None, scale=None):
    pb = arm.pose.bones[name]
    if rot is not None:
        pb.rotation_euler = rot
        pb.keyframe_insert("rotation_euler", frame=frame)
    if loc is not None:
        pb.location = loc
        pb.keyframe_insert("location", frame=frame)
    if scale is not None:
        pb.scale = scale
        pb.keyframe_insert("scale", frame=frame)

# undulasi bergelombang kepala->ekor, kaki mendayung diagonal,
# sayap bilah mengepak, kumis bergoyang. Frame 1 == 120 (loop).
for f in list(range(1, 121, 5)) + [120]:  # key 120 == pose frame 1 (loop persis)
    ph = 2 * math.pi * (f - 1) / 119
    key_bone("pinggul", f, loc=(0, 0, 0.07 * math.sin(ph)),
             rot=(0.05 * math.sin(ph - 1.6), 0, 0.07 * math.cos(ph - 1.6)))
    key_bone("spine1", f, rot=(0.06 * math.sin(ph - 1.1), 0, 0.08 * math.cos(ph - 1.1)))
    breath_s = 1 + 0.04 * math.sin(2 * ph)
    key_bone("dada", f, rot=(0.06 * math.sin(ph - 0.6), 0, 0.08 * math.cos(ph - 0.6)),
             scale=(breath_s, breath_s, 1 + 0.02 * math.sin(2 * ph)))
    key_bone("leher", f, rot=(0.05 * math.sin(ph - 0.2), 0.07 * math.sin(ph),
                              0.09 * math.cos(ph - 0.2)))
    key_bone("head", f, rot=(0, 0.11 * math.sin(ph + 0.4), 0.17 * math.sin(ph + 1.0)))
    key_bone("jaw", f, rot=(0, 0.15 + 0.14 * math.sin(2 * ph - 1.0), 0))
    for i in range(1, 6):
        key_bone(f"tail{i}", f,
                 rot=(0.07 * math.sin(ph - 1.6 - i * 0.65),
                      0.08 * math.sin(ph - i * 0.65),
                      0.11 * math.cos(ph - 1.6 - i * 0.65)))
    for s, side in ((1, "Kiri"), (-1, "Kanan")):
        flap = math.sin(ph - 0.5)
        key_bone(f"wing{side}Upper", f, rot=(s * 0.26 * flap, 0, s * 0.06 * flap))
        key_bone(f"wing{side}Fore", f, rot=(s * 0.20 * math.sin(ph - 1.15), 0, 0))
        key_bone(f"kumis{side}", f, rot=(s * 0.13 * math.sin(ph + 0.8),
                                         0.10 * math.cos(ph + 0.5), 0))
        # dayung diagonal: depan Kiri sefase belakang Kanan
        ph_d = ph if s > 0 else ph + math.pi
        ph_b = ph + math.pi if s > 0 else ph
        key_bone(f"legDepan{side}Upper", f,
                 rot=(0.30 * math.sin(ph_d), 0.16 * math.cos(ph_d), 0))
        key_bone(f"legDepan{side}Lower", f,
                 rot=(0.22 * math.sin(ph_d - 0.7), 0, 0))
        key_bone(f"legBelakang{side}Upper", f,
                 rot=(0.30 * math.sin(ph_b), 0.16 * math.cos(ph_b), 0))
        key_bone(f"legBelakang{side}Lower", f,
                 rot=(0.22 * math.sin(ph_b - 0.7), 0, 0))
# tanpa animasi efek: hanya animasi tubuh di atas.

# ---------------------------------------------------------------- scene
world = bpy.data.worlds.new("World"); scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.012, 0.012, 0.020, 1)
bg.inputs[1].default_value = 0.45

def look_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()

def area_light(name, loc, energy, size, color, target=(0, 0, 3.2)):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy, data.shape, data.size = energy, 'DISK', size
    data.color = color
    o = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(o)
    o.location = loc; look_at(o, target)
    return o

area_light("KeyLight", (7, -7, 10), 560, 6, (1.0, 0.88, 0.62))
area_light("FillLight", (-7, -5, 6), 240, 7, (0.55, 0.42, 1.0))
area_light("RimLight", (-5, 8, 9), 520, 5, (1.0, 0.78, 0.30))
sun_data = bpy.data.lights.new("Sun", 'SUN'); sun_data.energy = 1.0
sun_data.color = (0.75, 0.70, 1.0)
sun = bpy.data.objects.new("Sun", sun_data)
bpy.context.collection.objects.link(sun)
sun.rotation_euler = (math.radians(48), math.radians(12), math.radians(-35))

cam_data = bpy.data.cameras.new("Camera"); cam_data.lens = 42
cam = bpy.data.objects.new("Camera", cam_data)
bpy.context.collection.objects.link(cam)
scene.camera = cam
orbit = bpy.data.objects.new("OrbitRig", None)
bpy.context.collection.objects.link(orbit)
orbit.location = (0, 0, 3.2)
cam.parent = orbit

scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 16
scene.eevee.use_bloom = False
scene.view_settings.view_transform = 'Standard'
scene.use_nodes = False  # tanpa glow compositor

def set_cam(loc, target=(0, 0, 3.2)):
    orbit.rotation_euler = (0, 0, 0)
    cam.location = Vector(loc) - orbit.location
    look_at(cam, Vector(target) - orbit.location)

def render_still(name, loc, target=(0, 0, 3.2), res=(1024, 768), frame=30,
                 hide=()):
    for o in bpy.data.objects:
        if o.name.startswith(hide) if hide else False:
            o.hide_render = True
    scene.frame_set(frame)
    set_cam(loc, target)
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = os.path.join(RENDER, name)
    bpy.ops.render.render(write_still=True)
    for o in bpy.data.objects:
        o.hide_render = False
    print("RENDER", name)

def render_video(name, res=(640, 480), step=2):
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = os.path.join(RENDER, name)
    scene.render.image_settings.file_format = 'FFMPEG'
    scene.render.ffmpeg.format = 'MPEG4'
    scene.render.ffmpeg.codec = 'H264'
    scene.frame_step = step
    scene.render.fps = 12
    bpy.ops.render.render(animation=True)
    scene.frame_step = 1
    scene.render.fps = 24
    scene.render.image_settings.file_format = 'PNG'
    print("VIDEO", name)

if __name__ == "__main__":
    import sys
    mode = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "all"
    if mode == "quick":
        render_still("perspektif.png", (5.0, -14.5, 6.2))
        render_still("samping.png", (0, -15, 3.8))
        render_still("closeup-kepala.png", (8.6, -5.2, 5.4),
                     target=(4.35, 0, 4.25), res=(900, 900), frame=45)
        render_still("closeup-kaki.png", (4.3, -3.9, 2.6),
                     target=(1.80, -0.70, 1.72), res=(900, 900))
    if mode in ("all", "stills"):
        render_still("perspektif.png", (5.0, -14.5, 6.2))
        render_still("depan.png", (14.5, 0, 4.2))
        render_still("samping.png", (0, -15, 3.8))
        render_still("belakang.png", (-14.5, 2.0, 5.2))
        render_still("closeup-kepala.png", (8.6, -5.2, 5.4),
                     target=(4.35, 0, 4.25), res=(900, 900), frame=45)
        render_still("closeup-kaki.png", (4.3, -3.9, 2.6),
                     target=(1.80, -0.70, 1.72), res=(900, 900))
        for f in (1, 30, 60, 90, 120):
            render_still(f"anim-frame{f:03d}.png", (5.0, -14.5, 6.2), frame=f)
    if mode == "loopfix":
        render_still("anim-frame120.png", (5.0, -14.5, 6.2), frame=120)
    if mode == "finish":
        for f in (60, 90, 120):
            render_still(f"anim-frame{f:03d}.png", (5.0, -14.5, 6.2), frame=f)
    if mode in ("all", "save", "finish", "loopfix"):
        scene.frame_set(1); set_cam((5.0, -14.5, 6.2))
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "voltanis_v2.blend"))
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "voltanis_v2.glb"),
                                  export_format='GLB', export_apply=False,
                                  export_animations=True)
        print("SAVED blend+glb")
    if mode in ("all", "video", "orbit", "finish"):
        set_cam((5.0, -14.5, 6.2))
        if mode != "orbit":
            render_video("preview-animasi.mp4")
        set_cam((5.0, -14.5, 6.2))
        for f, ang in ((1, 0), (120, 2 * math.pi * 119 / 120)):
            orbit.rotation_euler = (0, 0, ang)
            orbit.keyframe_insert("rotation_euler", frame=f)
        render_video("preview-orbit.mp4", res=(640, 640))
        orbit.rotation_euler = (0, 0, 0)
        if orbit.animation_data and orbit.animation_data.action:
            orbit.animation_data.action = None
    print("VOLTANIS_V2_SELESAI", mode)
