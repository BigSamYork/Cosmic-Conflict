class_name CockpitInstruments
extends Control

const PilotBindings := preload("res://scripts/pilot_bindings.gd")
const SOURCE_SIZE := Vector2(1376, 768)
const ATLAS_SIZE := Vector2(1024, 512)
const PANELS: Dictionary = {
	# Reflected window normal in local UV, distance from centre and intensity.
	"combiner": {"rect": Rect2(0, 0, 512, 128), "light": Vector4(0.57, 0.82, -0.31, 0.083),
		"corners": [Vector2(504, 98), Vector2(871, 98), Vector2(847, 188), Vector2(528, 188)]},
	"left": {"rect": Rect2(0, 128, 256, 224), "light": Vector4(-0.77, 0.64, -0.28, 0.067),
		"corners": [Vector2(243, 628), Vector2(361, 578), Vector2(410, 692), Vector2(292, 742)]},
	"right": {"rect": Rect2(256, 128, 256, 224), "light": Vector4(0.82, 0.57, -0.36, 0.074),
		"corners": [Vector2(1014, 578), Vector2(1132, 628), Vector2(1083, 742), Vector2(965, 692)]},
	"radar": {"rect": Rect2(512, 128, 256, 224), "light": Vector4(0.14, 0.99, -0.32, 0.039),
		"corners": [Vector2(616, 633), Vector2(759, 633), Vector2(775, 764), Vector2(600, 764)]},
	"shield_gauges": {"rect": Rect2(512, 0, 256, 128), "light": Vector4(-0.51, 0.86, -0.15, 0.049),
		"corners": [Vector2(446, 616), Vector2(584, 616), Vector2(584, 698), Vector2(446, 698)]},
	"ammo_gauges": {"rect": Rect2(768, 0, 256, 128), "light": Vector4(0.43, 0.90, -0.30, 0.057),
		"corners": [Vector2(791, 616), Vector2(929, 616), Vector2(929, 698), Vector2(791, 698)]}
}
const CYAN := Color("#8edee6")
const WHITE := Color("#ebf7f9")
const MUTED := Color("#9cb5bf")
const AMBER := Color("#ffbf77")
const ALERT := Color("#ff947b")
const RULE := Color("#41606d")
const DARK := Color("#06141a")
const SCOPE_CENTER := Vector2(128, 121)
const SCOPE_RADIUS := Vector2(97, 59)

var flight: FlightState
var campaign: CampaignState
var phase_title: String = ""
var objective: String = ""
var release_fire_hint := false
var incoming_count: int = 0
var boss_fraction: float = -1.0
var boss_hits := 0
var boss_warning := ""
var show_target_ranges := false
var radar_contacts: Array[Dictionary] = []
var scope_range := 360.0
var intercept_seconds := INF
var collision_seconds := INF
var escape_side := 1.0
var fps: float = 60.0
var blast_warning: bool = false
var tractor_active: bool = false
var web_warning: bool = false
var radar_jam: float = 0.0
var thermal_warning: bool = false
var vent_warning: bool = false
var frost_warning: bool = false
var gate_warning: bool = false
var acid_warning: bool = false
var in_transit: bool = false
var transit_seconds: int = 0
var reduced_effects := false
var font: Font = ThemeDB.fallback_font
var _briefing := ""
var _rows := PackedStringArray()

static func artwork_transform(viewport_size: Vector2) -> Transform2D:
	var factor: float = maxf(viewport_size.x / SOURCE_SIZE.x, viewport_size.y / SOURCE_SIZE.y)
	return Transform2D(Vector2(factor, 0), Vector2(0, factor), (viewport_size - SOURCE_SIZE * factor) * 0.5)

static func inverse_projection(corners: PackedVector2Array) -> Basis:
	assert(corners.size() == 4)
	var p: Vector2 = corners[0]
	var q: Vector2 = corners[1]
	var r: Vector2 = corners[2]
	var s: Vector2 = corners[3]
	var difference: Vector2 = p - q + r - s
	var g: float = 0.0
	var h: float = 0.0
	if difference.length_squared() > 0.00001:
		var a: Vector2 = q - r
		var b: Vector2 = s - r
		var determinant: float = a.cross(b)
		assert(absf(determinant) > 0.00001)
		g = difference.cross(b) / determinant
		h = a.cross(difference) / determinant
	var matrix := Basis(
		Vector3(q.x - p.x + g * q.x, q.y - p.y + g * q.y, g),
		Vector3(s.x - p.x + h * s.x, s.y - p.y + h * s.y, h),
		Vector3(p.x, p.y, 1.0))
	return matrix.inverse()

