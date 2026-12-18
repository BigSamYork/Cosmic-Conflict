class_name MissionWorld
extends Node3D

signal missile_requested(origin: Vector3, direction: Vector3)
signal sweep_requested(emitter: ThermalEmitter)
signal rock_shattered(rock: Asteroid)
signal encounter_notice(text: String)
signal sound_requested(id: String)
signal laser_requested(fighter: EnemyFighter)
const RescueConvoy := preload("res://scripts/rescue_convoy.gd")
const CrossingRock := preload("res://scripts/crossing_rock.gd")
const CreditHoops := preload("res://scripts/credit_hoops.gd")
# Travel and lateral offset in metres. Each crossing lies midway between rows.
const BELT_HOOPS := [Vector2(712, 8), Vector2(1579, -8), Vector2(2446, 8)]
const HOOP_APPROACH := 144.0
const HOOP_REWARD := 100
const PERFECT_BELT_SCORE := 600
const WAVE_SIZE := 3
const MINING_DISTANCE := 1152.0
const MINING_ROWS := 22
const DOGFIGHT_BRIEFS := {
	"ignis": "SOLAR SLINGSHOT / LEAD THE BOOSTING INTERCEPTORS",
	"cryo": "FROST RELAY / BREAK A GUNSHIP TO STUN ITS ESCORTS",
	"vespera": "PHASE SKIP / SCOUTS CAN BLINK AFTER THE FIRST HIT",
	"xylo": "BROOD NURSE / SEPARATE ESCORTS FROM THEIR HEAVY",
	"thalassa": "FORKED SALVOS / WATCH BOTH WINGTIPS",
	"kharon": "SENTRY ANCHOR / FLANK THE BRAKING GUNSHIPS",
}
var crossing: CrossingRock
var event_rng := RandomNumberGenerator.new()
var crossing_clock := 0.0
var next_meteor := false
var nurse_clock := 0.0
var targets: Array[RangeTarget] = []
var boss: BossEncounter
var convoy: RescueConvoy
var phase: String = ""
var sector: String = "ignis"
var health_scale: float = 1.0
var wave_clock: float = 0.0
var wave_index: int = 0
var wave_limit := 4
var pursuit: PursuitWing
var encounter := ""
var callsign := ""
var scanner := false
var drifting_merchant: EnemyFighter
var wing_size: int:
	get: return 1 if encounter in ["trader", "fugitive"] else WAVE_SIZE
# IDs only. The checkpoint can rebuild a field or a formation without saving
# nodes, transient fire or the transforms of a whole fleet.
var defeated: Array[int] = []
var mining := false
var local_port: StationHangar
var mining_seed := 0
var elapsed: float = 0.0
var backdrop: BeltBackdrop
var webs: Array[LaserWeb] = []
var pilot_frame: Transform3D
var web_index: int = 0
var pending_webs: int = 0
var pirates: Array[PirateSkirmisher] = []
var pirate_index: int = 0
var asteroid_course: Transform3D
var belt_hoops: CreditHoops
var hoop_results: Array[bool] = []
var next_hoop: int:
	get: return hoop_results.size()
var visual_time: float = 0.0
var drone_clock: float = 3.0
var carrier_drones: Array[EnemyFighter] = []
var drone_launches: int = 0

func ensure_convoy() -> RescueConvoy:
	if convoy == null:
		convoy = RescueConvoy.new()
		convoy.callsign = callsign
		add_child(convoy)
		convoy.configure("station" if encounter == "defense" else sector)
	return convoy

