extends SceneTree

const NativeRender := preload("res://tests/native_render.gd")
const MainScene: PackedScene = preload("res://main.tscn")
const OpeningStageScript := preload("res://scripts/opening_stage.gd")
const CompletionScene: PackedScene = preload("res://completion.tscn")

var failures: int = 0
var screenshot_dir: String = ""

func _initialize() -> void:
	call_deferred("_run")

func _save_shot(vp: Viewport, filename: String) -> void:
	if screenshot_dir.is_empty() or DisplayServer.get_name() == "headless":
		return
	await process_frame
	await process_frame
	await RenderingServer.frame_post_draw
	var img := vp.get_texture().get_image()
	if img != null:
		img.save_png(screenshot_dir.path_join(filename))

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	for i in range(args.size()):
		if args[i] == "--screenshots" and i + 1 < args.size():
			screenshot_dir = args[i + 1]
			DirAccess.make_dir_recursive_absolute(screenshot_dir)

	root.size = Vector2i(1920, 1080)
	DisplayServer.window_set_size(Vector2i(1920, 1080))

	# Item 1: FreeCAD Aegis Titan X-wing Starfury geometry + matching octagonal interior canopy
	var titan_mesh: Mesh = FleetArt.mesh_for("titan", "fleet")
	var titan_aabb := titan_mesh.get_aabb()
	check(titan_aabb.size.x > 9.5 and titan_aabb.size.y > 3.8 and titan_mesh.get_faces().size() / 3 > 15000,
		"FreeCAD Aegis Titan features wide X-wing quad-nacelle geometry (size %s, %d tris)" % [str(titan_aabb.size), titan_mesh.get_faces().size() / 3])
	var titan_cockpit := Image.new()
	titan_cockpit.load_png_from_buffer(FileAccess.get_file_as_bytes("res://assets/cockpits/titan.png"))
	# Verify central octagonal window (688,350) is clear while faceted octagonal mullions at (~391, 365) and (~436, 94) are opaque
	check(titan_cockpit.get_pixel(688, 350).a == 0.0 and titan_cockpit.get_pixel(391, 365).a > 0.85 and titan_cockpit.get_pixel(436, 94).a > 0.85,
		"Titan interior cockpit matches exterior faceted multi-pane octagonal canopy struts")

	# Items 2 & 3 + v1.0.23 Photorealistic Intro Sequence (FreeCAD + GIMP + ACES)
	VectorArt.set_graphics_quality(2)
	var intro_stage := OpeningStageScript.new()
	root.add_child(intro_stage)
	await process_frame
	check(intro_stage.get_world_3d().environment.tonemap_mode == Environment.TONE_MAPPER_ACES,
		"Intro sequence enables ACES filmic tonemapping and sky radiance reflections")
	for shot_id in ["aegis", "blockade", "departure", "answer"]:
		intro_stage.stage(shot_id)
		var hull: MeshInstance3D = intro_stage.subject.get_child(0)
		check(hull.material_override is ShaderMaterial and hull.material_override.shader == OpeningStageScript.Cine.PBR,
			"The lead ship in " + shot_id + " uses the undamaged cinematic material")
		check_plating(hull, shot_id)
		var all_pristine := true
		for node in intro_stage.set_pieces.find_children("*", "MeshInstance3D", true, false):
			var mi := node as MeshInstance3D
			if mi != null and mi.material_override == FleetArt.hull_material:
				var param: Variant = mi.get_instance_shader_parameter(&"hull_detail_transform")
				if not (param is Vector4 and (param as Vector4).w < 0.0):
					all_pristine = false
		check(all_pristine, "All ships in intro shot '%s' have damage disabled (pristine)" % shot_id)
		if shot_id == "aegis":
			check((intro_stage.subject.get_child(0) as MeshInstance3D).mesh == FleetArt.mesh_for("usv_aegis_colony_ship", "fleet"),
				"Intro shot 'aegis' uses the new FreeCAD USV Aegis-4 Colony Transport")
			intro_stage.advance(1.2)
			var uv: PackedVector2Array = hull.mesh.surface_get_arrays(0)[Mesh.ARRAY_TEX_UV]
			var tagged := 0
			for point in uv:
				tagged += int(absf(point.y - 0.375) < 0.002)
			check(tagged > 0 and tagged < uv.size() and hull.material_override.get_shader_parameter("ring_angle") > 0,
				"Only the tagged habitat and spokes turn about the transfer hub")
			await _save_shot(root, "v23_01_intro_aegis_photoreal.png")
		elif shot_id == "blockade":
			check((intro_stage.subject.get_child(0) as MeshInstance3D).mesh == FleetArt.mesh_for("blockade_dreadnought", "fleet"),
				"Intro shot 'blockade' uses the new FreeCAD Blockade Railgun Dreadnought & Jump Gates")
			intro_stage.advance(1.2)
			await _save_shot(root, "v23_02_intro_blockade_photoreal.png")
		elif shot_id == "departure":
			var subj_mesh := (intro_stage.subject.get_child(0) as MeshInstance3D).mesh
			check(subj_mesh == FleetArt.mesh_for("intro_cruiser", "fleet"),
				"Intro sequence pilot ship uses the new FreeCAD Command Cruiser (intro_cruiser.glb)")
			check(intro_stage.set_pieces.has_node("RailCradle") and intro_stage.vents.size() == 2,
				"Launch berth includes its supporting cradle and both purge lines")
			intro_stage.mount_holo_table([])
			check(not intro_stage.table_visible() and intro_stage.camera.position.is_equal_approx(intro_stage.from),
				"An empty telemetry set goes straight to the launch view")
			intro_stage.advance(2.8)
			await _save_shot(root, "v23_03_intro_departure_photoreal.png")
		elif shot_id == "answer":
			var separation := PackedVector3Array()
			for wing in intro_stage.formation:
				separation.append(wing.position - intro_stage.subject.position)
			intro_stage.advance(1.4)
			var climbing := intro_stage.subject.position.normalized()
			check(climbing.y > 0.0 and climbing.dot(-intro_stage.subject.basis.z.normalized()) > 0.9999,
				"Vanguard ascends in the direction of its bow")
			var in_formation := separation.size() == 2
			for i in separation.size():
				var relative := intro_stage.formation[i].position - intro_stage.subject.position
				in_formation = in_formation and relative.distance_to(separation[i]) < 0.001 and relative.dot(climbing) < 0
			check(in_formation, "Both escorts keep station behind the cruiser")
			await _save_shot(root, "v23_04_intro_answer_photoreal.png")
	intro_stage.free()
	await process_frame

	# Verify 2x slower Astra Station docking schedule (8s approach + 8s docking = 16s)
	check(is_equal_approx(FlightDirector.STATION_APPROACH_DURATION, 8.0) and is_equal_approx(FlightDirector.DOCK_DURATION, 8.0),
		"Astra station docking approach and berth transition take 2x longer (8s + 8s = 16s)")

	# Items 5, 6, 7: Off-screen dogfight spawns, more shielded ships (1/3 wide & transparent on High), 8 asteroid variants & wide sizes
	var m_world := MissionWorld.new()
	root.add_child(m_world)
	var arbitrary_pilot := Transform3D(Basis.from_euler(Vector3(0.28, -1.15, 0.12)), Vector3(140.0, -35.0, 290.0))
	m_world.build("orbit", arbitrary_pilot, "thalassa")
	var second_pilot := Transform3D(Basis.from_euler(Vector3(-0.34, 2.05, -0.18)), Vector3(-80.0, 52.0, -410.0))
	m_world.spawn_wave(second_pilot)
	var shielded_count := 0
	var all_offscreen := true
	for i in range(m_world.targets.size()):
		var f := m_world.targets[i] as EnemyFighter
		if f == null:
			continue
		if f.has_directional_shield():
			shielded_count += 1
		var ref_frame := arbitrary_pilot if i < 3 else second_pilot
		var rel: Vector3 = ref_frame.affine_inverse() * f.spawn_position
		# Forward is -Z in camera space; rel.z > 0 means behind the camera plane (completely off-screen!)
		if rel.z <= 0.0:
			all_offscreen = false
	check(all_offscreen, "Every dogfight wave spawns behind the pilot camera plane (never teleporting in front)")
	check(shielded_count >= 5, "Majority of dogfight ships (%d of 6 across 2 waves) carry directional shields" % shielded_count)
	m_world.free()

	var belt_world := MissionWorld.new()
	root.add_child(belt_world)
	belt_world.build("asteroids", Transform3D.IDENTITY, "ignis")
	var seen_variants := {}
	var min_r := INF
	var max_r := 0.0
	for t in belt_world.targets:
		var rock := t as Asteroid
		if rock != null:
			seen_variants[rock.variant] = true
			min_r = minf(min_r, rock.radius)
			max_r = maxf(max_r, rock.radius)
	check(seen_variants.size() == 8 and min_r <= 2.5 and max_r >= 13.0,
		"Asteroid field uses all %d distinct rock shapes and wide radii (%.1fm to %.1fm)" % [seen_variants.size(), min_r, max_r])
	belt_world.free()
	await process_frame

	# Items 1, 4, 9, 10, 11, 12 in Main Game (Titan cockpit + High Hangar 3x Battleships + Oil + Glowing Exhaust + Crane Cam)
	var game: Node3D = MainScene.instantiate()
	game.automated_session = true
	root.add_child(game)
	await process_frame
	await process_frame
	var save_path := "user://test_v1022_%d.json" % Time.get_ticks_usec()
	game.store = CampaignStore.new(save_path)
	game._change_setting("graphics_quality", 2)

	game.campaign = CampaignState.new()
	game.campaign.ship = "titan"
	game.campaign.primary_level = 2
	game.campaign.hull = game.campaign.hull_capacity()
	game.campaign.shields = game.campaign.shield_capacity()
	game.campaign.sector = "thalassa"
	game.campaign.phase = "ground"
	game.is_campaign = true
	await game._load_phase()
	game.resume_flight()
	await process_frame
	await _save_shot(game.get_viewport(), "v22_03_titan_octagonal_cockpit_flight.png")

	# Dock at Astra Hangar on High graphics with 3.0x Aegis Titan!
	game._clear_stage()
	game.station = null
	game.hud.station_tab = "hangar"
	game.hangar_cam_preset = 3 # [4] MY SHIP -> giant 3.0x Aegis Titan between repair bays!
	game._show_market()
	var st := game.station as StationHangar
	st.advance(3.6)
	game._apply_hangar_camera()
	await process_frame
	check(st.player_berth_ship != null and is_equal_approx(st.player_berth_ship.scale.x, 3.0) and st.player_berth_half_extents.x * 2.0 > 28.0,
		"Aegis Titan in hangar is scaled 3.0x (>28m span) and fits between the repair slips")
	check(st.oil_leaks.size() == 5 and (st.oil_leaks[0]["holder"] as Node3D).visible and ((st.traffic_ships[0]["glow_plume"] as Node3D).visible),
		"High hangar enables reflective leaking oil pools and volumetric glowing departure exhausts")
	await _save_shot(game.get_viewport(), "v22_04_hangar_3x_starfury_titan_and_oil.png")

	# Switch to Crane Load Cam [2] + verify mouse-wheel zoom in/out + off-screen takeoff & persistent landing!
	game._select_hangar_camera(1)
	st.advance(1.8)
	game._apply_hangar_camera()
	var fov_default: float = game.camera.fov
	var wheel_up := InputEventMouseButton.new()
	wheel_up.button_index = MOUSE_BUTTON_WHEEL_UP
	wheel_up.pressed = true
	for _w in range(4):
		game._unhandled_input(wheel_up)
	var fov_zoomed_in: float = game.camera.fov
	var wheel_down := InputEventMouseButton.new()
	wheel_down.button_index = MOUSE_BUTTON_WHEEL_DOWN
	wheel_down.pressed = true
	for _w in range(6):
		game._unhandled_input(wheel_down)
	var fov_zoomed_out: float = game.camera.fov
	check(fov_zoomed_in < fov_default - 15.0 and fov_zoomed_out > fov_zoomed_in + 20.0,
		"Mouse wheel zooms Hangar camera smoothly in (%.1f deg) and out (%.1f deg)" % [fov_zoomed_in, fov_zoomed_out])
	game.hangar_zoom_fov = 75.0
	game._apply_hangar_camera()

	# Outbound ships wait in the aft launch tunnel behind its closed blast door, which opens, lets the ship out and
	# closes again; landing ships stay parked permanently.
	st.docked_session_start = st.age
	st._advance_traffic()
	var first_out := st.launch_ships[0]["node"] as Node3D
	var aft_start_z: float = first_out.position.z
	var door_shut := st.launch_portal.open_amount < 0.01
	st.advance(3.6)
	var door_open := st.launch_portal.open_amount > 0.95 and first_out.position.z > aft_start_z + 2.0
	st.advance(14.0)
	var door_reclosed := st.launch_portal.open_amount < 0.01 and first_out.position.z > 0.0
	check(aft_start_z < LaunchPortal.DOOR_Z and aft_start_z > LaunchPortal.DOOR_Z - LaunchPortal.TUNNEL_DEPTH and door_shut and door_open and door_reclosed,
		"Outbound ships wait inside the aft launch tunnel (z=%.1fm) while the door opens, fly out, and the door closes behind them" % aft_start_z)
	st.advance(17.4)
	var dock1_node := st.dock_ships[0]["node"] as Node3D
	var dock2_node := st.dock_ships[1]["node"] as Node3D
	st.advance(25.0)
	check(bool(st.dock_ships[0]["landed"]) and bool(st.dock_ships[1]["landed"]) and dock1_node.visible and dock2_node.visible and not (st.dock_ships[0]["plume"] as Node3D).visible,
		"Landed hangar ships remain permanently parked on their pads and never disappear")
	await _save_shot(game.get_viewport(), "v23_05_hangar_landed_ships_and_platforms.png")

	# Also verify 3.2x Nova Bastion and 2.0x smaller playable ships (Rook Scout & Vector Hawk) + High-tier hull detail texture!
	var hi_tex := FleetArt.hull_material.get_shader_parameter("hull_detail_tex") as Texture2D
	check(hi_tex != null and hi_tex.get_width() == 1024 and hi_tex.get_height() == 1024,
		"High graphics mode binds the 1024x1024 panel and bevel texture")
	for finish in [FleetArt.scenery, st.bay_clean, st.bay_worn, st.bay_pilot]:
		check(finish.get_shader_parameter("hull_detail_tex") == FleetArt.HULL_HIGH_DETAIL,
			"Workshop, pristine and worn berth finishes share the flight panel texture")
	for id in ["boss_heart", "boss_membrane"]:
		var organ := FleetArt.model(id)
		check(organ.get_child(0).get_instance_shader_parameter("chitin") == true,
			"Living tissue bypasses the panel finish on " + id)
		organ.free()

	game.campaign._equip_hull("bastion")
	game.campaign.phase = "market"
	game.hangar_cam_preset = 3
	game._show_market()
	check(st.player_berth_ship != null and is_equal_approx(st.player_berth_ship.scale.x, 3.2),
		"Nova Bastion in hangar is scaled 3.2x between the repair slips")

	for small_ship in ["rook", "hawk"]:
		game.campaign._equip_hull(small_ship)
		game.campaign.phase = "market"
		game.hangar_cam_preset = 3
		game._show_market()
		check(st.player_berth_ship != null and is_equal_approx(st.player_berth_ship.scale.x, 2.0) and st.player_berth_half_extents.x * 2.0 > 12.0,
			"Smaller playable ship '%s' is scaled 2.0x (>12m span) in the hangar" % small_ship)
		await _save_shot(game.get_viewport(), "v24_hangar_2x_%s_high.png" % small_ship)

	game._toggle_debug()
	await process_frame
	await process_frame
	var ship_grid := game.hud.menu.find_child("DebugShipSelectorGrid", true, false) as GridContainer
	check(ship_grid != null and ship_grid.get_child_count() == 6 and game.get_viewport().get_visible_rect().encloses(game.hud.menu.get_global_rect()),
		"Debug menu exposes all 5 selectable ships + Unlock All Ships and fits 1920x1080")
	await _save_shot(game.get_viewport(), "v23_06_debug_menu_all_ships_and_completion.png")
	for test_ship in ["emergency", "titan", "bastion", "hawk", "rook"]:
		game._debug_action(test_ship)
		check(game.campaign.ship == test_ship, "Debug menu equips ship: " + test_ship)
	game._debug_action("all_ships")
	check(game.campaign.parked_ships.size() == 3, "Debug menu unlocks all remaining ships to hangar")
	game._debug_action("close")

	if FileAccess.file_exists(save_path):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(save_path))
	await NativeRender.close_game(game)

	# Item 8: Photorealistic Happy-Ending Completion Sequence (all 4 shots!)
	CompletionSequence.launch_for_campaign("titan", 2, 1, false)
	var comp: CompletionSequence = CompletionScene.instantiate()
	root.add_child(comp)
	await process_frame
	comp.set_process(false)
	var seen_shots: Array[String] = []
	for cue_idx in range(CompletionSequence.CUES.size()):
		var shot_name := String(CompletionSequence.CUES[cue_idx]["shot"])
		comp._update_frame(1.1)
		var line: String = CompletionSequence.CUES[cue_idx]["text"]
		var lines_ok := " ".join(comp.caption_pages) == line
		for page in comp.caption_pages:
			comp.get_node("Overlay").write(page)
			lines_ok = lines_ok and (comp.get_node("Overlay/Caption") as Label).get_line_count() <= 2
		if comp.caption_page >= 0:
			comp.get_node("Overlay").write(comp.caption_pages[comp.caption_page])
		check(lines_ok, "Complete caption fits in at most two rows for each page of " + shot_name)
		if not seen_shots.has(shot_name):
			seen_shots.append(shot_name)
			await _save_shot(root, "v22_07_completion_%s.png" % shot_name)
		if cue_idx < CompletionSequence.CUES.size() - 1:
			comp._next_cue()
	check(seen_shots == ["armada", "flyby", "touchdown", "promenade"],
		"Photorealistic completion sequence stages all four happy-ending shots: " + str(seen_shots))
	check_reunion(comp.stage)
	comp.hull.stop()
	comp.score.stop()
	await create_timer(0.16).timeout
	comp.free()
	VectorArt.set_graphics_quality(1)
	await process_frame

	print("FLEET_HANGAR_COMPLETION_FAILURES=", failures)
	quit(failures)

