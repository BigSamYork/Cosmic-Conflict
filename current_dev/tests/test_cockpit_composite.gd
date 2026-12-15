extends SceneTree

var failures: int = 0

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	if DisplayServer.get_name() == "headless":
		push_error("Cockpit compositing must be checked with native rendering.")
		quit(1)
		return
	root.size = Vector2i(1920, 1080)
	var scene: PackedScene = load("res://main.tscn")
	var game: Node3D = scene.instantiate()
	root.add_child(game)
	await process_frame
	game.mode = game.Mode.PAUSE
	game.hud.show_menu("flight", game.settings)
	var background := CanvasLayer.new()
	background.layer = 0
	game.add_child(background)
	var world_color := ColorRect.new()
	world_color.color = Color("#16405f")
	world_color.mouse_filter = Control.MOUSE_FILTER_IGNORE
	background.add_child(world_color)
	world_color.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var placement: Transform2D = CockpitInstruments.artwork_transform(root.get_visible_rect().size)
	var indicator := ColorRect.new()
	indicator.position = placement * Vector2(690, 680) - Vector2(8, 8)
	indicator.size = Vector2(16, 16)
	indicator.color = Color("#ef374a")
	indicator.z_index = 100
	indicator.mouse_filter = Control.MOUSE_FILTER_IGNORE
	game.hud.add_child(indicator)
	await process_frame
	await RenderingServer.frame_post_draw
	await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = root.get_texture().get_image()
	var pixel_scale: Vector2 = Vector2(image.get_size()) / root.get_visible_rect().size
	var window: Color = image.get_pixelv(Vector2i((placement * Vector2(688, 350)) * pixel_scale))
	var metal: Color = image.get_pixelv(Vector2i((placement * Vector2(690, 608)) * pixel_scale))
	var hud_pixel: Color = image.get_pixelv(Vector2i((placement * Vector2(690, 680)) * pixel_scale))
	check(similar(window, world_color.color), "World renders through the transparent windshield")
	check(not similar(metal, world_color.color), "Cockpit frame renders above the world")
	check(similar(hud_pixel, indicator.color), "Live HUD renders above the cockpit artwork")
	var base: Texture2D = game.cockpit_artwork.texture
	game._set_cockpit("hawk", 1)
	check(game.cockpit_skin == "hawk" and game.gun_level_displayed == 1 and game.cockpit_artwork.texture != base, "Native rendering selects the hull and first gun upgrade")
	var first_upgrade: Texture2D = game.cockpit_artwork.texture
	await RenderingServer.frame_post_draw
	var idle: Image = root.get_texture().get_image()
	for _i in range(12):
		game._advance_rotors(1.0 / 60, true)
	await RenderingServer.frame_post_draw
	var spinning: Image = root.get_texture().get_image()
	var crop := Rect2i(Vector2i((placement * Vector2(288, 508)) * pixel_scale), Vector2i(Vector2(72, 40) * placement.get_scale() * pixel_scale))
	check(idle.get_region(crop).get_data() != spinning.get_region(crop).get_data(), "Firing Quad Plasma visibly spins the cyclotron core inside the shroud")
	game._advance_rotors(0.05, false)
	check(game.rotor_speed > 0.0, "Rotor coasts rather than snapping to rest on release")
	for _i in range(60):
		game._advance_rotors(1.0 / 60, false)
	check(game.rotor_speed == 0.0, "Rotor comes to rest with the trigger released")
	game._set_cockpit("hawk", 2)
	check(game.gun_level_displayed == 2 and game.cockpit_artwork.texture != first_upgrade, "Second primary tier selects its distinct gun artwork")
	for ship: String in CampaignState.SHIPS:
		game._set_cockpit(ship)
		var frame: Texture2D = game.cockpit_artwork.texture
		var deck: Texture2D = game.cockpit_foredeck.texture
		check(frame.resource_path == "res://assets/cockpits/%s.png" % ship and deck.resource_path == "res://assets/cockpits/foredecks/%s.png" % ship, "Frame and forward hull match " + ship)
		check(game.hull_plate.text == String(CampaignState.SHIPS[ship].name).to_upper(), "Instrument panel identifies " + ship)
		await RenderingServer.frame_post_draw
		var view: Image = root.get_texture().get_image()
		check(similar(view.get_pixelv(Vector2i((placement * Vector2(688, 350)) * pixel_scale)), world_color.color), "Clear central sightline for " + ship)
		game.cockpit_foredeck.hide()
		await RenderingServer.frame_post_draw
		var without_deck: Image = root.get_texture().get_image()
		var hull_samples := 0
		for y in range(430, 572, 8):
			for x in range(8, 1370, 8):
				var pixel := Vector2i((placement * Vector2(x, y)) * pixel_scale)
				if similar(without_deck.get_pixelv(pixel), world_color.color) and not similar(view.get_pixelv(pixel), world_color.color):
					hull_samples += 1
		check(hull_samples >= 12, "Forward hull is visible through the glazing on " + ship)
		game.cockpit_foredeck.show()
	check(FleetArt.hull_material.get_shader_parameter("hull_grime_tex") != null and FleetArt.hull_material.get_shader_parameter("hull_scars_tex") != null, "Exterior fleet hulls bind grime and blaster-scorch textures")
	# Verify progressive canopy damage, cabin smoke, and cabin fire as hull drops
	game.is_campaign = true
	game.campaign = CampaignState.new()
	game.flight = FlightState.new()
	game.flight.configure_campaign(game.campaign)
	game.mode = game.Mode.FLIGHT
	game._set_cockpit("rook", 0)
	game._refresh_cabin_hazards(0.0)
	check(not game.cabin_hazards.canopy_layer.visible and not game.cabin_hazards.smoke_fire_layer.visible, "Undamaged campaign hull has no canopy cracks, smoke, or fire")
	await RenderingServer.frame_post_draw
	var clean_pane: Image = root.get_texture().get_image()
	game.flight.hull = game.flight.max_hull * 0.50
	game._refresh_cabin_hazards(0.4)
	check(game.cabin_hazards.canopy_layer.visible and game.cabin_hazards.smoke_active and not game.cabin_hazards.fire_active, "Moderate hull damage cracks the canopy and starts cabin smoke before fire")
	game.flight.hull = game.flight.max_hull * 0.16
	game._refresh_cabin_hazards(0.5)
	check(game.cabin_hazards.fire_active and game.cabin_hazards.smoke_fire_layer.visible, "Severe hull damage ignites cabin fire alongside heavy canopy fractures")
	await RenderingServer.frame_post_draw
	var damaged_pane: Image = root.get_texture().get_image()
	var crack_crop := Rect2i(Vector2i((placement * Vector2(180, 300)) * pixel_scale), Vector2i(Vector2(120, 110) * placement.get_scale() * pixel_scale))
	var fire_crop := Rect2i(Vector2i((placement * Vector2(150, 480)) * pixel_scale), Vector2i(Vector2(100, 105) * placement.get_scale() * pixel_scale))
	check(clean_pane.get_region(crack_crop).get_data() != damaged_pane.get_region(crack_crop).get_data(), "Progressive canopy fractures and chips render visibly on the outer windshield")
	check(clean_pane.get_region(fire_crop).get_data() != damaged_pane.get_region(fire_crop).get_data(), "Progressive cabin smoke and fire render visibly above the damaged coaming")
	var frozen_cabin_clock: float = game.cabin_hazards.cabin_age
	game.mode = game.Mode.PAUSE
	game._refresh_cabin_hazards(1.0)
	check(is_equal_approx(game.cabin_hazards.cabin_age, frozen_cabin_clock), "Pausing freezes cabin smoke and fire animation")
	await check_damage_composite(game)
	game.is_campaign = false
	game._set_cockpit("", 2)
	check(game.cockpit_foredeck.texture == null and game.hull_plate.text.is_empty() and game.cockpit_artwork.material == null and game.gun_level_displayed == 0, "Recovery clears the previous hull and its upgrades")
	game.queue_free()
	await process_frame
	print("COCKPIT_COMPOSITE_FAILURES=", failures)
	quit(failures)

