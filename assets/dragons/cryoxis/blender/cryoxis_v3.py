"""Cryoxis Dragon v3 - kepala sangar (moncong pendek lebar, alis marah,
rahang kuat bertaring), badan/sayap/kaki v1 dipertahankan.
Blender 4.0.2 headless. Checklist: berdiri 4 kaki podium, badan tebal,
4 jari berkuku/kaki, sayap es transparan bergerigi (beda lobby),
animasi tubuh (napas/kepala/rahang/sayap/ekor) + efek es terpisah."""
import bpy, math, os, random
from mathutils import Vector, Euler

random.seed(11)
OUT = os.path.expanduser("~/workspace/blender-assets/cryoxis")
RENDER = os.path.join(OUT, "render-v3")
os.makedirs(RENDER, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, 120
scene.render.fps = 24

# ---------------------------------------------------------------- materials
def principled(mat):
    return mat.node_tree.nodes["Principled BSDF"]

def make_material(name, base, accent, rough=0.42, emission=None,
                  emission_strength=0.0, alpha=1.0, voronoi=0.0, noise_mix=0.45):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bsdf = principled(m)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Alpha"].default_value = alpha
    if alpha < 1.0:
        m.blend_method = 'BLEND'; m.shadow_method = 'NONE'
    tex = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.2
    noise.inputs["Detail"].default_value = 5.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.32
    ramp.color_ramp.elements[0].color = (*base, 1)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (*accent, 1)
    nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    if voronoi:
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.feature = 'DISTANCE_TO_EDGE'
        vor.inputs["Scale"].default_value = voronoi
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.28
        bump.inputs["Distance"].default_value = 0.06
        nt.links.new(tex.outputs["Object"], vor.inputs["Vector"])
        nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
        bsdf.inputs["Emission Strength"].name  # keep ref
        m["emission_base"] = emission_strength
    return m

MAT_BODY = make_material("SisikEs", (0.015, 0.16, 0.42), (0.05, 0.55, 0.85),
                         rough=0.38, voronoi=20.0)
MAT_BELLY = make_material("PelatPerutEs", (0.62, 0.82, 0.95), (0.92, 0.98, 1.0),
                          rough=0.32, voronoi=8.0)
MAT_CRYSTAL = make_material("KristalEs", (0.35, 0.78, 1.0), (0.9, 0.99, 1.0),
                            rough=0.16, emission=(0.25, 0.8, 1.0),
                            emission_strength=0.38)
MAT_CLAW = make_material("KukuEs", (0.75, 0.9, 1.0), (1.0, 1.0, 1.0), rough=0.25)
MAT_EYE = make_material("MataCyan", (0.0, 0.5, 0.7), (0.4, 1.0, 1.0),
                        rough=0.15, emission=(0.2, 0.95, 1.0), emission_strength=2.4)
MAT_STONE = make_material("BatuPodium", (0.16, 0.2, 0.28), (0.38, 0.45, 0.55),
                          rough=0.85, voronoi=5.0)
MAT_RUNE = make_material("RuneEs", (0.1, 0.7, 1.0), (0.7, 1.0, 1.0),
                         rough=0.3, emission=(0.2, 0.85, 1.0), emission_strength=0.9)
MAT_SNOW = make_material("Salju", (0.85, 0.95, 1.0), (1, 1, 1), rough=0.6,
                         emission=(0.5, 0.85, 1.0), emission_strength=0.35)

def wing_material():
    """Membran es: gradasi pangkal cyan -> tepi putih, urat frost voronoi,
    semi-transparan seperti kaca beku."""
    m = bpy.data.materials.new("MembranSayapEs"); m.use_nodes = True
    m.blend_method = 'BLEND'; m.shadow_method = 'NONE'
    nt = m.node_tree; bsdf = principled(m)
    bsdf.inputs["Roughness"].default_value = 0.18
    bsdf.inputs["Alpha"].default_value = 0.42
    tex = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.05
    ramp.color_ramp.elements[0].color = (0.02, 0.38, 0.85, 1)
    ramp.color_ramp.elements[1].position = 0.95
    ramp.color_ramp.elements[1].color = (0.30, 0.78, 1.0, 1)
    nt.links.new(tex.outputs["UV"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], ramp.inputs["Fac"])
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = 'DISTANCE_TO_EDGE'
    vor.inputs["Scale"].default_value = 9.0
    vramp = nt.nodes.new("ShaderNodeValToRGB")
    vramp.color_ramp.elements[0].position = 0.0
    vramp.color_ramp.elements[0].color = (1, 1, 1, 1)
    vramp.color_ramp.elements[1].position = 0.16
    vramp.color_ramp.elements[1].color = (0, 0, 0, 1)
    mix = nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type = 'ADD'
    mix.inputs["Fac"].default_value = 0.28
    nt.links.new(tex.outputs["Object"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], vramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix.inputs["Color1"])
    nt.links.new(vramp.outputs["Color"], mix.inputs["Color2"])
    nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Emission Color"].default_value = (0.25, 0.8, 1.0, 1)
    bsdf.inputs["Emission Strength"].default_value = 0.12
    m["emission_base"] = 0.12
    return m
MAT_WING = wing_material()
MAT_WINGBONE = make_material("TulangSayap", (0.01, 0.1, 0.32), (0.05, 0.4, 0.75),
                             rough=0.4, voronoi=10.0)

def aura_material():
    m = bpy.data.materials.new("AuraFresnel"); m.use_nodes = True
    m.blend_method = 'BLEND'; m.shadow_method = 'NONE'
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    fres = nt.nodes.new("ShaderNodeFresnel"); fres.inputs["IOR"].default_value = 1.25
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.45
    ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (0.35, 0.9, 1.0, 1)
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.name = "AuraEmit"; emit.inputs["Strength"].default_value = 0.75
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fres.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], emit.inputs["Color"])
    nt.links.new(fres.outputs["Fac"], mix.inputs["Fac"])
    nt.links.new(transp.outputs[0], mix.inputs[1])
    nt.links.new(emit.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m
MAT_AURA = aura_material()

def mist_material(name="KabutEs"):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.blend_method = 'BLEND'; m.shadow_method = 'NONE'
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex = nt.nodes.new("ShaderNodeTexCoord")
    grad = nt.nodes.new("ShaderNodeTexGradient"); grad.gradient_type = 'SPHERICAL'
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.75, 0.93, 1.0, 1)
    ramp.color_ramp.elements[1].position = 0.95
    ramp.color_ramp.elements[1].color = (0, 0, 0, 1)
    emit = nt.nodes.new("ShaderNodeEmission"); emit.name = "MistEmit"
    emit.inputs["Strength"].default_value = 0.55
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tex.outputs["UV"], grad.inputs["Vector"])
    nt.links.new(grad.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], emit.inputs["Color"])
    nt.links.new(ramp.outputs["Alpha"], mix.inputs["Fac"])
    nt.links.new(emit.outputs[0], mix.inputs[1])
    nt.links.new(transp.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m
MAT_MIST = mist_material()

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
                if sy > 0: w *= 1 - 0.38 * sy * sy; h *= 1 + 0.13 * sy
                else: w *= 1 + 0.15 * abs(sy); h *= 0.97
            if shape == 'angular':
                # penampang superellipse bersudut: sisi pipih tegas,
                # punggung atas ber-ridge, bawah rata (garis rahang)
                cx = math.copysign(abs(cx) ** 0.62, cx)
                sy = math.copysign(abs(sy) ** 0.62, sy)
                if sy > 0.55 and abs(cx) < 0.45: h *= 1.10
                elif sy > 0: h *= 0.93
                if sy < 0: h *= 0.82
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
          flatten=0.55, bend=0.10):
    base = Vector(base); direction = Vector(direction).normalized()
    ref = Vector((0, 0, 1)) if abs(direction.z) < 0.85 else Vector((0, 1, 0))
    side = ref.cross(direction).normalized()
    up = direction.cross(side).normalized()
    profile = [(0.0, 0.55), (0.18, 1.0), (0.45, 0.82), (0.72, 0.5), (0.92, 0.22)]
    radial = 6; verts, faces = [], []
    jitter = [1.0, 0.78, 1.12, 0.85, 1.05, 0.72]
    for t, wr in profile:
        center = base + direction * (length * t) + up * (bend * length * t * t)
        for k in range(radial):
            th = 2 * math.pi * k / radial + 0.35 * t
            off = (side * (math.cos(th) * width * wr * jitter[k] * flatten) +
                   up * (math.sin(th) * width * wr * jitter[k]))
            verts.append(tuple(center + off))
    tip = base + direction * length + up * (bend * length)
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

