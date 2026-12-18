extends Node3D
## Hostile airspace shares the survey flight's terrain and controls. The
## atmospheric camera is a second, stabilised view of that same 3D world.

const Sites := preload("res://scripts/planet_sites.gd")
const Beam := preload("res://scripts/discharge_art.gd")
const PHOTO_RANGE := 148.0
const DROP_RANGE := 21.0
const PERIMETER := 238.0
const LOCK_TIME := 0.78
const PAYLOAD_LENGTH := 3.2
const COOLDOWNS := [3.2, 4.6, 4.8, 4.8]
const HOSTILE := Color("#ff745c")

var kind: String
var remaining: float
var max_hull: float
var max_shields: float
var hull: float
var shields: float
var damage := 0.0
var clock := 0.0
var hit_flash := 0.0
var shutter := 0.0
var failed := false
var launch := false
var flight := 0.0
var origin := Vector3.ZERO
var guards := Sites.GUARDS.duplicate()
var contacts: Array[Node3D] = []
var seekers: Array[EnemyMissile] = []
var scope := SubViewport.new()
var distance := INF
var locked := false
var warning := ""
var target := Vector3.ZERO
var aim: Node3D
var _host
var _base := Node3D.new()
var _optic := Camera3D.new()
var _sight_lines: Array[MeshInstance3D] = []
var _tracking := PackedVector3Array()
var _blasts: Array[DestructionEffect] = []
var _streaks: Array[MeshInstance3D] = []
var _wave: MeshInstance3D
var _warhead: Node3D
var _level := 0
var _gun_delay := 0.0
var _previous: Vector3
var _failure_delay := 1.8
var _impact_age := 99.0
var _photo_ready := false

func build(host, orders: Dictionary, save: Dictionary, level: int) -> void:
	_host = host
	_level = level
	kind = orders.kind
	remaining = orders.remaining
	hull = orders.hull
	shields = orders.shields
	max_hull = orders.max_hull
	max_shields = orders.max_shields
	if not save.is_empty() and save.kind == kind:
		remaining = minf(remaining, save.remaining)
		hull = minf(max_hull, save.hull)
		shields = minf(max_shields, save.shields)
		clock = save.clock
		damage = save.damage
		failed = save.failed
		launch = save.launch
		flight = save.flight
		origin = Vector3(save.origin[0], save.origin[1], save.origin[2])
		for i in guards.size():
			guards[i] = int(save.guards[i])
		for shot in save.seekers:
			_missile(Vector3(shot[0],shot[1],shot[2]), Vector3(shot[3],shot[4],shot[5]), shot[6])
	var pad: Node3D = host.pads[host.target_site]
	pad.hide()
	target = pad.position + Vector3.UP * 12.0
	_previous = host.hull.position
	_install(pad)
	_tracker()
	if launch and flight < 1.0:
		_deploy()
	_update_targets(_previous)
	_sight(_previous)

func snapshot() -> Dictionary:
	var missiles := []
	for shot in seekers:
		if shot.active:
			var p := shot.position
			var d := shot.direction
			missiles.append([p.x, p.y, p.z, d.x, d.y, d.z, shot.age])
	return {"kind": kind, "remaining": remaining, "clock": clock, "hull": hull, "shields": shields,
		"damage": damage, "guards": guards.duplicate(), "failed": failed, "launch": launch, "flight": flight,
		"origin": [origin.x, origin.y, origin.z], "seekers": missiles}

func _install(pad: Node3D) -> void:
	_base.transform = pad.transform
	add_child(_base)
	var spire := FleetArt.model("overlord_spire", "ground")
	spire.scale = Vector3.ONE * 0.77
	spire.position.y = 3.44
	_base.add_child(spire)
	StageArt.shadow(_base, Vector3.ZERO, Vector2(34, 26), 0.82)
	var strip := IndustrialArt.new()
	strip.rod(Vector3.DOWN * 0.24, Vector3.UP * 0.17, 26.6, IndustrialArt.SEAL, IndustrialArt.STEEL, 24)
	for i in 24:
		var b := Basis(Vector3.UP, i * TAU / 24.0)
		for r in [27, 47]:
			var p: Vector3 = b.z * r
			strip.box(p + Vector3.UP, Vector3(r * 0.235, 2.3, 1.91), IndustrialArt.IRON, 0.22, b)
			strip.box(p + Vector3.UP * 2.18, Vector3(r * 0.146, 0.19, 0.61), HOSTILE, 0.02, b, IndustrialArt.LIGHT)
			if i % 4 == 0:
				strip.rod(p, p + Vector3.UP * 6.8, 0.83, IndustrialArt.IRON, IndustrialArt.FRAME, 8, 0.58)
				strip.rod(p + Vector3.UP * 6.8, p + Vector3.UP * 7.7, 0.44, HOSTILE, IndustrialArt.LIGHT)
	var ring := strip.instance()
	ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	_base.add_child(ring)
	_base.visible = flight < 1.0
	if not _base.visible:
		_ruins()
	for i in guards.size():
		var unit: Node3D
		if i < 2:
			var p := pad.transform * Vector3(-32 if i == 0 else 32, 2.2, 21)
			var footing := VectorArt.turret_base()
			footing.position = p
			footing.scale = Vector3.ONE * 1.8
			add_child(footing)
			unit = VectorArt.turret_head() if i == 0 else FleetArt.model("boss_launcher")
			unit.position = p + Vector3.UP * 3.8
			unit.scale = Vector3.ONE * 1.8
		else:
			unit = FleetArt.model("delta")
			var jets := StationHangar.engine_streams("delta", 4.5, true)
			unit.add_child(jets)
			unit.set_meta("jets", jets)
		add_child(unit)
		unit.visible = guards[i] > 0
		contacts.append(unit)
		var line := Beam.channel(HOSTILE, 0.072, Beam.Shape.GUIDE)
		line.hide()
		add_child(line)
		_sight_lines.append(line)
		_tracking.append(Vector3.INF)

