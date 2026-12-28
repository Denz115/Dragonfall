class_name CryoxisAura
extends Node3D
## Aura es Cryoxis — bahasa visual SENGAJA berlawanan dari aura api Pyroxis.
##
## Pyroxis (api): lidah api naik mengelilingi tubuh, bara spiral NAIK,
## asap naik, cincin rune berputar, cahaya oranye berkedip cepat.
## Cryoxis (es): TIDAK ada lidah/shell, TIDAK ada bara naik, TIDAK ada
## rune berputar. Unsur-unsurnya:
##  1. Retakan frost statis menyebar di tanah (disc tekstur, denyut lambat,
##     tidak berputar) — tanah membeku di bawahnya.
##  2. Kabut dingin: puff lembut lahir di badan lalu TURUN dan menyebar
##     mendatar di tanah (udara dingin lebih berat), blend normal bukan add.
##  3. Salju/kristal kecil JATUH lambat sambil bergoyang mengelilingi tubuh.
##  4. Kristal es TUMBUH dari tanah mengelilingi kaki (satu mesh gabungan),
##     makin tinggi/rapat per level — siluet tajam, bukan lidah api.
##  5. Napas dingin berkala: hembusan kabut ke depan-bawah dari mulut.
##  6. Cahaya biru pucat stabil, napas lambat (bukan kedip api).
##
## Aturan Vage: bertahap Lv0 percik frost tipis -> Lv7 epic penuh;
## rarity menentukan skala (MYTHIC penuh, bawahnya seadanya,
## UNCOMMON/COMMON tanpa aura). Anatomi tetap terlihat: semua unsur
## di tanah / sekitar kaki / partikel tipis, tidak menutupi badan.
## Ringan: maks 5 draw call (disc, kristal, salju, kabut, napas),
## maks ~86 partikel di Lv7, 1 OmniLight tanpa bayangan.
##
## Pakai: tempel node ini sebagai anak node naga (kaki di y=0),
## panggil set_level(0..7) dan set_rarity("MYTHIC") dst.
## Tekstur dicari relatif terhadap script ini (folder textures/).

const LEVEL_SCALE := [0.05, 0.20, 0.36, 0.53, 0.70, 0.84, 0.93, 1.0]
const LEVEL_NAMES := ["percik frost tipis", "kabut kaki tipis",
	"retakan frost menyebar", "kristal kecil tumbuh",
	"kabut tanah + salju", "kristal mengelilingi kaki",
	"nyaris beku penuh", "BEKU EPIC PENUH"]
const RARITY_SCALE := {
	"MYTHIC": 1.0, "LEGEND": 0.45, "EPIC": 0.32, "RARE": 0.18,
	"UNCOMMON": 0.0, "COMMON": 0.0,
}
# jumlah cincin kristal maks per rarity (pengganti "shells" Pyroxis)
const RARITY_CRYSTAL_RINGS := {
	"MYTHIC": 3, "LEGEND": 1, "EPIC": 1, "RARE": 0,
	"UNCOMMON": 0, "COMMON": 0,
}

var level: int = 0
var rarity: String = "MYTHIC"
var quality: String = "auto"  # high / auto / medium (ikut mode game)

var _disc: MeshInstance3D
var _disc_mat: StandardMaterial3D
var _crystals: MeshInstance3D
var _crystal_mat: StandardMaterial3D
var _snow: CPUParticles3D
var _fog: CPUParticles3D
var _breath: CPUParticles3D
var _light: OmniLight3D
var _t: float = 0.0
var _breath_t: float = 2.0
var _scale_now: float = 0.0
## posisi mulut relatif node aura, diisi pemanggil bila tahu tulang kepala
var mouth_offset := Vector3(0, 2.6, -2.2)
var facing := Vector3(0, 0, -1)

func _tex(name: String) -> Texture2D:
	var base := (get_script() as Script).resource_path.get_base_dir()
	return load(base + "/textures/" + name)

func _ready() -> void:
	_build()
	apply()

func _particles(tex_name: String, additive: bool, quad_size := 1.0) -> CPUParticles3D:
	var p := CPUParticles3D.new()
	var mat := StandardMaterial3D.new()
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD if additive \
		else BaseMaterial3D.BLEND_MODE_MIX
	mat.albedo_texture = _tex(tex_name)
	mat.vertex_color_use_as_albedo = true
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	var quad := QuadMesh.new()
	quad.size = Vector2(quad_size, quad_size)
	quad.material = mat
	p.mesh = quad
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(p)
	return p

