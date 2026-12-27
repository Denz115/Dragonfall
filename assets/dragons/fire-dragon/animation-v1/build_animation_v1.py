"""Animasi v1 naga api kepala baru: buntut, kaki (4 jari), kepala bergerak.

Jalankan dari folder head-v2:
  blender -b dragon-head-v2-fire-aura.blend --python animation-v1/build_animation_v1.py

- Kaki lama hanya 3 cakar tanpa jari: cakar lama dihapus, tiap kaki
  dibuatkan tepat 4 jari (2 ruas) bercakar, menyatu ke telapak.
- Rig armature: spine, neck, head, tail1-5, wing_near/far, dan tiap
  kaki upper/lower/foot. Bobot vertex dihitung dari posisi terhadap
  rantai sendi (blend halus antar tulang).
- Aura mengikuti: shell/emitter partikel/ribbon memakai armature
  modifier yang sama; glow/flow/lampu api di-parent ke tulang.
- Timeline 1-120 @24fps loop: buntut melambai bergelombang pangkal->
  ujung, kaki berdiri di tempat: angkat-turun telapak kecil, geser tumpuan, jari menekuk, kepala menoleh/mengangguk,
  sayap napas halus, badan bob kecil.
Hasil: animation-v1/dragon-head-v2-animation-v1.blend + .glb (naga+rig
saja, tanpa FX) dan laporan verifikasi di stdout.
Versi lama tidak diubah/dihapus.
"""
import math
import os

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(bpy.data.filepath))
OUT = os.path.join(HERE, "animation-v1")
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene
scene.frame_set(1)

# ---------------------------------------------------------------- kaki: 4 jari
# posisi telapak dari build_dragon_head_v2.py leg()
FEET = {
    "LegFrontNear": Vector((-1.56, -0.78, 0.13)),
    "LegFrontFar": Vector((-0.64, 0.84, 0.13)),
    "LegHindNear": Vector((0.76, -0.76, 0.13)),
    "LegHindFar": Vector((0.66, 1.04, 0.13)),
}
BODY_MAT = bpy.data.materials["BodyRed"]
IVORY = bpy.data.materials["HornClaw"]

removed = []
for name in list(FEET):
    for i in range(3):  # cakar lama: 3 per kaki, tanpa jari
        o = bpy.data.objects.get(f"{name}Claw{i}")
        if o:
            removed.append(o.name)
            bpy.data.objects.remove(o, do_unlink=True)
print("ANIM cakar lama dihapus:", removed)


def segment(name, a, b, r1, r2, material):
    """Cone/tube antara dua titik dunia, transform di-apply (origin 0)."""
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cone_add(
        vertices=10, radius1=r1, radius2=r2, depth=d.length,
        location=(a + b) / 2)
    o = bpy.context.object
    o.name = name
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    o.data.materials.append(material)
    for p in o.data.polygons:
        p.use_smooth = True
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.select_set(False)
    return o


toe_objects = {}
for leg_name, foot in FEET.items():
    toes = []
    for i, dy in enumerate((-0.255, -0.085, 0.085, 0.255)):  # tepat 4 jari
        spread = 1.0 + abs(dy) * 0.55
        base = foot + Vector((0.06, dy * 0.62, -0.015))
        mid = foot + Vector((-0.20, dy * 0.92, -0.045))
        tip = foot + Vector((-0.38, dy * spread, -0.030))
        claw_tip = foot + Vector((-0.62, dy * spread * 1.12, -0.065))
        toes.append(segment(f"{leg_name}Toe{i}A", base, mid, 0.062, 0.052, BODY_MAT))
        toes.append(segment(f"{leg_name}Toe{i}B", mid, tip, 0.052, 0.040, BODY_MAT))
        claw = segment(f"{leg_name}Toe{i}Claw", tip, claw_tip, 0.040, 0.004, IVORY)
        toes.append(claw)
    toe_objects[leg_name] = toes
print("ANIM jari dibuat: 4 per kaki x 4 kaki")

# ---------------------------------------------------------------- armature
arm_data = bpy.data.armatures.new("DragonRig")
arm = bpy.data.objects.new("DragonRig", arm_data)
scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')

