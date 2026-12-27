extends Node3D
## Dragonfall 3D — vertical slice.
## Pyroxis (LEGEND, elemen api) mempertahankan markas dari gelombang zombie.
## Semua aset visual (map, zombie, naga) dibuat di Blender dan dimuat sebagai GLB.
## Engine hanya mengurus gameplay + partikel real-time (aura/semburan/skill).

const DRAGON_NAME := "Pyroxis"
const DRAGON_RARITY := "LEGEND"
const DRAGON_COST := 100
const DRAGON_RANGE := 9.5
const DRAGON_DAMAGE := 22.0
const DRAGON_COOLDOWN := 0.85
const SKILL_COOLDOWN := 12.0
const SKILL_DAMAGE := 110.0
const SKILL_RADIUS := 4.5
const TOTAL_WAVES := 5

const PATH: Array[Vector3] = [
	Vector3(-18, 0, -8), Vector3(-8, 0, -8), Vector3(-8, 0, 4),
	Vector3(6, 0, 4), Vector3(6, 0, -6), Vector3(17.2, 0, -6),
]
const PADS: Array[Vector3] = [
	Vector3(-13, 0, -3), Vector3(-3, 0, -3), Vector3(-13, 0, 8),
	Vector3(1, 0, 9), Vector3(11, 0, 1), Vector3(11, 0, -12),
]

var gold := 260
var lives := 20
var wave := 0
var wave_active := false
var spawn_left := 0
var spawn_timer := 0.0
var game_over := false
var paused_game := false
var speed_mult := 1.0
var skill_cd := 0.0
var skill_targeting := false
var placing := false
var time_alive := 0.0

var camera: Camera3D
var cam_target := Vector3(0, 0, -1)
var cam_dist := 34.0
var dragons: Array = []   # {node, pad, cd, aura, light, base_y}
var zombies: Array = []   # {node, hp, max_hp, speed, wp, reward, bar_fg, bar_bg, phase, dead}
var projectiles: Array = [] # {node, target, speed}
var occupied := {}
var ui := {}
var drag_start := Vector2.ZERO
var dragging := false
var drag_moved := false
var pinch_dist := 0.0
var touches := {}

func _ready() -> void:
	_build_environment()
	_load_map()
	_build_camera()
	_build_ui()
	_update_ui()
	_show_message("Ketuk kartu Pyroxis, lalu ketuk petak batu untuk menempatkannya.")

func _build_environment() -> void:
	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.45, 0.72, 0.92)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.75, 0.82, 0.95)
	env.ambient_light_energy = 0.5
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	we.environment = env
	add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-52, -38, 0)
	sun.light_energy = 1.05
	sun.light_color = Color(1.0, 0.94, 0.82)
	sun.shadow_enabled = true
	add_child(sun)

func _load_map() -> void:
	var scene: PackedScene = load("res://assets/arena-01.glb")
	if scene:
		add_child(scene.instantiate())
	else:
		push_error("arena-01.glb tidak ditemukan")

func _build_camera() -> void:
	camera = Camera3D.new()
	camera.fov = 46.0
	add_child(camera)
	_update_camera()

func _update_camera() -> void:
	var offset := Vector3(0, cam_dist * 0.86, cam_dist * 0.62)
	camera.position = cam_target + offset
	camera.look_at(cam_target, Vector3.UP)

# ---------------------------------------------------------------- UI
func _mk_label(text: String, size: int, color := Color.WHITE) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.65))
	l.add_theme_constant_override("shadow_offset_x", 2)
	l.add_theme_constant_override("shadow_offset_y", 2)
	return l