# ---------------------------------------------------------------- podium
def cylinder(name, loc, radius, depth, material, vertices=40):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius,
                                        depth=depth, location=loc)
    o = bpy.context.object; o.name = name
    o.data.materials.append(material)
    bev = o.modifiers.new("Bevel", 'BEVEL'); bev.width = 0.05; bev.segments = 2
    return o

cylinder("PodiumBawah", (0, 0, 0.16), 3.9, 0.32, MAT_STONE)
cylinder("PodiumAtas", (0, 0, 0.45), 3.35, 0.3, MAT_STONE)
bpy.ops.mesh.primitive_torus_add(major_radius=2.85, minor_radius=0.035,
                                 major_segments=64, minor_segments=8,
                                 location=(0, 0, 0.615))
rune = bpy.context.object; rune.name = "RunePodium"
rune.data.materials.append(MAT_RUNE)
bpy.ops.mesh.primitive_circle_add(vertices=48, radius=16, fill_type='NGON',
                                  location=(0, 0, -0.02))
ground = bpy.context.object; ground.name = "Tanah"
ground.data.materials.append(make_material("TanahEs", (0.05, 0.1, 0.2),
                                           (0.12, 0.22, 0.38), rough=0.9))
for i in range(14):
    ang = i / 14 * 2 * math.pi + random.uniform(-0.1, 0.1)
    r = random.uniform(3.45, 3.8)
    x, y = math.cos(ang) * r, math.sin(ang) * r
    shard(f"KristalPodium{i}", (x, y, 0.3),
          (math.cos(ang) * 0.35, math.sin(ang) * 0.35, 1),
          random.uniform(0.5, 1.15), random.uniform(0.11, 0.2))
for i in range(8):
    ang = random.uniform(0, 2 * math.pi); r = random.uniform(4.4, 6.5)
    shard(f"KristalTanah{i}", (math.cos(ang) * r, math.sin(ang) * r, 0),
          (random.uniform(-.3, .3), random.uniform(-.3, .3), 1),
          random.uniform(0.7, 1.6), random.uniform(0.16, 0.3))

# ---------------------------------------------------------------- body
SPINE = [C(1.6, -1.7, 0.82, 0.07), C(0.2, -2.15, 0.78, 0.13),
         C(-1.5, -1.8, 0.88, 0.22), C(-2.3, -0.7, 1.18, 0.34),
         C(-2.05, 0.05, 1.82, 0.48, 0.52), C(-1.25, 0, 2.3, 0.62, 0.68),
         C(-0.25, 0, 2.35, 0.66, 0.72), C(0.7, 0, 2.55, 0.70, 0.76),
         C(1.3, 0, 2.95, 0.52, 0.58), C(1.75, 0, 3.45, 0.42, 0.48),
         C(2.1, 0, 3.8, 0.38, 0.42)]
