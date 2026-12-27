extends SceneTree
## Uji otomatis gameplay headless: tempatkan Pyroxis, jalankan gelombang,
## pakai skill, buktikan menang/kalah bisa tercapai tanpa error.

func _initialize() -> void:
	Engine.time_scale = 30.0
	var main = load("res://main.tscn").instantiate()
	root.add_child(main)
	await process_frame
	await process_frame
	print("AUTOTEST mulai gold=", main.gold, " lives=", main.lives)
	main._place_dragon(1)
	main._place_dragon(4)
	print("AUTOTEST naga terpasang=", main.dragons.size(), " gold=", main.gold)
	assert(main.dragons.size() == 2)
	var guard := 0
	while not main.game_over and guard < 400:
		guard += 1
		if not main.wave_active and main.wave < main.TOTAL_WAVES:
			# tambah naga bila emas cukup dan petak kosong
			for i in main.PADS.size():
				if not main.occupied.has(i) and main.gold >= main.DRAGON_COST:
					main._place_dragon(i)
					break
			main._start_wave()
			print("AUTOTEST gelombang ", main.wave, " naga=", main.dragons.size(), " gold=", main.gold, " lives=", main.lives)
		if main.skill_cd <= 0.0 and main.zombies.size() >= 3:
			main._cast_skill(main.zombies[0].node.position)
			print("AUTOTEST skill Meteor Api dipakai")
		await create_timer(0.5).timeout
	print("AUTOTEST selesai game_over=", main.game_over, " wave=", main.wave,
		" lives=", main.lives, " gold=", main.gold, " naga=", main.dragons.size())
	if main.game_over:
		print("AUTOTEST LULUS: akhir permainan tercapai (menang bila lives>0)")
		quit(0)
	else:
		print("AUTOTEST GAGAL: permainan tidak selesai")
		quit(1)