func _ruins() -> void:
	var debris := FleetArt.model("wreck_ignis_1", "ground")
	debris.transform = _base.transform
	debris.scale = Vector3.ONE * 2.0
	add_child(debris)
	StageArt.shadow(self, _base.position, Vector2(49, 49), 0.96)

func _tracker() -> void:
	# Keep the exterior craft out of its own belly camera.
	for part: GeometryInstance3D in _host.hull.find_children("*", "GeometryInstance3D", true, false):
		part.layers = 2
	scope.world_3d = get_world_3d()
	scope.size = Vector2i(416, 258)
	scope.gui_disable_input = true
	scope.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(scope)
	_optic.cull_mask = 1
	_optic.fov = 58.0
	_optic.near = 0.27
	_optic.far = 1300.0
	scope.add_child(_optic)
	_optic.make_current()

func _clear(a: Vector3, b: Vector3) -> bool:
	for j in range(1, 12):
		var point := a.lerp(b, j / 12.0)
		if point.y <= _host.basin.floor_height(Vector2(point.x, point.z)):
			return false
	return true

func _sight(pilot: Vector3) -> void:
	var offset := Vector2(target.x - pilot.x, target.z - pilot.z)
	distance = offset.length()
	var taken: bool = kind == "recon" and _host.completed_site >= 0
	var strike := kind == "strike"
	var forward := Vector2.UP.rotated(_host.yaw)
	var facing := distance < 25 or forward.dot(offset.normalized()) > 0.86
	var near := distance <= (DROP_RANGE if strike else PHOTO_RANGE)
	locked = not launch and not taken and near and facing and pilot.y <= _base.position.y + 125.0 and _clear(pilot, target)
	if taken:
		# A shutter freezes the actual scene texture. The exposure position
		# suffices to rebuild the photograph on load without saving pixels.
		if _photo_ready:
			return
		_photo_ready = true
		_optic.position = origin
		scope.render_target_update_mode = SubViewport.UPDATE_ONCE
	elif distance > 350.0 and _impact_age > 2:
		scope.render_target_update_mode = SubViewport.UPDATE_DISABLED
		return
	else:
		scope.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		_optic.position = pilot
	# Strike scope looks straight down for the final approach. The
	# recon gimbal tracks the installation while it is in front of us.
	var point := target if (not strike or distance > 76.0 or launch) else pilot + Vector3.DOWN * 50
	var up := Vector3.FORWARD if absf(_optic.position.direction_to(point).y) > 0.96 else Vector3.UP
	_optic.look_at(point, up)

func complete() -> bool:
	return _host.completed_site >= 0

func can_leave() -> bool:
	return not failed and distance >= PERIMETER and (not launch or flight >= 1.0)

func objective() -> String:
	if failed:
		return "Ship lost" if hull <= 0 else "Deadline expired"
	if complete():
		return "Return to orbit with the report" if can_leave() else "Fly clear of the %d m perimeter" % int(PERIMETER)
	if launch:
		return "Missile released. Clear the perimeter."
	if locked:
		return "Installation in frame. Take the photo." if kind == "recon" else "Over target. Release the nuclear missile."
	if distance < PHOTO_RANGE and _host.hull.position.y > _base.position.y + 125:
		return "Descend below 125 m over the base"
	if kind == "recon":
		return "Face the base within %d m for a photo" % int(PHOTO_RANGE)
	return "Fly directly over the installation"