loft("Badan", SPINE, MAT_BODY, radial=22, per=5)
loft("AuraBadan", [(p, rx * 1.09, rz * 1.09) for p, rx, rz in SPINE],
     MAT_AURA, radial=18, per=5, subdiv=2)
# tail tip crystal burst
for i in range(7):
    a = i / 7 * 2 * math.pi
    shard(f"EkorKristal{i}", (1.62, -1.7, 0.82),
          (math.cos(a) * 0.7, math.sin(a) * 0.7, 0.75),
          random.uniform(0.35, 0.6), 0.09)
# belly plates underside
plate_pts = [(-1.15, 1.78, 0.1), (-0.7, 1.74, 0.05), (-0.25, 1.73, 0.0),
             (0.2, 1.8, -0.08), (0.65, 1.92, -0.15), (1.05, 2.14, -0.3),
             (1.4, 2.5, -0.5), (1.68, 2.95, -0.65), (1.92, 3.35, -0.7)]
for i, (x, z, pitch) in enumerate(plate_pts):
    ellipsoid(f"PelatPerut{i}", (x, 0, z), (0.30, 0.44, 0.16), MAT_BELLY,
              rot=(0, pitch, 0))
# back crystal spikes
spike_pts = [(-2.0, 2.32, 0.42), (-1.55, 2.92, 0.55), (-1.0, 3.02, 0.62),
             (-0.45, 3.05, 0.66), (0.1, 3.18, 0.62), (0.6, 3.32, 0.55),
             (1.05, 3.5, 0.48), (1.45, 3.82, 0.42), (1.8, 4.05, 0.36)]
for i, (x, z, ln) in enumerate(spike_pts):
    shard(f"DuriPunggung{i}", (x, 0, z - 0.12), (-0.45, 0, 1), ln, 0.13)
for i, (x, y, z) in enumerate([(-2.28, -0.68, 1.45), (-1.85, -1.35, 1.1),
                               (-0.8, -2.05, 0.98), (0.55, -2.12, 0.9)]):
    shard(f"DuriEkor{i}", (x, y, z), (-0.3, 0, 1), 0.34, 0.09)

# ---------------------------------------------------------------- head
# v3 ala Pyroxis lobby (versi es): tengkorak memanjang ANGULAR bersudut,
# dahi miring, punggung hidung lurus menurun ke moncong runcing berisi,
# rahang bawah panjang kuat, brow ridge besar, tanduk sweep ke belakang-atas.
# Bukan bola bulat pipi gemoy v2, bukan moncong ramping cicak.
HEAD = [C(1.82, 0, 3.66, 0.40, 0.47), C(2.14, 0, 3.86, 0.43, 0.49),
        C(2.46, 0, 3.95, 0.39, 0.43), C(2.76, 0, 3.89, 0.33, 0.37),
        C(3.06, 0, 3.79, 0.27, 0.31), C(3.34, 0, 3.71, 0.175, 0.21),
        C(3.58, 0, 3.68, 0.105, 0.145)]
loft("Kepala", HEAD, MAT_BODY, radial=20, per=3, shape='angular', subdiv=1)
loft("AuraKepala", [(p, rx * 1.10, rz * 1.10) for p, rx, rz in HEAD],
     MAT_AURA, radial=16, per=3, subdiv=2, shape='angular')
# ridge punggung hidung lurus tegas dari dahi ke ujung moncong
tube("PunggungHidung", [(2.42, 0, 4.30, 0.085), (2.76, 0, 4.18, 0.075),
                        (3.08, 0, 4.02, 0.06), (3.38, 0, 3.89, 0.045)],
     MAT_BODY, radial=10, shape='angular', subdiv=1)
shard("DuriHidung", (3.42, 0, 3.82), (0.45, 0, 0.9), 0.42, 0.09)
shard("DuriHidungKecil", (3.08, 0, 4.04), (0.25, 0, 1), 0.26, 0.06)
# rahang bawah panjang kuat bersudut, dagu naik di ujung
loft("Rahang", [C(1.92, 0, 3.34, 0.35, 0.25), C(2.36, 0, 3.27, 0.31, 0.21),
                C(2.78, 0, 3.25, 0.25, 0.17), C(3.16, 0, 3.29, 0.18, 0.13),
                C(3.48, 0, 3.39, 0.11, 0.10)],
     MAT_BODY, radial=18, per=3, shape='angular', subdiv=1)
