# Sistem efek aura + partikel api untuk naga kepala baru (head-v2).
# Jalankan: blender -b dragon-head-v2.blend --python add_fire_aura_head_v2.py
# Shell kontur & glow mata/tanduk/frill disesuaikan ke kepala baru.
# Semua efek masuk collection FX_Aura_Api (hide/show untuk aktif/nonaktif).
# Ganti elemen: ubah ELEMENT di bawah lalu jalankan ulang script ini.
import bpy, math, os, random
from mathutils import Vector

OUT = os.path.dirname(os.path.abspath(__file__))
ELEMENT = {
    "name": "Api",
    "colors": [(1.0, 0.08, 0.01), (1.0, 0.38, 0.02), (1.0, 0.82, 0.12)],  # merah, jingga, kuning
    "particle_count": 420,      # total 3 sistem, ringan
    "particle_lifetime": 48,
    "rise": 0.55,
}
random.seed(27)
scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, 120
scene.render.fps = 24

# --- bersihkan FX lama bila script dijalankan ulang ---
old = bpy.data.collections.get("FX_Aura_Api")
if old:
    for o in list(old.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(old)
fx = bpy.data.collections.new("FX_Aura_Api")
scene.collection.children.link(fx)

def link_fx(obj):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    fx.objects.link(obj)
    return obj

def emission_mat(name, rgb, strength, alpha_mix=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1)
    em.inputs["Strength"].default_value = strength
    if alpha_mix is None:
        nt.links.new(em.outputs[0], out.inputs[0])
    else:  # fresnel: tepi menyala, tengah transparan -> mengikuti bentuk tubuh
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.45
        ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
        ramp.color_ramp.elements[1].position = 0.92
        ramp.color_ramp.elements[1].color = (alpha_mix, alpha_mix, alpha_mix, 1)
        nt.links.new(lw.outputs["Fresnel"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], mix.inputs["Fac"])
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
    return m, em

cols = ELEMENT["colors"]
shell_mat, shell_em = emission_mat("FX_AuraShell", cols[1], 2.2, alpha_mix=0.34)
ribbon_mats = [emission_mat(f"FX_Ribbon{i}", c, 3.2)[0] for i, c in enumerate(cols)]
ember_mats = [emission_mat(f"FX_Ember{i}", c, 5.0)[0] for i, c in enumerate(cols)]
glow_mats = [(emission_mat(f"FX_Glow{i}", c, 6.0)) for i, c in enumerate(cols)]

# denyut aura: kekuatan emission naik-turun sepanjang timeline
for f, s in [(1, 1.1), (30, 1.8), (60, 1.2), (90, 1.9), (120, 1.1)]:
    shell_em.inputs["Strength"].default_value = s
    shell_em.inputs["Strength"].keyframe_insert("default_value", frame=f)

# empty penggerak tekstur displace shell (aura bergelombang hidup)
mover = bpy.data.objects.new("FX_AuraMover", None); fx.objects.link(mover)
mover["element"] = ELEMENT["name"]
for f, z in [(1, 0.0), (120, 2.4)]:
    mover.location = (0, 0, z); mover.keyframe_insert("location", frame=f)
tex = bpy.data.textures.new("FX_AuraNoise", type='CLOUDS'); tex.noise_scale = 0.32

# --- 1. AURA SHELL mengikuti mesh tubuh utama ---
SHELL_PARTS = ["Body", "Neck", "Tail", "SkullSnout", "LowerJaw", "NoseBridge",
               "CheekFrillNear", "CheekFrillFar", "HornNear", "HornFar",
               "LegFrontNear", "LegFrontFar", "LegHindNear", "LegHindFar",
               "WingNearArm", "WingFarArm",
               "WingNearMembraneLead", "WingNearMembrane0", "WingNearMembrane1",
               "WingNearMembrane2", "WingNearMembraneRear",
               "WingFarMembraneLead", "WingFarMembrane0", "WingFarMembrane1",
               "WingFarMembrane2", "WingFarMembraneRear"]
shell_count = 0
for name in SHELL_PARTS:
    src = bpy.data.objects.get(name)
    if not src or src.type != 'MESH':
        continue
    dup = src.copy(); dup.data = src.data.copy(); dup.name = "FX_Shell_" + name
    dup.data.materials.clear(); dup.data.materials.append(shell_mat)
    dis = dup.modifiers.new("FX_AuraDisplace", 'DISPLACE')
    dis.texture = tex; dis.strength = 0.085; dis.mid_level = 0.0
    dis.texture_coords = 'OBJECT'; dis.texture_coords_object = mover
    fx.objects.link(dup); shell_count += 1

# --- 2. RIBBON energi mengikuti leher-badan-ekor & tepi sayap ---
def ribbon(name, points, mat, bevel=0.022):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = bevel; cu.bevel_resolution = 2; cu.resolution_u = 6
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(points) - 1)
    for bp, co in zip(sp.bezier_points, points):
        bp.co = co; bp.handle_left_type = 'AUTO'; bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new(name, cu); fx.objects.link(o)
    cu.materials.append(mat)
    return o