func _width(text: String, pixels: int) -> float:
	return font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, pixels).x

func _line(x: float, y: float, width: float, text: String, pixels: int, color: Color, align := HORIZONTAL_ALIGNMENT_LEFT) -> void:
	# Limit a line to its own legend field, even with changing credit totals
	# or a high refresh rate. Never sample a neighbouring instrument cell.
	var span := _width(text, pixels)
	if span > width:
		pixels = maxi(10, floori(pixels * width / span))
		while pixels > 10 and _width(text, pixels) > width:
			pixels -= 1
	draw_string(font, Vector2(x, y), text, align, width, pixels, color)

func _draw() -> void:
	if flight == null:
		return
	for kind: String in PANELS:
		var rect: Rect2 = PANELS[kind].rect
		draw_set_transform(rect.position)
		match kind:
			"combiner": _combiner()
			"left": _left_mfd()
			"right": _right_mfd()
			"radar": _radar()
			"shield_gauges": _gauges(flight.shield_fraction(), false)
			"ammo_gauges": _gauges(flight.heat / 100.0, true)
	draw_set_transform(Vector2.ZERO)

func objective_rows(text: String) -> PackedStringArray:
	# A balanced break avoids a lone word next to the clock. Prefer the
	# authored phrase separator when both complete phrases fit.
	if _width(text, 19) <= 470:
		return PackedStringArray([text])
	var best := INF
	var split := -1
	for at in range(1, text.length() - 1):
		if text[at] != " " or text[at + 1] == "/":
			continue
		var a := _width(text.left(at), 19)
		var b := _width(text.substr(at + 1), 19)
		var score := maxf(a, b)
		if text[at - 1] == "/" and score <= 470:
			score -= 96
		if score < best:
			best = score
			split = at
	if split < 0:
		return PackedStringArray([text])
	return PackedStringArray([text.left(split), text.substr(split + 1)])

func _combiner() -> void:
	# During transit the director supplies the active leg fraction in
	# boss_fraction. Its clock counts down across the entire transit.
	var progress := flight.course_progress()
	var tag := ""
	if in_transit:
		progress = maxf(0.0, boss_fraction)
		tag = "LEG"
	elif boss_fraction >= 0.0:
		progress = boss_fraction
		tag = "%d HITS  /  BOSS" % boss_hits
	progress = clampf(progress, 0.0, 1.0)
	var readout_width := 183 if not in_transit and boss_fraction >= 0 else 99
	_line(20, 23, 472 if tag.is_empty() else 464 - readout_width, phase_title, 18, CYAN)
	if not tag.is_empty():
		_line(492 - readout_width, 23, readout_width, "%s %d%%" % [tag, roundi(progress * 100)], 16, AMBER, HORIZONTAL_ALIGNMENT_RIGHT)
	if _briefing != objective:
		_briefing = objective
		_rows = objective_rows(objective)
	if _rows.size() == 2:
		_line(20, 45, 472, _rows[0], 19, WHITE)
		_line(20, 67, 472, _rows[1], 19, WHITE)
	elif not _rows.is_empty():
		_line(20, 56, 472, _rows[0], 23, WHITE)
	if not in_transit and is_inf(flight.duration):
		_line(20, 101, 92, "%d m/s" % roundi(flight.speed), 25, WHITE)
	else:
		var seconds := transit_seconds if in_transit else int(flight.elapsed)
		_line(20, 101, 92, "%02d:%02d" % [seconds / 60, seconds % 60], 29, WHITE)
	draw_line(Vector2(119, 79), Vector2(119, 103), RULE, 2)
	_director()
	draw_rect(Rect2(20, 111, 472, 5), Color("#233e4a"))
	if progress > 0.0:
		draw_rect(Rect2(20, 111, 472 * progress, 5), CYAN if in_transit else AMBER)
	for i in range(1, 10):
		draw_rect(Rect2(roundf(20.0 + 47.2 * i), 111, 1, 5), DARK)