shard("DuriDagu", (3.36, 0, 3.30), (0.55, 0, -1), 0.48, 0.10)
shard("DuriDaguKecil", (2.98, 0, 3.16), (0.2, 0, -1), 0.30, 0.07)
for s in (1, -1):
    side = 'Kiri' if s > 0 else 'Kanan'
    # otot rahang pipih bersudut (bukan pipi membulat)
    shard(f"Pipi{side}", (2.30, s * 0.36, 3.60), (-0.85, s * 0.35, -0.35),
          0.55, 0.13, material=MAT_BODY, flatten=0.45)
    # brow ridge besar bersudut: depan turun tajam menaungi mata (galak)
    tube(f"Alis{side}", [(2.42, s * 0.19, 4.26, 0.075), (2.76, s * 0.30, 4.16, 0.095),
                         (3.06, s * 0.31, 4.00, 0.06), (3.24, s * 0.27, 3.90, 0.03)],
         MAT_BODY, radial=10, shape='angular', subdiv=1)
    shard(f"AlisKristal{side}", (2.44, s * 0.29, 4.26), (-0.75, s * 0.25, 1),
          0.46, 0.08)
    # bibir menyeringai: garis mulut panjang di atas deret gigi
    tube(f"Bibir{side}", [(2.42, s * 0.34, 3.56, 0.07), (2.82, s * 0.29, 3.52, 0.075),
                          (3.20, s * 0.21, 3.52, 0.06), (3.50, s * 0.12, 3.58, 0.04)],
         MAT_BODY, radial=10, shape='angular', subdiv=1)
    # mata kecil tajam cyan di bawah brow
    ellipsoid(f"Mata{side}", (2.86, s * 0.325, 3.95), (0.105, 0.028, 0.038),
              MAT_EYE, rot=(s * 0.45, -0.40, s * -0.40))
    # tanduk kristal BESAR sweep ke belakang-atas berlapis dua (siluet Pyroxis)
    tube(f"Tanduk{side}",
         [(2.30, s * 0.27, 4.24, 0.16), (1.96, s * 0.42, 4.64, 0.115),
          (1.46, s * 0.52, 4.90, 0.07), (0.94, s * 0.58, 4.98, 0.02)],
         MAT_CRYSTAL, radial=12, shape='angular', subdiv=1)
    tube(f"TandukKecil{side}",
         [(2.52, s * 0.30, 4.26, 0.10), (2.24, s * 0.46, 4.62, 0.065),
          (1.92, s * 0.56, 4.82, 0.018)], MAT_CRYSTAL, radial=10,
         shape='angular', subdiv=1)
    # lubang hidung jelas di ujung moncong runcing
    ellipsoid(f"Hidung{side}", (3.62, s * 0.09, 3.72), (0.06, 0.045, 0.045),
              MAT_WINGBONE)
    # duri + sirip pipi kristal tajam menyapu ke belakang
    shard(f"DuriPipi{side}", (2.22, s * 0.42, 3.72), (-1, s * 0.40, -0.10),
          0.72, 0.10)
    for i in range(5):
        a = -0.60 + i * 0.36
        shard(f"SuraiPipi{side}{i}", (2.10, s * 0.38, 3.90),
              (-math.cos(a), s * 0.55, math.sin(a)),
              0.78 - abs(i - 2) * 0.08, 0.09)
for i in range(9):  # duri mahkota belakang kepala menyapu
    a = math.radians(122 - i * 15)
    shard(f"SuraiKepala{i}", (2.02, 0, 4.12),
          (math.cos(a), random.uniform(-.12, .12), math.sin(a)),
          1.0 - abs(i - 4) * 0.10, 0.11)
for i in range(7):  # surai bahu (dipertahankan)
    a = math.radians(125 - i * 17)
    shard(f"SuraiBahu{i}", (1.28, 0, 3.35),
          (math.cos(a), random.uniform(-.15, .15), math.sin(a)),
          0.7 - abs(i - 3) * 0.07, 0.10)
# gigi: taring besar melengkung + deret gigi sepanjang rahang panjang
for s in (1, -1):
    side = 'Kiri' if s > 0 else 'Kanan'
    shard(f"Taring{side}", (3.34, s * 0.17, 3.52), (0.18, 0, -1), 0.44, 0.07,
          material=MAT_CLAW, flatten=0.8, bend=-0.22)
    shard(f"TaringBawah{side}", (3.18, s * 0.15, 3.34), (0.12, 0, 1), 0.34, 0.055,
          material=MAT_CLAW, flatten=0.8, bend=-0.18)
    for i, x in enumerate((2.56, 2.72, 2.88, 3.04)):
        shard(f"GigiAtas{side}{i}", (x, s * (0.30 - i * 0.025), 3.50),
              (0.10, 0, -1), 0.24 - i * 0.015, 0.045,
              material=MAT_CLAW, flatten=0.8)
        shard(f"GigiBawah{side}{i}", (x + 0.05, s * (0.25 - i * 0.02), 3.36),
              (0.10, 0, 1), 0.18, 0.04, material=MAT_CLAW, flatten=0.8)

# ---------------------------------------------------------------- legs/paws
def paw(name, ankle, s, scale=1.0):
    ax, ay, az = ankle
    ellipsoid(f"{name}Telapak", (ax + 0.08 * scale, ay, az - 0.05),
              (0.30 * scale, 0.30 * scale, 0.16 * scale), MAT_BODY)
    # 3 front toes fan + 1 back-inner toe; each with sharp claw
    toe_defs = [(0.52, -0.30), (0.60, 0.0), (0.52, 0.30), (-0.30, -s * 0.34)]
    for i, (dx, dy) in enumerate(toe_defs):
        bx, by = ax + 0.16 * scale, ay + dy * 0.55 * scale
        mx, my = ax + dx * 0.62 * scale, ay + dy * scale
        tx, ty = ax + dx * scale, ay + dy * 1.25 * scale
        tube(f"{name}Jari{i}",
             [(bx, by, az - 0.06, 0.095 * scale),
              (mx, my, az - 0.14, 0.075 * scale),
              (tx, ty, az - 0.20, 0.052 * scale)], MAT_BODY, radial=10, per=4)
        cdir = Vector((dx, dy * 0.8, -0.55)).normalized()
        shard(f"{name}Kuku{i}", (tx, ty, az - 0.20), tuple(cdir),
              0.30 * scale, 0.058 * scale, material=MAT_CLAW, flatten=0.75)