ribbon("FX_RibbonSpine", [(-3.30, -0.70, 3.16), (-2.35, -0.32, 3.02), (-1.55, -0.08, 2.82),
                          (-0.70, 0.06, 2.92), (0.10, 0.16, 2.76), (0.85, 0.32, 2.68),
                          (1.60, 0.42, 2.28), (2.45, 0.38, 1.80), (3.20, 0.0, 1.30),
                          (3.75, -0.62, 0.92), (3.92, -1.45, 0.68), (3.84, -2.30, 0.55)],
       ribbon_mats[1], 0.016)
ribbon("FX_RibbonBelly", [(-2.75, -0.62, 2.52), (-1.90, -0.18, 2.02), (-0.95, -0.02, 1.18),
                          (0.0, 0.14, 1.30), (0.85, 0.30, 1.26), (1.60, 0.42, 1.42)],
       ribbon_mats[0], 0.011)
ribbon("FX_RibbonWingNear", [(-0.60, -0.38, 2.50), (-0.95, -1.55, 3.28), (-0.05, -2.85, 3.65),
                             (1.70, -3.60, 3.40)], ribbon_mats[2], 0.018)
ribbon("FX_RibbonWingFar", [(-0.60, 0.38, 2.50), (-0.95, 1.27, 3.48), (-0.05, 2.34, 3.90),
                            (1.50, 2.95, 3.64)], ribbon_mats[2], 0.018)

# --- 3. PARTIKEL api dari permukaan tubuh (3 sistem warna) ---
# emitter gabungan tak terlihat: salinan Body/Neck/Tail digabung
bpy.ops.object.select_all(action='DESELECT')
emitters = []
for name in ("Body", "Neck", "Tail"):
    src = bpy.data.objects[name]
    d = src.copy(); d.data = src.data.copy(); d.name = "FX_EmitterPart"
    fx.objects.link(d); emitters.append(d)
for d in emitters:
    d.select_set(True)
bpy.context.view_layer.objects.active = emitters[0]
bpy.ops.object.join()
emitter = bpy.context.object; emitter.name = "FX_ParticleEmitter"
emitter.display_type = 'WIRE'
# PENTING: geser mesh emitter sedikit ke luar sepanjang normal. Bila mesh
# transparan ini persis berhimpit dengan permukaan Body/Neck/Tail, Cycles
# melewatkan permukaan ekor yang tipis sehingga ekor terlihat transparan
# (terbukti di render sebelum perbaikan; menyembunyikan emitter membuat
# ekor solid lagi, sedangkan shell/kabut/glare bukan penyebabnya).
for _v in emitter.data.vertices:
    _v.co += _v.normal * 0.03
emitter.data.update()
# mesh emitter transparan penuh (slot 1); partikel memakai slot material sesudahnya
_invis = bpy.data.materials.new("FX_Invisible"); _invis.use_nodes = True
_nt = _invis.node_tree; _nt.nodes.clear()
_o = _nt.nodes.new("ShaderNodeOutputMaterial"); _t = _nt.nodes.new("ShaderNodeBsdfTransparent")
_nt.links.new(_t.outputs[0], _o.inputs[0])
emitter.data.materials.clear(); emitter.data.materials.append(_invis)
for _p in emitter.data.polygons:
    _p.material_index = 0

# objek bara kecil untuk render partikel
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.052, location=(0, 0, -5))
ember = bpy.context.object; ember.name = "FX_EmberTemplate"; link_fx(ember)
ember.hide_render = True

per = ELEMENT["particle_count"] // 3
for i in range(3):
    ps = emitter.modifiers.new(f"FX_Particles{i}", 'PARTICLE_SYSTEM').particle_system
    st = ps.settings
    st.type = 'EMITTER'; st.count = per
    st.frame_start = -60; st.frame_end = 120  # sudah terisi sejak frame 1
    st.lifetime = ELEMENT["particle_lifetime"] * (0.75 + 0.25 * i)
    st.lifetime_random = 0.55
    st.emit_from = 'FACE'; st.distribution = 'RAND'
    st.normal_factor = 0.32 + 0.10 * i        # menyembur keluar mengikuti permukaan
    st.factor_random = 0.85                    # variasi arah
    st.object_factor = 0.0
    st.tangent_factor = 0.35; st.tangent_phase = random.uniform(-1, 1)  # berputar mengelilingi
    st.particle_size = 0.85 + 0.30 * i
    st.size_random = 0.75                      # variasi ukuran
    st.render_type = 'OBJECT'; st.instance_object = ember
    st.use_rotations = True
    st.effector_weights.gravity = -0.22         # bara naik melawan gravitasi
    st.drag_factor = 0.25; st.brownian_factor = 0.35
    # material per sistem lewat slot material emitter
    emitter.data.materials.append(ember_mats[i])
    st.material = len(emitter.data.materials)