# sendi kaki dari build script: hip, knee, ankle, foot
LEG_JOINTS = {
    "LegFrontNear": [(-1.05, -0.42, 1.62), (-1.45, -0.66, 0.92), (-1.28, -0.74, 0.32), (-1.56, -0.78, 0.13)],
    "LegFrontFar": [(-0.88, 0.46, 1.62), (-0.58, 0.72, 0.90), (-0.76, 0.80, 0.32), (-0.64, 0.84, 0.13)],
    "LegHindNear": [(0.85, -0.32, 1.58), (1.38, -0.62, 0.95), (0.98, -0.72, 0.34), (0.76, -0.76, 0.13)],
    "LegHindFar": [(1.00, 0.60, 1.58), (0.62, 0.92, 0.92), (0.90, 1.00, 0.34), (0.66, 1.04, 0.13)],
}
TAIL_JOINTS = [(1.55, 0.42, 1.72), (2.40, 0.38, 1.38), (3.15, 0.02, 0.98),
               (3.68, -0.58, 0.66), (3.92, -1.38, 0.44), (3.82, -2.18, 0.40)]
NECK_JOINTS = [(-1.55, -0.05, 2.02), (-2.52, -0.42, 2.82), (-2.86, -0.58, 2.86)]

BONES = {}  # nama -> (head, tail, parent)


def bone(name, head, tail, parent=None):
    eb = arm_data.edit_bones.new(name)
    eb.head = head
    eb.tail = tail
    if parent:
        eb.parent = arm_data.edit_bones[parent]
        eb.use_connect = False
    BONES[name] = (Vector(head), Vector(tail), parent)
    return eb


bone("spine", (0.2, 0.2, 1.9), (-1.2, 0.0, 1.95))
bone("neck", NECK_JOINTS[0], NECK_JOINTS[1], "spine")
bone("head", (-2.74, -0.58, 2.90), (-3.70, -0.80, 2.80), "neck")
for i in range(5):
    bone(f"tail{i+1}", TAIL_JOINTS[i], TAIL_JOINTS[i + 1],
         "spine" if i == 0 else f"tail{i}")
bone("wing_near", (-0.60, -0.38, 2.42), (-0.05, -2.85, 3.57), "spine")
bone("wing_far", (-0.60, 0.38, 2.42), (-0.05, 2.34, 3.90), "spine")
for leg_name, joints in LEG_JOINTS.items():
    short = leg_name.replace("Leg", "").lower()  # frontnear dst
    bone(f"{short}_upper", joints[0], joints[1], "spine")
    bone(f"{short}_lower", joints[1], joints[2], f"{short}_upper")
    bone(f"{short}_foot", joints[2], Vector(joints[3]) + Vector((-0.35, 0, -0.05)),
         f"{short}_lower")
    for ti, dy in enumerate((-0.255, -0.085, 0.085, 0.255)):
        foot = Vector(joints[3])
        bone(f"{short}_toe{ti}", foot + Vector((0.02, dy * 0.7, -0.02)),
             foot + Vector((-0.45, dy * 1.1, -0.06)), f"{short}_foot")
bpy.ops.object.mode_set(mode='OBJECT')

# ---------------------------------------------------------------- bobot vertex
def chain_u(point, joints):
    """Parameter u (0..n-1) proyeksi titik terdekat pada rantai sendi."""
    best = (1e18, 0.0)
    for i in range(len(joints) - 1):
        a, b = Vector(joints[i]), Vector(joints[i + 1])
        ab = b - a
        t = max(0.0, min(1.0, (point - a).dot(ab) / ab.length_squared))
        d = (point - (a + ab * t)).length
        if d < best[0]:
            best = (d, i + t)
    return best[1]


def chain_weights(point, joints, bone_names, width=0.55):
    u = chain_u(point, joints)
    w = {}
    for i, bn in enumerate(bone_names):
        v = max(0.0, 1.0 - abs(u - i) / width)
        if v > 0.001:
            w[bn] = v
    s = sum(w.values()) or 1.0
    return {k: v / s for k, v in w.items()}


def rigid(bn):
    return lambda p: {bn: 1.0}


