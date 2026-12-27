extends SceneTree

func _initialize() -> void:
	Engine.time_scale = 3.0
	var main = load("res://main.tscn").instantiate()
	root.add_child(main)
	await process_frame
	await process_frame
	main._place_dragon(1)
	main._place_dragon(4)
	main._start_wave()
	await create_timer(6.0).timeout
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	img.save_png(OS.get_cmdline_user_args()[0] if OS.get_cmdline_user_args().size() > 0 else "/tmp/dragonfall-shot.png")
	print("SCREENSHOT tersimpan ", img.get_size())
	quit(0)