func _mk_button(text: String, size: int) -> Button:
	var b := Button.new()
	b.text = text
	b.add_theme_font_size_override("font_size", size)
	b.custom_minimum_size = Vector2(150, 64)
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.10, 0.16, 0.22, 0.92)
	sb.corner_radius_top_left = 16
	sb.corner_radius_top_right = 16
	sb.corner_radius_bottom_left = 16
	sb.corner_radius_bottom_right = 16
	sb.border_color = Color(1.0, 0.62, 0.15)
	sb.set_border_width_all(2)
	b.add_theme_stylebox_override("normal", sb)
	var sb2 := sb.duplicate() as StyleBoxFlat
	sb2.bg_color = Color(0.35, 0.16, 0.05, 0.95)
	b.add_theme_stylebox_override("hover", sb2)
	b.add_theme_stylebox_override("pressed", sb2)
	var sb3 := sb.duplicate() as StyleBoxFlat
	sb3.bg_color = Color(0.16, 0.16, 0.16, 0.75)
	sb3.border_color = Color(0.45, 0.45, 0.45)
	b.add_theme_stylebox_override("disabled", sb3)
	b.add_theme_color_override("font_color", Color.WHITE)
	b.add_theme_color_override("font_disabled_color", Color(0.75, 0.75, 0.75))
	return b

func _build_ui() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var top := HBoxContainer.new()
	top.set_anchors_preset(Control.PRESET_TOP_WIDE)
	top.add_theme_constant_override("separation", 28)
	top.offset_left = 18
	top.offset_top = 10
	layer.add_child(top)
	ui.gold = _mk_label("", 30, Color(1, 0.85, 0.3))
	ui.lives = _mk_label("", 30, Color(1, 0.45, 0.45))
	ui.wave = _mk_label("", 30)
	top.add_child(ui.gold)
	top.add_child(ui.lives)
	top.add_child(ui.wave)

	ui.msg = _mk_label("", 24, Color(1, 0.96, 0.8))
	ui.msg.set_anchors_preset(Control.PRESET_CENTER_TOP)
	ui.msg.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	ui.msg.offset_top = 52
	ui.msg.offset_left = -420
	ui.msg.offset_right = 420
	layer.add_child(ui.msg)

	var bottom := HBoxContainer.new()
	bottom.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	bottom.alignment = BoxContainer.ALIGNMENT_CENTER
	bottom.add_theme_constant_override("separation", 16)
	bottom.offset_bottom = -14
	bottom.offset_top = -96
	layer.add_child(bottom)

	ui.card = _mk_button("%s\n%s • %d emas" % [DRAGON_NAME, DRAGON_RARITY, DRAGON_COST], 22)
	ui.card.custom_minimum_size = Vector2(230, 78)
	ui.card.pressed.connect(func() -> void:
		if gold >= DRAGON_COST and not game_over:
			placing = true
			skill_targeting = false
			_show_message("Ketuk petak batu kosong untuk menempatkan %s." % DRAGON_NAME)
		else:
			_show_message("Emas tidak cukup untuk %s." % DRAGON_NAME))
	bottom.add_child(ui.card)

	ui.skill = _mk_button("Meteor Api", 22)
	ui.skill.custom_minimum_size = Vector2(200, 78)
	ui.skill.pressed.connect(func() -> void:
		if skill_cd <= 0.0 and not game_over:
			skill_targeting = true
			placing = false
			_show_message("Ketuk titik di arena untuk menjatuhkan Meteor Api!"))
	bottom.add_child(ui.skill)

	ui.start = _mk_button("▶ Gelombang 1", 22)
	ui.start.custom_minimum_size = Vector2(210, 78)
	ui.start.pressed.connect(_start_wave)
	bottom.add_child(ui.start)

	ui.pause = _mk_button("⏸", 24)
	ui.pause.custom_minimum_size = Vector2(76, 78)
	ui.pause.pressed.connect(func() -> void:
		paused_game = not paused_game
		ui.pause.text = "▶" if paused_game else "⏸")
	bottom.add_child(ui.pause)

	ui.speed = _mk_button("1x", 24)
	ui.speed.custom_minimum_size = Vector2(76, 78)
	ui.speed.pressed.connect(func() -> void:
		speed_mult = 2.0 if speed_mult == 1.0 else 1.0
		ui.speed.text = "2x" if speed_mult == 2.0 else "1x")
	bottom.add_child(ui.speed)

	ui.overlay = PanelContainer.new()
	ui.overlay.set_anchors_preset(Control.PRESET_CENTER)
	ui.overlay.offset_left = -280
	ui.overlay.offset_right = 280
	ui.overlay.offset_top = -150
	ui.overlay.offset_bottom = 150
	ui.overlay.visible = false
	layer.add_child(ui.overlay)
	var vb := VBoxContainer.new()
	vb.alignment = BoxContainer.ALIGNMENT_CENTER
	vb.add_theme_constant_override("separation", 18)
	ui.overlay.add_child(vb)
	ui.overlay_text = _mk_label("", 36)
	ui.overlay_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	ui.overlay_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	vb.add_child(ui.overlay_text)
	var again := _mk_button("Main Lagi", 26)
	again.pressed.connect(func() -> void: get_tree().reload_current_scene())
	vb.add_child(again)