# --- 4. GLOW khusus: mata, tanduk, ujung sayap, cakar, ujung ekor ---
GLOW_POINTS = [
    ("EyeNear", (-3.07, -1.00, 2.96), 0.070), ("EyeFar", (-3.23, -0.42, 2.96), 0.065),
    ("HornNear", (-1.78, -0.64, 3.48), 0.075), ("HornFar", (-1.98, 0.00, 3.48), 0.075),
    ("FrillNear", (-2.26, -0.86, 2.98), 0.065), ("FrillFar", (-2.56, 0.00, 3.16), 0.065),
    ("WingNearTip", (1.70, -3.60, 3.33), 0.10), ("WingFarTip", (1.50, 2.95, 3.57), 0.10),
    ("WingNearClaw", (-0.45, -2.95, 3.81), 0.07), ("WingFarClaw", (-0.45, 2.44, 4.06), 0.07),
    ("ClawFrontNear", (-1.95, -0.78, 0.10), 0.075), ("ClawFrontFar", (-1.03, 0.84, 0.10), 0.07),
    ("ClawHindNear", (0.37, -0.76, 0.10), 0.075), ("ClawHindFar", (0.27, 1.04, 0.10), 0.07),
    ("TailTip", (3.88, -2.80, 0.42), 0.13),
]
for idx, (name, loc, r) in enumerate(GLOW_POINTS):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r, location=loc)
    g = bpy.context.object; g.name = "FX_Glow_" + name; link_fx(g)
    g.data.materials.append(glow_mats[idx % 3][0])
    phase = idx * 7
    for f in range(1, 121, 15):
        s = 1.0 + 0.38 * math.sin(2 * math.pi * (f + phase) / 45.0)
        g.scale = (s, s, s); g.keyframe_insert("scale", frame=f)

# cahaya api hidup: 3 point light berdenyut tidak sinkron
for name, loc, energy, col in [("Head", (-3.4, -1.4, 3.1), 14, cols[2]),
                               ("Body", (-0.3, -1.2, 2.6), 22, cols[1]),
                               ("Tail", (3.4, -0.9, 1.1), 12, cols[0])]:
    ld = bpy.data.lights.new("FX_Light_" + name, 'POINT')
    ld.energy = energy; ld.color = col; ld.shadow_soft_size = 0.6
    lo = bpy.data.objects.new("FX_Light_" + name, ld); lo.location = loc; fx.objects.link(lo)
    for f in range(1, 121, 12):
        ld.energy = energy * (1 + 0.35 * math.sin(2 * math.pi * f / 36.0 + len(name)))
        ld.keyframe_insert("energy", frame=f)

# --- 5. PARTIKEL KRISTAL kecil melayang organik (sistem terpisah) ---
bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.045, radius2=0.0, depth=0.16,
                                location=(0, 0, -5))
crystal = bpy.context.object; crystal.name = "FX_CrystalTemplate"; link_fx(crystal)
crystal.hide_render = True
crystal_mat, _ = emission_mat("FX_Crystal", cols[2], 3.4)
crystal.data.materials.append(crystal_mat)
ps = emitter.modifiers.new("FX_Crystals", 'PARTICLE_SYSTEM').particle_system
st = ps.settings
st.type = 'EMITTER'; st.count = 110
st.frame_start = -80; st.frame_end = 120
st.lifetime = 90; st.lifetime_random = 0.5
st.emit_from = 'FACE'; st.distribution = 'RAND'
st.normal_factor = 0.55; st.factor_random = 0.55
st.tangent_factor = 0.55; st.tangent_phase = 0.6   # melayang berputar organik
st.particle_size = 0.8; st.size_random = 0.8
st.render_type = 'OBJECT'; st.instance_object = crystal
st.use_rotations = True; st.rotation_mode = 'VEL'
st.effector_weights.gravity = -0.10
st.drag_factor = 0.35; st.brownian_factor = 0.55