func _alert(text: String, tint: Color) -> void:
	_line(132, 98, 360, text, 18, tint)

func _director() -> void:
	if in_transit:
		_alert("TRANSIT / TIME TO ARRIVAL", CYAN)
	elif not boss_warning.is_empty():
		_alert(boss_warning, ALERT)
	elif flight.roll_remaining > 0:
		_alert("BARREL ROLL / DEFLECTING", CYAN)
	elif intercept_seconds < 2.5:
		var roll := "ROLL" if OS.has_feature("android") else "ROLL [%s]" % PilotBindings.caption("barrel_roll")
		_alert("MISSILE %.1fs / BREAK OR %s" % [intercept_seconds, roll], ALERT)
	elif collision_seconds < FlightDeckSensors.WARNING_WINDOW:
		var warning := "IMPACT %.1fs / EVADE" % collision_seconds
		if escape_side != 0:
			warning = "PULL %s / IMPACT %.1fs" % ["LEFT" if escape_side < 0 else "RIGHT", collision_seconds]
		_alert(warning, AMBER)
	elif blast_warning:
		_alert("VOLATILE BLAST / CLEAR THE AREA", Color("#f3a2ee"))
	elif thermal_warning:
		_alert("THERMAL SWEEP / DODGE UP OR DOWN", ALERT)
	elif acid_warning:
		_alert("CORROSIVE GEYSER / KEEP CLEAR", AMBER)
	elif flight.frost_remaining > 0:
		_alert(("FROST / STEERING 65%% / %.1fs" if flight.frost_slowdown else "ICE IMPACT / %.1fs") % flight.frost_remaining, CYAN)
	elif frost_warning:
		_alert("FROST FISSURE / KEEP CLEAR", CYAN)
	elif gate_warning:
		_alert("SIDE LASER GATES / CENTER LANE CLEAR", AMBER)
	elif web_warning:
		_alert("LASER WEB / SHOOT A NODE OR DODGE", AMBER)
	elif tractor_active:
		_alert("TRACTOR LOCK / RECOVERING MINERALS", CYAN)
	elif flight.evade_remaining > 0:
		_alert("EVASIVE SHIFT / DEFLECTING", CYAN)
	elif incoming_count > 0:
		_alert("%02d INCOMING / SHOOT OR EVADE" % incoming_count, ALERT)
	elif flight.overheat_remaining > 0:
		_alert("OVERHEAT / VENTING %.1fs" % flight.overheat_remaining, ALERT)
	elif radar_jam > 0:
		_alert("TURRET TRACKING JAMMED / %.1fs" % radar_jam, CYAN)
	elif vent_warning:
		_alert("HEAT VENT / KEEP CLEAR OF THE PLUME", AMBER)
	elif flight.precision_hold:
		_alert("LINE HELD / GUNS FREE", CYAN)
	elif flight.autopilot_active:
		_alert("AUTOPILOT / GUNS FREE", CYAN)
	else:
		_alert("MANUAL / THROTTLE %d%%" % flight.throttle_percent, MUTED)