func _show_message(t: String) -> void:
	ui.msg.text = t

func _update_ui() -> void:
	ui.gold.text = "🪙 %d" % gold
	ui.lives.text = "❤ %d" % lives
	ui.wave.text = "Gelombang %d/%d" % [wave, TOTAL_WAVES]
	ui.card.disabled = gold < DRAGON_COST or game_over
	if skill_cd > 0.0:
		ui.skill.text = "Meteor Api\n%.0f dtk" % ceil(skill_cd)
		ui.skill.disabled = true
	else:
		ui.skill.text = "Meteor Api\nSIAP"
		ui.skill.disabled = game_over
	if wave_active:
		ui.start.text = "Zombie: %d" % (spawn_left + zombies.size())
		ui.start.disabled = true
	elif wave >= TOTAL_WAVES:
		ui.start.text = "Selesai"
		ui.start.disabled = true
	else:
		ui.start.text = "▶ Gelombang %d" % (wave + 1)
		ui.start.disabled = game_over

# ---------------------------------------------------------------- gameplay
func _start_wave() -> void:
	if wave_active or game_over or wave >= TOTAL_WAVES:
		return
	wave += 1
	wave_active = true
	spawn_left = 5 + wave * 3
	spawn_timer = 0.0
	_show_message("Gelombang %d datang dari portal!" % wave)
	_update_ui()

func _spawn_zombie() -> void:
	var scene: PackedScene = load("res://assets/zombie-01.glb")
	var node: Node3D = scene.instantiate() if scene else Node3D.new()
	node.position = PATH[0]
	add_child(node)
	# animasi jalan Blender terbawa GLB
	var ap := node.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if ap and ap.has_animation("Walk"):
		ap.get_animation("Walk").loop_mode = Animation.LOOP_LINEAR
		ap.play("Walk")
	var hp := 55.0 + wave * 38.0
	# bilah darah melayang
	var bg := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(1.1, 0.14)
	bg.mesh = q
	var mb := StandardMaterial3D.new()
	mb.albedo_color = Color(0.12, 0.12, 0.12, 0.8)
	mb.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mb.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	bg.material_override = mb
	bg.position = Vector3(0, 2.25, 0)
	node.add_child(bg)
	var fg := MeshInstance3D.new()
	var q2 := QuadMesh.new()
	q2.size = Vector2(1.04, 0.09)
	fg.mesh = q2
	var mf := StandardMaterial3D.new()
	mf.albedo_color = Color(0.35, 0.95, 0.35)
	mf.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mf.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	fg.material_override = mf
	fg.position = Vector3(0, 2.25, 0.01)
	node.add_child(fg)
	zombies.append({
		"node": node, "hp": hp, "max_hp": hp,
		"speed": 1.55 + wave * 0.14, "wp": 1,
		"reward": 12 + wave * 2, "bar_fg": fg,
		"phase": randf() * TAU, "dead": false, "flash": 0.0,
	})