func check_plating(hull: MeshInstance3D, shot: String) -> void:
	var material := hull.material_override as ShaderMaterial
	check(material != null and material.get_shader_parameter("is_ship_hull") == true
			and material.get_shader_parameter("hull_detail_tex") == FleetArt.HULL_HIGH_DETAIL
			and material.get_shader_parameter("hull_detail_scale") > 0.0
			and material.get_shader_parameter("tile_size") == 0.0,
			shot + " has a dedicated hull finish with a positive panel scale")

func check_reunion(stage: CompletionStage) -> void:
	var plates := FleetArt.mesh_for("landing_gear", "ground").get_aabb()
	for id: String in CampaignState.SHIPS:
		stage.player_hull = id
		stage.stage("armada")
		check_plating(stage.hero_ship.get_child(0), id + " in formation")
		var visible := stage.wingmen.size() == 6
		var ships: Array[Node3D] = [stage.flagship, stage.hero_ship]
		ships.append_array(stage.wingmen)
		for tick in 24:
			if tick > 0:
				stage.advance(11.18 / 23.0)
			for ship in ships:
				visible = visible and stage.camera.is_position_in_frustum(ship.global_position)
		check(visible, "All six convoys and the escort are framed for both cues with " + id)
		stage.stage("flyby")
		stage.advance(6.09)
		check(stage.hero_ship.position.z > -140 and stage.camera.position.z > -140 and stage.wingmen.size() == 3,
			"The honor flight stays outside the terminal on the last frame with " + id)
		stage.stage("touchdown")
		check_plating(stage.hero_ship.get_child(0), id + " at touchdown")
		check(stage.cloth.get_shader_parameter("is_ship_hull") != true
				and stage.dock_guest.material_override == stage.cloth,
				"Passengers keep their own unplated material")
		var last := INF
		var clearance_ok := true
		var hull_box := FleetArt.mesh_for(id).get_aabb()
		for tick in 67:
			if tick > 0:
				stage.advance(0.1)
			var tread := stage.landing_gear.global_transform * plates
			var body := stage.hero_ship.global_transform * hull_box
			clearance_ok = clearance_ok and tread.position.y >= -0.001 and tread.position.y <= last + 0.001
			clearance_ok = clearance_ok and body.position.y > 0 and body.end.z < stage.dock_guest.position.z - 1.0
			last = tread.position.y
		check(clearance_ok and absf(last) < 0.001, id + " settles on its gear and stays behind the pedestrian line")
		check(stage.palm.get_parent() == stage.forearm and stage.forearm.get_parent() == stage.humanoid_wave_arm
				and stage.humanoid_wave_arm.get_parent() == stage.humanoid_greeter,
				"Greeter hand, forearm and shoulder stay linked")
	stage.stage("promenade")
	check(stage.set_pieces.has_node("PressureGlazing"), "The gallery has a glazed outer wall")
	var slab := stage.set_pieces.get_node("FloorSlab") as MeshInstance3D
	var floor_bounds := slab.transform * slab.get_aabb()
	check(floor_bounds.position.z < -21.5 and floor_bounds.end.z > 18.5
			and slab.material_override.get_shader_parameter("tile_size") > 0.0
			and slab.material_override.get_shader_parameter("is_ship_hull") != true,
			"Walking tiles extend past the spectators to the observation railing")
	var positions := PackedVector3Array()
	for ship in stage.promenade_ships:
		positions.append(ship.position)
	stage.advance(7.89)
	for i in positions.size():
		var ship := stage.promenade_ships[i]
		var direction := (ship.position - positions[i]).normalized()
		check(direction.dot(-ship.basis.z.normalized()) > 0.999 and ship.position.z < -30,
			"Flypast follows the nose and stays outside the glass")

func check(condition: bool, description: String) -> void:
	if condition:
		print("PASS: ", description)
	else:
		push_error("FAIL: " + description)
		failures += 1