func build(next_phase: String, entry: Transform3D = Transform3D.IDENTITY, destination: String = "ignis", arrival: PackedVector3Array = PackedVector3Array()) -> void:
	phase = next_phase
	sector = destination
	crossing_clock = event_rng.randf_range(8.0, 15.0)
	next_meteor = event_rng.randf() < 0.5
	if phase.ends_with("_boss"):
		boss = BossEncounter.new()
		boss.orbital = phase == "orbit_boss"
		boss.sector = sector
		boss.health_scale = health_scale
		add_child(boss)
		boss.configure_pursuit(entry)
		boss.sweep_requested.connect(func(emitter: ThermalEmitter) -> void: sweep_requested.emit(emitter))
		targets.assign(boss.parts)
	elif phase == "orbit":
		if encounter == "defense":
			ensure_convoy().advance(0.0, entry, false)
		_next_formation(entry)
	elif phase == "asteroids":
		asteroid_course = entry
		if not mining:
			belt_hoops = CreditHoops.new()
			add_child(belt_hoops)
			if sector == "xylo":
				_build_hive(entry, arrival)
				return
		const NEAR_RADII := [4.6, 2.3, 6.8, 3.2, 7.9, 2.7, 5.5, 3.9]
		const OUTER_RADII := [11.8, 3.1, 9.4, 13.4, 4.4, 10.6, 12.6, 5.8]
		for i in range(MINING_ROWS if mining else 58):
			var travel: float = 70 + i * 51.0
			for slot in range(4):
				var deposit := i * 4 + slot
				if mining and defeated.has(deposit):
					continue
				var asteroid := Asteroid.new()
				asteroid.glacial = sector == "cryo"
				asteroid.travel = travel + (9 if slot % 2 == 1 else 0)
				if i == 0 and slot == 0:
					asteroid.radius = 4.6
				elif slot < 2:
					asteroid.radius = float(NEAR_RADII[(i * 3 + slot * 5) % NEAR_RADII.size()])
				else:
					asteroid.radius = float(OUTER_RADII[(i * 5 + slot * 3) % OUTER_RADII.size()])
				asteroid.variant = (i * 3 + slot * 2) % AsteroidArt.VARIANTS
				asteroid.near_pass = slot < 2
				asteroid.phase = i * 1.7 + slot
				asteroid.indestructible = slot < 2 and (i + (1 if slot == 1 else -1)) % 3 == 0
				asteroid.volatile = not asteroid.indestructible and i % 7 == 2 and slot % 2 == 0
				asteroid.mineral = not asteroid.indestructible and not asteroid.volatile and i % 5 == 0
				asteroid.routed = true
				asteroid.course = entry
				var angle: float = i * 1.4 + (PI if slot % 2 == 0 else 0.0) + (0.22 if slot >= 2 else 0.0)
				asteroid.course_position = _belt_position(asteroid.travel, asteroid.collision_radius(), angle, slot, i)
				if mining:
					_configure_deposit(asteroid, deposit, slot, angle)
				add_child(asteroid)
				targets.append(asteroid)
		backdrop = BeltBackdrop.new()
		add_child(backdrop)
		var tint := FrontierArt.OCEAN if sector == "thalassa" else FrontierArt.SAND if sector == "kharon" else Color("#b28dc8") if sector == "vespera" else Color("#8e8296")
		backdrop.build(entry, sector == "cryo", arrival, tint, MINING_DISTANCE if mining else INF)

func _configure_deposit(rock: Asteroid, deposit: int, slot: int, angle: float) -> void:
	# Per-rock seed keeps a partially mined belt unchanged after a reload.
	var rng := RandomNumberGenerator.new()
	rng.seed = mining_seed * 7919 + deposit
	rock.deposit_id = deposit
	rock.phase = rng.randf_range(0.0, TAU)
	rock.variant = rng.randi_range(0, AsteroidArt.VARIANTS - 1)
	rock.indestructible = false
	rock.volatile = false
	# Alternate sides. Keep gold veins within manual reach in both axes and
	# leave the centre lane clear even for the widest hull.
	rock.mineral = slot == 0 or (slot == 1 and rng.randf() < 0.35)
	if slot < 2:
		rock.radius = rng.randf_range(1.8, 3.0)
		var side := 1.0 if (deposit / 4 + slot + mining_seed) % 2 == 0 else -1.0
		var at := Vector3(side * rng.randf_range(6.7, 9.2), rng.randf_range(-2.5, 2.5), 0)
		rock.course_position = FlightDirector.asteroid_frame(rock.travel) * at
	else:
		rock.radius = rng.randf_range(4.5, 10.5)
		rock.course_position = _belt_position(rock.travel, rock.collision_radius(), angle + mining_seed, slot, deposit / 4)