def leg(name, hip, knee, ankle, s, paw_scale=1.0, thigh=0.34):
    ellipsoid(f"{name}Otot", ((hip[0] + knee[0]) / 2, (hip[1] + knee[1]) / 2,
                              (hip[2] + knee[2]) / 2),
              (thigh, thigh * 0.85, thigh * 1.5), MAT_BODY,
              rot=(0, 0.25 if hip[0] > knee[0] else -0.25, 0))
    tube(f"{name}Atas", [(*hip, 0.30), (*knee, 0.20)], MAT_BODY, radial=14)
    tube(f"{name}Bawah", [(*knee, 0.19), (*ankle, 0.13)], MAT_BODY, radial=14)
    paw(name, ankle, s, paw_scale)

for s, side in ((1, "Kiri"), (-1, "Kanan")):
    leg(f"KakiDepan{side}", (0.85, s * 0.52, 2.35), (0.98, s * 0.68, 1.5),
        (0.92, s * 0.72, 0.82), s, paw_scale=1.0, thigh=0.32)
    leg(f"KakiBelakang{side}", (-1.25, s * 0.58, 2.3), (-1.02, s * 0.88, 1.55),
        (-1.48, s * 0.9, 0.84), s, paw_scale=1.15, thigh=0.40)

# ---------------------------------------------------------------- wings
# Pembeda dari lobby: membran es transparan, tepi icicle, jari bercakar kristal,
# bentuk runcing menyapu ke belakang.
def membrane(name, rays, span0, span1):
    """rays: list of point-lists (wrist->tip). Grid fan antar ray, camber."""
    rows = 7
    verts, faces, uvs = [], [], []
    n = len(rays)
    for i, ray in enumerate(rays):
        for j in range(rows):
            t = j / (rows - 1)
            # sample ray polyline
            seg = t * (len(ray) - 1); k = min(int(seg), len(ray) - 2)
            f = seg - k
            p = Vector(ray[k]) * (1 - f) + Vector(ray[k + 1]) * f
            camber = math.sin(t * math.pi) * 0.16
            p = p + Vector((0, 0, -camber * 0.4))
            verts.append(tuple(p))
            uvs.append((span0 + (span1 - span0) * i / (n - 1), t))
    for i in range(n - 1):
        for j in range(rows - 1):
            a = i * rows + j; b = (i + 1) * rows + j
            faces.append((a, b, b + 1, a + 1))
    mesh = bpy.data.meshes.new(name); mesh.from_pydata(verts, [], faces); mesh.update()
    uv = mesh.uv_layers.new(name="UVMap")
    for loop in mesh.loops:
        uv.data[loop.index].uv = uvs[loop.vertex_index]
    o = bpy.data.objects.new(name, mesh); bpy.context.collection.objects.link(o)
    mesh.materials.append(MAT_WING)
    for p in mesh.polygons: p.use_smooth = True
    sol = o.modifiers.new("Solidify", 'SOLIDIFY'); sol.thickness = 0.02
    sub = o.modifiers.new("Subdiv", 'SUBSURF'); sub.levels = 1; sub.render_levels = 2
    return o

WING_PTS = {}
for s, side in ((1, "Kiri"), (-1, "Kanan")):
    shoulder = Vector((0.35, s * 0.45, 3.1))
    elbow = Vector((-0.75, s * 1.95, 4.75))
    wrist = Vector((-2.15, s * 3.15, 5.55))
    tips = [Vector((-4.45, s * 4.05, 4.95)), Vector((-4.85, s * 3.35, 3.7)),
            Vector((-4.5, s * 2.55, 2.6)), Vector((-3.2, s * 1.6, 2.0))]
    hip_attach = Vector((-1.55, s * 0.62, 2.45))
    WING_PTS[side] = (shoulder, elbow, wrist, tips)
    tube(f"Sayap{side}Lengan", [(*shoulder, 0.17), (*elbow, 0.125),
                                (*wrist, 0.09)], MAT_WINGBONE, radial=12)
    shard(f"Sayap{side}CakarPergelangan", tuple(wrist), (-0.5, s * 0.3, 0.8),
          0.55, 0.09)
    rays = []
    for i, tip in enumerate(tips):
        mid = wrist.lerp(tip, 0.55) + Vector((0, 0, 0.12))
        tube(f"Sayap{side}Jari{i}", [(*wrist, 0.065), (*mid, 0.045),
                                     (*tip, 0.022)], MAT_WINGBONE, radial=10)
        shard(f"Sayap{side}CakarJari{i}", tuple(tip),
              tuple((tip - wrist).normalized() + Vector((0, 0, -0.25))),
              0.42, 0.065)
        # trailing edge point sagging inward between tips handled by ray curve
        rays.append([tuple(wrist), tuple(mid), tuple(tip)])
    rays.append([tuple(wrist),
                 tuple(wrist.lerp(hip_attach, 0.5) + Vector((-0.5, 0, -0.3))),
                 tuple(hip_attach)])
    membrane(f"Sayap{side}Membran", rays, 0.25, 1.0)
    # inner membrane shoulder-elbow-wrist-hip
    membrane(f"Sayap{side}MembranDalam",
             [[tuple(shoulder), tuple(shoulder.lerp(hip_attach, 0.5)), tuple(hip_attach)],
              [tuple(elbow), tuple(elbow.lerp(hip_attach, 0.55)), tuple(hip_attach)],
              [tuple(wrist), tuple(wrist.lerp(hip_attach, 0.5) + Vector((-0.5, 0, -0.3))),
               tuple(hip_attach)]], 0.0, 0.3)
    # icicle fringe along trailing edge (tips + sags)
    edge = []
    for i in range(len(tips) - 1):
        edge.append(tips[i])
        edge.append(tips[i].lerp(tips[i + 1], 0.5) + Vector((0.45, 0, 0.28)))
    edge.append(tips[-1])
    for i, p in enumerate(edge):
        shard(f"Sayap{side}EsGantung{i}", tuple(p), (0.12, s * 0.08, -1),
              random.uniform(0.34, 0.58), 0.07)
    for i in range(5):  # crystals along arm
        p = shoulder.lerp(elbow, i / 4) if i < 3 else elbow.lerp(wrist, (i - 2) / 3)
        shard(f"Sayap{side}KristalLengan{i}", tuple(p), (-0.4, s * 0.2, 1),
              0.34, 0.07)