func release() -> void:
	if complete() and can_leave():
		_host.command("orbit")
		return
	if not locked or complete() or failed or launch:
		_host._hint(objective())
		return
	origin = _host.hull.position
	locked = false
	if kind == "recon":
		_host.completed_site = _host.target_site
		shutter = 0.28
		_sight(origin)
		_host.sound.play_cue("avionics_switch")
		_host._hint("Photo secured. Leave the restricted airspace.")
	else:
		launch = true
		# Start under the actual hull, including its bank. Spawning at
		# camera height clips the round through the fuselage and the scope.
		var craft: MeshInstance3D = _host.hull.get_child(0)
		var box := craft.global_transform * craft.get_aabb()
		origin.y = box.position.y - PAYLOAD_LENGTH * 0.62
		_deploy()
		_host.sound.play_cue("secondary_concussion")
	_host.autopilot = false
	_host._checkpoint()

func _deploy() -> void:
	_warhead = VectorArt.enemy_missile(VectorArt.CYAN)
	_warhead.rotation.x = -PI / 2.0
	_warhead.scale = Vector3.ONE * PAYLOAD_LENGTH / FleetArt.mesh_for("interceptor_round").get_aabb().size.z
	_warhead.position = origin.lerp(target, flight * flight)
	add_child(_warhead)

func _impact() -> void:
	_warhead.queue_free()
	_base.hide()
	_impact_age = 0.0
	_ruins()
	_blast(target, 43.0)
	_wave = Beam.shock(Beam.Wave.REACTOR)
	_wave.position = target
	add_child(_wave)
	for i in 2:
		if guards[i] > 0:
			_destroy(i)
	_host.sound.play_reactor_blast()
	_host.completed_site = _host.target_site
	_host._hint("Direct hit. Withdraw from the base.")
	_host._checkpoint()

func _blast(point: Vector3, size: float) -> void:
	var cloud := DestructionEffect.new()
	cloud.size = size
	cloud.position = point
	cloud.reduced = VectorArt.graphics_quality == 0
	add_child(cloud)
	_blasts.append(cloud)

func _beam(from: Vector3, to: Vector3, enemy: bool) -> void:
	var beam := Beam.channel(HOSTILE, 0.29, Beam.Shape.TRACER) if enemy else PrimaryArt.segment(_level)
	Beam.align(beam, from, to)
	beam.set_meta("until", clock + 0.117)
	add_child(beam)
	_streaks.append(beam)

func _animate(delta: float) -> void:
	_impact_age += delta
	if _wave:
		var t := minf(1, _impact_age / 1.9)
		_wave.scale = Vector3(1, 0.42, 1) * (12.0 + t * 151.0)
		Beam.shock_phase(_wave, t)
		if t >= 1:
			_wave.queue_free()
			_wave = null
	for cloud in _blasts.duplicate():
		cloud.advance(delta)
		if cloud.complete():
			cloud.queue_free()
			_blasts.erase(cloud)
	for streak in _streaks.duplicate():
		if float(streak.get_meta("until")) < clock:
			streak.queue_free()
			_streaks.erase(streak)

func _destroy(i: int) -> void:
	guards[i] = 0
	contacts[i].hide()
	_sight_lines[i].hide()
	_blast(contacts[i].position, 6.0)
	_host.sound.play_cue("boss_breach")

func _hit(amount: float) -> void:
	if failed:
		return
	var absorbed := minf(amount, shields)
	shields -= absorbed
	var harm := minf(amount - absorbed, hull)
	damage += harm
	hull -= harm
	hit_flash = 0.42
	_host.sound.play_cue("hull_impact" if harm > 0 else "shield_hit")
	if hull <= 0:
		_fail()

func _fail() -> void:
	failed = true
	_host.completed_site = -1
	_host.autopilot = false
	_host.speed = 0.0
	_host.throttle = 0.0
	_host.panel.release_controls()
	if hull <= 0:
		_blast(_host.hull.position, 8.0)
		_host.sound.play_reactor_blast()
	else:
		_host.sound.play_cue("patrol_failed")

func _missile(at: Vector3, direction: Vector3, age: float) -> void:
	var rocket := EnemyMissile.new()
	rocket.direction = direction
	rocket.position = at
	rocket.age = age
	rocket.hit_pilot.connect(_hit.bind(EnemyMissile.DAMAGE))
	add_child(rocket)
	seekers.append(rocket)

