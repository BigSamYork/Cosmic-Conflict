extends SceneTree

class TouchFixture extends FlightHUD:
	var touch_area := Rect2()

	func _draw_projection(safe: Rect2, touch: bool) -> void:
		if touch_area.has_area():
			super._draw_projection(touch_area, true)
		else:
			super._draw_projection(safe, touch)

var failures := 0
var captures := ""
var hud: TouchFixture
var background: ColorRect

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	if DisplayServer.get_name() == "headless":
		push_error("Flight HUD coverage requires a native renderer.")
		quit(1)
		return
	for argument in OS.get_cmdline_user_args():
		if argument.begins_with("--capture-dir="):
			captures = argument.trim_prefix("--capture-dir=")
	root.size = Vector2i(1920, 1080)
	root.unfocusable = true
	root.mouse_passthrough = true
	background = ColorRect.new()
	root.add_child(background)
	background.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	hud = TouchFixture.new()
	hud.campaign = CampaignState.new()
	hud.flight = FlightState.new()
	hud.flight.configure_campaign(hud.campaign)
	root.add_child(hud)
	hud.show_menu("flight", {"reduced_effects": false})
	await check_dispatch()
	await check_watch()
	await check_sight()
	await check_warnings()
	await check_status()
	hud.free()
	background.free()
	print("FLIGHT_HUD_RENDER_FAILURES=", failures)
	quit(failures)

func frame(label: String = "") -> Image:
	hud.queue_redraw()
	await process_frame
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	if not label.is_empty() and not captures.is_empty():
		check(image.save_png(captures.path_join(label + ".png")) == OK, "Saved " + label)
	return image

func check_watch() -> void:
	var v := hud.campaign.voyage
	v.sunday = v.Sunday.new()
	v.sunday.nell = v.Sunday.Watch.new()
	v.sunday.flying = true
	var watch := v.sunday.nell
	background.color = Color("#0e141c")
	hud.cursor = Vector2(960, 540)
	hud.flight.distance = GroundRoute.FORK + 130.
	v.board.elapsed = 34.
	for sector: String in watch.CALLS:
		hud.campaign.sector = sector
		watch.launch(sector, 0.)
		watch.fork(false, 30.)
		hud.story_speaker = watch.CALLS[sector][1]
		hud.story_caption = watch.CALLS[sector][2]
		hud.story_seconds = 6.
		hud.fork_notice = watch.guide(hud.flight.distance, hud.flight.offset, v.board.elapsed)
		for inset in [Rect2(), Rect2(134, 12, 1724, 1032)]:
			hud.touch_area = inset
			await frame("nell-" + sector if not inset.has_area() else "")
			check(hud.flight_labels.panels.has(&"fork") and clear_layout(), "Nell's approach marker clears the sight: " + sector)
	hud.touch_area = Rect2()
	hud.flight.distance = 0.
	hud.story_seconds = 0.
	hud.fork_notice = ""
	hud.campaign.sector = "ignis"
	v.sunday = null
	v.board.elapsed = 0.

func contrasting(image: Image, rect: Rect2i) -> int:
	var count := 0
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			var delta := image.get_pixel(x, y) - background.color
			if absf(delta.r) + absf(delta.g) + absf(delta.b) > 0.65:
				count += 1
	return count

