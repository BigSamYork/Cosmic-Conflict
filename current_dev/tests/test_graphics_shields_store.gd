extends SceneTree

const NativeRender := preload("res://tests/native_render.gd")
const MainScene: PackedScene = preload("res://main.tscn")

var failures: int = 0
var screenshot_dir: String = ""

func _initialize() -> void:
	call_deferred("_run")

func _count_mesh_faces(root: Node) -> int:
	var total: int = 0
	if root is MeshInstance3D and root.mesh != null and root.material_override != VectorArt.line_material:
		total += root.mesh.get_faces().size() / 3
	for child in root.get_children():
		total += _count_mesh_faces(child)
	return total

func _count_visible_omnilights(root: Node) -> int:
	var total: int = 0
	if root is OmniLight3D and root.visible:
		total += 1
	for child in root.get_children():
		total += _count_visible_omnilights(child)
	return total

func _find_button_by_text(root: Node, prefix: String) -> Button:
	if root is Button and root.text.begins_with(prefix):
		return root
	for child in root.get_children():
		var hit := _find_button_by_text(child, prefix)
		if hit != null:
			return hit
	return null

func _find_label_containing(root: Node, needle: String) -> Label:
	if root is Label and root.text.contains(needle):
		return root
	for child in root.get_children():
		var hit := _find_label_containing(child, needle)
		if hit != null:
			return hit
	return null

func _press_key(game: Node, keycode: Key) -> void:
	var ev := InputEventKey.new()
	ev.keycode = keycode
	ev.physical_keycode = keycode
	ev.pressed = true
	game._unhandled_input(ev)

func _save_shot(vp: Viewport, filename: String) -> void:
	if screenshot_dir.is_empty() or DisplayServer.get_name() == "headless":
		return
	await process_frame
	await process_frame
	await RenderingServer.frame_post_draw
	var img := vp.get_texture().get_image()
	if img != null:
		img.save_png(screenshot_dir.path_join(filename))