func _build_hive(entry: Transform3D, arrival: PackedVector3Array) -> void:
	for i in range(58):
		for slot in range(4):
			var egg := EggShip.new()
			egg.travel = 70 + i * 51.0 + (9 if slot % 2 == 1 else 0)
			egg.radius = 5.0 + i % 4 * 1.2
			egg.variant = (i + slot) % 2
			egg.cargo = i % 5 == 0 and slot % 2 == 0
			egg.infested = not egg.cargo and i % 4 == 2 and slot == (i / 4) % 4
			egg.near_pass = slot < 2
			egg.phase = i * 1.7 + slot
			egg.course = entry
			var angle: float = i * 1.4 + (PI if slot % 2 == 0 else 0) + (0.22 if slot >= 2 else 0)
			egg.course_position = _belt_position(egg.travel, egg.collision_radius(), angle, slot, i)
			add_child(egg)
			targets.append(egg)
	var hive := HiveBackdrop.new()
	add_child(hive)
	hive.build_hive(entry, arrival)
	backdrop = hive

static func _belt_position(travel: float, radius: float, angle: float, slot: int, row: int) -> Vector3:
	var clearance := radius + (3.3 if slot < 2 else 20.0 + row % 3 * 7.0)
	# Open a pocket on the marked side for the approach and return to centre.
	for gate: Vector2 in BELT_HOOPS:
		if slot < 2 and cos(angle) * gate.y > 0 and travel >= gate.x - HOOP_APPROACH - 20 and travel <= gate.x + 90:
			clearance += absf(gate.y)
	return FlightDirector.asteroid_frame(travel) * Vector3(cos(angle) * clearance, sin(angle) * clearance, 0)

func collect_belt_hoops(delta: float, previous: Vector3, current: Vector3, campaign: CampaignState, flight: FlightState) -> int:
	if phase != "asteroids" or mining or next_hoop >= BELT_HOOPS.size() or flight.hull <= 0:
		return 0
	var gate: Vector2 = BELT_HOOPS[next_hoop]
	if flight.distance < gate.x - HOOP_APPROACH:
		return 0
	if belt_hoops.hoop == null:
		var pose := asteroid_course * FlightDirector.asteroid_frame(gate.x)
		belt_hoops.spawn_fixed(pose.translated_local(Vector3.RIGHT * gate.y), HOOP_REWARD, campaign.voyage.enabled)
		var notice := "OPTIONAL / %s HOOP / %d %s" % ["RIGHT" if gate.y > 0 else "LEFT", HOOP_REWARD, "PTS" if campaign.voyage.enabled else "CR"]
		if next_hoop == 0:
			notice += " / ALL THREE +%d SCORE" % PERFECT_BELT_SCORE
		encounter_notice.emit(notice)
		sound_requested.emit("radar_ping")
	var collected := belt_hoops.advance(delta, previous, current, campaign, flight)
	if collected > 0 or flight.distance > gate.x + 12:
		belt_hoops.clear()
		hoop_results.append(collected > 0)
		if perfect_belt():
			campaign.combat_score += PERFECT_BELT_SCORE
		if collected == 0 and absf(flight.offset.x) > 2:
			encounter_notice.emit("HOOP PASSED / RETURN TO CENTER")
	return collected

func perfect_belt() -> bool:
	return next_hoop == BELT_HOOPS.size() and not hoop_results.has(false)