# ---------------------------------------------------------------- effects
def mist_sprite(name, loc, scale, rot=(math.radians(75), 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
    o = bpy.context.object; o.name = name
    o.scale = (scale, scale * 0.55, 1); o.rotation_euler = rot
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    o.data.materials.append(MAT_MIST)
    o.visible_shadow = False
    return o

mist_objs = []
for i in range(7):
    ang = i / 7 * 2 * math.pi
    mist_objs.append(mist_sprite(f"KabutKaki{i}",
                                 (math.cos(ang) * 1.9, math.sin(ang) * 1.9, 0.85),
                                 random.uniform(1.6, 2.4),
                                 rot=(math.radians(78), 0, ang)))
breath = []
for s in (1, -1):
    breath.append(mist_sprite(f"NapasEs{'Kiri' if s>0 else 'Kanan'}",
                              (4.15, s * 0.22, 3.55), 0.9,
                              rot=(math.radians(80), 0, math.radians(-70))))
particles = []
for i in range(70):
    ang = random.uniform(0, 2 * math.pi); r = random.uniform(1.2, 4.6)
    loc = (math.cos(ang) * r, math.sin(ang) * r, random.uniform(0.7, 5.6))
    if i % 3 == 0:
        o = shard(f"PartikelKristal{i}", loc,
                  (random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-.4, 1)),
                  random.uniform(0.14, 0.3), 0.045)
    else:
        o = ellipsoid(f"PartikelSalju{i}", loc,
                      (0.035, 0.035, 0.035), MAT_SNOW)
    particles.append((o, Vector(loc), random.uniform(0.6, 1.6),
                      random.uniform(0, 6.28)))

# ---------------------------------------------------------------- rig
BONES = {
    "hips": ((-1.25, 0, 2.3), (-0.25, 0, 2.35), None),
    "spine": ((-0.25, 0, 2.35), (0.7, 0, 2.55), "hips"),
    "chest": ((0.7, 0, 2.55), (1.3, 0, 2.95), "spine"),
    "neck": ((1.3, 0, 2.95), (1.95, 0, 3.65), "chest"),
    "head": ((1.95, 0, 3.65), (3.5, 0, 3.62), "neck"),
    "jaw": ((2.05, 0, 3.40), (3.5, 0, 3.36), "head"),
    "tail1": ((-1.25, 0, 2.3), (-2.05, 0.05, 1.82), "hips"),
    "tail2": ((-2.05, 0.05, 1.82), (-2.3, -0.7, 1.18), "tail1"),
    "tail3": ((-2.3, -0.7, 1.18), (-1.5, -1.8, 0.88), "tail2"),
    "tail4": ((-1.5, -1.8, 0.88), (0.2, -2.15, 0.78), "tail3"),
    "tail5": ((0.2, -2.15, 0.78), (1.6, -1.7, 0.82), "tail4"),
}
for s, side in ((1, "Kiri"), (-1, "Kanan")):
    sh, el, wr, _ = WING_PTS[side]
    BONES[f"wing{side}Upper"] = (tuple(sh), tuple(el), "chest")
    BONES[f"wing{side}Fore"] = (tuple(el), tuple(wr), f"wing{side}Upper")
    BONES[f"legDepan{side}Upper"] = ((0.85, s * .52, 2.35), (0.98, s * .68, 1.5), "chest")
    BONES[f"legDepan{side}Lower"] = ((0.98, s * .68, 1.5), (0.92, s * .72, 0.82), f"legDepan{side}Upper")
    BONES[f"legDepan{side}Foot"] = ((0.92, s * .72, 0.82), (1.45, s * .72, 0.62), f"legDepan{side}Lower")
    BONES[f"legBelakang{side}Upper"] = ((-1.25, s * .58, 2.3), (-1.02, s * .88, 1.55), "hips")
    BONES[f"legBelakang{side}Lower"] = ((-1.02, s * .88, 1.55), (-1.48, s * .9, 0.84), f"legBelakang{side}Upper")
    BONES[f"legBelakang{side}Foot"] = ((-1.48, s * .9, 0.84), (-0.95, s * .9, 0.62), f"legBelakang{side}Lower")

arm_data = bpy.data.armatures.new("RigCryoxis")
arm = bpy.data.objects.new("RigCryoxis", arm_data)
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
    if n.startswith(("Kepala", "Tanduk", "Alis", "Mata", "Hidung", "SuraiKepala",
                     "SuraiPipi", "GigiAtas", "AuraKepala", "PunggungHidung",
                     "DuriHidung", "Pipi", "DuriPipi", "Bibir")) or \
            (n.startswith("Taring") and not n.startswith("TaringBawah")):
        return [("head", 1.0)]
    if n.startswith(("Rahang", "GigiBawah", "TaringBawah", "DuriDagu")):
        return [("jaw", 1.0)]
    if n.startswith("EkorKristal"):
        return [("tail5", 1.0)]
    if n.startswith("SuraiBahu"):
        return [("chest", 1.0)]
    cand = None
    for side in ("Kiri", "Kanan"):
        if n.startswith(f"Sayap{side}"):
            cand = [f"wing{side}Upper", f"wing{side}Fore", "chest"]
        elif n.startswith(f"KakiDepan{side}"):
            cand = [f"legDepan{side}Upper", f"legDepan{side}Lower", f"legDepan{side}Foot"]
        elif n.startswith(f"KakiBelakang{side}"):
            cand = [f"legBelakang{side}Upper", f"legBelakang{side}Lower", f"legBelakang{side}Foot"]
    if cand is None:
        cand = ["hips", "spine", "chest", "neck", "head",
                "tail1", "tail2", "tail3", "tail4", "tail5"]
    dists = sorted(((seg_dist(p, BONES[c][0], BONES[c][1]), c) for c in cand))
    (d1, c1), (d2, c2) = dists[0], dists[1]
    w2 = 0.5 * math.exp(-((d2 - d1) / 0.35) ** 2) if d2 - d1 < 0.8 else 0.0
    return [(c1, 1 - w2), (c2, w2)] if w2 > 0.01 else [(c1, 1.0)]

SKIP = ("Podium", "RunePodium", "Tanah", "KristalPodium", "KristalTanah",
        "Partikel", "Kabut", "NapasEs", "RigCryoxis")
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

# ---------------------------------------------------------------- animation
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

for f in range(1, 121, 5):
    ph = 2 * math.pi * (f - 1) / 119
    breath_s = 1 + 0.045 * math.sin(2 * ph)
    key_bone("chest", f, scale=(breath_s, breath_s, 1 + 0.02 * math.sin(2 * ph)))
    key_bone("hips", f, loc=(0, 0, 0.035 * math.sin(2 * ph + 0.5)))
    key_bone("neck", f, rot=(0, 0.06 * math.sin(ph), 0.05 * math.sin(ph + 1.0)))
    key_bone("head", f, rot=(0, 0.10 * math.sin(ph + 0.4), 0.16 * math.sin(ph + 1.0)))
    key_bone("jaw", f, rot=(0, 0.14 + 0.13 * math.sin(2 * ph - 1.0), 0))
    for i in range(1, 6):
        key_bone(f"tail{i}", f,
                 rot=(0.05 * math.sin(ph - i * 0.7), 0.09 * math.sin(ph - i * 0.7),
                      0.10 * math.cos(ph - i * 0.7)))
    for s, side in ((1, "Kiri"), (-1, "Kanan")):
        flap = math.sin(ph - 0.5)
        key_bone(f"wing{side}Upper", f, rot=(s * 0.22 * flap, 0, s * 0.05 * flap))
        key_bone(f"wing{side}Fore", f, rot=(s * 0.16 * math.sin(ph - 1.1), 0, 0))
        key_bone(f"legDepan{side}Upper", f, rot=(0.03 * s * math.sin(2 * ph), 0, 0))
        key_bone(f"legBelakang{side}Upper", f, rot=(-0.03 * s * math.sin(2 * ph), 0, 0))
# particles drift, mist rotate, breath pulse, emission pulse
for o, base, speed, phase in particles:
    for f in (1, 40, 80, 120):
        ph = 2 * math.pi * (f - 1) / 119
        o.location = base + Vector((0.18 * math.sin(ph * speed + phase),
                                    0.18 * math.cos(ph * speed + phase),
                                    0.28 * math.sin(ph * speed * 0.7 + phase)))
        o.keyframe_insert("location", frame=f)
    o.location = base
for i, o in enumerate(mist_objs):
    for f in (1, 60, 120):
        o.rotation_euler.z = (f - 1) / 119 * 0.6 * (1 if i % 2 else -1)
        o.keyframe_insert("rotation_euler", frame=f)
    o.rotation_euler.z = 0
for o in breath:
    for f in range(1, 121, 10):
        ph = 2 * math.pi * (f - 1) / 119
        sc = 0.75 + 0.45 * max(0.0, math.sin(2 * ph - 1.0))
        o.scale = (sc, sc, sc)
        o.keyframe_insert("scale", frame=f)
    o.scale = (1, 1, 1)
for mat in (MAT_CRYSTAL, MAT_RUNE, MAT_EYE, MAT_WING):
    bsdf = principled(mat); base = mat["emission_base"]
    for f in (1, 30, 60, 90, 120):
        bsdf.inputs["Emission Strength"].default_value = base * (1 + 0.35 * math.sin(2 * math.pi * (f - 1) / 119 * 2))
        bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
    bsdf.inputs["Emission Strength"].default_value = base
aura_emit = MAT_AURA.node_tree.nodes["AuraEmit"]
for f in (1, 30, 60, 90, 120):
    aura_emit.inputs["Strength"].default_value = 0.75 * (1 + 0.3 * math.sin(2 * math.pi * (f - 1) / 119 * 2))
    aura_emit.inputs["Strength"].keyframe_insert("default_value", frame=f)
aura_emit.inputs["Strength"].default_value = 0.75

# ---------------------------------------------------------------- scene
world = bpy.data.worlds.new("World"); scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.05, 0.16, 0.32, 1)
bg.inputs[1].default_value = 0.45