func _place_dragon(pad_idx: int) -> void:
	if occupied.has(pad_idx) or gold < DRAGON_COST:
		_show_message("Petak itu sudah terisi." if occupied.has(pad_idx) else "Emas tidak cukup.")
		return
	gold -= DRAGON_COST
	occupied[pad_idx] = true
	placing = false
	var scene: PackedScene = load("res://assets/pyroxis.glb")
	var node: Node3D = scene.instantiate()
	node.position = PADS[pad_idx] + Vector3(0, 0.35, 0)
	node.scale = Vector3.ONE * 0.5
	node.rotation.y = PI * 0.75
	add_child(node)
	_fix_pyroxis_materials(node)
	# animasi idle Blender bila terbawa GLB
	var ap := node.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if ap and ap.get_animation_list().size() > 0:
		var anim := ap.get_animation_list()[0]
		ap.get_animation(anim).loop_mode = Animation.LOOP_LINEAR
		ap.play(anim)
	# aura api partikel engine (patokan aura Blender Pyroxis)
	var aura := CPUParticles3D.new()
	aura.amount = 90
	aura.lifetime = 1.15
	aura.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	aura.emission_sphere_radius = 1.25
	aura.direction = Vector3(0, 1, 0)
	aura.spread = 32.0
	aura.initial_velocity_min = 0.9
	aura.initial_velocity_max = 1.9
	aura.gravity = Vector3(0, 0.7, 0)
	aura.scale_amount_min = 0.05
	aura.scale_amount_max = 0.13
	aura.color = Color(1.0, 0.45, 0.08, 0.85)
	aura.position = PADS[pad_idx] + Vector3(0, 0.8, 0)
	add_child(aura)
	var light := OmniLight3D.new()
	light.light_color = Color(1.0, 0.5, 0.15)
	light.light_energy = 1.1
	light.omni_range = 6.5
	light.position = PADS[pad_idx] + Vector3(0, 2.2, 0)
	add_child(light)
	dragons.append({"node": node, "pad": pad_idx, "cd": 0.0, "light": light,
		"base_y": node.position.y, "phase": randf() * TAU})
	_show_message("%s %s menjaga petak itu! Mulai gelombang bila siap." % [DRAGON_NAME, DRAGON_RARITY])
	_update_ui()


func _fix_pyroxis_materials(node: Node) -> void:
	# Shader prosedural Blender (BodyRed/BellyCream/WingMembrane) tidak terbawa
	# GLB sehingga warnanya putih; pasang warna dasar sesuai patokan Blender.
	var colors := {
		"BodyRed": Color(0.72, 0.15, 0.04),
		"BellyCream": Color(0.96, 0.84, 0.58),
		"WingMembrane": Color(0.88, 0.34, 0.10),
		"BodyDark": Color(0.45, 0.08, 0.05),
		"SpikeMaroon": Color(0.30, 0.05, 0.08),
	}
	var stack: Array = [node]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		for c in n.get_children():
			stack.append(c)
		if n is MeshInstance3D:
			var mi := n as MeshInstance3D
			for s in mi.get_surface_override_material_count():
				var mat := mi.get_active_material(s)
				if mat and colors.has(mat.resource_name):
					var dup := mat.duplicate() as StandardMaterial3D
					if dup:
						dup.albedo_color = colors[mat.resource_name]
						mi.set_surface_override_material(s, dup)

func _cast_skill(point: Vector3) -> void:
	skill_targeting = false
	skill_cd = SKILL_COOLDOWN
	# meteor jatuh + ledakan partikel
	var meteor := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = 0.55
	sm.height = 1.1
	meteor.mesh = sm
	var mm := StandardMaterial3D.new()
	mm.albedo_color = Color(1, 0.4, 0.05)
	mm.emission_enabled = true
	mm.emission = Color(1, 0.35, 0.02)
	mm.emission_energy_multiplier = 3.0
	meteor.material_override = mm
	meteor.position = point + Vector3(-6, 13, -4)
	add_child(meteor)
	var trail := CPUParticles3D.new()
	trail.amount = 70
	trail.lifetime = 0.55
	trail.direction = Vector3(0.45, 1, 0.3)
	trail.spread = 18.0
	trail.initial_velocity_min = 2.0
	trail.initial_velocity_max = 4.0
	trail.scale_amount_min = 0.08
	trail.scale_amount_max = 0.2
	trail.color = Color(1, 0.5, 0.1, 0.9)
	meteor.add_child(trail)
	projectiles.append({"node": meteor, "target_pos": point, "speed": 26.0, "skill": true})
	_update_ui()