func _update_targets(pilot: Vector3) -> void:
	var heading := Vector2.UP.rotated(_host.yaw)
	aim = null
	var priority := INF
	for i in contacts.size():
		if guards[i] <= 0:
			continue
		var unit := contacts[i]
		if i < 2:
			if absf(unit.position.direction_to(pilot).y) < 0.9999:
				unit.look_at(pilot)
		else:
			# Interceptors peel off from opposite sides and repeatedly cross
			# the pilot's path. Position is reproducible from the saved clock.
			var angle := clock * 0.86 + (i - 2) * PI
			var p := target.lerp(pilot, 0.62) + Vector3(cos(angle) * 75, sin(angle * 2.0) * 21, sin(angle) * 62)
			p.y = maxf(p.y + 17, _host.basin.floor_height(Vector2(p.x, p.z)) + 33)
			unit.position = p
			unit.basis = Basis.looking_at(Vector3(-75 * sin(angle), 42 * cos(angle * 2), 62 * cos(angle)))
			StationHangar.set_exhaust(unit.get_meta("jets"), 0.65, clock)
		var offset := unit.position - pilot
		var bearing := heading.dot(Vector2(offset.x, offset.z).normalized())
		var score := offset.length() + 305 * (1.0 - bearing)
		if score < priority and bearing >= 0.71 and offset.length() < 340 and _clear(pilot, unit.position):
			priority = score
			aim = unit
	for rocket in seekers:
		if not rocket.active:
			continue
		var offset := rocket.position - pilot
		var bearing := heading.dot(Vector2(offset.x, offset.z).normalized())
		if bearing >= 0.42 and offset.length() < minf(210.0, priority) and _clear(pilot, rocket.position):
			priority = offset.length()
			aim = rocket

func fire() -> void:
	if _gun_delay > 0 or failed:
		return
	_gun_delay = FlightState.FIRE_INTERVAL
	var pilot: Node3D = _host.hull
	var point := pilot.position - pilot.basis.z * 350
	if is_instance_valid(aim):
		point = aim.position
		if aim is EnemyMissile:
			aim.receive_hit()
			_blast(point, 2.2)
		else:
			var i := contacts.find(aim)
			guards[i] -= 1 + _level
			if guards[i] <= 0:
				_destroy(i)
		aim = null
	for side in [-1, 1]:
		_beam(pilot.transform * Vector3(side * 2.1, 0.08, -2.1), point, false)
	_host.sound.play_cue(["gun_pulse", "gun_quad", "gun_tachyon"][_level])

func _defenses(pilot: Vector3, delta: float) -> void:
	warning = ""
	for i in contacts.size():
		var unit := contacts[i]
		var line := _sight_lines[i]
		var reach := 339.0 if i < 2 else 172.0
		if guards[i] <= 0 or distance > 357.0 or pilot.distance_to(unit.position) > reach or not _clear(unit.position, pilot):
			_tracking[i] = Vector3.INF
			line.hide()
			continue
		var progress := fposmod(clock + i * 1.69, COOLDOWNS[i])
		if progress >= COOLDOWNS[i] - LOCK_TIME:
			if not _tracking[i].is_finite():
				_tracking[i] = pilot
				_host.sound.play_cue("hazard_alert")
			Beam.align(line, unit.position, pilot)
			warning = "MISSILE LOCK" if i == 1 else "LASER LOCK"
		elif _tracking[i].is_finite():
			line.hide()
			if i == 1:
				var path := EnemyMissile.aim_direction(unit.position, pilot, (pilot - _previous) / delta)
				if absf(path.y) < 0.99999:
					_missile(unit.position, path, 0)
					_host.sound.play_cue("enemy_missile")
			else:
				var aim_point := _tracking[i].lerp(pilot, 0.78)
				_beam(unit.position, aim_point, true)
				_host.sound.play_cue("enemy_laser")
				if pilot.distance_to(aim_point) <= 8.2:
					_hit(8.0 if i == 0 else 5.0)
			_tracking[i] = Vector3.INF
	for shot in seekers.duplicate():
		shot.advance(delta, _previous, pilot, 2.75, not failed)
		if shot.active and shot.position.y <= _host.basin.floor_height(Vector2(shot.position.x, shot.position.z)):
			shot.retire()
		if not shot.active:
			shot.queue_free()
			seekers.erase(shot)
		elif shot.position.distance_to(pilot) < 135:
			warning = "INCOMING MISSILE"
	_previous = pilot

func advance(delta: float, trigger: bool) -> void:
	clock += delta
	hit_flash = maxf(0, hit_flash - delta)
	shutter = maxf(0, shutter - delta)
	_animate(delta)
	if failed:
		_failure_delay -= delta
		if hull <= 0:
			_host.hull.hide()
			_host.cockpit.hide()
		if _failure_delay <= 0:
			_host.modal = "leaving"
			_host.returned.emit(_host.snapshot())
		return
	remaining = maxf(0, remaining - delta)
	if remaining == 0:
		_fail()
		return
	var pilot: Vector3 = _host.hull.position
	_sight(pilot)
	_update_targets(pilot)
	_gun_delay = maxf(0, _gun_delay - delta)
	if trigger:
		fire()
	_defenses(pilot, delta)
	if launch and flight < 1 and not failed:
		flight = minf(1.0, flight + delta / 1.28)
		_warhead.position = origin.lerp(target, flight * flight)
		if flight == 1:
			_impact()