func advance(delta: float, pilot: Transform3D, distance: float = -1.0) -> void:
	pilot_frame = pilot
	if phase == "orbit_boss" and sector == "cryo":
		_advance_carrier_drones(delta, pilot)
		return
	if phase == "asteroids":
		elapsed += delta
		animate_belt(delta, pilot)
		if mining:
			return
		# Follow actual progress on the course when the pilot changes throttle.
		if distance < 0.0:
			distance = elapsed * FlightDirector.ASTEROID_SPEED
		if sector in ["cryo", "ignis"]:
			_advance_crossings(delta, pilot, distance)
		if pirate_index < 3 and distance >= (10.0 + pirate_index * 16.0) * FlightDirector.ASTEROID_SPEED and distance < 55.0 * FlightDirector.ASTEROID_SPEED:
			var pirate := PirateSkirmisher.new()
			pirate.biological = sector == "xylo"
			pirate.health_scale = health_scale
			pirate.travel = distance + 65.0
			pirate.phase = pirate_index * 1.7
			pirate.course = asteroid_course
			add_child(pirate)
			pirate.missile_requested.connect(func(at: Vector3, direction: Vector3) -> void: missile_requested.emit(at, direction))
			pirates.append(pirate)
			targets.append(pirate)
			pirate_index += 1
			sound_requested.emit("radar_ping")
		for i in range(pirates.size() - 1, -1, -1):
			var pirate: PirateSkirmisher = pirates[i]
			if pirate.destroyed or pirate.expired:
				targets.erase(pirate)
				pirate.queue_free()
				pirates.remove_at(i)
		return
	if phase != "orbit":
		return
	elapsed += delta
	if drifting_merchant != null:
		drifting_merchant.global_position += drifting_merchant.velocity * delta
		drifting_merchant.rotate_object_local(Vector3.FORWARD, 0.12 * delta)
	if encounter != "trader":
		_advance_crossings(delta, pilot)
	_advance_formation(delta)
	while pending_webs > 0:
		pending_webs -= 1
		_deploy_web()
	var live := 0
	for i in range(targets.size() - 1, -1, -1):
		if not targets[i] is EnemyFighter:
			continue
		var target := targets[i] as EnemyFighter
		if target.destroyed:
			register_defeat(target)
			target.queue_free()
			targets.remove_at(i)
		else:
			target.attack_frame = pilot.basis
			if target.assault_target != null and convoy.destroyed:
				target.assault_target = null # Return to attacking the pilot.
			live += 1
	wave_clock += delta
	var reinforcement_delay := pursuit.reinforcement_delay if pursuit != null else 8.0
	if wave_index < wave_limit and (live == 0 or (live <= wing_size and wave_clock >= reinforcement_delay)):
		_next_formation(pilot)
		if not orbit_cleared():
			sound_requested.emit("radar_ping")
	if encounter == "defense" and not convoy.destroyed:
		_assign_raider()

func _assign_raider() -> void:
	# One bomber commits to the tender while the wing harasses the pilot.
	# Destroying the bomber forces the survivors to reacquire their target.
	var attacker: EnemyFighter
	for target in targets:
		if not target is EnemyFighter or target.destroyed or target.web_layer:
			continue
		if target.assault_target != null:
			return
		if attacker == null or target.heavy:
			attacker = target
	if attacker != null:
		attacker.assault_target = convoy
		attacker.laser_cooldown = 3.0
		sound_requested.emit("hazard_alert")

func contact_label(fighter: EnemyFighter) -> String:
	var title := ""
	match encounter:
		"trader": title = "TRADER / " + callsign
		"fugitive": title = callsign
		"assassin": title = callsign if fighter.encounter_id == 0 else "HEAVY ESCORT"
		"patrol": title = callsign if fighter.encounter_id == 0 else ""
		"defense": title = "BOMBER" if fighter.assault_target != null else ""
	if scanner and not fighter.destroyed:
		title += (" / " if not title.is_empty() else "") + "%d HP" % fighter.armor
	return title.to_upper()