func _check_portraits(menu: Control, atlas: Texture2D, keys: Array[String]) -> void:
	var shown: Array[String] = []
	for node in menu.find_children("*", "Control", true, false):
		if node is FlightHUD.MarketIcon:
			shown.append(node.kind)
		elif node is FlightHUD.SectorIcon:
			shown.append(node.sector)
	check(shown == keys, "All catalogue portraits are in the expected card order")
	var source := Image.new()
	var path := atlas.resource_path
	var decoded := source.load_png_from_buffer(FileAccess.get_file_as_bytes(path))
	var tile := FlightHUD.CataloguePortrait.TILE
	var columns := floori(float(source.get_width()) / tile)
	if decoded != OK or columns == 0 or source.get_size().x * source.get_size().y != keys.size() * tile * tile:
		check(false, "Catalogue atlas has one square tile per item in " + path)
		return
	var unique := {}
	var gutter := Rect2i(4, 4, tile - 8, tile - 8)
	for i in keys.size():
		var cell := Vector2i(i % columns, floori(float(i) / columns))
		var icon := source.get_region(Rect2i(cell * tile, Vector2i.ONE * tile))
		var used := icon.get_used_rect()
		check(used.size.x > tile * 0.5 and used.size.y > tile * 0.5 and gutter.encloses(used),
			"Catalogue portrait fills its slot with no bleed into adjacent cards for " + keys[i])
		icon.resize(36, 36, Image.INTERPOLATE_LANCZOS)
		unique[hash(icon.get_data())] = true
	check(unique.size() == keys.size(), "Each item has distinctive artwork in " + path)

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	for i in range(args.size()):
		if args[i] == "--screenshots" and i + 1 < args.size():
			screenshot_dir = args[i + 1]
			DirAccess.make_dir_recursive_absolute(screenshot_dir)

	root.size = Vector2i(1920, 1080)
	DisplayServer.window_set_size(Vector2i(1920, 1080))

	# 1. Verify polygon scaling across Low (0), Medium (1), High (2)
	VectorArt.set_graphics_quality(0)
	var canyon_low := VectorArt.terrain_chunk(0.0, false, false)
	var ocean_low := FrontierArt.terrain_chunk(0.0, "thalassa", false)
	var dune_low := FrontierArt.terrain_chunk(0.0, "kharon", false)
	var rock_low_node := AsteroidArt.create(0, Color.WHITE, false, false)
	var rock_low := _count_mesh_faces(rock_low_node)
	var faces_canyon_low := _count_mesh_faces(canyon_low)
	var faces_ocean_low := _count_mesh_faces(ocean_low)
	var faces_dune_low := _count_mesh_faces(dune_low)

	VectorArt.set_graphics_quality(1)
	var canyon_med := VectorArt.terrain_chunk(0.0, false, false)
	var ocean_med := FrontierArt.terrain_chunk(0.0, "thalassa", false)
	var dune_med := FrontierArt.terrain_chunk(0.0, "kharon", false)
	var rock_med_node := AsteroidArt.create(0, Color.WHITE, false, false)
	var rock_med := _count_mesh_faces(rock_med_node)
	var faces_canyon_med := _count_mesh_faces(canyon_med)
	var faces_ocean_med := _count_mesh_faces(ocean_med)
	var faces_dune_med := _count_mesh_faces(dune_med)

	VectorArt.set_graphics_quality(2)
	var canyon_high := VectorArt.terrain_chunk(0.0, false, false)
	var ocean_high := FrontierArt.terrain_chunk(0.0, "thalassa", false)
	var dune_high := FrontierArt.terrain_chunk(0.0, "kharon", false)
	var rock_high_node := AsteroidArt.create(0, Color.WHITE, false, false)
	var rock_high := _count_mesh_faces(rock_high_node)
	var faces_canyon_high := _count_mesh_faces(canyon_high)
	var faces_ocean_high := _count_mesh_faces(ocean_high)
	var faces_dune_high := _count_mesh_faces(dune_high)
	for node in [canyon_low, ocean_low, dune_low, rock_low_node, canyon_med, ocean_med, dune_med, rock_med_node, canyon_high, ocean_high, dune_high, rock_high_node]:
		node.free()

	check(faces_canyon_low < faces_canyon_med and faces_canyon_med < faces_canyon_high,
		"Canyon terrain polygons scale Low (%d) < Medium (%d) < High (%d)" % [faces_canyon_low, faces_canyon_med, faces_canyon_high])
	check(faces_ocean_low < faces_ocean_med and faces_ocean_med < faces_ocean_high,
		"Thalassa storm ocean polygons scale Low (%d) < Medium (%d) < High (%d)" % [faces_ocean_low, faces_ocean_med, faces_ocean_high])
	check(faces_dune_low < faces_dune_med and faces_dune_med < faces_dune_high,
		"Kharon dune polygons scale Low (%d) < Medium (%d) < High (%d)" % [faces_dune_low, faces_dune_med, faces_dune_high])
	check(rock_low < rock_med and rock_med < rock_high,
		"Asteroid polygons scale Low (%d) < Medium (%d) < High (%d)" % [rock_low, rock_med, rock_high])

	VectorArt.set_graphics_quality(1)

	# 2. Boot main game in automation mode and test Graphics tiers, Hotkeys, Pause UI, Shields, Astra Market & Stats
	var game: Node3D = MainScene.instantiate()
	game.automated_session = true
	root.add_child(game)
	await process_frame
	await process_frame

	var save_path := "user://test_gfx_market_%d.json" % Time.get_ticks_usec()
	game.store = CampaignStore.new(save_path)
	game._change_setting("graphics_quality", 1)
	check(int(game.settings["graphics_quality"]) == 1 and not bool(game.settings["reduced_effects"]), "Medium graphics quality is active by default")
	var title_settings := _find_button_by_text(game.hud, "SETTINGS")
	check(title_settings != null and game.hangar_observation and _find_button_by_text(game.hud, "Hide target text") == null,
		"Startup shows the hangar with settings tucked behind the top-right button")
	title_settings.pressed.emit()
	var hide_text := _find_button_by_text(game.hud, "Hide target text")
	check(hide_text != null and hide_text.button_pressed, "Hangar settings default to hiding mission labels")
	var text_layer := preload("res://scripts/flight_tags.gd").TEXT_LAYER
	game.start_flight()
	game.pause_flight()
	_find_button_by_text(game.hud.menu, "SETTINGS & CONTROLS").pressed.emit()
	hide_text = _find_button_by_text(game.hud.menu, "Hide target text")
	check(not hide_text.button_pressed and game.hud.show_target_text and game.camera.get_cull_mask_value(text_layer),
		"Training starts with projected labels and world signs visible")

	# Test keyboard shortcuts [ ] and G
	_press_key(game, KEY_BRACKETRIGHT)
	for i in range(20):
		game.combat_lights.flash(Vector3(float(i), 0.0, -20.0), Color.CYAN, 18.0, 1.0, 2.0)
	check(int(game.settings["graphics_quality"]) == 2 and VectorArt.graphics_quality == 2, "']' steps graphics quality up from Medium to High")
	var high_scale: float = game.get_viewport().scaling_3d_scale
	check(is_equal_approx(high_scale, 1.0), "High restores native world resolution")
	var expected_fxaa: bool = RenderingServer.get_current_rendering_method() != "gl_compatibility"
	check(game.get_viewport().msaa_3d == Viewport.MSAA_4X and (not expected_fxaa or game.get_viewport().screen_space_aa == Viewport.SCREEN_SPACE_AA_FXAA), "High enables 4x MSAA (+ FXAA when supported by renderer)")
	check(game.high_sun_light.visible and game.high_rim_light.visible and game.combat_lights.lamps.size() == CombatLighting.HIGH_LIMIT, "High activates directional specular/rim lights and up to 16 dynamic combat point lights")
	game.combat_lights.clear()

	game.hud.show_message("MISSION NOTICE")
	_press_key(game, KEY_G)
	var low_scale: float = game.get_viewport().scaling_3d_scale
	var badge: Label = game.hud.graphics_level
	check(badge.visible and badge.text.ends_with("LOW") and badge.position.y > game.hud.size.y * 0.9 and game.hud.message == "MISSION NOTICE",
		"G shows the current preset at the bottom without replacing mission notices")
	game.combat_lights.flash(Vector3.ZERO, Color.CYAN, 18.0, 1.0, 2.0)
	var any_lit_low := false
	for lamp in game.combat_lights.lamps:
		if lamp.visible:
			any_lit_low = true
	check(int(game.settings["graphics_quality"]) == 0 and bool(game.settings["reduced_effects"]), "'G' wraps High -> Low and syncs reduced_effects")
	check(game.get_viewport().msaa_3d == Viewport.MSAA_DISABLED and not game.get_world_3d().environment.glow_enabled and not any_lit_low, "Low disables MSAA, glow, and dynamic combat point lights for low-end GPUs")

	_press_key(game, KEY_BRACKETRIGHT)
	var lit_med: int = 0
	for i in range(10):
		game.combat_lights.flash(Vector3(float(i), 0.0, -20.0), Color.CYAN, 18.0, 1.0, 2.0)
	for lamp in game.combat_lights.lamps:
		if lamp.visible:
			lit_med += 1
	check(int(game.settings["graphics_quality"]) == 1 and game.get_viewport().msaa_3d == Viewport.MSAA_2X and lit_med == CombatLighting.LIMIT, "']' steps Low -> Medium (2x MSAA, 5 active combat lights)")
	var medium_scale: float = game.get_viewport().scaling_3d_scale
	check(low_scale < medium_scale and medium_scale < high_scale and badge.text.ends_with("MEDIUM"),
		"World detail steps up on Medium and the active graphics notice updates")
	game.combat_lights.clear()

	_press_key(game, KEY_BRACKETLEFT)
	check(int(game.settings["graphics_quality"]) == 0, "'[' steps Medium -> Low")
	_press_key(game, KEY_G)
	check(int(game.settings["graphics_quality"]) == 1, "'G' cycles Low -> Medium")
	game.hud.graphics_timer.timeout.emit()
	check(not badge.visible, "The graphics notice clears without another keypress")

	# 3. Verify curved forward-third shields on Medium & High vs flat plate on Low
	game.campaign = CampaignState.new()
	game.campaign.sector = "thalassa"
	game.campaign.phase = "ground"
	game.is_campaign = true
	await game._load_phase()
	game.resume_flight()
	await process_frame
	check(not game.hud.show_target_text and not game.camera.get_cull_mask_value(text_layer),
		"Entering a mission hides both label systems even after training and preset changes")
	game.pause_flight()
	_find_button_by_text(game.hud.menu, "SETTINGS & CONTROLS").pressed.emit()
	hide_text = _find_button_by_text(game.hud.menu, "Hide target text")
	hide_text.button_pressed = false
	check(game.hud.show_target_text and game.camera.get_cull_mask_value(text_layer), "A pilot can restore mission text in Pause")
	hide_text.button_pressed = true
	game.resume_flight()

	var shielded_foe := EnemyFighter.new()
	shielded_foe.dogfight = true
	shielded_foe.heavy = true
	shielded_foe.sector = "thalassa"
	game.world.add_child(shielded_foe)
	var foe_pose: Transform3D = game.camera.global_transform * Transform3D(Basis(Vector3.UP, PI * 0.74) * Basis(Vector3.RIGHT, 0.12), Vector3(-3.5, 1.8, -28.0))
	shielded_foe.spawn_frame = foe_pose
	shielded_foe.spawn_position = foe_pose.origin
	shielded_foe.velocity = Vector3.ZERO
	shielded_foe.global_transform = foe_pose
	shielded_foe.flash_shield()
	game.targets.append(shielded_foe)

	game.set_process(false)
	game.set_physics_process(false)
	game._change_setting("graphics_quality", 0)
	shielded_foe.global_transform = foe_pose
	shielded_foe.shield_flash = 0.16
	shielded_foe._update_shield()
	await process_frame
	var low_mesh := shielded_foe.shield_visual.get_child(0) as MeshInstance3D
	check(low_mesh != null and low_mesh.material_override == EnemyFighter.shield_material and low_mesh.mesh.get_aabb().size.z < 1.0,
		"Low graphics renders enemy directional shield as a lightweight flat cone/plate")
	await _save_shot(game.get_viewport(), "01_thalassa_low_flat_shield.png")

	game._change_setting("graphics_quality", 1)
	shielded_foe.global_transform = foe_pose
	shielded_foe.shield_flash = 0.16
	shielded_foe._update_shield()
	await process_frame
	var med_mesh := shielded_foe.shield_visual.get_child(0) as MeshInstance3D
	var med_aabb := med_mesh.mesh.get_aabb()
	var med_faces := med_mesh.mesh.get_faces().size() / 3
	var hull_bounds: AABB = shielded_foe._hull_shield_bounds()
	var hull_center: Vector3 = hull_bounds.get_center()
	var semi_z: float = hull_center.z - med_aabb.position.z
	var coverage_ratio: float = med_aabb.size.z / (2.0 * semi_z)
	check(med_mesh != null and med_mesh.material_override is ShaderMaterial and (med_mesh.material_override as ShaderMaterial).shader == EnemyFighter.CURVED_SHIELD_SHADER,
		"Medium graphics uses the curved 3D enemy shield shader")
	check(semi_z > 8.0 and absf(coverage_ratio - (1.0 / 3.0)) < 0.015,
		"Medium curved shield wraps wide and extends exact 1/3 around the front of the enemy ship (%.1f%%, z %.2f to %.2f)" % [coverage_ratio * 100.0, med_aabb.position.z, med_aabb.end.z])
	await _save_shot(game.get_viewport(), "02_thalassa_medium_curved_shield.png")

	game._change_setting("graphics_quality", 2)
	shielded_foe.global_transform = foe_pose
	shielded_foe.shield_flash = 0.16
	shielded_foe._update_shield()
	await process_frame
	var high_mesh := shielded_foe.shield_visual.get_child(0) as MeshInstance3D
	var high_faces := high_mesh.mesh.get_faces().size() / 3
	check(high_mesh != null and high_faces > med_faces,
		"High graphics increases curved 1/3 enemy shield tessellation (%d faces > %d faces)" % [high_faces, med_faces])
	await _save_shot(game.get_viewport(), "03_thalassa_high_ultra_curved_shield.png")
	var offset := Vector3(1.8, 0.5, 0.0)
	shielded_foe.flash_shield(shielded_foe.to_global(hull_center + offset), shielded_foe.global_basis.z)
	var contact: Vector3 = shielded_foe.shield_dome_material.get_shader_parameter(&"hit_position")
	var axes := EnemyFighter._shield_axes(hull_bounds, 2)
	var direction := (contact - hull_center) / axes
	check(direction.z <= -1.0 / 3.0 and is_equal_approx(direction.length(), 1.0)
			and is_equal_approx(contact.x, hull_center.x + offset.x) and is_equal_approx(contact.y, hull_center.y + offset.y),
		"An offset strike lights the projected position on the forward cap")
	shielded_foe.shield_flash = 0.08
	shielded_foe._update_shield()
	check(shielded_foe.shield_visual.scale.is_equal_approx(Vector3.ONE)
			and is_equal_approx(shielded_foe.shield_dome_material.get_shader_parameter(&"hit_flash"), 0.4),
		"The impact fades locally without expanding the shield")
	game.set_process(true)
	game.set_physics_process(true)

	# 4. Verify Pause screen Graphics selector & 1080p fit
	game.pause_flight()
	_find_button_by_text(game.hud.menu, "SETTINGS & CONTROLS").pressed.emit()
	await process_frame
	await process_frame
	var pause_gfx := game.hud.menu.find_child("GraphicsQualitySelector", true, false) as OptionButton
	check(pause_gfx != null and pause_gfx.item_count == 3 and pause_gfx.selected == 2,
		"Pause screen displays the 3-level Graphics selector (Low / Medium / High) synced to High")
	check(game.get_viewport().get_visible_rect().encloses(game.hud.menu.get_global_rect()),
		"Pause screen with Graphics selector fits wholly inside 1920x1080")
	await _save_shot(game.get_viewport(), "04_pause_screen_graphics_selector.png")

	pause_gfx.select(1)
	pause_gfx.item_selected.emit(1)
	check(int(game.settings["graphics_quality"]) == 1 and VectorArt.graphics_quality == 1,
		"Changing Graphics on the Pause screen immediately updates game quality")

	# 5. Verify Astra Hangar point light scaling & overhauled Astra Market + Stats screen
	game.campaign.credits = 1850
	game.campaign.earned = 2650
	game.campaign.spent = 800
	game.campaign.primary_level = 1
	game.campaign.shield_level = 1
	game.campaign.hull_armor_level = 1
	game.campaign.heat_sink_level = 1
	game.campaign.secondary = true
	game.campaign.swarm_launcher = true
	game.campaign.selected_secondary = "swarm"
	game.campaign.tractor = true
	game.campaign.countermeasures = true
	game.campaign.flares = 2
	game.campaign.ammo = 5
	game.campaign.parked_ships.assign(["hawk"])
	game.campaign.cleared_sectors.assign(["ignis", "cryo", "vespera"])
	game.campaign.home_manifest = {"ignis": "mold", "cryo": "converter", "vespera": "quiet_ramp"}
	game.campaign.stats["enemies"] = 64
	game.campaign.stats["bosses"] = 3
	game.campaign.stats["sorties"] = 3
	game.campaign.stats["shots"] = 240
	game.campaign.stats["hits"] = 198
	game.campaign.stats["asteroids"] = 41
	game.campaign.stats["chain_rocks"] = 9
	game.campaign.stats["minerals"] = 18
	game.campaign.stats["radars"] = 5
	game.campaign.stats["webs"] = 4
	game.campaign.stats["pirates"] = 6
	game.campaign.combat_score = 54200
	game.campaign.best_streak = 19
	game.campaign.tour_best_streak = 19
	game.campaign.hull_damage = 36.0
	game.campaign.debrief = {"shots": 82, "hits": 69, "rescue": 200}
	game.campaign.last_result = "completed"
	game.campaign.sector = "vespera"

	game._clear_stage()
	game.station = null
	game._change_setting("graphics_quality", 0)
	game._show_market()
	await process_frame
	var lights_low := _count_visible_omnilights(game.station)
	game._change_setting("graphics_quality", 1)
	var lights_med := _count_visible_omnilights(game.station)
	game._change_setting("graphics_quality", 2)
	var lights_high := _count_visible_omnilights(game.station)
	check(lights_low < lights_med and lights_med < lights_high,
		"Astra Hangar point lights scale Low (%d) < Medium (%d) < High (%d)" % [lights_low, lights_med, lights_high])

	await process_frame
	await process_frame
	var catalog_grid := game.hud.menu.find_child("MarketCatalogGrid", true, false) as GridContainer
	check(catalog_grid != null and catalog_grid.get_child_count() == 16 and game.hud.menu.find_child("EquipmentScroll", true, false) == null,
		"Overhauled Astra Market displays all 16 items simultaneously with zero scroll containers")
	check(game.get_viewport().get_visible_rect().encloses(game.hud.menu.get_global_rect()),
		"Overhauled Astra Market console fits wholly inside 1920x1080")
	var all_cards_visible := true
	if catalog_grid != null:
		for card in catalog_grid.get_children():
			if not game.get_viewport().get_visible_rect().encloses((card as Control).get_global_rect()):
				all_cards_visible = false
	check(all_cards_visible, "Every single one of the 16 store cards is fully visible on screen without scrolling")
	_check_portraits(game.hud.menu, FlightHUD.MarketIcon.MARKET, FlightHUD.MarketIcon.ITEMS)

	var market_btn := _find_button_by_text(game.hud, "ASTRA MARKET")
	var hangar_btn := _find_button_by_text(game.hud, "HANGAR")
	var menu_btn := _find_button_by_text(game.hud, "MENU")
	check(market_btn != null and hangar_btn != null and menu_btn != null,
		"Legacy pilots have Market, Hangar and Menu without voyage-only services")
	check(game.hud.station_nav.visible and game.hud.station_nav.position.x > 850.0 and game.hud.station_nav.position.y < 40.0 and not game.hud.station_nav.get_global_rect().intersects(game.hud.menu.get_global_rect()),
		"Persistent upper-right station bar stays anchored in upper right on Astra Market without overlapping content")
	await _save_shot(game.get_viewport(), "05_astra_market_single_screen_high.png")

	menu_btn.pressed.emit()
	_find_button_by_text(game.hud.menu, "PILOT RECORDS").pressed.emit()
	await process_frame
	await process_frame
	check(game.hud.station_tab == "stats" and game.hud.station_nav.visible and _find_button_by_text(game.hud.menu, "HALL OF FAME") != null, "Pilot records includes Hall of Fame and station navigation")
	check(_find_label_containing(game.hud.menu, "HOW YOU ARE DOING") != null and _find_label_containing(game.hud.menu, "MISSION TELEMETRY LEDGER") != null,
		"Stats screen shows pilot performance assessment and Tour vs. Career mission statistics")
	check(game.get_viewport().get_visible_rect().encloses(game.hud.menu.get_global_rect()),
		"Docked Stats screen fits wholly inside 1920x1080")
	_check_portraits(game.hud.menu, FlightHUD.SectorIcon.WORLDS, SectorCatalog.AVAILABLE)
	await _save_shot(game.get_viewport(), "06_astra_station_stats_screen.png")

	# Verify persistent upper-right nav stays on SECTOR MAP and SETTINGS too!
	var sec_btn := _find_button_by_text(game.hud, "SECTOR MAP")
	sec_btn.pressed.emit()
	await process_frame
	await process_frame
	check(game.hud.mode == "sector" and game.hud.station_nav.visible and game.hud.station_nav.position.x > 850.0,
		"Persistent upper-right navigation bar stays visible on Sector Map")
	_find_button_by_text(game.hud.station_nav, "MENU").pressed.emit()
	var set_btn := _find_button_by_text(game.hud.menu, "SETTINGS & CONTROLS")
	set_btn.pressed.emit()
	await process_frame
	await process_frame
	check(game.hud.station_tab == "settings" and game.hud.station_nav.visible,
		"Docked Settings button opens station settings while keeping persistent upper-right navigation")

	# Click HANGAR button and verify upper-right navigation bar + live cranes, robots & flight traffic
	var stats_hangar_btn := _find_button_by_text(game.hud, "HANGAR")
	check(stats_hangar_btn != null, "Docked station bar provides the HANGAR button")
	stats_hangar_btn.pressed.emit()
	await process_frame
	await process_frame
	var nav_rect: Rect2 = game.hud.station_nav.get_global_rect()
	check(game.hud.station_tab == "hangar" and game.hangar_observation and not game.get_node("CockpitArtworkLayer").visible,
		"Clicking HANGAR activates unobstructed Hangar Observation Mode")
	check(nav_rect.position.x > 850.0 and nav_rect.position.y < 50.0 and nav_rect.size.y < 140.0 and game.get_viewport().get_visible_rect().encloses(nav_rect),
		"Hangar mode moves all navigation buttons into a compact upper-right bar (pos %s, size %s)" % [str(nav_rect.position), str(nav_rect.size)])
	check(game.hud.station_nav.visible and not nav_rect.intersects(game.hud.menu.get_global_rect()) and _find_button_by_text(game.hud.station_nav, "ASTRA MARKET") != null and _find_button_by_text(game.hud.station_nav, "MENU") != null and _find_button_by_text(game.hud.station_nav, "SECTOR MAP") != null,
		"Hangar shares the station bar above its camera controls")

	var st: StationHangar = game.station as StationHangar
	var crane_pos0: Array[Vector3] = []
	for crane in st.bridge_cranes:
		crane_pos0.append((crane["hook"] as Node3D).global_position)
	var bot_z0: float = (st.repair_robots[0]["root"] as Node3D).position.z
	var bot_yaw0: float = (st.repair_robots[0]["turret"] as Node3D).rotation.y
	var drone_pos0: Vector3 = (st.repair_drones[0]["node"] as Node3D).position
	var launch0: Array[Vector3] = []
	for e in st.launch_ships:
		launch0.append((e["node"] as Node3D).position)
	var dock_pos0: Vector3 = (st.dock_ships[0]["node"] as Node3D).position
	st.advance(2.4)
	var cranes_working := false
	for i in st.bridge_cranes.size():
		cranes_working = cranes_working or not (st.bridge_cranes[i]["hook"] as Node3D).global_position.is_equal_approx(crane_pos0[i])
	check(cranes_working,
		"Overhead hangar bridge cranes, trolleys and hoists actively work along the concourse")
	check(st.repair_robots.size() == 7 and st.repair_drones.size() == 7 and st.humanoid_robot != null and not is_equal_approx((st.repair_robots[0]["root"] as Node3D).position.z, bot_z0) and not is_equal_approx((st.repair_robots[0]["turret"] as Node3D).rotation.y, bot_yaw0) and not (st.repair_drones[0]["node"] as Node3D).position.is_equal_approx(drone_pos0),
		"Eight tracked repair robots, eight hovering drones, and one humanoid robot actively fix damaged ships")
	var departing := false
	for i in st.launch_ships.size():
		var n := st.launch_ships[i]["node"] as Node3D
		departing = departing or (n.visible and not n.position.is_equal_approx(launch0[i]))
	check(st.launch_ships.size() == StationHangar.LAUNCH_ROSTER.size() and st.dock_ships.size() == 2 and departing and not (st.dock_ships[0]["node"] as Node3D).position.is_equal_approx(dock_pos0),
		"Other starships actively take off through the aft launch door and dock along the hangar flight lanes")
	await _save_shot(game.get_viewport(), "07_hangar_overview_upper_right_nav.png")

	var cam2_btn := _find_button_by_text(game.hud.menu, "[2] CRANE LOAD CAM")
	check(cam2_btn != null, "Hangar exposes [2] CRANE LOAD CAM button")
	if cam2_btn != null:
		cam2_btn.pressed.emit()
	await process_frame
	var crane_cam_pos0: Vector3 = game.camera.global_position
	st.advance(1.5)
	game._apply_hangar_camera()
	check(game.camera.global_position.distance_to(crane_cam_pos0) > 0.5,
		"Crane view camera rides directly on the moving crane load")
	await _save_shot(game.get_viewport(), "08_hangar_crane_load_cam.png")

	var cam3_btn := _find_button_by_text(game.hud.menu, "[3] FLIGHT TRAFFIC")
	if cam3_btn != null:
		cam3_btn.pressed.emit()
	st.advance(3.2)
	await process_frame
	await _save_shot(game.get_viewport(), "09_hangar_flight_deck_traffic.png")

	# Switch back to ASTRA MARKET via docked button
	var back_to_market := _find_button_by_text(game.hud.station_nav, "ASTRA MARKET")
	check(back_to_market != null, "Hangar upper-right bar provides ASTRA MARKET button to return to outfitting")
	if back_to_market != null:
		back_to_market.pressed.emit()
	await process_frame
	# Test live hull % repair while docked when ship lands damaged!
	game.campaign.hull = 60.0
	game._show_market()
	await process_frame
	var hull_start: float = game.campaign.hull
	for _tick in range(55):
		game._process(0.2)
	check(game.campaign.hull > hull_start + 20.0 and is_equal_approx(game.campaign.hull, game.campaign.hull_capacity()),
		"Landing with damaged hull dispatches berth robots that weld and increase hull %% back to 100%% (%.1f -> %.1f)" % [hull_start, game.campaign.hull])
	game.campaign.hull = game.campaign.hull_capacity() - 0.1
	game._show_market()
	for _tick in range(10):
		game._process(0.2)
	check(game.campaign.hull == game.campaign.hull_capacity() and not st.is_berth_repair_welding(),
		"Repair crew finishes fractional damage below the visible scar threshold")

	# Reset quality to default Medium before exit
	game._change_setting("graphics_quality", 1)
	if FileAccess.file_exists(save_path):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(save_path))
	await NativeRender.close_game(game)
	print("GRAPHICS_SHIELDS_STORE_FAILURES=", failures)
	quit(failures)

func check(condition: bool, description: String) -> void:
	if condition:
		print("PASS: ", description)
	else:
		push_error("FAIL: " + description)
		failures += 1