func _build() -> void:
	# 1. retakan frost di tanah (statis, tidak berputar)
	_disc = MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(9.2, 9.2)
	_disc.mesh = plane
	_disc_mat = StandardMaterial3D.new()
	_disc_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_disc_mat.albedo_texture = _tex("frost_ground.png")
	_disc_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_disc.material_override = _disc_mat
	_disc.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_disc.position = Vector3(0, 0.06, 0)
	add_child(_disc)
	# 2. kristal es tumbuh mengelilingi kaki, satu mesh gabungan
	_crystals = MeshInstance3D.new()
	_crystals.mesh = _crystal_mesh()
	_crystal_mat = StandardMaterial3D.new()
	_crystal_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_crystal_mat.albedo_color = Color(0.22, 0.55, 0.95, 0.90)
	_crystal_mat.emission_enabled = true
	_crystal_mat.emission = Color(0.35, 0.70, 1.0)
	_crystal_mat.emission_energy_multiplier = 0.9
	_crystal_mat.roughness = 0.15
	_crystal_mat.metallic = 0.1
	_crystals.material_override = _crystal_mat
	_crystals.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_crystals)
	# 3. salju jatuh lambat mengelilingi tubuh
	_snow = _particles("snowflake.png", true, 0.24)
	_snow.lifetime = 3.4
	_snow.local_coords = false
	_snow.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	_snow.emission_sphere_radius = 3.1
	_snow.direction = Vector3(0, -1, 0)
	_snow.spread = 26.0
	_snow.initial_velocity_min = 0.35
	_snow.initial_velocity_max = 0.8
	_snow.gravity = Vector3(0, -0.55, 0)  # jatuh, lawan bara Pyroxis
	_snow.tangential_accel_min = 0.25
	_snow.tangential_accel_max = 0.6  # goyang pelan, bukan spiral naik
	_snow.scale_amount_min = 0.6
	_snow.scale_amount_max = 1.5
	_snow.color = Color(0.80, 0.92, 1.0, 0.75)
	_snow.position = Vector3(0, 3.6, 0)
	# 4. kabut dingin turun menyebar di tanah
	_fog = _particles("frost_fog.png", false)
	_fog.lifetime = 3.0
	_fog.local_coords = false
	_fog.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	_fog.emission_sphere_radius = 1.9
	_fog.direction = Vector3(0, -0.35, 0)
	_fog.spread = 75.0  # menyebar mendatar ke segala arah
	_fog.initial_velocity_min = 0.5
	_fog.initial_velocity_max = 1.1
	_fog.gravity = Vector3(0, -0.45, 0)  # udara dingin tenggelam
	_fog.radial_accel_min = 0.35
	_fog.radial_accel_max = 0.7  # merambat keluar di tanah
	_fog.scale_amount_min = 1.1
	_fog.scale_amount_max = 2.1
	_fog.color = Color(0.72, 0.86, 1.0, 0.13)
	_fog.position = Vector3(0, 1.5, 0)
	# 5. napas dingin berkala ke depan-bawah
	_breath = _particles("frost_fog.png", false)
	_breath.amount = 12
	_breath.lifetime = 1.15
	_breath.one_shot = true
	_breath.explosiveness = 0.85
	_breath.local_coords = false
	_breath.spread = 15.0
	_breath.initial_velocity_min = 2.2
	_breath.initial_velocity_max = 3.6
	_breath.gravity = Vector3(0, -0.9, 0)  # hembusan dingin jatuh
	_breath.scale_amount_min = 0.35
	_breath.scale_amount_max = 0.8
	_breath.color = Color(0.85, 0.94, 1.0, 0.38)
	_breath.emitting = false
	# 6. cahaya dingin stabil
	_light = OmniLight3D.new()
	_light.light_color = Color(0.55, 0.80, 1.0)
	_light.light_energy = 0.5
	_light.omni_range = 7.5
	_light.omni_attenuation = 1.35
	_light.shadow_enabled = false
	_light.position = Vector3(0, 1.6, 0)
	add_child(_light)