func register_defeat(fighter: EnemyFighter) -> void:
	if fighter.destroyed and fighter.encounter_id >= 0 and not defeated.has(fighter.encounter_id):
		defeated.append(fighter.encounter_id)

func disengage_merchant(fighter: EnemyFighter, up: Vector3) -> void:
	# Keep the surrendered hull in view, coasting clear of the cargo lane.
	targets.erase(fighter)
	fighter.expired = true
	fighter.collision_layer = 0
	fighter.guided_lockable = false
	fighter.velocity += up * 8.0
	drifting_merchant = fighter

func remaining_enemies() -> int:
	var count := 0
	for id in range(wave_index * wing_size, wave_limit * wing_size):
		if not defeated.has(id):
			count += 1
	for target in targets:
		if target is EnemyFighter and not target.destroyed:
			count += 1
	return count

func orbit_cleared() -> bool:
	return phase == "orbit" and remaining_enemies() == 0

func _next_formation(pilot: Transform3D) -> void:
	# Resume at the first surviving wave, including partial formations.
	wave_clock = 0
	var before := targets.size()
	while wave_index < wave_limit and before == targets.size():
		spawn_wave(pilot)

func spawn_wave(pilot: Transform3D) -> void:
	for i in range(wing_size):
		var id := wave_index * wing_size + i
		if defeated.has(id):
			continue
		var fighter := EnemyFighter.new()
		fighter.encounter_id = id
		fighter.attack_frame = pilot.basis
		fighter.sector = sector
		fighter.health_scale = health_scale
		fighter.dogfight = true
		fighter.sector_tactic = true
		fighter.pursuit = pursuit
		fighter.new_design = true
		fighter.delta_wing = (wave_index + i) % 3 == 2
		fighter.winged = not fighter.delta_wing and (wave_index + i) % 2 == 1
		fighter.merchant = encounter == "trader"
		fighter.heavy = i == 2 or encounter in ["assassin", "fugitive"]
		if pursuit != null and i == 0 and wave_index % 2 == 1:
			fighter.heavy = true
		fighter.web_layer = i == 1 and wave_index % 2 == 1 and encounter != "defense"
		if pursuit != null and pursuit.force == PursuitWing.Force.POLICE:
			fighter.web_layer = false
		fighter.shielded_escort = not fighter.heavy and not fighter.web_layer and not fighter.merchant
		fighter.phase = wave_index * 1.7 + i
		fighter.spawn_frame = pilot
		# Spawn strictly behind the camera plane (|bearing| >= 96 deg -> local +Z > 0) so ships
		# never pop or teleport into view in front of the pilot during dogfighting.
		var angles: PackedFloat32Array = PackedFloat32Array([96.0, -114.0, 146.0]) if wave_index % 2 == 0 else PackedFloat32Array([-98.0, 116.0, -146.0])
		var bearing: float = deg_to_rad(angles[i])
		var distance: float = 85.0 + i * 18
		fighter.spawn_position = pilot * Vector3(sin(bearing) * distance, (i - 1) * 16, -cos(bearing) * distance)
		var heading: Vector3 = (pilot.origin - fighter.spawn_position).normalized()
		fighter.velocity = (-pilot.basis.z * 13.0 + heading * 3.0) if i < 2 else -pilot.basis.z * 10.0
		if fighter.merchant:
			# The player has overtaken the merchant's wake at the intercept.
			fighter.spawn_position = pilot * Vector3(11, 3, -98)
			fighter.velocity = -pilot.basis.z * 30
			fighter.basis = pilot.basis
		add_child(fighter)
		fighter.global_position = fighter.spawn_position
		fighter.cooldown = 2.5 + i
		if pursuit != null:
			# Stagger the salvos. Only the initial wing, including a partial
			# wing on resume, needs time to acquire the pilot at handoff.
			var delay := pursuit.opening_delay if elapsed == 0.0 else 0.0
			fighter.laser_cooldown = delay + 1.65 + i * 0.85
			fighter.cooldown = delay + fighter.cooldown * pursuit.missile_reload
		fighter.laser_requested.connect(laser_requested.emit)
		fighter.missile_requested.connect(func(at: Vector3, direction: Vector3) -> void: missile_requested.emit(at, direction))
		if fighter.web_layer:
			fighter.web_requested.connect(_request_web)
		targets.append(fighter)
	wave_index += 1