# --- 6. ALIRAN ENERGI tubuh -> sayap & ekor: bola cahaya berjalan di jalur ---
FLOW_PATHS = [
    [(-0.7, -0.2, 2.55), (-0.95, -1.55, 3.28), (-0.05, -2.85, 3.65), (1.70, -3.60, 3.40)],
    [(-0.7, 0.2, 2.55), (-0.95, 1.27, 3.48), (-0.05, 2.34, 3.90), (1.50, 2.95, 3.64)],
    [(0.2, 0.16, 2.30), (1.55, 0.42, 1.95), (2.45, 0.38, 1.55), (3.20, 0.0, 1.10),
     (3.75, -0.62, 0.80), (3.88, -2.55, 0.45)],
    [(-1.6, -0.1, 2.35), (-2.35, -0.35, 2.85), (-3.20, -0.70, 3.02)],  # tubuh -> kepala
]
def path_point(pts, t):
    pts = [Vector(p) for p in pts]
    segs = [(pts[i+1] - pts[i]).length for i in range(len(pts) - 1)]
    d = t * sum(segs)
    for i, L in enumerate(segs):
        if d <= L:
            return pts[i].lerp(pts[i+1], d / L if L else 0)
        d -= L
    return pts[-1]

flow_orbs = 0
for pi, pts in enumerate(FLOW_PATHS):
    for k in range(4):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.055, location=pts[0])
        orb = bpy.context.object; orb.name = f"FX_Flow{pi}_{k}"; link_fx(orb)
        orb.data.materials.append(glow_mats[(pi + k) % 3][0])
        for f in range(1, 121, 10):
            t = ((f / 120.0) + k / 4.0) % 1.0
            orb.location = path_point(pts, t)
            orb.keyframe_insert("location", frame=f)
            s = 0.7 + 0.6 * math.sin(math.pi * t)
            orb.scale = (s, s, s); orb.keyframe_insert("scale", frame=f)
        flow_orbs += 1

# --- 7. KABUT ENERGI tipis: volume ellipsoid rendah di sekitar tubuh ---
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1.0,
                                     location=(0.1, -0.1, 1.85))
mist = bpy.context.object; mist.name = "FX_EnergyMist"; link_fx(mist)
mist.scale = (4.2, 2.5, 1.7)
mm = bpy.data.materials.new("FX_Mist"); mm.use_nodes = True
nt = mm.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial")
vol = nt.nodes.new("ShaderNodeVolumePrincipled")
vol.inputs["Color"].default_value = (*cols[1], 1)
vol.inputs["Density"].default_value = 0.055
vol.inputs["Emission Color"].default_value = (*cols[0], 1)
vol.inputs["Emission Strength"].default_value = 0.08
noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 1.6
coord = nt.nodes.new("ShaderNodeTexCoord")
mapping = nt.nodes.new("ShaderNodeMapping")
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
ramp.color_ramp.elements[1].position = 0.95; ramp.color_ramp.elements[1].color = (0.035, 0.035, 0.035, 1)
nt.links.new(coord.outputs["Object"], mapping.inputs["Vector"])
nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], vol.inputs["Density"])
nt.links.new(vol.outputs[0], out.inputs["Volume"])
mist.data.materials.append(mm)
for f, z in [(1, 0.0), (120, 1.8)]:  # kabut bergeser hidup
    mapping.inputs["Location"].default_value = (0, 0, z)
    mapping.inputs["Location"].keyframe_insert("default_value", frame=f)

# --- 8. GLOW compositor (Glare fog-glow) ---
scene.use_nodes = True
ct = scene.node_tree; ct.nodes.clear()
rl = ct.nodes.new("CompositorNodeRLayers")
glare = ct.nodes.new("CompositorNodeGlare")
glare.glare_type = 'FOG_GLOW'; glare.quality = 'HIGH'
glare.threshold = 0.72; glare.size = 7; glare.mix = -0.55
comp = ct.nodes.new("CompositorNodeComposite")
ct.links.new(rl.outputs["Image"], glare.inputs["Image"])
ct.links.new(glare.outputs["Image"], comp.inputs["Image"])

# --- render 3 frame bukti gerakan, sudut 3/4 sama seperti render-34 ---
scene.render.engine = 'CYCLES'
scene.cycles.samples = 14; scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1024, 768
cam = bpy.data.objects.get("Camera")
if cam:
    cam.location = (-6.8, -10.6, 4.2)
    d = Vector((0.25, -0.1, 1.70)) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "dragon-head-v2-fire-aura.blend"))
for f in (1, 40, 80):
    scene.frame_set(f)
    scene.render.filepath = os.path.join(OUT, f"render-aura-frame{f}.png")
    bpy.ops.render.render(write_still=True)
    print(f"FX_AURA rendered frame {f}")
print(f"FX_AURA shell={shell_count} particles={per*3} glow={len(GLOW_POINTS)} "
      f"collection={fx.name} objects={len(fx.objects)}")