def look_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()

def area_light(name, loc, energy, size, color, target=(0, 0, 2.4)):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy, data.shape, data.size = energy, 'DISK', size
    data.color = color
    o = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(o)
    o.location = loc; look_at(o, target)
    return o

area_light("KeyLight", (6, -7, 9), 520, 6, (0.85, 0.93, 1.0))
area_light("FillLight", (-7, -4, 5), 220, 7, (0.55, 0.8, 1.0))
area_light("RimLight", (-4, 8, 8), 480, 5, (0.4, 0.9, 1.0))
sun_data = bpy.data.lights.new("Sun", 'SUN'); sun_data.energy = 1.1
sun_data.color = (0.9, 0.96, 1.0)
sun = bpy.data.objects.new("Sun", sun_data)
bpy.context.collection.objects.link(sun)
sun.rotation_euler = (math.radians(48), math.radians(12), math.radians(-35))

cam_data = bpy.data.cameras.new("Camera"); cam_data.lens = 42
cam = bpy.data.objects.new("Camera", cam_data)
bpy.context.collection.objects.link(cam)
scene.camera = cam
orbit = bpy.data.objects.new("OrbitRig", None)
bpy.context.collection.objects.link(orbit)
orbit.location = (0, 0, 2.4)
cam.parent = orbit