func _left_mfd() -> void:
	_line(16, 31, 224, "TRAINING SHIELD" if flight.training else "DEFLECTOR", 21, CYAN)
	var low := flight.shields < 0.20 * flight.max_shields
	if flight.max_shields <= 0:
		_line(16, 75, 224, "NOT FITTED", 30, AMBER)
	else:
		_line(16, 76, 88, "%03d" % int(flight.shields), 39, AMBER if low else WHITE)
		_line(109, 75, 120, "/  %03d" % int(flight.max_shields), 26, MUTED)
	# The inset Android ROLL key follows this divider. Reserve rows 85–111.
	draw_line(Vector2(16, 98), Vector2(240, 98), RULE, 2)
	_line(16, 135, 64, "HULL", 19, MUTED)
	if flight.training:
		_line(88, 135, 152, "SAFE", 24, WHITE)
	else:
		var critical := flight.hull < 0.3 * flight.max_hull
		_line(88, 135, 58, "%03d" % int(flight.hull), 28, ALERT if critical else WHITE)
		_line(153, 134, 87, "/ %03d" % int(flight.max_hull), 22, MUTED)
	var touch := OS.has_feature("android")
	var reserve := "SYS / SURGE READY" if touch else "SURGE [%s] READY" % PilotBindings.caption("shield_surge")
	if flight.surge_remaining > 0.0:
		reserve = "SURGE %ds" % ceili(flight.surge_remaining)
	if flight.training:
		reserve = "%02d SHIELD HITS" % flight.impacts
	elif flight.max_shields <= 0:
		reserve = "HULL EXPOSED"
	elif flight.shields < flight.max_shields:
		reserve = "RESTART %.1fs" % flight.recharge_delay if flight.recharge_delay > 0.0 else "CHARGING / " + reserve
	_line(16, 169, 224, reserve, 18, MUTED)
	var evade := "DASH" if touch else "%s / %s" % [PilotBindings.caption("evade"), PilotBindings.caption("barrel_roll")]
	evade += " READY" if flight.evade_cooldown <= 0 else " %.1fs" % flight.evade_cooldown
	var flares := campaign != null and campaign.countermeasures and not flight.training
	_line(16, 202, 147 if flares else 224, evade, 18, CYAN)
	if flares:
		var stock := "FLARE" if touch else "[%s]" % PilotBindings.caption("countermeasures")
		stock += " ×%d" % campaign.flares if flight.countermeasure_cooldown <= 0 else " %.1fs" % flight.countermeasure_cooldown
		_line(166, 202, 74, stock, 18, CYAN if campaign.flares > 0 else AMBER, HORIZONTAL_ALIGNMENT_RIGHT)

func _right_mfd() -> void:
	var primary: String = ["PULSE", "PLASMA", "TACHYON"][flight.primary_level]
	var venting := flight.overheat_remaining > 0
	var status := "VENTING" if venting else "BURST" if flight.heat_governor else "ONLINE"
	_line(16, 31, 126, primary, 23, WHITE)
	_line(145, 30, 95, "LOCKED" if release_fire_hint else status, 16, ALERT if venting else CYAN, HORIZONTAL_ALIGNMENT_RIGHT)
	_line(16, 62, 224, flight.primary_damage_label(), 22, WHITE)
	if flight.training and not flight.training_heat_active():
		_line(16, 93, 224, "TRAINING / NO HEAT", 18, MUTED)
	else:
		_line(16, 93, 130, "HEAT %02d%%" % int(flight.heat), 20, ALERT if venting or flight.heat >= 90 else AMBER)
		if venting:
			_line(151, 93, 89, "%.1fs" % flight.overheat_remaining, 20, ALERT, HORIZONTAL_ALIGNMENT_RIGHT)
	if campaign != null and not flight.training and campaign.owns_secondary(campaign.selected_secondary):
		var weapon := campaign.selected_secondary
		var label := "SWARM" if weapon == "swarm" else "EMP NOVA" if weapon == "emp" else "CONC"
		var launches := floori(float(flight.ammo) / CampaignState.SECONDARIES[weapon].ammo)
		var tint := AMBER if launches <= 1 else WHITE
		_line(16, 122, 134, "%s ×%d" % [label, launches], 18, tint)
		_line(154, 122, 86, "%02d AMMO" % flight.ammo, 17, tint, HORIZONTAL_ALIGNMENT_RIGHT)
	else:
		_line(16, 122, 224, "NO SECONDARY FITTED", 17, MUTED)
	draw_line(Vector2(16, 133), Vector2(240, 133), RULE, 2)
	_line(16, 156, 224, "POWER / " + flight.power_mode.to_upper(), 17, CYAN)
	var credits: int = campaign.credits if campaign != null and not flight.training else 0
	_line(16, 181, 224, "%d CR" % credits, 17, MUTED)
	_line(16, 206, 105, "%02d m/s" % int(flight.speed), 17, MUTED)
	_line(128, 206, 112, "%03d FPS" % int(fps), 17, MUTED, HORIZONTAL_ALIGNMENT_RIGHT)