func check_sight() -> void:
	hud.cursor = Vector2(1112, 520)
	hud.flight.primary_level = 1
	hud.flight.offset_velocity = Vector2(0, 14)
	hud.lead_marker = Vector2(810, 465)
	hud.show_lead = true
	hud.sensors.escape_side = -1.0
	hud.sensors.collision_seconds = 0.6
	hud.incoming.assign([Vector2(1310, 481)])
	var aim := Rect2i(1096, 504, 32, 32)
	var heat := Rect2i(1092, 545, 40, 9)
	for color in [Color("#eef5fa"), Color("#0e141c")]:
		background.color = color
		var empty := await frame()
		hud.flight.heat = 93
		var hot := await frame()
		hud.flight.hit_flash = 0.17
		var hit := await frame("ice" if color.r > 0.5 else "space")
		check(contrasting(empty, aim) > 98 and contrasting(empty, Rect2i(1015, 529, 39, 19)) > 40,
			"Sight and horizon contrast against " + color.to_html())
		check(contrasting(empty, Rect2i(792, 447, 36, 36)) > 42 and contrasting(empty, Rect2i(849, 589, 32, 27)) > 55,
			"Lead and escape cues contrast against " + color.to_html())
		check(contrasting(empty, Rect2i(1287, 458, 46, 46)) > 100, "The incoming bearing remains legible")
		check(hot.get_region(aim).get_data() == empty.get_region(aim).get_data() and contrasting(hot, heat) > 21,
			"Heating adds a separate arc outside the sight")
		check(hot.get_region(heat).get_data() == hit.get_region(heat).get_data() and hot.get_region(aim).get_data() != hit.get_region(aim).get_data(),
			"Hit feedback changes the inner sight without moving the thermal arc")
		hud.flight.heat = 0
		hud.flight.hit_flash = 0
	var normal := await frame()
	hud.flight.last_hit_hull = true
	hud.flight.damage_flash = 0.35
	var flash := await frame("impact")
	hud.settings["reduced_effects"] = true
	var quiet := await frame("quiet")
	var rim := flash.get_pixel(3, 540).r
	var edge := normal.get_pixel(3, 540).r
	var reduced := quiet.get_pixel(3, 540).r
	check(rim > flash.get_pixel(92, 540).r and edge < reduced and reduced < (edge + rim) * 0.5,
		"Edge response tapers into the cockpit and respects reduced effects")
	check(normal.get_region(aim).get_data() == flash.get_region(aim).get_data(),
		"Impact light leaves the sight unchanged")
	hud.settings["reduced_effects"] = false

func check_dispatch() -> void:
	const Tags := preload("res://scripts/flight_tags.gd")
	var camera := Camera3D.new()
	root.add_child(camera)
	var marker := Tags.make("DISABLE", Tags.AMBER)
	root.add_child(marker)
	background.hide()
	# The radar in the Ignis rescue projects just below the battery sign.
	var sign := Tags.place(marker, camera.project_position(Vector2(840, 498), 85), 85)
	hud.contacts.assign([{"screen": sign.get_center() + Vector2.DOWN * 21, "distance": 85,
		"label": "RADAR / JAM TRACKING", "color": Color.AQUA}])
	for inset in [Rect2(), Rect2(134, 12, 1724, 1032)]:
		hud.touch_area = inset
		await frame("dispatch" if not inset.has_area() else "dispatch-inset")
		var layout := hud.flight_labels
		var guard := Rect2(layout.project(sign.position), sign.size / layout.scale)
		var clear := layout.tags.size() == 1 and layout.leaders.size() == 2
		for box in layout.tags:
			clear = clear and not box.intersects(guard)
		for i in range(0, layout.leaders.size(), 2):
			var interval := layout._span(guard, layout.leaders[i], layout.leaders[i + 1])
			clear = clear and interval.x > interval.y
		check(clear and sign.has_area(), "Both the radar text and its leader clear the rescue label")
	hud.touch_area = Rect2()
	marker.hide()
	await frame()
	check(not hud.flight_labels.blocked.has(sign), "Hidden dispatch labels release their reserved space")
	hud.contacts.clear()
	background.show()
	marker.free()
	camera.free()

func clear_layout() -> bool:
	var layout := hud.flight_labels
	var boxes := layout.tags.duplicate()
	boxes.append_array(layout.panels.values())
	for i in boxes.size():
		var box: Rect2 = boxes[i]
		if not layout.glass.encloses(box) or box.intersects(layout.combiner):
			return false
		if box.grow(33).has_point(layout.project(hud.cursor)):
			return false
		if hud.guide_radius > 0 and box.grow(hud.guide_radius / layout.scale + 16).has_point(layout.project(hud.guide_center)):
			return false
		for j in i:
			if box.intersects(boxes[j]):
				return false
		for index in range(0, layout.leaders.size(), 2):
			var start := layout.leaders[index]
			var end := layout.leaders[index + 1]
			var corners := PackedVector2Array([box.position + Vector2.ONE, Vector2(box.end.x - 1, box.position.y + 1),
				box.end - Vector2.ONE, Vector2(box.position.x + 1, box.end.y - 1)])
			for edge in 4:
				if Geometry2D.segment_intersects_segment(start, end, corners[edge], corners[(edge + 1) % 4]) != null:
					return false
	for i in range(0, layout.leaders.size(), 2):
		for j in range(0, i, 2):
			if Geometry2D.segment_intersects_segment(layout.leaders[i], layout.leaders[i + 1],
					layout.leaders[j], layout.leaders[j + 1]) != null:
				return false
	return true

