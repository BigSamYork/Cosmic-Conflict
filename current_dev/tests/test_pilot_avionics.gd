extends SceneTree

var failures := 0

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	check_maneuvers()
	check_reactor()
	check_steering()
	await check_sensor_picture()
	for sector in ["vespera", "xylo"]:
		check_belt(sector, [false, false, false])
		check_belt(sector, [true, true, true])
	check_belt("xylo", [true, false, true])
	print("PILOT_AVIONICS_FAILURES=", failures)
	quit(failures)

func check_maneuvers() -> void:
	var pilot := FlightState.new()
	pilot.configure_campaign(CampaignState.new())
	pilot.aim.x = -0.8
	check(pilot.request_barrel_roll().is_empty(), "A ready pilot starts a roll toward the pointer")
	check(pilot.deflect_projectile() and not pilot.impact("LASER GATE"), "A roll deflects fire and evades an external hit")
	check(pilot.impact("ATTACHED PARASITE", 2, true), "Internal hull damage still applies")
	pilot.advance(FlightState.ROLL_DURATION * 0.5, false)
	check(is_equal_approx(pilot.roll_bank(false), -PI) and absf(pilot.roll_bank(true)) < 0.2, "Roll reaches inverted attitude and respects reduced motion")
	var frozen := pilot.roll_remaining
	pilot.advance(10.0, false, false)
	check(pilot.roll_remaining == frozen, "Pause freezes the roll")
	var successor := FlightState.new()
	successor.inherit_evasion(pilot)
	check(successor.roll_remaining == pilot.roll_remaining and successor.roll_side == pilot.roll_side, "Roll carries through a continuous handoff")
	pilot.advance(FlightState.ROLL_DURATION * 0.5, false)
	check(pilot.roll_bank(false) == 0.0 and not pilot.deflect_projectile() and not pilot.request_evasion().is_empty(), "Full rotation ends immunity and shares the dash capacitor")
	pilot.advance(FlightState.EVADE_COOLDOWN, false)
	check(pilot.request_evasion().is_empty(), "Dash recharges normally after a roll")

func check_reactor() -> void:
	var state := FlightState.new()
	state.configure_campaign(CampaignState.new())
	state.shields = 30.0
	state.request_shield_surge()
	check(is_equal_approx(state.shields, 53.0) and state.heat == FlightState.SURGE_HEAT and state.surge_remaining > 0.0, "Shield surge trades reactor heat for shields")
	state.request_shield_surge()
	check(is_equal_approx(state.shields, 53.0), "Surge bank cannot discharge twice")
	for fps in [30, 120]:
		var gun := FlightState.new()
		gun.configure_campaign(CampaignState.new())
		gun.heat_governor = true
		for i in range(fps * 15):
			gun.advance(1.0 / fps, true)
		check(gun.shots > 50 and gun.overheat_events == 0, "Thermal governor cycles live bursts at %d Hz" % fps)

func check_steering() -> void:
	var state := FlightState.new()
	state.configure_campaign(CampaignState.new())
	state.aim = Vector2(0, 0.7)
	state.strafe = Vector2.RIGHT
	state.advance(0.5, false)
	check(state.offset.x > 45.0 and state.offset.y < -4, "Independent thrusters preserve aim on the other axis")
	state.strafe = Vector2.ZERO
	state.precision_hold = true
	var held := state.offset
	state.aim = Vector2(-1.0, -1.0)
	state.advance(1.0, false)
	check(state.offset.is_equal_approx(held), "Precision clutch holds the flight line while the guns traverse")
	var director := FlightDirector.new()
	director.begin_phase("orbit", Transform3D.IDENTITY)
	for i in range(60):
		director.advance("orbit", 1.0 / 60, 0.0, i / 60.0, [], Vector2.RIGHT)
	check(director.frame.origin.x > 9.0 and -director.frame.basis.z.x > 0.8, "A manual turn changes orbital heading and trajectory")