func capture_damage(view: SubViewport) -> Image:
	await process_frame
	await RenderingServer.frame_post_draw
	return view.get_texture().get_image()

func check_damage_mask(ship: String, artwork: Image, marks: Image) -> void:
	var sites: Vector4 = CabinHazards.FRAME_SITES[ship]
	var glass := 0
	var metal := 0
	var overspill := 0
	for y in range(0, 509, 2):
		for x in range(0, artwork.get_width(), 2):
			if marks.get_pixel(x, y).a < 0.024:
				continue
			if artwork.get_pixel(x, y).a < 0.08:
				glass += 1
				continue
			var p := Vector2(x, y)
			if minf(p.distance_to(Vector2(sites.x, sites.y)), p.distance_to(Vector2(sites.z, sites.w))) > 21:
				overspill += 1
			else:
				metal += 1
	check(glass > 260 and metal > 10 and overspill == 0, "%s fractures stay in the glazing and dents stay on the frame" % ship)

func count_hot(image: Image, region: Rect2i) -> int:
	var count := 0
	for y in range(region.position.y, region.end.y):
		for x in range(region.position.x, region.end.x):
			var color := image.get_pixel(x, y)
			count += int(color.r > 0.41 and color.g > 0.23 and color.a > 0.52)
	return count

func check_damage_composite(game: Node3D) -> void:
	# Isolate the overlay at source resolution to inspect coverage without
	# weather, animated instrument pixels or frame resampling.
	var view := SubViewport.new()
	view.size = Vector2i(CockpitInstruments.SOURCE_SIZE)
	view.transparent_bg = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(view)
	var artwork := TextureRect.new()
	artwork.self_modulate.a = 0.0
	view.add_child(artwork)
	var cabin := CabinHazards.new()
	artwork.add_child(cabin)
	var state := FlightState.new()
	state.configure_campaign(CampaignState.new())
	state.hull = state.max_hull * 0.08
	check(CabinHazards.CANOPY_DETAIL.get_image().has_mipmaps() and CabinHazards.SMOKE_FIRE_TEX.get_image().has_mipmaps(),
		"Packed damage maps retain detail filtering at smaller resolutions")
	for ship: String in CampaignState.SHIPS:
		game._set_cockpit(ship)
		artwork.texture = game.cockpit_artwork.texture
		cabin.update_state(0.0, state, ship, true, false, false)
		cabin.smoke_fire_layer.hide()
		var marks := await capture_damage(view)
		check_damage_mask(ship, artwork.texture.get_image(), marks)
	game._set_cockpit("rook", 2)
	artwork.texture = game.cockpit_artwork.texture
	cabin.update_state(0.0, state, "rook", true, false, false)
	check(cabin.canopy_material.get_shader_parameter(&"frame_tex") == artwork.texture, "The fitted shroud changes the fracture mask")
	cabin.canopy_layer.hide()
	var neutral := await capture_damage(view)
	state.offset_velocity = Vector2(21, -7)
	cabin.update_state(0.0, state, "rook", true, false, false)
	cabin.canopy_layer.hide()
	var banking := await capture_damage(view)
	var high := Rect2i(30, 281, 280, 181)
	check(neutral.get_region(high).get_data() != banking.get_region(high).get_data(), "Banking carries smoke across the upper glass")
	check(count_hot(banking, Rect2i(136, 556, 48, 45)) > 40 and count_hot(banking, Rect2i(1180, 632, 56, 34)) > 30,
		"Fire stays rooted in the port seal and starboard vent")
	for key: String in CockpitInstruments.PANELS:
		var corners := PackedVector2Array(CockpitInstruments.PANELS[key].corners)
		var occupied := 0
		for y in range(1, view.size.y, 9):
			for x in range(1, view.size.x, 9):
				if banking.get_pixel(x, y).a > 0.005 and Geometry2D.is_point_in_polygon(Vector2(x, y), corners):
					occupied += 1
		check(occupied == 0, "Smoke and fire leave the %s panel clear" % key)
	state.offset_velocity = Vector2.ZERO
	state.hull = state.max_hull * 0.48
	cabin.update_state(1.04, state, "rook", true, false, false)
	cabin.canopy_layer.hide()
	var sparks := await capture_damage(view)
	cabin.update_state(0.88, state, "rook", true, true, false)
	cabin.canopy_layer.hide()
	var held := await capture_damage(view)
	check(sparks.get_data() == held.get_data(), "Pause freezes airborne debris and smoke pixels")
	cabin.update_state(0.0, state, "rook", true, false, true)
	cabin.canopy_layer.hide()
	var quiet := await capture_damage(view)
	# Sample the flying particles above the exposed copper in the seal.
	var arc := Rect2i(81, 508, 143, 80)
	check(count_hot(sparks, arc) > 4 and count_hot(quiet, arc) == 0 and quiet.get_used_rect().has_area(),
		"Reduced effects remove electrical bursts while retaining smoke before ignition")
	state.hull = state.max_hull * 0.10
	cabin.update_state(0.0, state, "rook", true, false, true)
	cabin.canopy_layer.hide()
	var reduced_fire := await capture_damage(view)
	cabin.update_state(0.63, state, "rook", true, false, true)
	cabin.canopy_layer.hide()
	var reduced_after := await capture_damage(view)
	check(reduced_fire.get_data() == reduced_after.get_data() and count_hot(reduced_fire, arc) > 30,
		"Reduced effects keep the fire visible and stop airborne embers and flicker")
	view.free()

func similar(a: Color, b: Color) -> bool:
	return maxf(absf(a.r - b.r), maxf(absf(a.g - b.g), absf(a.b - b.b))) < 0.04

func check(condition: bool, description: String) -> void:
	if condition:
		print("PASS: ", description)
	else:
		push_error("FAIL: " + description)
		failures += 1