func check_warnings() -> void:
	hud.fork_notice = "FORK IN 10s  /  RELAY WALKER\nLEFT: PAD COURIER     RIGHT: RELAY WALKER"
	hud.campaign.assisted = true
	hud.campaign.credits = 973410
	hud.campaign.combat_score = 12863129
	hud.release_fire_hint = true
	hud.story_seconds = 100.0
	hud.story_speaker = "CLINIC KEEPER"
	hud.story_caption = "Stop there. Under the awning, everyone. We'll take the covered ramp."
	hud.radio_speaker = "FROST COURT"
	hud.radio_caption = "I buried the ward records under a mile of ice. Last night the drill picked up a heartbeat. This morning there are two."
	hud.message = "FROST / STEERING DAMPED FOR 2s / SHIFT REMAINS AVAILABLE"
	hud.message_until = INF
	hud.flight.last_impact = "CRYO FROST"
	hud.flight.heat = 86
	hud.flight.hit_flash = 0.06
	hud.contacts.assign([
		{"screen": Vector2(960, 500), "distance": 74, "color": Color.RED, "boss_part": true,
			"focused_module": "LEFT RADAR / DISRUPT GUIDANCE", "shielded": false},
		{"screen": Vector2(932, 487), "distance": 82, "color": Color.RED, "boss_part": true, "shielded": true},
		{"screen": Vector2(811, 452), "distance": 56, "label_screen": Vector2(811, 411),
			"label": "BROOD / HOLD FIRE", "urgent": true, "color": Color.RED},
		{"screen": Vector2(1115, 450), "distance": 41, "label": "ICE / SHOOT TO CLEAR", "urgent": true, "color": Color.ORANGE},
	])
	hud.guide_center = Vector2(1030, 510)
	hud.guide_radius = 85
	hud.guide_progress = 0.65
	hud.guide_locked = true
	hud.salvage_contacts.assign([Vector2(653, 481), Vector2(1280, 545)])
	hud.incoming.assign([Vector2(1040, 372), Vector2(1426, -100), Vector2(2190, 919), Vector2(1426, 91)])
	hud.hoop_labels.assign([Vector2(1386, 550)])
	hud.show_target_ranges = true
	var seen := ["fork", "score", "guide", "message", "impact", "release", "story", "intercept", "module"]
	for cursor: Vector2 in [Vector2(1030, 389), Vector2(1030, 580), Vector2.ZERO, Vector2(1920, 0), Vector2(1920, 1080), Vector2(0, 1080)]:
		hud.cursor = cursor
		await frame("overlap" if cursor == Vector2(1030, 389) else "")
		var panels := hud.flight_labels.panels
		check(seen.all(func(key: String) -> bool: return panels.has(StringName(key))) and clear_layout(),
			"Captions, prompts, tags and leaders stay clear with the cursor at " + str(cursor))
		check(panels[&"intercept"].get_center().y < 540 and panels[&"story"].get_center().y > 540,
			"Both radio channels retain their own screen bands")
		check(hud.flight_labels.tags.size() >= 2 and hud.flight_labels.leaders.size() >= 2, "Urgent labels and a clear connector remain visible")
		var markers := hud.flight_labels.blocked.filter(func(box: Rect2) -> bool: return box.size == FlightHUD.INCOMING_SIZE)
		check(markers.size() == hud.incoming.size() and markers.all(func(box: Rect2) -> bool:
			return hud.flight_labels.glass.encloses(box) and not panels.values().any(func(other: Rect2) -> bool: return box.intersects(other))),
			"Clamped incoming bearings stay inside the glass and clear of all instructions")
		hud.guide_locked = not hud.guide_locked
	hud.show_target_text = false
	await frame("no_target_text")
	var layout := hud.flight_labels
	check(layout.tags.is_empty() and layout.leaders.is_empty() and not layout.panels.has(&"module") and not layout.panels.has(&"guide"),
		"Hide target text suppresses names, salvage, ranges, module and transfer captions")
	check(layout.panels.has(&"release") and layout.panels.has(&"story") and layout.blocked.any(func(b: Rect2) -> bool: return b.size == Vector2.ONE * 54),
		"Target brackets, pilot prompts and transmissions survive decluttering")
	hud.show_target_ranges = false
	hud.contacts[0].impact_armor = .42
	hud.contacts[0].impact_alpha = 1.
	hud.boss_fraction = .42
	await frame("boss_hits")
	check(layout.tags.size() == 1 and layout.tags[0].size.y < 16 and not layout.panels.has(&"module") and clear_layout(),
		"A hit gives a compact graphical meter with both optional overlays hidden")
	hud.contacts[0].erase("impact_armor")
	await frame()
	check(layout.tags.is_empty(), "No meter on an unstruck or merely focused module")
	hud.boss_fraction = -1
	hud.show_target_ranges = true
	hud.show_target_text = true
	hud.cursor = Vector2(1070, 499)
	hud.touch_area = Rect2(134, 0, 1724, 1056)
	await frame("touch")
	check(clear_layout() and not hud.flight_labels.panels.has(&"keys") and hud.flight_labels.panels.has(&"release"),
		"An inset mobile layout leaves room for the thumb controls and omits keyboard hints")
	hud.touch_area = Rect2()
	hud.radio_caption = "They're waking up down here."
	hud.radio_speaker = "WARD NURSE"
	hud.guide_progress = -1
	await frame()
	check(not hud.flight_labels.panels.has(&"guide") and clear_layout(), "A single-pass transfer clears the hold caption on a speaker change")