func check_sensor_picture() -> void:
	var pilot := Camera3D.new()
	root.add_child(pilot)
	var state := FlightState.new()
	var sensors := FlightDeckSensors.new()
	var missile := EnemyMissile.new()
	missile.position = Vector3(0, 0, -100)
	missile.direction = Vector3.BACK
	root.add_child(missile)
	var pickup := MineralPickup.new()
	pickup.position = Vector3(10, 18, 28)
	root.add_child(pickup)
	var rock := Asteroid.new()
	root.add_child(rock)
	rock.global_position = Vector3(0, 0, -24)
	var targets: Array[RangeTarget] = [rock]
	var missiles: Array[EnemyMissile] = [missile]
	var pickups: Array[MineralPickup] = [pickup]
	sensors.scan(pilot, state, targets, missiles, pickups, [], null, Vector2.ZERO)
	check(sensors.returns.size() == 3 and sensors.returns[0].kind == &"missile", "The scanner distinguishes ordnance, salvage and belt hazards")
	check(sensors.intercept_seconds < 1.0 and sensors.collision_seconds < 1.0, "Collision prediction distinguishes two independent imminent threats")
	check(sensors.returns.any(func(e: Dictionary) -> bool: return e.kind == &"salvage" and e.point.y > 0.0), "A pickup behind the cockpit appears aft on the tactical scope")
	missile.diverted = true
	var last_scan := sensors.previous_time
	state.elapsed += 0.02
	pilot.rotate_z(0.62)
	sensors.scan(pilot, state, targets, missiles, pickups, [], null, Vector2.ZERO)
	check(is_equal_approx(sensors.horizon_bank, 0.62) and sensors.previous_time == last_scan and sensors.intercept_seconds < 1.0,
		"Bank motion reaches the horizon between tactical scans")
	pilot.rotation = Vector3.ZERO
	sensors.cycle_range()
	sensors.scan(pilot, state, targets, missiles, pickups, [], null, Vector2.ZERO)
	check(sensors.range_m == 720 and is_inf(sensors.intercept_seconds), "Range switch refreshes the scan and diverted ordnance drops out")
	var motion := Vector3(32, 4, 0)
	var rel := Vector3(0, 0, -300)
	var t := FlightDeckSensors.plasma_intercept(rel, motion)
	check(t > 0 and is_equal_approx((rel + t * motion).length(), PlasmaBolt.SPEED * t), "Gunsight lead matches the actual plasma velocity")
	state.primary_level = 1
	var fighter := EnemyFighter.new()
	fighter.dogfight = true
	root.add_child(fighter)
	fighter.position = Vector3(0, 0, -90)
	targets.append(fighter)
	var sight := pilot.unproject_position(fighter.position)
	for i in 3:
		state.elapsed += .016
		fighter.position.x += .16
		sensors.scan(pilot, state, targets, missiles, pickups, [], null, sight)
		if i > 0:
			var intercept := FlightDeckSensors.plasma_intercept(fighter.position, Vector3.RIGHT * 10.)
			check(sensors.lead_target == fighter and absf(sensors.lead_world.x - fighter.position.x - 10. * intercept) < .001,
				"Plasma sight follows the moving fighter between radar sweeps")
	var crossing := EnemyFighter.new()
	crossing.dogfight = true
	root.add_child(crossing)
	crossing.position = pilot.project_position(sight, 90.)
	targets.append(crossing)
	for i in 2:
		state.elapsed += .016
		sensors.scan(pilot, state, targets, missiles, pickups, [], null, sight)
	check(sensors.lead_target == fighter, "A near tie retains the current fighter instead of jumping between silhouettes")
	fighter.position.x += 5.
	state.elapsed += .016
	sensors.scan(pilot, state, targets, missiles, pickups, [], null, sight)
	check(sensors.lead_target == crossing, "A clearly better target takes over the sight")
	crossing.hide()
	fighter.hide()
	state.elapsed += .016
	sensors.scan(pilot, state, targets, missiles, pickups, [], null, sight)
	check(sensors.lead_target == null, "A vanished fighter leaves no stale aim point")
	fighter.queue_free()
	crossing.queue_free()
	for node in [rock, pickup, missile, pilot]:
		node.queue_free()
	await process_frame