func _scope_grid() -> void:
	# The antenna beam is a soft sector behind the graticule and returns.
	# Tying it to flight time also freezes the sweep on pause.
	if not reduced_effects:
		var bearing := fmod(flight.elapsed * 1.7, TAU)
		var fan := PackedVector2Array([SCOPE_CENTER])
		var colors := PackedColorArray([Color(CYAN, 0.035)])
		for i in 13:
			var weight := i / 12.0
			fan.append(SCOPE_CENTER + Vector2.from_angle(bearing - 0.75 * (1.0 - weight)) * SCOPE_RADIUS)
			colors.append(Color(CYAN, 0.16 * weight * weight))
		draw_polygon(fan, colors)
		draw_line(SCOPE_CENTER, fan[-1], Color(CYAN, 0.24), 1.3, true)
	for ring in range(1, 4):
		var path := PackedVector2Array()
		for j in 49:
			path.append(SCOPE_CENTER + Vector2.from_angle(j * TAU / 48) * SCOPE_RADIUS * (ring / 3.0))
		draw_polyline(path, Color("#46707c") if ring == 3 else Color("#30505c"), 1.45, true)
	for j in 24:
		var dir := Vector2.from_angle(j * TAU / 24)
		var outer := SCOPE_CENTER + dir * SCOPE_RADIUS
		var major := j % 3 == 0
		if j % 6 == 0:
			draw_line(SCOPE_CENTER + dir * 10, outer, Color("#314c5a"), 1.2, true)
		draw_line(outer, outer - dir * (7 if major else 3.5), MUTED if major else RULE, 1.6, true)
	draw_colored_polygon(PackedVector2Array([SCOPE_CENTER + Vector2(0, -7),
		SCOPE_CENTER + Vector2(5, 5), SCOPE_CENTER + Vector2(0, 3), SCOPE_CENTER + Vector2(-5, 5)]), WHITE)

func _scope_dropout() -> void:
	var tick := 0.0 if reduced_effects else floorf(flight.elapsed * 8.0)
	# Restrict the broken bands to the ellipse, away from range and timer.
	for i in 6:
		var phase := i * 7.927 + tick * 1.34
		var y := (i - 2.5) * 17.5 + 4.0 * sin(phase)
		var dy := minf(1.0, (absf(y) + 5.0) / SCOPE_RADIUS.y)
		var half := SCOPE_RADIUS.x * sqrt(1.0 - dy * dy)
		var line := SCOPE_CENTER + Vector2(-half, y)
		var depth := 3.0 + fposmod(cos(phase) * 51.0, 6.0)
		draw_line(line, line + Vector2.RIGHT * half * 2, Color("#041818cd"), depth)
		for band in 3:
			var offset := fposmod(sin(phase + band * 1.241) * 41.0, 0.72)
			var width := fposmod(cos(phase * 0.42 + band) * 30.0, 0.19) + 0.076
			var start := line + Vector2(offset * half * 2, (band - 1) * depth * 0.36)
			draw_line(start, start + Vector2.RIGHT * width * half * 2, Color("#91ba8390"), 1.7, true)
	_line(16, 211, 224, "SPORE STATIC   %.1fs" % flight.radar_static_remaining, 19, AMBER, HORIZONTAL_ALIGNMENT_CENTER)

func _scope_return(contact: Dictionary) -> void:
	var point: Vector2 = contact.point
	var at := SCOPE_CENTER + point * SCOPE_RADIUS
	var kind: StringName = contact.get("kind", &"hostile")
	var tint := MUTED
	match kind:
		&"missile", &"hostile": tint = Color("#ff7a68")
		&"danger": tint = AMBER
		&"salvage": tint = Color("#8de4b3")
		&"objective": tint = Color("#ffde92")
	var selected: bool = contact.get("selected", false)
	if selected:
		draw_circle(at, 10.0, Color("#040e16d0"), true, -1, true)
		draw_arc(at, 10.0, 0, TAU, 20, WHITE, 2.2, true)
	elif kind != &"obstacle":
		draw_circle(at, 5.9, Color("#030f18cb"), true, -1, true)
	var altitude: float = contact.get("altitude", 0.0)
	if absf(altitude) > 18.0:
		var stem := at + Vector2(5.0, 0.0)
		var end := stem - Vector2(0.0, signf(altitude) * clampf(6.0 + absf(altitude) * 0.04, 6.0, 12.0))
		draw_line(stem, end, tint, 1.7, true)
		draw_line(end, end + Vector2(3.5, 0), tint, 1.7, true)
	match kind:
		&"missile", &"hostile":
			draw_colored_polygon(PackedVector2Array([at + Vector2(0, -5), at + Vector2(5, 4), at + Vector2(-5, 4)]), tint)
			if kind == &"missile":
				draw_arc(at, 7, 0, TAU, 16, tint, 1.9, true)
		&"danger":
			draw_colored_polygon(PackedVector2Array([at + Vector2.UP * 5, at + Vector2.RIGHT * 5,
				at + Vector2.DOWN * 5, at + Vector2.LEFT * 5]), tint)
		&"salvage":
			draw_line(at - Vector2(5, 0), at + Vector2(5, 0), tint, 2.5, true)
			draw_line(at - Vector2(0, 5), at + Vector2(0, 5), tint, 2.5, true)
		&"objective":
			draw_rect(Rect2(at - Vector2(4, 4), Vector2(8, 8)), tint, false, 2.1)
		_:
			draw_circle(at, 3, tint, true, -1, true)

