extends SceneTree
## Non-flight console regression checks. Run with a renderer to also check
## the silhouette, transparent gutter and visible coverage of each preview.

const CantinaAudio := preload("res://scripts/cantina_audio.gd")
var hud: FlightHUD
var failures := 0
var capture_dir := ""
var native := false

func _initialize() -> void:
	call_deferred("_run")

func _check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)

func _settle(screen: String) -> Rect2:
	await process_frame
	await process_frame
	var bounds := hud.menu.get_global_rect()
	_check(bounds.size.y > 44.0 and root.get_visible_rect().encloses(bounds), "%s outside viewport or collapsed %s" % [screen, bounds])
	for child: Control in hud.menu.find_children("*", "Control", true, false):
		if not child.is_visible_in_tree():
			continue
		if child is Label:
			_check(child.get_visible_line_count() >= child.get_line_count(), "%s cut off %s" % [screen, child.text])
		if child is BaseButton or child is Label or child is LineEdit or child is Range:
			_check(bounds.grow(1.0).encloses(child.get_global_rect()), "%s crossed the panel at %s" % [screen, child.name])
	return bounds

func _preview(id: String, level: int) -> void:
	var display: TextureRect = hud.menu.find_child("MarketPreview", true, false)
	_check(display != null, "Missing preview of " + id)
	if display == null or not native:
		return
	await RenderingServer.frame_post_draw
	var image := display.texture.get_image()
	var size := image.get_size()
	var silhouette := image.get_used_rect()
	var safe := Rect2i(Vector2i.ZERO, size).grow(-9)
	var ratio := maxf(float(silhouette.size.x) / size.x, float(silhouette.size.y) / size.y)
	_check(safe.encloses(silhouette) and ratio > 0.65, "%s level %d preview %s in %s" % [id, level, silhouette, size])
	if not capture_dir.is_empty():
		var frame := root.get_texture().get_image()
		var scale := Vector2(frame.get_size()) / root.get_visible_rect().size
		var bounds := display.get_global_rect()
		var area := Rect2i(Vector2i(bounds.position * scale), Vector2i(bounds.size * scale))
		frame.get_region(area).save_png(capture_dir.path_join("studio-%s-%d.png" % [id, level]))

func _run() -> void:
	native = DisplayServer.get_name() != "headless"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-dir="):
			capture_dir = arg.trim_prefix("--capture-dir=")
			DirAccess.make_dir_recursive_absolute(capture_dir)
	root.content_scale_size = Vector2i(1920, 1080)
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
	root.size = Vector2i(1920, 1080)
	hud = FlightHUD.new()
	hud.flight = FlightState.new()
	root.add_child(hud)
	hud.can_resume = true
	hud.show_menu("title", {})
	var first := await _settle("title")
	_check(first.position.x > 850 and first.size.y < 140, "Startup navigation must leave the central hangar unobstructed")
	hud.show_menu("title", {})
	_check(first.is_equal_approx(await _settle("repeated title")), "Reopening an identical screen changed its backing")
	hud.show_menu("title_settings", {})
	await _settle("sound settings")
	var crowd := hud.menu.find_child("crowd_volume", true, false) as HSlider
	_check(crowd != null and crowd.value == CantinaAudio.Crowd.DEFAULT_VOLUME, "Crowd slider matches the room mix")
	hud.show_menu("extras", {})
	await _settle("extras")
	var state := CampaignState.new()
	state.phase = "market"
	hud.show_sector_map(state)
	await _settle("sector selection")
	for index in 4:
		hud.show_station_hangar(state, index)
		var bar := await _settle("hangar camera %d" % index)
		_check(bar.position.x > 850 and bar.size.y < 140, "Hangar controls intrude on the central view")
	var docked := preload("res://tests/pilot_fixture.gd").docked()
	hud.show_sector_map(docked, "exchange")
	await _settle("trade header")
	var header := hud.station_nav.get_global_rect()
	var badge := hud.station_status_label.text
	for index in 4:
		hud.show_station_hangar(docked, index)
		var panel := await _settle("docked hangar %d" % index)
		_check(hud.station_nav.visible and hud.station_nav.get_global_rect().is_equal_approx(header)
			and not header.intersects(panel), "Same station header as Trade, clear of cameras")
		_check(hud.station_status_label.text == badge and hud.station_nav.find_child("Station_hull", true, false) != null
			and hud.station_nav.find_child("Station_fuel", true, false) != null, "Keep hull and fuel commands in hangar")
	hud.show_station_stats(state)
	await _settle("first sortie")
	for id: String in SectorCatalog.AVAILABLE:
		var found := false
		for label: Label in hud.menu.find_children("*", "Label", true, false):
			if label.text == SectorCatalog.DISTRESS[id]:
				found = label.autowrap_mode != TextServer.AUTOWRAP_OFF and not label.clip_text
		_check(found, "Missing or truncated rescue message for " + id)
	state.credits = 1000000000
	state.assisted = true
	state.last_result = "completed"
	state.debrief.rescue = CampaignState.FIRST_RESCUE_MINIMUM
	state.sector = "thalassa"
	state.secondary = true
	state.emp_launcher = true
	state.swarm_launcher = true
	state.selected_secondary = "swarm"
	state.tractor = true
	state.countermeasures = true
	state.headlight = true
	for id: String in CampaignState.SHIPS:
		state.ship = id
		state.parked_ships.assign(["rook", "hawk", "titan", "bastion"])
		state.parked_ships.erase(id)
		for level in 3:
			state.primary_level = level
			hud.show_market(state)
			await _settle("%s market level %d" % [id, level])
			await _preview(id, level)
	hud.flight.configure_campaign(state)
	hud.show_menu("pause", {"voice_volume": 100, "music_volume": 0, "crowd_volume": 100, "graphics_quality": 2})
	await _settle("campaign pause")
	state.ship = ""
	state.credits = 0
	hud.show_market(state)
	await _settle("rescue pod")
	_check(hud.menu.find_child("MarketPreview", true, false) == null, "An ejected pilot still has a hull preview")
	var full_name := "W".repeat(40)
	hud.show_named_games([full_name], true, "A checkpoint named %s already exists." % full_name, _unused_slot, _unused_slot, _noop)
	await _settle("maximum save name")
	hud.queue_free()
	await process_frame
	print("CONSOLE_LAYOUT_FAILURES=", failures)
	quit(1 if failures else 0)

func _noop() -> void:
	pass

func _unused_slot(_slot: String) -> void:
	pass