func check_belt(sector: String, intended: Array[bool]) -> void:
	var world := MissionWorld.new()
	root.add_child(world)
	var course := Transform3D(Basis(Vector3.UP, 0.83), Vector3(500, 91, -1206))
	world.build("asteroids", course, sector)
	var pilot := Camera3D.new()
	root.add_child(pilot)
	var sensors := FlightDeckSensors.new()
	sensors.belt = world
	var campaign := CampaignState.new()
	campaign.sector = sector
	campaign.phase = "asteroids"
	var state := FlightState.new()
	state.configure_campaign(campaign)
	state.duration = FlightDirector.ASTEROID_DURATION
	state.speed = FlightDirector.ASTEROID_SPEED
	pilot.global_transform = course * FlightDirector.asteroid_frame(0)
	var alerts := 0
	var hits := 0
	var paid := 0
	var dt := 1.0 / 30
	while not state.complete():
		state.aim = Vector2.ZERO
		if world.next_hoop < intended.size() and intended[world.next_hoop]:
			var gate: Vector2 = MissionWorld.BELT_HOOPS[world.next_hoop]
			if state.distance >= gate.x - MissionWorld.HOOP_APPROACH:
				state.aim.x = 0.215 * signf(gate.y)
		state.advance(dt, false)
		var previous := pilot.global_position
		pilot.global_transform = (course * FlightDirector.asteroid_frame(state.distance)).translated_local(Vector3(state.offset.x, state.offset.y, 0))
		sensors.scan(pilot, state, world.targets, [], [], [], null, Vector2.ZERO)
		if is_finite(sensors.collision_seconds):
			alerts += 1
		for rock in world.targets:
			if absf(rock.travel - state.distance) > 20: continue
			var closest := Geometry3D.get_closest_point_to_segment(rock.global_position, previous, pilot.global_position)
			if closest.distance_to(rock.global_position) <= rock.collision_radius() + state.collision_radius:
				hits += 1
		paid += world.collect_belt_hoops(dt, previous, pilot.global_position, campaign, state)
	var route := "%s belt %s" % [sector, intended]
	var collected := intended.count(true)
	var perfect := collected == 3
	check(hits == 0 and alerts == 0, "%s clears the curved path (%d hits, %d warning frames)" % [route, hits, alerts])
	check(world.hoop_results == intended and paid == 100 * collected and campaign.credits == paid and campaign.earned == paid, "%s only pays for rings actually crossed" % route)
	check(world.perfect_belt() == perfect and campaign.combat_score == (600 if perfect else 0), "%s awards the three-hoop score once without extra credits" % route)
	if sector == "vespera" and collected == 0:
		state.elapsed = 0
		state.distance = 0
		state.aim.x = -0.11
		pilot.global_transform = course * FlightDirector.asteroid_frame(0)
		sensors.scan(pilot, state, world.targets, [], [], [], null, Vector2.ZERO)
		check(sensors.collision_seconds > 1 and sensors.collision_seconds < 1.5 and sensors.escape_side == 1, "An off-centre collision gives a verified right correction")
		# Place a second rock directly across that correction. No safe left or right turn remains.
		world.targets[1].global_position = course * FlightDirector.asteroid_point(79)
		sensors.cycle_range()
		sensors.scan(pilot, state, world.targets, [], [], [], null, Vector2.ZERO)
		check(is_finite(sensors.collision_seconds) and sensors.escape_side == 0, "The cockpit withholds an unsafe direction when both escape paths are blocked")
	pilot.free()
	world.free()

func check(ok: bool, description: String) -> void:
	if ok:
		print("PASS: ", description)
	else:
		failures += 1
		push_error(description)