func _explode(point: Vector3) -> void:
	var boom := CPUParticles3D.new()
	boom.amount = 160
	boom.lifetime = 0.9
	boom.one_shot = true
	boom.explosiveness = 0.92
	boom.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	boom.emission_sphere_radius = 0.6
	boom.direction = Vector3(0, 1, 0)
	boom.spread = 180.0
	boom.initial_velocity_min = 3.5
	boom.initial_velocity_max = 8.0
	boom.gravity = Vector3(0, -5, 0)
	boom.scale_amount_min = 0.09
	boom.scale_amount_max = 0.24
	boom.color = Color(1, 0.48, 0.08)
	boom.position = point + Vector3(0, 0.7, 0)
	add_child(boom)
	boom.emitting = true
	var light := OmniLight3D.new()
	light.light_color = Color(1, 0.45, 0.1)
	light.light_energy = 3.2
	light.omni_range = 11.0
	light.position = point + Vector3(0, 2.0, 0)
	add_child(light)
	var tw := create_tween()
	tw.tween_property(light, "light_energy", 0.0, 0.55)
	tw.tween_callback(light.queue_free)
	get_tree().create_timer(1.4).timeout.connect(boom.queue_free)
	for z in zombies:
		if not z.dead and z.node.position.distance_to(point) <= SKILL_RADIUS:
			_damage_zombie(z, SKILL_DAMAGE)

func _damage_zombie(z: Dictionary, dmg: float) -> void:
	if z.dead:
		return
	z.hp -= dmg
	z.flash = 0.12
	var ratio: float = clamp(z.hp / z.max_hp, 0.0, 1.0)
	z.bar_fg.scale.x = max(ratio, 0.001)
	(z.bar_fg.material_override as StandardMaterial3D).albedo_color = \
		Color(0.95, 0.3, 0.2) if ratio < 0.35 else Color(0.35, 0.95, 0.35)
	if z.hp <= 0.0:
		z.dead = true
		gold += int(z.reward)
		_death_puff(z.node.position)
		z.node.queue_free()
		_update_ui()

func _death_puff(pos: Vector3) -> void:
	var p := CPUParticles3D.new()
	p.amount = 36
	p.lifetime = 0.7
	p.one_shot = true
	p.explosiveness = 0.9
	p.direction = Vector3(0, 1, 0)
	p.spread = 70.0
	p.initial_velocity_min = 1.5
	p.initial_velocity_max = 3.5
	p.gravity = Vector3(0, -3, 0)
	p.scale_amount_min = 0.07
	p.scale_amount_max = 0.16
	p.color = Color(0.55, 0.85, 0.4, 0.9)
	p.position = pos + Vector3(0, 1.0, 0)
	add_child(p)
	p.emitting = true
	get_tree().create_timer(1.1).timeout.connect(p.queue_free)

func _fire_at(d: Dictionary, z: Dictionary) -> void:
	var ball := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = 0.22
	sm.height = 0.44
	ball.mesh = sm
	var mm := StandardMaterial3D.new()
	mm.albedo_color = Color(1, 0.45, 0.05)
	mm.emission_enabled = true
	mm.emission = Color(1, 0.38, 0.02)
	mm.emission_energy_multiplier = 3.5
	ball.material_override = mm
	ball.position = d.node.position + Vector3(0, 1.55, 0)
	add_child(ball)
	var trail := CPUParticles3D.new()
	trail.amount = 42
	trail.lifetime = 0.4
	trail.spread = 24.0
	trail.initial_velocity_min = 0.6
	trail.initial_velocity_max = 1.6
	trail.scale_amount_min = 0.06
	trail.scale_amount_max = 0.15
	trail.color = Color(1, 0.52, 0.1, 0.9)
	ball.add_child(trail)
	projectiles.append({"node": ball, "target": z, "speed": 17.0, "skill": false})