func _crystal_mesh() -> ArrayMesh:
	# 3 cincin kristal (luar/tengah/dalam) digabung satu mesh; cincin
	# ditandai vertex color R = indeks cincin/2 untuk shader-less
	# penyembunyian per level lewat skala node per cincin tidak bisa,
	# jadi level mengatur skala keseluruhan + alpha material.
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rings := [
		{"n": 14, "rx": 3.3, "rz": 2.9, "h": 1.15},
		{"n": 11, "rx": 2.55, "rz": 2.2, "h": 0.8},
		{"n": 8, "rx": 1.85, "rz": 1.6, "h": 0.52},
	]
	for ri in rings.size():
		var ring: Dictionary = rings[ri]
		for i in int(ring.n):
			var frac := fposmod(sin(float(i * 7 + ri * 13) * 78.233) * 43758.5453, 1.0)
			var frac2 := fposmod(sin(float(i * 3 + ri) * 12.9898) * 12543.21, 1.0)
			var a := float(i) / float(ring.n) * TAU + ri * 0.23 + (frac - 0.5) * 0.16
			var base := Vector3(cos(a) * float(ring.rx), 0.0, sin(a) * float(ring.rz))
			var h := float(ring.h) * (0.65 + 0.7 * frac)
			var w := 0.16 + 0.13 * frac2
			# miring keluar menjauhi tubuh, seperti es tumbuh dari tanah
			var tip := base + Vector3(cos(a) * h * 0.38, h, sin(a) * h * 0.38)
			var tangent := Vector3(-sin(a), 0, cos(a))
			var radial := Vector3(cos(a), 0, sin(a))
			var corners := [base + tangent * w, base + radial * w,
				base - tangent * w, base - radial * w]
			for k in 4:
				var c1: Vector3 = corners[k]
				var c2: Vector3 = corners[(k + 1) % 4]
				st.set_color(Color(float(ri) / 2.0, 1, 1, 1))
				st.add_vertex(c1)
				st.add_vertex(c2)
				st.add_vertex(tip)
	st.generate_normals()
	return st.commit()

func set_level(lvl: int) -> void:
	level = clampi(lvl, 0, 7)
	apply()

func set_rarity(r: String) -> void:
	rarity = r
	apply()

func aura_scale() -> float:
	return LEVEL_SCALE[level] * float(RARITY_SCALE.get(rarity, 0.0))

func apply() -> void:
	if _disc == null:
		return
	var s := aura_scale()
	_scale_now = s
	var on := s > 0.0
	visible = on
	if not on:
		return
	var lvl := level
	# tanah membeku: retakan makin luas + pekat, Lv0 hanya samar
	var disc_r := 0.45 + 0.55 * s
	_disc.scale = Vector3(disc_r, 1, disc_r)
	_disc_mat.albedo_color = Color(0.72, 0.86, 1.0, 0.14 + 0.55 * s)
	# kristal tumbuh bertahap: Lv0-1 belum ada, Lv7 penuh
	var rings_on: int = mini([0, 0, 1, 1, 2, 2, 3, 3][lvl],
		int(RARITY_CRYSTAL_RINGS.get(rarity, 0)))
	_crystals.visible = rings_on > 0
	var cs := (0.35 + 0.65 * s) * (0.55 + 0.15 * rings_on)
	_crystals.scale = Vector3(cs, 0.30 + 0.70 * s, cs)
	_crystal_mat.albedo_color.a = 0.45 + 0.45 * s
	_crystal_mat.emission_energy_multiplier = 0.35 + 0.85 * s
	# partikel hemat: salju maks 60, kabut maks 14 (mode auto)
	var snow_base: int = {"high": 80, "auto": 60, "medium": 34}.get(quality, 60)
	_snow.amount = maxi(2, int(round(snow_base *
		[0.08, 0.25, 0.40, 0.55, 0.70, 0.85, 0.93, 1.0][lvl] *
		float(RARITY_SCALE.get(rarity, 0.0)))))
	_snow.emitting = true
	var fog_base: int = {"high": 20, "auto": 14, "medium": 8}.get(quality, 14)
	_fog.amount = maxi(1, int(round(fog_base *
		[0.0, 0.30, 0.45, 0.60, 0.75, 0.85, 0.93, 1.0][lvl] *
		float(RARITY_SCALE.get(rarity, 0.0)))))
	_fog.emitting = lvl >= 1
	_breath.amount = maxi(3, int(round(12.0 * (0.25 + 0.75 * s))))
	_light.visible = lvl >= 2 and quality != "medium"
	_light.light_energy = 0.5 * s

func _process(dt: float) -> void:
	if not visible or _scale_now <= 0.0:
		return
	_t += dt
	# denyut sangat lambat (tanah membeku), bukan kedip api
	var pulse := 0.92 + 0.08 * sin(_t * 0.9)
	_disc_mat.albedo_color.a = (0.14 + 0.55 * _scale_now) * pulse
	if _light.visible:
		_light.light_energy = 0.5 * _scale_now * (0.9 + 0.1 * sin(_t * 0.7))
	# napas dingin berkala, lebih sering saat level tinggi
	_breath_t -= dt
	if _breath_t <= 0.0:
		_breath_t = randf_range(2.6, 4.2) - _scale_now * 1.2
		_breath.position = mouth_offset
		_breath.direction = (facing + Vector3(0, -0.28, 0)).normalized()
		_breath.restart()
