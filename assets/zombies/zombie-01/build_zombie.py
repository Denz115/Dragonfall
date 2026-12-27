# Zombie-01 Dragonfall — stylized fantasy zombie, full procedural Blender build.
# Blender coords: Z up, facing -Y (=> +Z in Godot after glTF Y-up export).
# Root origin at soles (z=0), total height ~1.9 units.
# Parts are separate objects with joint pivots: Head, Torso, ArmL, ArmR, LegL, LegR
# under ZombieRoot, so the game can animate nodes procedurally.
# Object-level NLA clips Walk / Attack / Die are exported into the GLB.
import bpy, math, os, json, random, struct
from mathutils import Vector, Matrix, Euler

random.seed(115)
OUT = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- scene reset
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------------------------------------------------------------- materials
def srgb(hexstr):
    h = hexstr.lstrip('#')
    rgb = [int(h[i:i+2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb)

def make_mat(name, base, dark=None, light=None, rough=0.85, noise_scale=6.0,
             bump=0.25, emission=None, emission_strength=0.0, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*srgb(base), 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*srgb(emission), 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if dark and light:
        # procedural mottling: noise -> ramp(dark..light) -> base color, noise -> bump
        tex = nt.nodes.new("ShaderNodeTexCoord")
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = (noise_scale, noise_scale, noise_scale)
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Detail"].default_value = 5.0
        noise.inputs["Roughness"].default_value = 0.75
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.25
        ramp.color_ramp.elements[0].color = (*srgb(dark), 1.0)
        ramp.color_ramp.elements[1].position = 0.75
        ramp.color_ramp.elements[1].color = (*srgb(light), 1.0)
        bumpn = nt.nodes.new("ShaderNodeBump")
        bumpn.inputs["Strength"].default_value = bump
        bumpn.inputs["Distance"].default_value = 0.02
        nt.links.new(tex.outputs["Object"], mapping.inputs["Vector"])
        nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(noise.outputs["Fac"], bumpn.inputs["Height"])
        nt.links.new(bumpn.outputs["Normal"], bsdf.inputs["Normal"])
    return m

MAT = {
    "Skin":      make_mat("Skin",      "#7c9862", "#5a7442", "#93ac74", 0.75, 7.0, 0.35),
    "SkinDark":  make_mat("SkinDark",  "#658550", "#49663a", "#7f9c66", 0.8, 7.0, 0.35),
    "Shirt":     make_mat("Shirt",     "#7a5c3e", "#573f28", "#96754f", 0.95, 9.0, 0.4),
    "ShirtDark": make_mat("ShirtDark", "#5d4630", "#40301f", "#74604a", 0.95, 9.0, 0.4),
    "Pants":     make_mat("Pants",     "#5c6470", "#3f454f", "#78828f", 0.95, 9.0, 0.4),
    "Belt":      make_mat("Belt",      "#4a3421", "#332211", "#63482c", 0.8, 6.0, 0.3),
    "Buckle":    make_mat("Buckle",    "#c9ae52", None, None, 0.4, metallic=0.25),
    "Hair":      make_mat("Hair",      "#2e3324", "#1c2015", "#454d33", 0.9, 10.0, 0.3),
    "EyeGlow":   make_mat("EyeGlow",   "#ffd23e", None, None, 0.3,
                          emission="#ffbe1e", emission_strength=3.2),
    "Teeth":     make_mat("Teeth",     "#e8ddba", "#c9b98d", "#f7efD2", 0.55, 8.0, 0.15),
    "Bone":      make_mat("Bone",      "#d9cba3", "#b3a078", "#efe4c4", 0.7, 6.0, 0.25),
    "Mouth":     make_mat("Mouth",     "#3d1420", "#26090f", "#57202f", 0.6, 6.0, 0.2),
    "Tongue":    make_mat("Tongue",    "#7e3a4c", "#5c2736", "#9c5468", 0.55, 7.0, 0.25),
    "Wound":     make_mat("Wound",     "#5e2436", "#3f1624", "#7c3549", 0.65, 8.0, 0.3),
    "Stitch":    make_mat("Stitch",    "#26221e", None, None, 0.9),
    "Nail":      make_mat("Nail",      "#4c4438", "#332d24", "#665c4a", 0.6, 8.0, 0.2),
    "Shoe":      make_mat("Shoe",      "#54443a", "#382c24", "#70604f", 0.9, 8.0, 0.35),
    "Sole":      make_mat("Sole",      "#2f2a26", "#1e1a17", "#453f38", 0.95, 8.0, 0.3),
    "Moss":      make_mat("Moss",      "#4e7a35", "#35571f", "#6f9c4c", 1.0, 14.0, 0.5),
    "ShroomCap": make_mat("ShroomCap", "#a8543c", "#7e3a26", "#c47455", 0.8, 8.0, 0.25),
    "ShroomStem":make_mat("ShroomStem","#d8c9a8", "#b3a078", "#efe4c4", 0.85, 8.0, 0.25),
    "Vein":      make_mat("Vein",      "#4d6b45", None, None, 0.7),
}

# ---------------------------------------------------------------- mesh builder
def noise3(p):
    return 0.5 + 0.5 * math.sin(p.x * 23.7 + p.y * 17.3) * math.sin(p.y * 19.1 + p.z * 27.9) \
                 * math.sin(p.z * 13.7 + p.x * 29.3)

class Builder:
    """Accumulates custom geometry (tubes / ellipsoids / lathes) into one mesh."""
    def __init__(self):
        self.verts = []
        self.faces = []
        self.face_mat = []
        self.colors = []

    def _add(self, verts, faces, mat, tint=1.0):
        base = len(self.verts)
        for v in verts:
            self.verts.append(tuple(v))
            t = tint * (0.82 + 0.36 * noise3(Vector(v)))
            self.colors.append((t, t, t, 1.0))
        for f in faces:
            self.faces.append(tuple(base + i for i in f))
            self.face_mat.append(mat)

    # tapered tube along a polyline; radii = list of (rx, ry) or scalars
    def tube(self, points, radii, mat, radial=10, cap_start=True, cap_end=True,
             jagged_end=0.0, closed=False, tint=1.0):
        pts = [Vector(p) for p in points]
        n = len(pts)
        rads = [(r, r) if isinstance(r, (int, float)) else r for r in radii]
        # frames via parallel transport
        tang = []
        for i in range(n):
            if closed:
                t = pts[(i + 1) % n] - pts[(i - 1) % n]
            elif i == 0:
                t = pts[1] - pts[0]
            elif i == n - 1:
                t = pts[-1] - pts[-2]
            else:
                t = pts[i + 1] - pts[i - 1]
            tang.append(t.normalized())
        ref = Vector((0, 0, 1)) if abs(tang[0].z) < 0.9 else Vector((1, 0, 0))
        normal = (ref - tang[0] * ref.dot(tang[0])).normalized()
        rings = []
        for i in range(n):
            normal = (normal - tang[i] * normal.dot(tang[i]))
            if normal.length < 1e-6:
                normal = tang[i].cross(Vector((1, 0, 0)))
            normal = normal.normalized()
            binorm = tang[i].cross(normal).normalized()
            ring = []
            for j in range(radial):
                a = 2 * math.pi * j / radial
                off = normal * (math.cos(a) * rads[i][0]) + binorm * (math.sin(a) * rads[i][1])
                p = pts[i] + off
                if jagged_end and i == n - 1 and not closed:
                    tear = (0.5 + 0.5 * math.sin(a * 3 + 1.7)) * (0.5 + 0.5 * math.sin(a * 7))
                    p = p + tang[i] * (jagged_end * tear)
                ring.append(p)
            rings.append(ring)
        verts = [p for ring in rings for p in ring]
        faces = []
        seg = n if closed else n - 1
        for i in range(seg):
            i2 = (i + 1) % n
            for j in range(radial):
                j2 = (j + 1) % radial
                faces.append((i * radial + j, i2 * radial + j,
                              i2 * radial + j2, i * radial + j2))
        if cap_start and not closed:
            c = len(verts); verts.append(pts[0] - tang[0] * rads[0][0] * 0.55)
            for j in range(radial):
                faces.append((c, (j + 1) % radial, j))
        if cap_end and not closed:
            c = len(verts); verts.append(pts[-1] + tang[-1] * rads[-1][0] * 0.55)
            off = (n - 1) * radial
            for j in range(radial):
                faces.append((c, off + j, off + (j + 1) % radial))
        self._add(verts, faces, mat, tint)

    def ellipsoid(self, center, radii, mat, seg=16, rings=11, rot=None,
                  deform=None, tint=1.0):
        c = Vector(center); r = Vector(radii)
        R = Euler(rot).to_matrix() if rot else Matrix.Identity(3)
        verts, faces = [], []
        for i in range(rings + 1):
            phi = math.pi * i / rings
            for j in range(seg):
                th = 2 * math.pi * j / seg
                d = Vector((math.sin(phi) * math.cos(th),
                            math.sin(phi) * math.sin(th), math.cos(phi)))
                p = Vector((d.x * r.x, d.y * r.y, d.z * r.z))
                if deform:
                    p = deform(d, p)
                verts.append(c + R @ p)
        for i in range(rings):
            for j in range(seg):
                j2 = (j + 1) % seg
                faces.append((i * seg + j, (i + 1) * seg + j,
                              (i + 1) * seg + j2, i * seg + j2))
        self._add(verts, faces, mat, tint)

    def box(self, center, size, mat, rot=None, tint=1.0):
        c = Vector(center); s = Vector(size) / 2
        R = Euler(rot).to_matrix() if rot else Matrix.Identity(3)
        corners = [Vector((x * s.x, y * s.y, z * s.z))
                   for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)]
        quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1),
                 (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        verts, faces = [], []
        for q in quads:  # duplicated verts per face => crisp edges
            base = len(verts)
            for idx in q:
                verts.append(c + R @ corners[idx])
            faces.append(tuple(base + k for k in range(4)))
        self._add(verts, faces, mat, tint)

    def spike(self, base, tip, r, mat, bend=None, radial=8):
        b, t = Vector(base), Vector(tip)
        mid = (b + t) / 2 + (Vector(bend) if bend else Vector())
        self.tube([b, mid, t], [r, r * 0.62, 0.004], mat, radial=radial)

    # cloth lathe: profile = [(z, y_off, rx, ry)], jagged hem + torn holes
    def cloth(self, profile, mat, seg=22, hem_jag=0.0, holes=(), tint=1.0):
        rings = []
        for ri, (z, yo, rx, ry) in enumerate(profile):
            ring = []
            for j in range(seg):
                a = 2 * math.pi * j / seg
                zz = z
                if ri == 0 and hem_jag:  # bottom hem torn upward in places
                    tear = max(0.0, math.sin(a * 3 + 0.6)) ** 2 * 0.7 \
                         + max(0.0, math.sin(a * 8 + 2.0)) ** 3 * 0.5
                    zz = z + hem_jag * tear
                wob = 1.0 + 0.03 * math.sin(a * 5 + z * 9)
                ring.append(Vector((math.cos(a) * rx * wob,
                                    yo + math.sin(a) * ry * wob, zz)))
            rings.append(ring)
        verts = [p for ring in rings for p in ring]
        faces = []
        for i in range(len(profile) - 1):
            for j in range(seg):
                j2 = (j + 1) % seg
                a_mid = 2 * math.pi * (j + 0.5) / seg
                skip = False
                for (ha, hz, hr) in holes:  # (angle, z, radius) torn hole
                    da = abs((a_mid - ha + math.pi) % (2 * math.pi) - math.pi)
                    if da < hr and abs(profile[i][0] - hz) < hr * 0.55:
                        skip = True
                if not skip:
                    faces.append((i * seg + j, (i + 1) * seg + j,
                                  (i + 1) * seg + j2, i * seg + j2))
        self._add(verts, faces, mat, tint)

    def stitches(self, start, end, count, width, mat="Stitch", lift=None):
        """Zig-zag thread crossing a wound line from start to end."""
        s, e = Vector(start), Vector(end)
        d = e - s
        side = d.cross(Vector(lift) if lift else Vector((0, -1, 0)))
        if side.length < 1e-6:
            side = Vector((1, 0, 0))
        side = side.normalized() * width
        pts = []
        for i in range(count * 2 + 1):
            t = i / (count * 2)
            pts.append(s + d * t + side * (1 if i % 2 == 0 else -1))
        self.tube(pts, [0.0048] * len(pts), mat, radial=5)

    def build_object(self, name, location):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        mesh.update()
        mat_index = {}
        for mname in self.face_mat:
            if mname not in mat_index:
                mat_index[mname] = len(mesh.materials)
                mesh.materials.append(MAT[mname])
        for poly, mname in zip(mesh.polygons, self.face_mat):
            poly.material_index = mat_index[mname]
            poly.use_smooth = True
        # vertex-color mottling (exports to GLB as COLOR_0)
        attr = mesh.color_attributes.new(name="Col", type='FLOAT_COLOR', domain='POINT')
        for i, c in enumerate(self.colors):
            attr.data[i].color = c
        # simple planar UVs so importers always have a UV set
        uv = mesh.uv_layers.new(name="UVMap")
        for loop in mesh.loops:
            v = self.verts[loop.vertex_index]
            uv.data[loop.index].uv = (v[0] * 2.0 + 0.5, v[2] * 2.0)
        obj = bpy.data.objects.new(name, mesh)
        obj.location = location
        bpy.context.collection.objects.link(obj)
        return obj

# ---------------------------------------------------------------- TORSO
# local origin = hips (0,0,0.95). Hunched: chest/neck pushed forward (-Y).
def build_torso():
    b = Builder()
    # skin core under the shirt (shows through torn holes)
    b.tube([(0, 0.01, -0.10), (0, -0.02, 0.12), (0, -0.10, 0.32),
            (0, -0.19, 0.47), (0, -0.25, 0.56)],
           [(0.185, 0.145), (0.205, 0.155), (0.235, 0.165),
            (0.225, 0.155), (0.13, 0.11)], "Skin", radial=14)
    # belly sagging forward
    b.ellipsoid((0, -0.10, 0.10), (0.19, 0.15, 0.17), "Skin")
    # pelvis / pants top
    b.cloth([(-0.16, 0.01, 0.20, 0.155), (-0.06, 0.0, 0.225, 0.17),
             (0.04, -0.01, 0.23, 0.175)], "Pants", hem_jag=0.03)
    b.ellipsoid((0, 0.01, -0.13), (0.195, 0.15, 0.11), "Pants")
    # torn shirt: jagged hem, holes front (-Y is angle -pi/2) and side
    b.cloth([(0.02, -0.01, 0.245, 0.19), (0.16, -0.05, 0.255, 0.195),
             (0.30, -0.11, 0.265, 0.20), (0.43, -0.18, 0.255, 0.19),
             (0.52, -0.23, 0.20, 0.155), (0.57, -0.26, 0.115, 0.10)],
            "Shirt", hem_jag=0.13,
            holes=[(-math.pi / 2 + 0.72, 0.30, 0.30),   # chest tear
                   (-math.pi / 2 - 0.88, 0.16, 0.27),   # belly tear
                   (0.35, 0.36, 0.26)])                 # side tear
    # collar ring, half torn away
    collar = []
    for j in range(15):
        a = -2.4 + 4.4 * j / 14
        collar.append((math.cos(a) * 0.125, -0.26 + math.sin(a) * 0.105,
                       0.565 + 0.012 * math.sin(a * 3)))
    b.tube(collar, [0.022] * len(collar), "ShirtDark", radial=7)
    # short torn sleeves over the shoulders (arms rotate inside them)
    for sgn in (1, -1):
        b.tube([(sgn * 0.17, -0.17, 0.50), (sgn * 0.27, -0.22, 0.465),
                (sgn * 0.335, -0.30, 0.43)],
               [(0.115, 0.115), (0.105, 0.105), (0.095, 0.095)],
               "Shirt", radial=12, jagged_end=-0.07)
    # belt: flattened tube ring + buckle + hanging strap end
    belt = []
    for j in range(24):
        a = 2 * math.pi * j / 24
        belt.append((math.cos(a) * 0.242, -0.015 + math.sin(a) * 0.188,
                     0.045 + 0.018 * math.sin(a)))
    b.tube(belt, [(0.030, 0.042)] * 24, "Belt", radial=8, closed=True)
    b.box((0, -0.242, 0.045), (0.11, 0.03, 0.085), "Buckle",
          rot=(math.radians(8), 0, 0))
    b.box((0, -0.250, 0.045), (0.07, 0.02, 0.05), "Belt",
          rot=(math.radians(8), 0, 0))
    b.tube([(0.10, -0.185, 0.03), (0.13, -0.20, -0.08), (0.12, -0.19, -0.17)],
           [(0.032, 0.014), (0.030, 0.013), (0.024, 0.011)], "Belt", radial=8)
    for i in range(3):  # belt holes on the strap
        b.ellipsoid((0.125 - i * 0.004, -0.205, -0.06 - i * 0.045),
                    (0.008, 0.006, 0.008), "Stitch", seg=8, rings=6)
    # spine bone spikes poking through the shirt back (+Y side)
    for i, (z, yo, ln) in enumerate([(0.02, 0.16, 0.09), (0.14, 0.135, 0.12),
                                     (0.27, 0.10, 0.14), (0.39, 0.045, 0.13),
                                     (0.50, -0.02, 0.10)]):
        b.spike((0.0, yo, z), (0.01 * (1 if i % 2 else -1), yo + ln * 0.75, z + ln),
                0.030 - i * 0.002, "Bone", bend=(0, 0.02, 0.01))
    # exposed ribs over a dark wound patch on the right chest tear
    b.ellipsoid((-0.115, -0.238, 0.30), (0.080, 0.024, 0.105), "Wound",
                rot=(0, 0, math.radians(12)))
    for i in range(3):
        z = 0.37 - i * 0.065
        b.tube([(-0.185, -0.225, z), (-0.125, -0.272, z - 0.018),
                (-0.06, -0.262, z - 0.03)],
               [0.011, 0.013, 0.010], "Bone", radial=7)
    # stitched belly wound
    b.ellipsoid((0.10, -0.205, 0.13), (0.062, 0.018, 0.046), "Wound",
                rot=(0, 0, math.radians(-25)))
    b.stitches((0.05, -0.222, 0.16), (0.15, -0.218, 0.10), 5, 0.016)
    # scratch marks on left chest
    for i in range(3):
        x = 0.10 + i * 0.035
        b.tube([(x, -0.272, 0.42), (x + 0.012, -0.278, 0.345)],
               [0.006, 0.004], "Wound", radial=5)
    # moss patches + little mushrooms on the left shoulder / back
    for (x, y, z, r) in [(0.20, -0.16, 0.535, 0.06), (0.13, -0.02, 0.53, 0.05),
                         (-0.16, 0.06, 0.47, 0.04), (0.23, -0.02, 0.50, 0.038)]:
        b.ellipsoid((x, y, z), (r, r * 0.8, r * 0.45), "Moss", seg=12, rings=8)
    for (x, y, z, s) in [(0.21, -0.155, 0.555, 1.15), (0.16, -0.10, 0.555, 0.8),
                         (0.25, -0.19, 0.53, 0.65)]:
        b.tube([(x, y, z), (x + 0.008, y, z + 0.045 * s)],
               [0.013 * s, 0.010 * s], "ShroomStem", radial=7)
        b.ellipsoid((x + 0.01, y, z + 0.055 * s),
                    (0.034 * s, 0.034 * s, 0.020 * s), "ShroomCap", seg=12, rings=8)
        b.ellipsoid((x + 0.01, y - 0.018 * s, z + 0.068 * s),
                    (0.008 * s, 0.006 * s, 0.005 * s), "Teeth", seg=8, rings=6)
    # shoulder bone knob right side
    b.spike((-0.24, -0.14, 0.50), (-0.30, -0.10, 0.60), 0.026, "Bone",
            bend=(-0.015, 0.01, 0))
    return b.build_object("Torso", (0, 0, 0.95))

# ---------------------------------------------------------------- HEAD
# local origin = neck base (0,-0.30,1.50). Big head, open jaw, glowing eyes.
def build_head():
    b = Builder()
    # neck, leaning into the torso
    b.tube([(0, 0.045, -0.14), (0, 0.01, -0.04), (0, -0.02, 0.05)],
           [(0.085, 0.08), (0.078, 0.075), (0.082, 0.078)], "SkinDark", radial=12)
    b.ellipsoid((0, -0.085, -0.01), (0.035, 0.03, 0.04), "SkinDark")  # throat lump
    b.stitches((-0.07, -0.055, -0.06), (0.06, -0.075, -0.10), 4, 0.016)
    # skull: big, brow-heavy, tapered lower face
    def skull_deform(d, p):
        p = Vector(p)
        if d.z < -0.25:                      # narrow the jaw area of the skull
            k = 1.0 + (d.z + 0.25) * 0.38
            p.x *= k
            if d.y < 0:
                p.y *= 0.92
        if d.y < -0.55 and d.z > 0.05:       # heavy brow shelf
            p.y -= 0.018 * (d.z)
        if d.z > 0.75:                       # slightly flattened crown
            p.z *= 0.96
        return p
    b.ellipsoid((0, -0.03, 0.17), (0.205, 0.20, 0.225), "Skin",
                seg=20, rings=14, deform=skull_deform)
    # cheekbones + sunken cheeks
    for sgn in (1, -1):
        b.ellipsoid((sgn * 0.135, -0.155, 0.10), (0.065, 0.055, 0.06), "Skin")
        b.ellipsoid((sgn * 0.115, -0.165, 0.015), (0.055, 0.04, 0.055), "SkinDark")
    # brow ridge tube
    b.tube([(-0.145, -0.185, 0.265), (-0.07, -0.225, 0.285), (0, -0.232, 0.28),
            (0.07, -0.225, 0.285), (0.145, -0.185, 0.265)],
           [0.028, 0.034, 0.032, 0.034, 0.028], "SkinDark", radial=8)
    # eye sockets (dark) + glowing eyes, left one bigger / droopy lid
    for sgn, er, ez in ((1, 0.040, 0.215), (-1, 0.033, 0.222)):
        b.ellipsoid((sgn * 0.088, -0.205, ez), (0.052, 0.03, 0.048), "Mouth")
        b.ellipsoid((sgn * 0.088, -0.228, ez), (er, er * 0.8, er), "EyeGlow",
                    seg=14, rings=10)
    b.ellipsoid((0.088, -0.215, 0.252), (0.05, 0.032, 0.026), "SkinDark",
                rot=(math.radians(-18), 0, math.radians(-8)))  # droopy lid
    # nose: bent, one nostril dark
    b.tube([(0, -0.215, 0.20), (0.008, -0.255, 0.145), (0.016, -0.248, 0.105)],
           [0.026, 0.030, 0.034], "Skin", radial=9)
    b.ellipsoid((-0.018, -0.262, 0.10), (0.011, 0.008, 0.011), "Mouth", seg=8, rings=6)
    b.ellipsoid((0.038, -0.252, 0.102), (0.010, 0.008, 0.010), "Mouth", seg=8, rings=6)
    # ears, right one notched smaller
    b.ellipsoid((0.205, -0.02, 0.16), (0.028, 0.055, 0.07), "SkinDark",
                rot=(0, 0, math.radians(-10)))
    b.ellipsoid((-0.20, -0.015, 0.15), (0.024, 0.045, 0.052), "SkinDark",
                rot=(0, 0, math.radians(14)))
    # open mouth cavity + tongue lolling out
    b.ellipsoid((0, -0.175, 0.035), (0.105, 0.075, 0.085), "Mouth")
    b.tube([(0.01, -0.16, 0.0), (0.02, -0.225, -0.045), (0.03, -0.245, -0.10)],
           [(0.042, 0.020), (0.046, 0.018), (0.036, 0.014)], "Tongue", radial=9)
    # upper teeth: uneven row, two fangs, gaps
    for i, x in enumerate([-0.085, -0.058, -0.032, -0.008, 0.018, 0.045, 0.072, 0.095]):
        if i == 5:
            continue  # missing tooth
        ln = 0.075 if i in (0, 7) else 0.045 + 0.012 * ((i * 7) % 3)
        b.spike((x, -0.205, 0.085), (x * 1.05, -0.215, 0.085 - ln),
                0.0135, "Teeth", radial=6)
    # dropped-open jaw: U-tube + chin + lower teeth
    b.tube([(-0.135, -0.02, 0.075), (-0.145, -0.12, 0.0), (-0.10, -0.20, -0.055),
            (0, -0.225, -0.075), (0.10, -0.20, -0.055), (0.145, -0.12, 0.0),
            (0.135, -0.02, 0.075)],
           [0.045, 0.05, 0.052, 0.055, 0.052, 0.05, 0.045], "Skin", radial=10)
    b.ellipsoid((0, -0.215, -0.085), (0.075, 0.05, 0.045), "SkinDark")  # chin
    for i, x in enumerate([-0.07, -0.045, -0.02, 0.005, 0.03, 0.055, 0.08]):
        if i == 2:
            continue
        ln = 0.04 + 0.01 * ((i * 5) % 3)
        b.spike((x, -0.205, -0.045), (x, -0.21, -0.045 + ln), 0.011, "Teeth", radial=6)
    # forehead stitches + cheek wound
    b.stitches((-0.09, -0.168, 0.33), (0.045, -0.158, 0.355), 6, 0.013)
    b.ellipsoid((-0.155, -0.145, 0.06), (0.045, 0.028, 0.06), "Wound",
                rot=(0, 0, math.radians(20)))
    b.stitches((-0.175, -0.16, 0.105), (-0.135, -0.155, 0.02), 4, 0.014)
    # hair mass cap over crown/back (face protrudes in front of it)
    b.ellipsoid((0, 0.028, 0.20), (0.202, 0.19, 0.20), "Hair",
                seg=18, rings=12)
    # scraggly hair: strands from crown/back/sides
    for i in range(42):
        a = random.uniform(-0.4, math.pi + 0.4)      # biased to back (+Y)
        # direction on skull: a=pi/2 is back, a=-pi/2 front
        elev = random.uniform(0.15, 1.25)            # from horizontal up
        d = Vector((math.cos(a) * math.cos(elev), math.sin(a) * math.cos(elev),
                    math.sin(elev)))
        if d.y < -0.25 and d.z > 0.55:
            continue                                  # keep the bald patch
        start = Vector((d.x * 0.20, -0.03 + d.y * 0.195, 0.17 + d.z * 0.205))
        ln = random.uniform(0.08, 0.20) * (1.25 if d.y > 0.3 else 0.8)
        sway = Vector((random.uniform(-0.05, 0.05), random.uniform(0.0, 0.06),
                       -ln * 0.55))
        mid = start + d * 0.05 + sway * 0.4
        tip = start + d * 0.045 + sway + Vector((0, 0.02, -ln * 0.5))
        b.tube([start, mid, tip], [0.021, 0.016, 0.004], "Hair", radial=5)
    # a few moss tufts in the hair
    for (x, y, z) in [(0.10, 0.10, 0.34), (-0.13, 0.06, 0.30)]:
        b.ellipsoid((x, y, z), (0.045, 0.04, 0.03), "Moss", seg=10, rings=7)
    return b.build_object("Head", (0, -0.30, 1.50))

# ---------------------------------------------------------------- ARMS
# local origin = shoulder joint. Long arms reaching forward (-Y), claw hands.
def build_arm(name, sgn, lift, droop, missing_finger=None):
    b = Builder()
    elbow = Vector((sgn * 0.07, -0.30, -0.13 + lift))
    wrist = Vector((sgn * 0.045, -0.60, -0.05 + lift + droop))
    # upper arm + forearm, tapered, slight muscle bulge
    b.tube([(0, 0.02, 0.01), (sgn * 0.035, -0.15, -0.06 + lift * 0.5), elbow],
           [(0.088, 0.092), (0.078, 0.082), (0.060, 0.062)], "Skin", radial=12)
    b.tube([elbow, (sgn * 0.065, -0.45, -0.10 + lift + droop * 0.5), wrist],
           [(0.060, 0.062), (0.056, 0.058), (0.042, 0.044)], "Skin", radial=12)
    # torn sleeve cuff riding on the upper arm
    b.tube([(sgn * 0.01, -0.03, 0.0), (sgn * 0.03, -0.13, -0.05 + lift * 0.5)],
           [(0.102, 0.104), (0.094, 0.096)], "ShirtDark", radial=12,
           jagged_end=-0.06)
    # elbow bone spike
    b.spike(elbow + Vector((sgn * 0.02, 0.03, 0.01)),
            elbow + Vector((sgn * 0.05, 0.11, 0.07)), 0.020, "Bone")
    # forearm wound + stitches, vein lines
    wp = elbow.lerp(wrist, 0.45)
    b.ellipsoid(wp + Vector((sgn * 0.03, -0.01, 0.03)), (0.028, 0.055, 0.022),
                "Wound", rot=(math.radians(30), 0, 0))
    b.stitches(wp + Vector((sgn * 0.055, 0.035, 0.045)),
               wp + Vector((sgn * 0.05, -0.055, 0.04)), 4, 0.014)
    for k in range(2):
        off = Vector((sgn * (0.01 + k * 0.025), 0, 0.048 - k * 0.012))
        b.tube([elbow + off, elbow.lerp(wrist, 0.5) + off + Vector((0, 0, 0.008)),
                wrist + off * 0.7], [0.006, 0.007, 0.005], "Vein", radial=5)
    # big palm
    palm = wrist + Vector((0, -0.075, -0.01))
    b.ellipsoid(palm, (0.062, 0.085, 0.038), "Skin",
                rot=(math.radians(12), 0, sgn * math.radians(6)))
    # four curled fingers with claws
    for i, fx in enumerate([-0.045, -0.016, 0.014, 0.042]):
        if i == missing_finger:
            # stub with a bone tip
            base = palm + Vector((fx, -0.07, -0.005))
            b.tube([base, base + Vector((fx * 0.3, -0.045, -0.01))],
                   [0.016, 0.014], "SkinDark", radial=7)
            b.spike(base + Vector((fx * 0.3, -0.045, -0.01)),
                    base + Vector((fx * 0.35, -0.075, -0.015)), 0.009, "Bone", radial=6)
            continue
        ln = [0.115, 0.14, 0.13, 0.10][i]
        curl = 0.55 + 0.12 * ((i * 3) % 3)
        base = palm + Vector((fx, -0.072, -0.002))
        j1 = base + Vector((fx * 0.45, -ln * 0.42, -0.012))
        j2 = j1 + Vector((fx * 0.3, -ln * 0.36, -ln * 0.30 * curl))
        tip = j2 + Vector((fx * 0.15, -ln * 0.20, -ln * 0.34 * curl))
        b.tube([base, j1, j2, tip], [0.0175, 0.0155, 0.013, 0.0105],
               "Skin", radial=8)
        b.spike(tip, tip + Vector((fx * 0.1, -0.045, -0.035)), 0.0095,
                "Nail", bend=(0, -0.008, -0.012), radial=6)
        # knuckle bumps
        b.ellipsoid(j1, (0.019, 0.019, 0.017), "SkinDark", seg=9, rings=7)
    # thumb on the inner side
    tb = palm + Vector((-sgn * 0.055, -0.03, -0.01))
    tj = tb + Vector((-sgn * 0.035, -0.055, -0.02))
    tt = tj + Vector((-sgn * 0.012, -0.05, -0.045))
    b.tube([tb, tj, tt], [0.018, 0.015, 0.012], "Skin", radial=8)
    b.spike(tt, tt + Vector((-sgn * 0.005, -0.04, -0.032)), 0.0095,
            "Nail", bend=(0, -0.006, -0.01), radial=6)
    return b.build_object(name, (sgn * 0.30, -0.20, 1.40))

# ---------------------------------------------------------------- LEGS
# local origin = hip joint (z=0.95). LegL plants flat, LegR drags (limp).
def build_leg(name, sgn, limp):
    b = Builder()
    if limp:
        knee = Vector((sgn * 0.01, -0.16, -0.43))
        ankle = Vector((sgn * 0.05, 0.06, -0.79))
    else:
        knee = Vector((sgn * 0.02, -0.045, -0.46))
        ankle = Vector((sgn * 0.015, 0.01, -0.83))
    # skin leg core
    b.tube([(0, 0, 0.03), knee.lerp(Vector((0, 0, 0)), 0.45), knee,
            knee.lerp(ankle, 0.5), ankle],
           [(0.105, 0.11), (0.095, 0.10), (0.072, 0.075),
            (0.062, 0.065), (0.045, 0.047)], "Skin", radial=12)
    # torn pants over thigh + shin, jagged cuff
    cuff_t = 0.62 if limp else 0.78
    cuff = knee.lerp(ankle, cuff_t)
    b.tube([(0, 0, 0.06), knee.lerp(Vector((0, 0, 0)), 0.45), knee,
            knee.lerp(ankle, cuff_t * 0.55), cuff],
           [(0.125, 0.13), (0.115, 0.12), (0.092, 0.095),
            (0.082, 0.085), (0.076, 0.079)], "Pants", radial=13,
           jagged_end=-0.09)
    # knee wound showing through (limp leg) / patch on the other
    if limp:
        b.ellipsoid(knee + Vector((0, -0.068, 0.01)), (0.05, 0.02, 0.055), "Wound")
        b.stitches(knee + Vector((-0.04, -0.085, 0.04)),
                   knee + Vector((0.04, -0.085, -0.028)), 4, 0.013)
    else:
        b.box(knee + Vector((sgn * 0.055, -0.055, -0.02)), (0.075, 0.025, 0.09),
              "ShirtDark", rot=(math.radians(-8), 0, sgn * math.radians(10)))
        b.stitches(knee + Vector((sgn * 0.02, -0.075, 0.02)),
                   knee + Vector((sgn * 0.09, -0.07, -0.06)), 3, 0.012)
    # shin stitches + moss on the calf
    sp = knee.lerp(ankle, 0.45)
    b.stitches(sp + Vector((sgn * 0.05, -0.03, 0.05)),
               sp + Vector((sgn * 0.055, -0.025, -0.05)), 4, 0.013)
    b.ellipsoid(knee.lerp(ankle, 0.3) + Vector((0, 0.055, 0)),
                (0.04, 0.03, 0.055), "Moss", seg=10, rings=7)
    # ---- shoe
    if limp:
        # dragging shoe, toe turned out and down, sole partly visible
        foot_c = ankle + Vector((sgn * 0.045, -0.015, -0.02))
        rot = (math.radians(28), 0, sgn * math.radians(-22))
        b.ellipsoid(foot_c, (0.075, 0.145, 0.055), "Shoe", rot=rot)
        b.ellipsoid(foot_c + Vector((sgn * 0.012, 0.01, -0.045)),
                    (0.082, 0.155, 0.028), "Sole", rot=rot)
        toe = foot_c + Vector((sgn * 0.085, -0.085, -0.075))
    else:
        foot_c = ankle + Vector((0, -0.055, -0.045))
        b.ellipsoid(foot_c, (0.078, 0.15, 0.058), "Shoe")
        b.ellipsoid(foot_c + Vector((0, -0.005, -0.048)),
                    (0.085, 0.16, 0.027), "Sole")
        b.ellipsoid(foot_c + Vector((0, 0.085, 0.01)), (0.07, 0.06, 0.07), "Shoe")
        toe = foot_c + Vector((0, -0.145, -0.02))
    # torn toe cap: toes poking out with nails
    for i, tx in enumerate([-0.035, 0.0, 0.035]):
        tp = toe + Vector((tx, -0.01, 0.005 - abs(tx) * 0.15))
        b.ellipsoid(tp, (0.021, 0.032, 0.02), "SkinDark", seg=10, rings=7)
        b.spike(tp + Vector((0, -0.028, 0.008)),
                tp + Vector((0, -0.052, -0.002)), 0.008, "Nail", radial=6)
    # loose laces
    lace_base = ankle + Vector((0, -0.045, -0.045))
    for i in range(3):
        z = -i * 0.028
        b.tube([lace_base + Vector((-0.045, -i * 0.03, z)),
                lace_base + Vector((0, -0.012 - i * 0.03, z + 0.014)),
                lace_base + Vector((0.045, -i * 0.03, z))],
               [0.007, 0.007, 0.007], "Stitch", radial=5)
    b.tube([lace_base + Vector((0.05, 0, 0)), lace_base + Vector((0.10, -0.03, -0.045)),
            lace_base + Vector((0.085, -0.05, -0.055))],
           [0.006, 0.006, 0.004], "Stitch", radial=5)  # dangling lace
    return b.build_object(name, (sgn * 0.13, 0, 0.95))

# ---------------------------------------------------------------- assemble
root = bpy.data.objects.new("ZombieRoot", None)
root.empty_display_type = 'PLAIN_AXES'
root.empty_display_size = 0.25
bpy.context.collection.objects.link(root)

parts = {}
parts["Torso"] = build_torso()
parts["Head"] = build_head()
parts["ArmL"] = build_arm("ArmL", +1, lift=0.045, droop=0.0)
parts["ArmR"] = build_arm("ArmR", -1, lift=-0.035, droop=-0.05, missing_finger=3)
parts["LegL"] = build_leg("LegL", +1, limp=False)
parts["LegR"] = build_leg("LegR", -1, limp=True)
for obj in parts.values():
    obj.parent = root
BASE_LOC = {n: tuple(o.location) for n, o in parts.items()}
BASE_LOC["ZombieRoot"] = (0.0, 0.0, 0.0)
ALL = dict(parts); ALL["ZombieRoot"] = root

# ---------------------------------------------------------------- render setup
world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (*srgb("#b9cdd6"), 1.0)
bg.inputs[1].default_value = 0.55

gb = Builder()
gb.ellipsoid((0, 0, -0.06), (4.0, 4.0, 0.06), "Moss", seg=28, rings=6)
# ground uses its own plain material, not part of the export
ground = gb.build_object("Ground", (0, 0, 0))
gmat = make_mat("GroundMat", "#8fa392", "#71856f", "#a9bda9", 1.0, 3.0, 0.2)
ground.data.materials.clear()
ground.data.materials.append(gmat)
for poly in ground.data.polygons:
    poly.material_index = 0

def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

sun_data = bpy.data.lights.new("Sun", 'SUN')
sun_data.energy = 2.2
sun_data.angle = 0.35
sun = bpy.data.objects.new("Sun", sun_data)
sun.rotation_euler = (math.radians(52), math.radians(12), math.radians(-38))
bpy.context.collection.objects.link(sun)

key_data = bpy.data.lights.new("Key", 'AREA')
key_data.energy = 450
key_data.shape = 'DISK'
key_data.size = 3.0
key = bpy.data.objects.new("Key", key_data)
key.location = (-2.6, -3.2, 3.4)
bpy.context.collection.objects.link(key)
look_at(key, (0, -0.1, 0.9))

fill_data = bpy.data.lights.new("Fill", 'POINT')
fill_data.energy = 45
fill_data.color = srgb("#cfe4ff")
fill = bpy.data.objects.new("Fill", fill_data)
fill.location = (2.6, -2.2, 1.6)
bpy.context.collection.objects.link(fill)

cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 52
cam = bpy.data.objects.new("Cam", cam_data)
bpy.context.collection.objects.link(cam)
scene.camera = cam

scene.render.engine = 'CYCLES'
scene.cycles.samples = 12
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 4
scene.cycles.device = 'CPU'
scene.render.resolution_x = 800
scene.render.resolution_y = 800
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'Standard'

VIEWS = {
    "render-depan.png":   ((0.0, -3.7, 1.05), (0, -0.12, 0.92)),
    "render-samping.png": ((3.9, -0.25, 1.05), (0, -0.18, 0.92)),
    "render-34.png":      ((-2.45, -2.95, 1.75), (0, -0.15, 0.88)),
}
for fname, (pos, target) in VIEWS.items():
    cam.location = pos
    look_at(cam, target)
    scene.render.filepath = os.path.join(OUT, fname)
    bpy.ops.render.render(write_still=True)
    print("RENDERED", fname)

# ---------------------------------------------------------------- animation
# Object-level clips on NLA tracks (same track name on every part => one
# merged glTF animation per clip). Rotations in degrees (x, y, z).
D = math.radians
CLIPS = {
    "Walk": (1, [
        (1,  {"LegL": ((0, 0, 0), (-24, 0, 0)), "LegR": ((0, 0, 0), (17, 0, 0)),
              "ArmL": ((0, 0, 0), (11, 0, 3)), "ArmR": ((0, 0, 0), (-13, 0, -3)),
              "Torso": ((0, 0, 0), (2, 5, 4)), "Head": ((0, 0, 0), (3, -4, -6))}),
        (11, {"LegL": ((0, 0, 0), (-4, 0, 0)), "LegR": ((0, 0, 0), (-3, 0, 0)),
              "ArmL": ((0, 0, 0), (-2, 0, 2)), "ArmR": ((0, 0, 0), (0, 0, -2)),
              "Torso": ((0, 0, 0.038), (0, 0, 0)), "Head": ((0, 0, 0.012), (0, 0, -2))}),
        (21, {"LegL": ((0, 0, 0), (17, 0, 0)), "LegR": ((0, 0, 0), (-24, 0, 0)),
              "ArmL": ((0, 0, 0), (-13, 0, 3)), "ArmR": ((0, 0, 0), (11, 0, -3)),
              "Torso": ((0, 0, 0), (2, -5, -4)), "Head": ((0, 0, 0), (3, 4, 6))}),
        (31, {"LegL": ((0, 0, 0), (-3, 0, 0)), "LegR": ((0, 0, 0), (-4, 0, 0)),
              "ArmL": ((0, 0, 0), (0, 0, 2)), "ArmR": ((0, 0, 0), (-2, 0, -2)),
              "Torso": ((0, 0, 0.038), (0, 0, 0)), "Head": ((0, 0, 0.012), (0, 0, 2))}),
        (41, {"LegL": ((0, 0, 0), (-24, 0, 0)), "LegR": ((0, 0, 0), (17, 0, 0)),
              "ArmL": ((0, 0, 0), (11, 0, 3)), "ArmR": ((0, 0, 0), (-13, 0, -3)),
              "Torso": ((0, 0, 0), (2, 5, 4)), "Head": ((0, 0, 0), (3, -4, -6))}),
    ]),
    "Attack": (61, [
        (1,  {}),
        (9,  {"ArmL": ((0, 0, 0), (-58, 0, 14)), "ArmR": ((0, 0, 0), (-52, 0, -14)),
              "Torso": ((0, 0.02, 0.02), (-7, 0, 0)), "Head": ((0, 0, 0), (-9, 0, 5)),
              "LegL": ((0, 0, 0), (-8, 0, 0)), "LegR": ((0, 0, 0), (10, 0, 0))}),
        (15, {"ArmL": ((0, 0, 0), (40, 0, -6)), "ArmR": ((0, 0, 0), (46, 0, 6)),
              "Torso": ((0, -0.09, -0.02), (17, 0, 0)), "Head": ((0, -0.02, 0), (14, 0, -4)),
              "LegL": ((0, 0, 0), (-16, 0, 0)), "LegR": ((0, 0, 0), (12, 0, 0))}),
        (21, {"ArmL": ((0, 0, 0), (34, 0, -4)), "ArmR": ((0, 0, 0), (38, 0, 4)),
              "Torso": ((0, -0.07, -0.015), (14, 0, 0)), "Head": ((0, -0.015, 0), (11, 0, -3)),
              "LegL": ((0, 0, 0), (-14, 0, 0)), "LegR": ((0, 0, 0), (10, 0, 0))}),
        (31, {}),
    ]),
    "Die": (121, [
        (1,  {}),
        (10, {"Torso": ((0, 0, 0), (-4, 0, 9)), "Head": ((0, 0, 0), (-8, 0, 14)),
              "ArmL": ((0, 0, 0), (-34, 0, 22)), "ArmR": ((0, 0, 0), (-18, 0, -26)),
              "LegL": ((0, 0, 0), (6, 0, 0)), "LegR": ((0, 0, 0), (-10, 0, 0))}),
        (24, {"ZombieRoot": ((0, 0, 0.02), (52, 0, 0)),
              "ArmL": ((0, 0, 0), (-72, 0, 18)), "ArmR": ((0, 0, 0), (-64, 0, -20)),
              "Torso": ((0, 0, 0), (6, 0, 4)), "Head": ((0, 0, 0), (-12, 0, 8)),
              "LegL": ((0, 0, 0), (10, 0, 0)), "LegR": ((0, 0, 0), (-14, 0, 0))}),
        (34, {"ZombieRoot": ((0, 0, 0.15), (87, 0, 0)),
              "ArmL": ((0, 0, 0), (-58, 0, 30)), "ArmR": ((0, 0, 0), (-50, 0, -34)),
              "Torso": ((0, 0, 0), (4, 0, 2)), "Head": ((0, 0, 0), (16, 0, 10)),
              "LegL": ((0, 0, 0), (14, 0, 0)), "LegR": ((0, 0, 0), (-18, 0, 0))}),
        (40, {"ZombieRoot": ((0, 0, 0.115), (82, 0, 0)),
              "ArmL": ((0, 0, 0), (-52, 0, 26)), "ArmR": ((0, 0, 0), (-46, 0, -30)),
              "Torso": ((0, 0, 0), (3, 0, 2)), "Head": ((0, 0, 0), (13, 0, 9)),
              "LegL": ((0, 0, 0), (12, 0, 0)), "LegR": ((0, 0, 0), (-16, 0, 0))}),
        (51, {"ZombieRoot": ((0, 0, 0.125), (84, 0, 0)),
              "ArmL": ((0, 0, 0), (-54, 0, 28)), "ArmR": ((0, 0, 0), (-48, 0, -32)),
              "Torso": ((0, 0, 0), (3, 0, 2)), "Head": ((0, 0, 0), (14, 0, 10)),
              "LegL": ((0, 0, 0), (13, 0, 0)), "LegR": ((0, 0, 0), (-17, 0, 0))}),
    ]),
}

for clip_name, (offset, keys) in CLIPS.items():
    for obj_name, obj in ALL.items():
        if not obj.animation_data:
            obj.animation_data_create()
        action = bpy.data.actions.new(f"{clip_name}_{obj_name}")
        obj.animation_data.action = action
        base = Vector(BASE_LOC[obj_name])
        for frame, pose in keys:
            dloc, rot = pose.get(obj_name, ((0, 0, 0), (0, 0, 0)))
            obj.location = base + Vector(dloc)
            obj.rotation_euler = Euler((D(rot[0]), D(rot[1]), D(rot[2])))
            obj.keyframe_insert("location", frame=frame)
            obj.keyframe_insert("rotation_euler", frame=frame)
        obj.animation_data.action = None
        track = obj.animation_data.nla_tracks.new()
        track.name = clip_name
        strip = track.strips.new(clip_name, offset, action)
        strip.extrapolation = 'NOTHING'
        # restore base pose
        obj.location = base
        obj.rotation_euler = (0, 0, 0)

scene.frame_start = 1
scene.frame_end = 175
scene.frame_set(61)  # Attack clip frame 1 = clean base pose (NLA gaps evaluate to 0)

# ---------------------------------------------------------------- export GLB
bpy.ops.object.select_all(action='DESELECT')
for obj in ALL.values():
    obj.select_set(True)
bpy.context.view_layer.objects.active = root
# glTF cannot carry the procedural noise ramp: disconnect it for export so
# each material's flat base color is written, then reconnect for the .blend.
_saved_links = []
for _m in bpy.data.materials:
    if not _m.use_nodes:
        continue
    for _link in list(_m.node_tree.links):
        if _link.to_socket.name == "Base Color":
            _saved_links.append((_m, _link.from_socket, _link.to_socket))
            _m.node_tree.links.remove(_link)
bpy.ops.export_scene.gltf(
    filepath=os.path.join(OUT, "zombie-01.glb"),
    export_format='GLB',
    use_selection=True,
    export_apply=True,
    export_yup=True,
    export_animations=True,
    export_animation_mode='NLA_TRACKS',
    export_anim_slide_to_zero=True,
)
print("EXPORTED zombie-01.glb")
# The glTF exporter writes identity node transforms when parts carry NLA
# tracks (it evaluates a rest pose with no strip active). Inject the real
# joint-pivot translations (Blender (x,y,z) -> glTF (x,z,-y)) so the static
# pose is correct and the game can rotate nodes around their pivots.
_glb_path = os.path.join(OUT, "zombie-01.glb")
_data = open(_glb_path, "rb").read()
_json_len = struct.unpack("<I", _data[12:16])[0]
_gltf = json.loads(_data[20:20 + _json_len])
for _node in _gltf["nodes"]:
    _loc = BASE_LOC.get(_node.get("name"))
    if _loc and any(_loc):
        _node["translation"] = [_loc[0], _loc[2], -_loc[1]]
_json = json.dumps(_gltf, separators=(",", ":")).encode()
_json += b" " * ((4 - len(_json) % 4) % 4)
_rest = _data[20 + _json_len:]
_total = 12 + 8 + len(_json) + len(_rest)
with open(_glb_path, "wb") as _f:
    _f.write(struct.pack("<III", 0x46546C67, 2, _total))
    _f.write(struct.pack("<II", len(_json), 0x4E4F534A))
    _f.write(_json)
    _f.write(_rest)
print("GLB node pivot translations injected")
for _m, _from, _to in _saved_links:
    _m.node_tree.links.new(_from, _to)

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "zombie-01.blend"))

# ---------------------------------------------------------------- stats
bpy.context.view_layer.update()
stats = {"objects": {}, "total_tris": 0}
mins = Vector((1e9, 1e9, 1e9)); maxs = Vector((-1e9, -1e9, -1e9))
for name, obj in parts.items():
    tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    stats["objects"][name] = {"tris": tris, "verts": len(obj.data.vertices),
                              "pivot": [round(v, 3) for v in obj.location]}
    stats["total_tris"] += tris
    for corner in obj.bound_box:
        w = obj.matrix_world @ Vector(corner)
        mins = Vector(map(min, mins, w)); maxs = Vector(map(max, maxs, w))
stats["bounds_min"] = [round(v, 3) for v in mins]
stats["bounds_max"] = [round(v, 3) for v in maxs]
stats["size"] = [round(maxs[i] - mins[i], 3) for i in range(3)]
print("STATS " + json.dumps(stats))