func _advance_crossings(delta: float, pilot: Transform3D, distance: float = 0.0) -> void:
	if crossing == null:
		crossing_clock -= delta
		if crossing_clock > 0 or (phase == "asteroids" and distance > 54.0 * FlightDirector.ASTEROID_SPEED):
			return
		var center := pilot * Vector3(event_rng.randf_range(-6, 6), event_rng.randf_range(-4, 4), -70)
		if phase == "asteroids":
			var closest := INF
			var victim: Asteroid
			for target in targets:
				if not target is Asteroid or target.fragment or target.destroyed or target.indestructible:
					continue
				var ahead := -pilot.basis.z.dot(target.global_position - pilot.origin)
				if ahead < 60 or ahead > 150: continue
				var weight := target.global_position.distance_squared_to(center)
				if weight < closest:
					closest = weight
					victim = target
			if victim == null: return
			center = victim.global_position
		crossing = CrossingRock.new()
		crossing.meteor = sector == "ignis" if phase == "asteroids" else next_meteor
		var axis := -pilot.basis.y if event_rng.randf() < 0.5 else pilot.basis.x
		if crossing.meteor: axis = (pilot.basis.x * 0.45 - pilot.basis.y).normalized()
		crossing.drift = axis * (58 if crossing.meteor else 45)
		crossing.routed = true
		crossing.course_position = center - axis * 66.0
		crossing.radius = 3.2 if crossing.meteor else 5.0
		crossing.variant = event_rng.randi_range(0, AsteroidArt.VARIANTS - 1)
		add_child(crossing)
		targets.append(crossing)
		next_meteor = not next_meteor
		sound_requested.emit("rock_flyby")
		encounter_notice.emit("METEOR INBOUND / WATCH THE FIRE TRAIL" if crossing.meteor else "ROGUE ASTEROID / CROSSING TRAFFIC")
	var before := crossing.global_position
	if not crossing.destroyed:
		crossing.advance_crossing(delta)
		if phase == "asteroids":
			for target in targets.duplicate():
				if not target is Asteroid or target == crossing or target.destroyed or ((target.fragment or target.indestructible) and not crossing.meteor):
					continue
				var point := Geometry3D.get_closest_point_to_segment(target.global_position, before, crossing.global_position)
				if point.distance_to(target.global_position) <= crossing.collision_radius() + target.collision_radius():
					if crossing.meteor:
						target.indestructible = false # Iron cores resist pilot weapons, not meteor impacts.
					target.receive_hit(target.armor)
					rock_shattered.emit(target)
	if crossing.destroyed or crossing.age >= 4.0:
		targets.erase(crossing)
		crossing.queue_free()
		crossing = null
		crossing_clock = event_rng.randf_range(14, 23)