func _end_game(won: bool) -> void:
	game_over = true
	ui.overlay.visible = true
	ui.overlay_text.text = ("🏆 MENANG!\n%s %s menjaga markas sampai gelombang terakhir." % [DRAGON_NAME, DRAGON_RARITY]) \
		if won else "💀 MARKAS JATUH\nZombie menembus pertahanan %s." % DRAGON_NAME
	_update_ui()

func _process(delta: float) -> void:
	if paused_game or game_over:
		return
	var dt := delta * speed_mult
	time_alive += dt
	if skill_cd > 0.0:
		skill_cd = max(skill_cd - dt, 0.0)
		_update_ui()
	# spawn gelombang
	if wave_active and spawn_left > 0:
		spawn_timer -= dt
		if spawn_timer <= 0.0:
			_spawn_zombie()
			spawn_left -= 1
			spawn_timer = 1.25
			_update_ui()
	# zombie jalan di jalur + animasi prosedural
	for z in zombies:
		if z.dead:
			continue
		var node: Node3D = z.node
		var target: Vector3 = PATH[z.wp]
		var to := target - node.position
		to.y = 0
		if to.length() < 0.25:
			z.wp += 1
			if z.wp >= PATH.size():
				z.dead = true
				lives -= 1
				node.queue_free()
				_show_message("Zombie masuk markas! Nyawa tersisa %d." % lives)
				_update_ui()
				if lives <= 0:
					_end_game(false)
				continue
		else:
			var dir := to.normalized()
			node.position += dir * z.speed * dt
			node.rotation.y = lerp_angle(node.rotation.y, atan2(dir.x, dir.z), dt * 6.0)
		var t: float = time_alive * 7.0 + float(z.phase)
		node.position.y = abs(sin(t)) * 0.04
		node.rotation.z = sin(t) * 0.03
	zombies = zombies.filter(func(z): return not z.dead)
	# naga: target zombie terdepan dalam jangkauan
	for d in dragons:
		d.cd -= dt
		d.node.position.y = d.base_y + sin(time_alive * 1.7 + d.phase) * 0.05
		d.light.light_energy = 1.0 + sin(time_alive * 9.0 + d.phase) * 0.22
		var best: Dictionary = {}
		var best_prog := -1.0
		for z in zombies:
			var dist: float = d.node.position.distance_to(z.node.position)
			if dist <= DRAGON_RANGE:
				var prog: float = z.wp * 100.0 - z.node.position.distance_to(PATH[z.wp])
				if prog > best_prog:
					best_prog = prog
					best = z
		if not best.is_empty():
			var dir: Vector3 = best.node.position - d.node.position
			d.node.rotation.y = lerp_angle(d.node.rotation.y, atan2(dir.x, dir.z), dt * 5.0)
			if d.cd <= 0.0:
				d.cd = DRAGON_COOLDOWN
				_fire_at(d, best)
	# proyektil
	var keep: Array = []
	for p in projectiles:
		var node: Node3D = p.node
		var dest: Vector3
		if p.skill:
			dest = p.target_pos + Vector3(0, 0.4, 0)
		else:
			if p.target.dead or not is_instance_valid(p.target.node):
				node.queue_free()
				continue
			dest = p.target.node.position + Vector3(0, 1.05, 0)
		var to := dest - node.position
		if to.length() <= p.speed * dt + 0.18:
			if p.skill:
				_explode(p.target_pos)
			else:
				_damage_zombie(p.target, DRAGON_DAMAGE)
				_death_puff(dest)
			node.queue_free()
		else:
			node.position += to.normalized() * p.speed * dt
			keep.append(p)
	projectiles = keep
	# gelombang selesai?
	if wave_active and spawn_left == 0 and zombies.is_empty() and not game_over:
		wave_active = false
		var bonus := 40 + wave * 10
		gold += bonus
		if wave >= TOTAL_WAVES:
			_end_game(true)
		else:
			_show_message("Gelombang %d bersih! Bonus %d emas. Tempatkan %s lagi atau lanjut." % [wave, bonus, DRAGON_NAME])
		_update_ui()