func check_status() -> void:
	hud.fork_notice = ""
	hud.story_seconds = 0
	hud.radio_caption = ""
	hud.release_fire_hint = false
	hud.message_until = 0.0
	hud.flight.damage_flash = 0
	hud.guide_radius = 0
	hud.cursor = Vector2(960, 540)
	hud.salvage_contacts.clear()
	hud.incoming.clear()
	hud.contacts.assign([{"screen": Vector2(620, 452), "distance": 41, "color": Color.ORANGE}])
	var belt := MissionWorld.new()
	hud.sensors.belt = belt
	hud.campaign.phase = "asteroids"
	belt.hoop_results.assign([true, false])
	await frame("belt")
	var score: Rect2 = hud.flight_labels.panels[&"score"]
	check(clear_layout() and hud.flight_labels.tags.size() == 1, "Assisted score, all three hoop states and an enabled range fit")
	var controls := FlightHUD.TouchControls.new()
	root.add_child(controls)
	hud.touch_controls = controls
	controls.show()
	controls.set_avionics(hud.flight, true)
	controls.systems_open = true
	await frame("touch-avionics")
	var panel := controls.panel_rect(controls.safe_rect())
	check(hud.flight_labels.panels.has(&"score") and not panel.intersects(hud.flight_labels.panels[&"score"]),
		"The mobile score moves clear of the open avionics panel")
	hud.touch_controls = null
	controls.free()
	hud.show_target_ranges = false
	belt.hoop_results.append(false)
	await frame()
	check(hud.flight_labels.tags.is_empty(), "The range switch clears projected distances")
	var pilot := Camera3D.new()
	root.add_child(pilot)
	var through := Vector3(0, 0, -110)
	hud.track_transfer(pilot, through, 2.0, -1.0)
	var centered := await frame()
	check(hud.guide_center.is_equal_approx(hud.cursor) and hud.guide_radius == 22.0,
		"Transfer ticks follow the true projected centre independently of the sight")
	hud.track_transfer(pilot, through + Vector3.RIGHT * 280, 3.0, 0.2)
	var clear := await frame()
	var opening := Rect2i(934, 514, 52, 52)
	check(not hud.flight_labels.panels.has(&"guide") and centered.get_region(opening).get_data() != clear.get_region(opening).get_data(),
		"An aligned pallet keeps its marks and a fully off-screen guide has no floating caption")
	pilot.free()
	hud.sensors.belt = null
	belt.free()
	hud.flight.training = true
	await frame()
	check(hud.flight_labels.panels[&"score"].size.y < score.size.y and clear_layout(), "Training collapses the score strip")
	check(hud.flight_labels.panels.has(&"keys") != OS.has_feature("android"), "Desktop help is absent on Android")

func check(ok: bool, label: String) -> void:
	if ok:
		print("PASS: ", label)
	else:
		push_error(label)
		failures += 1