func _advance_formation(delta: float) -> void:
	if sector not in ["cryo", "xylo"]: return
	nurse_clock -= delta
	for leader in targets:
		if not leader is EnemyFighter or not leader.heavy: continue
		var discharge: bool = sector == "cryo" and leader.destroyed
		var nurse: bool = sector == "xylo" and not leader.destroyed and leader.stun_remaining <= 0 and nurse_clock <= 0
		if not discharge and not nurse: continue
		for escort in targets:
			if not escort is EnemyFighter or escort.heavy or escort.destroyed or leader.global_position.distance_to(escort.global_position) > 155: continue
			if discharge:
				escort.stun()
			elif escort.armor < escort.initial_armor:
				escort.armor += 1
				sound_requested.emit("shield_regen")
				encounter_notice.emit("BROOD NURSE / ESCORT REGENERATED")
		if discharge:
			sound_requested.emit("tracking_jam")
			encounter_notice.emit("FROST RELAY BROKEN / NEARBY ESCORTS STUNNED")
	if nurse_clock <= 0: nurse_clock = 5.0

func _advance_carrier_drones(delta: float, pilot: Transform3D) -> void:
	for i in range(carrier_drones.size() - 1, -1, -1):
		var drone: EnemyFighter = carrier_drones[i]
		if drone.destroyed or drone.expired:
			targets.erase(drone)
			carrier_drones.remove_at(i)
			drone.queue_free()
	if boss == null or boss.defeated() or boss.drone_bay == null or boss.drone_bay.destroyed or not boss.drone_bay.unlocked or boss.stun_remaining > 0:
		return
	drone_clock -= delta
	if drone_clock > 0 or carrier_drones.size() > 2:
		return
	drone_clock = 9.0 - boss.rage_stage * 1.5
	for side in [-1.0, 1.0]:
		var drone := EnemyFighter.new()
		drone.sector = "cryo"
		drone.health_scale = health_scale
		drone.new_design = true
		drone.dogfight = true
		drone.lifetime = 12.0
		drone.spawn_frame = pilot
		drone.spawn_position = boss.drone_bay.global_position + boss.global_basis * Vector3(side * 10, 3, 10)
		drone.velocity = -pilot.basis.z * 20 + pilot.basis.x * side * 4
		drone.phase = side
		add_child(drone)
		drone.global_position = drone.spawn_position
		drone.cooldown = 2.5 - boss.rage_stage * 0.45
		drone.missile_requested.connect(func(at: Vector3, direction: Vector3) -> void: missile_requested.emit(at, direction))
		targets.append(drone)
		carrier_drones.append(drone)
		drone_launches += 1
	sound_requested.emit("drone_launch")

func coast(delta: float, pilot: Transform3D) -> void:
	# Keep an existing fly-by moving. Do not tick the encounter clock,
	# schedule another crossing or update the attack AI.
	if mining:
		animate_belt(delta, pilot)
	elif phase == "orbit" and crossing != null:
		_advance_crossings(delta, pilot)

func animate_belt(delta: float, pilot: Transform3D) -> void:
	visual_time += delta
	backdrop.animate(visual_time, pilot.origin)
	for target in targets:
		if (target is Asteroid or target is EggShip) and pilot.origin.distance_squared_to(target.global_position) <= pow(VectorArt.VIEW_DISTANCE + 30.0, 2):
			target.animate(visual_time)

func _request_web() -> void:
	pending_webs = mini(3, pending_webs + 1)

func _deploy_web() -> void:
	if webs.size() >= 3:
		return
	var web := LaserWeb.new()
	add_child(web)
	web.global_transform = pilot_frame * Transform3D(Basis(Vector3.FORWARD, (-0.25 if web_index % 2 == 0 else 0.25)), Vector3(0, 0, -72))
	web_index += 1
	sound_requested.emit("web_cast")
	webs.append(web)
	targets.append_array(web.nodes)

func advance_webs(delta: float, previous_pilot: Vector3, pilot: Vector3, radius: float) -> bool:
	var hit: bool = false
	for i in range(webs.size() - 1, -1, -1):
		var web: LaserWeb = webs[i]
		if web.advance(delta, previous_pilot, pilot, radius):
			hit = true
		if web.complete():
			for node in web.nodes:
				targets.erase(node)
			web.queue_free()
			webs.remove_at(i)
	return hit

static func station() -> Node3D:
	return StationHangar.new()