# ---------------------------------------------------------------- input sentuh
func _ground_point(screen_pos: Vector2) -> Vector3:
	var from := camera.project_ray_origin(screen_pos)
	var dir := camera.project_ray_normal(screen_pos)
	if abs(dir.y) < 0.0001:
		return Vector3(999, 0, 999)
	var t := -from.y / dir.y
	return from + dir * t

func _tap(screen_pos: Vector2) -> void:
	if game_over:
		return
	var point := _ground_point(screen_pos)
	if skill_targeting:
		point.x = clamp(point.x, -19.0, 19.0)
		point.z = clamp(point.z, -13.0, 13.0)
		point.y = 0
		_cast_skill(point)
		return
	if placing:
		var best := -1
		var best_d := 2.6
		for i in PADS.size():
			var dist := Vector2(point.x, point.z).distance_to(Vector2(PADS[i].x, PADS[i].z))
			if dist < best_d:
				best_d = dist
				best = i
		if best >= 0:
			_place_dragon(best)
		else:
			_show_message("Ketuk tepat di petak batu lingkaran.")
		return
	# ketuk petak kosong langsung juga menempatkan bila emas cukup
	for i in PADS.size():
		if not occupied.has(i) and Vector2(point.x, point.z).distance_to(Vector2(PADS[i].x, PADS[i].z)) < 2.2:
			if gold >= DRAGON_COST:
				_place_dragon(i)
			else:
				_show_message("Emas tidak cukup. Kalahkan zombie untuk emas.")
			return

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		var e := event as InputEventScreenTouch
		if e.pressed:
			touches[e.index] = e.position
			if touches.size() == 1:
				dragging = true
				drag_moved = false
				drag_start = e.position
			elif touches.size() == 2:
				var pts := touches.values()
				pinch_dist = pts[0].distance_to(pts[1])
		else:
			touches.erase(e.index)
			if dragging and not drag_moved and touches.is_empty():
				_tap(e.position)
			dragging = false
	elif event is InputEventScreenDrag:
		var e := event as InputEventScreenDrag
		touches[e.index] = e.position
		if touches.size() == 2:
			var pts := touches.values()
			var nd: float = pts[0].distance_to(pts[1])
			if pinch_dist > 0.0:
				cam_dist = clamp(cam_dist * pinch_dist / max(nd, 1.0), 24.0, 52.0)
				_update_camera()
			pinch_dist = nd
			drag_moved = true
		elif dragging:
			if e.position.distance_to(drag_start) > 14.0:
				drag_moved = true
			if drag_moved:
				var scale := cam_dist / 900.0
				cam_target.x = clamp(cam_target.x - e.relative.x * scale, -12.0, 12.0)
				cam_target.z = clamp(cam_target.z - e.relative.y * scale, -9.0, 9.0)
				_update_camera()
	elif event is InputEventMouseButton:
		var e := event as InputEventMouseButton
		if e.button_index == MOUSE_BUTTON_WHEEL_UP and e.pressed:
			cam_dist = clamp(cam_dist - 2.5, 24.0, 52.0)
			_update_camera()
		elif e.button_index == MOUSE_BUTTON_WHEEL_DOWN and e.pressed:
			cam_dist = clamp(cam_dist + 2.5, 24.0, 52.0)
			_update_camera()
		elif e.button_index == MOUSE_BUTTON_LEFT:
			if e.pressed:
				dragging = true
				drag_moved = false
				drag_start = e.position
			else:
				if dragging and not drag_moved:
					_tap(e.position)
				dragging = false
	elif event is InputEventMouseMotion and dragging:
		var e := event as InputEventMouseMotion
		if e.position.distance_to(drag_start) > 14.0:
			drag_moved = true
		if drag_moved:
			var scale := cam_dist / 900.0
			cam_target.x = clamp(cam_target.x - e.relative.x * scale, -12.0, 12.0)
			cam_target.z = clamp(cam_target.z - e.relative.y * scale, -9.0, 9.0)
			_update_camera()