HEAD_PREFIXES = ("Skull", "LowerJaw", "JawMuscle", "Mouth", "Tongue", "Nose",
                 "Nostril", "Eye", "Pupil", "Brow", "Eyelid", "UpperTooth",
                 "LowerTooth", "FrontTooth", "Horn", "HeadSpike", "Cheek",
                 "FrillSpike", "HeadScales", "ChinSpike")
SPINE_OBJECTS = ("Body", "Belly", "ShoulderMuscleNear", "ShoulderMuscleFar",
                 "ThighMuscleNear", "ThighMuscleFar")


def weight_fn_for(name):
    base = name[9:] if name.startswith("FX_Shell_") else name
    if base.startswith(HEAD_PREFIXES):
        return rigid("head")
    if base in ("Neck", "Throat"):
        return lambda p: chain_weights(p, NECK_JOINTS, ["neck", "neck", "head"])
    if base in ("Tail", "TailSpade"):
        return lambda p: chain_weights(
            p, TAIL_JOINTS, ["tail1", "tail2", "tail3", "tail4", "tail5", "tail5"])
    if base.startswith("WingNear"):
        return rigid("wing_near")
    if base.startswith("WingFar"):
        return rigid("wing_far")
    for leg_name, joints in LEG_JOINTS.items():
        short = leg_name.replace("Leg", "").lower()
        if base.startswith(leg_name + "Toe"):
            ti = base[len(leg_name + "Toe")]
            return rigid(f"{short}_toe{ti}")
        if base == leg_name:
            return lambda p, j=joints, s=short: chain_weights(
                p, j, [f"{s}_upper", f"{s}_lower", f"{s}_foot", f"{s}_foot"])
    if base == "BackSpikesGN" or base == "ScalePlates":
        def fn(p):
            if p.x < -1.9:
                return chain_weights(p, NECK_JOINTS, ["neck", "neck", "head"])
            if p.x > 1.55:
                return chain_weights(p, TAIL_JOINTS,
                                     ["tail1", "tail2", "tail3", "tail4", "tail5", "tail5"])
            return {"spine": 1.0}
        return fn
    if base.startswith("BellyPlate") or base in SPINE_OBJECTS:
        return rigid("spine")
    return None


def apply_transforms(obj):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    obj.select_set(False)


def add_armature(obj, fn):
    apply_transforms(obj)
    groups = {}
    for v in obj.data.vertices:
        for bn, w in fn(v.co).items():
            if bn not in groups:
                groups[bn] = obj.vertex_groups.new(name=bn)
            groups[bn].add([v.index], w, 'REPLACE')
    mod = obj.modifiers.new("DragonArmature", 'ARMATURE')
    mod.object = arm
    # armature harus jalan sebelum displace/partikel supaya efek mengikuti
    while obj.modifiers[0] != mod:
        bpy.ops.object.modifier_move_up(modifier=mod.name)
    obj.parent = arm
    obj.matrix_parent_inverse = Matrix.Identity(4)


# ribbon kurva -> mesh supaya bisa vertex group + armature
for name in ("FX_RibbonSpine", "FX_RibbonBelly", "FX_RibbonWingNear", "FX_RibbonWingFar"):
    o = bpy.data.objects.get(name)
    if o and o.type == 'CURVE':
        dg = bpy.context.evaluated_depsgraph_get()
        mesh = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        new = bpy.data.objects.new(name + "_mesh", mesh)
        for coll in o.users_collection:
            coll.objects.link(new)
        bpy.data.objects.remove(o, do_unlink=True)
        new.name = name