func _radar() -> void:
	_line(16, 29, 174, "TAC / %d m" % roundi(scope_range), 21, CYAN)
	var key := "SYS" if OS.has_feature("android") else "[%s]" % PilotBindings.caption("radar_range")
	_line(176, 28, 64, key, 16, MUTED, HORIZONTAL_ALIGNMENT_RIGHT)
	_line(94, 49, 68, "FWD", 14, MUTED, HORIZONTAL_ALIGNMENT_CENTER)
	_scope_grid()
	if flight.radar_static_remaining > 0.0:
		_scope_dropout()
		return
	# Selection takes precedence even when a nearby missile sorts first.
	var selected := -1
	for i in range(radar_contacts.size() - 1, -1, -1):
		if radar_contacts[i].get("selected", false) and selected == -1:
			selected = i
		else:
			_scope_return(radar_contacts[i])
	if selected >= 0:
		_scope_return(radar_contacts[selected])
	var summary := "CLEAR"
	if not radar_contacts.is_empty():
		var first := radar_contacts[maxi(0, selected)]
		summary = String(first.get("kind", "TRACK")).to_upper()
		if show_target_ranges:
			summary += " %dm" % roundi(first.get("distance", 0.0))
	_line(16, 211, 178, summary, 18, WHITE)
	_line(196, 211, 44, "%02d" % radar_contacts.size(), 19, CYAN, HORIZONTAL_ALIGNMENT_RIGHT)

func _gauges(fraction: float, thermal: bool) -> void:
	# Five consecutive 20% channels at the original panel slot centres.
	var venting := thermal and flight.overheat_remaining > 0
	for i in 5:
		var level := clampf(fraction * 5.0 - i, 0.0, 1.0)
		var x := (i + 0.5) * 256.0 / 5.0
		var slot := Rect2(x - 8, 10, 16, 85)
		var tint := CYAN
		if thermal:
			tint = AMBER.lerp(Color("#ff704e"), smoothstep(0.6, 1.0, (i + level) / 5.0))
			if venting:
				tint = Color("#ff654e")
		draw_rect(slot.grow(2.5), Color("#38505b"))
		draw_rect(slot.grow(1), Color("#030b11"))
		draw_rect(slot, Color("#142832"))
		for mark in 5:
			var y := slot.position.y + mark * slot.size.y / 4
			var width := 7.5 if mark % 2 == 0 else 4.0
			draw_line(Vector2(x - 13 - width, y), Vector2(x - 13, y), MUTED if mark % 2 == 0 else RULE, 1.5)
		if thermal and i == 4:
			# The upper half of the last channel spans 90–100% heat.
			draw_rect(Rect2(x - 8, 10, 16, 42.5), Color("#522a28"))
			draw_rect(Rect2(x + 12, 10, 3, 42.5), Color("#e47858"))
		if level > 0.0:
			var top := maxf(10.0, slot.end.y - maxf(1.8, level * slot.size.y))
			var surface := PackedVector2Array([Vector2(x - 7, top), Vector2(x + 7, top),
				Vector2(x + 7, slot.end.y), Vector2(x - 7, slot.end.y)])
			var edge := Color(tint, 0.88)
			var base := Color(tint, 0.44)
			draw_polygon(surface, PackedColorArray([edge, edge, base, base]))
			draw_rect(Rect2(x - 7, top, 14, minf(2.6, slot.end.y - top)), tint.lerp(WHITE, 0.55))
		_line(x - 20, 118, 40, str((i + 1) * 20), 16, ALERT if thermal and i == 4 else MUTED, HORIZONTAL_ALIGNMENT_CENTER)