scene.render.engine = 'BLENDER_EEVEE'
try:
    scene.eevee.use_bloom = True
    scene.eevee.taa_render_samples = 16
    scene.eevee.bloom_intensity = 0.22
    scene.eevee.bloom_radius = 5.0
    scene.eevee.bloom_threshold = 0.85
except Exception as e:
    print("bloom skip", e)
scene.view_settings.view_transform = 'Standard'
scene.use_nodes = True
ctree = scene.node_tree; ctree.nodes.clear()
rl = ctree.nodes.new("CompositorNodeRLayers")
glare = ctree.nodes.new("CompositorNodeGlare")
glare.glare_type = 'FOG_GLOW'; glare.quality = 'HIGH'
glare.threshold = 0.88; glare.size = 7
comp = ctree.nodes.new("CompositorNodeComposite")
ctree.links.new(rl.outputs["Image"], glare.inputs["Image"])
ctree.links.new(glare.outputs["Image"], comp.inputs["Image"])

def set_cam(loc, target=(0, 0, 2.4)):
    orbit.rotation_euler = (0, 0, 0)
    cam.location = Vector(loc) - orbit.location
    look_at(cam, Vector(target) - orbit.location)

def render_still(name, loc, target=(0, 0, 2.4), res=(1024, 768), frame=30):
    scene.frame_set(frame)
    set_cam(loc, target)
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = os.path.join(RENDER, name)
    bpy.ops.render.render(write_still=True)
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
    if mode == "closeup":
        render_still("closeup-kaki-belakang.png", (-3.9, 3.1, 2.3),
                     target=(-1.25, 0.9, 0.62), res=(800, 800))
    if mode == "quick":
        render_still("closeup-kepala-34.png", (7.0, -5.0, 4.8),
                     target=(2.78, 0, 3.80), res=(900, 900), frame=45)
        render_still("closeup-kepala-samping.png", (2.78, -6.6, 4.0),
                     target=(2.78, 0, 3.80), res=(900, 900), frame=45)
        render_still("perspektif.png", (4.2, -14.5, 5.4))
        render_still("samping.png", (0, -15, 3.4))
        render_still("closeup-kaki-depan.png", (3.4, -3.4, 1.5),
                     target=(1.15, -0.72, 0.62), res=(800, 800))
    if mode in ("all", "stills"):
        render_still("perspektif.png", (4.2, -14.5, 5.4))          # sudut lobby
        render_still("depan.png", (11.5, 0, 3.4))
        render_still("samping.png", (0, -12.5, 3.2))
        render_still("belakang.png", (-11.5, 1.5, 4.2))
        render_still("closeup-kepala-34.png", (7.0, -5.0, 4.8),
                     target=(2.78, 0, 3.80), res=(900, 900), frame=45)
        render_still("closeup-kepala-samping.png", (2.78, -6.6, 4.0),
                     target=(2.78, 0, 3.80), res=(900, 900), frame=45)
        render_still("closeup-kaki-depan.png", (3.4, -3.4, 1.5),
                     target=(1.15, -0.72, 0.62), res=(900, 900))
        render_still("closeup-kaki-belakang.png", (-0.1, -4.3, 1.35),
                     target=(-1.25, -0.9, 0.62), res=(900, 900))
        for f in (1, 30, 60, 90, 120):
            render_still(f"anim-frame{f:03d}.png", (4.2, -14.5, 5.4), frame=f)
    if mode == "finish":
        for f in (60, 90, 120):
            render_still(f"anim-frame{f:03d}.png", (4.2, -14.5, 5.4), frame=f)
    if mode in ("all", "save", "finish"):
        scene.frame_set(1); set_cam((4.2, -14.5, 5.4))
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "cryoxis_v3.blend"))
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "cryoxis_v3.glb"),
                                  export_format='GLB', export_apply=False,
                                  export_animations=True)
        print("SAVED blend+glb")
    if mode in ("all", "video", "orbit", "finish"):
        set_cam((4.2, -14.5, 5.4))
        if mode != "orbit":
            render_video("preview-animasi.mp4")
        # orbit 360
        set_cam((4.2, -14.5, 5.4))
        for f, ang in ((1, 0), (120, 2 * math.pi * 119 / 120)):
            orbit.rotation_euler = (0, 0, ang)
            orbit.keyframe_insert("rotation_euler", frame=f)
        render_video("preview-orbit.mp4", res=(640, 640))
        orbit.rotation_euler = (0, 0, 0)
        if orbit.animation_data and orbit.animation_data.action:
            orbit.animation_data.action = None
    print("CRYOXIS_SELESAI", mode)