rigged = []
for obj in list(scene.objects):
    if obj.type != 'MESH' or obj.name in ("Ground", "FX_EmberTemplate",
                                          "FX_CrystalTemplate", "FX_EnergyMist"):
        continue
    if obj.name == "FX_ParticleEmitter":
        def emitter_fn(p):
            if p.x < -1.5:
                return chain_weights(p, NECK_JOINTS, ["neck", "neck", "head"])
            if p.x > 1.45:
                return chain_weights(p, TAIL_JOINTS,
                                     ["tail1", "tail2", "tail3", "tail4", "tail5", "tail5"])
            return {"spine": 1.0}
        bpy.context.view_layer.objects.active = obj
        add_armature(obj, emitter_fn)
        rigged.append(obj.name)
        continue
    if obj.name.startswith("FX_Ribbon"):
        if "WingNear" in obj.name:
            fn = rigid("wing_near")
        elif "WingFar" in obj.name:
            fn = rigid("wing_far")
        elif "Belly" in obj.name:
            fn = rigid("spine")
        else:  # spine ribbon: leher->badan->ekor
            def fn(p):
                if p.x < -1.55:
                    return chain_weights(p, NECK_JOINTS, ["neck", "neck", "head"])
                if p.x > 1.55:
                    return chain_weights(p, TAIL_JOINTS,
                                         ["tail1", "tail2", "tail3", "tail4", "tail5", "tail5"])
                return {"spine": 1.0}
        bpy.context.view_layer.objects.active = obj
        add_armature(obj, fn)
        rigged.append(obj.name)
        continue
    fn = weight_fn_for(obj.name)
    if fn is None:
        print("ANIM TANPA RIG (cek):", obj.name)
        continue
    bpy.context.view_layer.objects.active = obj
    add_armature(obj, fn)
    rigged.append(obj.name)
print(f"ANIM objek ter-rig armature: {len(rigged)}")

# glow / flow / lampu api: parent ke tulang terdekat (mengikuti gerakan)
BONE_PARENT = [
    ("FX_Glow_Eye", "head"), ("FX_Glow_Horn", "head"), ("FX_Glow_Frill", "head"),
    ("FX_Glow_WingNear", "wing_near"), ("FX_Glow_WingFar", "wing_far"),
    ("FX_Glow_ClawFrontNear", "frontnear_foot"),
    ("FX_Glow_ClawFrontFar", "frontfar_foot"),
    ("FX_Glow_ClawHindNear", "hindnear_foot"),
    ("FX_Glow_ClawHindFar", "hindfar_foot"),
    ("FX_Glow_TailTip", "tail5"), ("FX_Light_Head", "head"),
    ("FX_Light_Tail", "tail3"), ("FX_Light_Body", "spine"),
    ("FX_Flow0", "wing_near"), ("FX_Flow1", "wing_far"),
    ("FX_Flow2", "tail3"), ("FX_Flow3", "head"),
]
for obj in list(scene.objects):
    for prefix, bn in BONE_PARENT:
        if obj.name.startswith(prefix):
            obj.parent = arm
            obj.parent_type = 'BONE'
            obj.parent_bone = bn
            obj.matrix_parent_inverse = (
                arm.matrix_world @ arm.data.bones[bn].matrix_local).inverted()
            break

# ---------------------------------------------------------------- animasi
for pb in arm.pose.bones:
    pb.rotation_mode = 'QUATERNION'
REST = {bn: arm.data.bones[bn].matrix_local.copy() for bn in BONES}
HEAD_PT = {bn: Vector(BONES[bn][0]) for bn in BONES}


def set_bone(bn, parent_delta, rot_matrix=None, offset=None):
    """Pose tulang = delta parent + rotasi dunia mengelilingi pangkal tulang."""
    m = REST[bn].copy()
    if rot_matrix is not None:
        h = HEAD_PT[bn]
        m = (Matrix.Translation(h) @ rot_matrix @
             Matrix.Translation(-h) @ m)
    if offset is not None:
        m = Matrix.Translation(offset) @ m
    pb = arm.pose.bones[bn]
    pb.matrix = parent_delta @ m
    bpy.context.view_layer.update()
    return pb.matrix @ REST[bn].inverted()


def rot(axis, angle):
    return Matrix.Rotation(angle, 4, axis)


LEG_PHASE = {"frontnear": 0.0, "hindfar": 0.35,
             "frontfar": math.pi, "hindnear": math.pi + 0.35}

for frame in range(1, 122, 4):
    scene.frame_set(min(frame, 120))
    t = (frame - 1) / 120.0 * math.tau          # siklus kepala/ekor 5 detik
    p = t * 2                                    # siklus langkah 2,5 detik
    # badan: bob + goyang halus
    d_spine = set_bone("spine", Matrix.Identity(4),
                       rot('X', 0.015 * math.sin(p)) @ rot('Y', 0.015 * math.sin(p + 1.0)),
                       offset=Vector((0, 0.035 * math.sin(p),
                                      0.012 + 0.012 * math.sin(2 * p))))
    # leher + kepala menoleh/mengangguk/mengendus
    d_neck = set_bone("neck", d_spine,
                      rot('Z', 0.10 * math.sin(t)) @ rot('Y', 0.05 * math.sin(t + 1.0)))
    set_bone("head", d_neck,
             rot('Z', 0.17 * math.sin(t - 0.6)) @
             rot('Y', 0.08 * math.sin(t + 0.8) + 0.03 * math.sin(3 * t)))
    # buntut melambai bergelombang pangkal -> ujung (fase tertinggal)
    d = d_spine
    for i in range(1, 6):
        amp = 0.045 + 0.022 * i
        d = set_bone(f"tail{i}", d,
                     rot('Z', amp * math.sin(p - i * 0.75)) @
                     rot('Y', 0.022 * math.sin(p - i * 0.75 + 1.2)))
    # sayap napas/idle halus
    flap = 0.045 * math.sin(p + 0.5)
    set_bone("wing_near", d_spine, rot('X', -flap))
    set_bone("wing_far", d_spine, rot('X', flap))
    # kaki BERDIRI DI TEMPAT (koreksi Vage: bukan melangkah): angkat-turun
    # telapak kecil bergantian halus, geser tumpuan, jari menekuk-mengais.
    # Tidak ada siklus jalan, tidak maju/mundur.
    for short, phase in LEG_PHASE.items():
        tap = max(0.0, math.sin(p + phase)) ** 2          # angkat telapak kecil
        press = max(0.0, -math.sin(p + phase)) ** 2       # menekan tumpuan
        sway = math.sin(p + phase)
        d_up = set_bone(f"{short}_upper", d_spine,
                        rot('Y', 0.040 * sway) @ rot('X', 0.020 * math.sin(p + phase + 0.7)))
        d_lo = set_bone(f"{short}_lower", d_up,
                        rot('Y', 0.20 * tap - 0.015 * press))
        d_ft = set_bone(f"{short}_foot", d_lo,
                        rot('Y', -0.16 * tap + 0.02 * press))
        for ti in range(4):  # jari menekuk-mengais halus, fase berurutan
            curl = 0.16 * math.sin(p + phase + ti * 0.45) + 0.10 * tap
            set_bone(f"{short}_toe{ti}", d_ft, rot('Y', curl * 0.6))
    for pb in arm.pose.bones:
        pb.keyframe_insert("rotation_quaternion", frame=frame)
        pb.keyframe_insert("location", frame=frame)

scene.frame_start = 1
scene.frame_end = 120
scene.render.fps = 24
scene.frame_set(1)

blend_path = os.path.join(OUT, "dragon-head-v2-animation-v1.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print("ANIM tersimpan", blend_path)

# GLB: naga + rig + animasi saja (FX/ground disembunyikan dari ekspor)
bpy.ops.object.select_all(action='DESELECT')
exported = 0
for obj in scene.objects:
    if obj == arm or (obj.type == 'MESH' and not obj.name.startswith("FX_")
                      and obj.name != "Ground"):
        obj.select_set(True)
        exported += 1
bpy.context.view_layer.objects.active = arm
glb_path = os.path.join(OUT, "dragon-head-v2-animation-v1.glb")
bpy.ops.export_scene.gltf(filepath=glb_path, export_format='GLB',
                          use_selection=True, export_animations=True,
                          export_skins=True, export_apply=False)
print(f"ANIM GLB {glb_path} objek={exported} "
      f"ukuran={os.path.getsize(glb_path)}")

# laporan jari
for leg_name in FEET:
    toes = sorted({o.name.rsplit('Toe', 1)[1][0]
                   for o in scene.objects if o.name.startswith(leg_name + "Toe")})
    print(f"ANIM JARI {leg_name}: {len(toes)} jari {toes}")
print("ANIM SELESAI")
