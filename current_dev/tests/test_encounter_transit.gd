extends SceneTree
## Exercise real port orders and checkpoints with deterministic flight ticks.
const Atlas := preload("res://scripts/star_atlas.gd")
const Pilot := preload("res://tests/pilot_fixture.gd")
const Transit := preload("res://scripts/encounter_transit.gd")
const Keys := preload("res://scripts/pilot_bindings.gd")
const Scan := preload("res://scripts/customs_run.gd")
const Jail := preload("res://scripts/customs_jail.gd")
const RAID := Atlas.HOME + Atlas.WIDTH
var game
var failures := 0
var path := "user://transit-%s.json" % OS.get_process_id()

func _initialize() -> void:
	call_deferred("run")

func check(ok: bool, label: String) -> void:
	if not ok:
		failures += 1
		push_error(label)

func saved() -> CampaignState:
	var slot := CampaignStore.new(path)
	check(slot.load_game() == OK, "Readable transit checkpoint")
	return slot.state

func run() -> void:
	game = load("res://main.tscn").instantiate()
	game.normal_save_path = path
	game.automated_session = true
	game.settings.graphics_quality = 0
	root.add_child(game)
	game.set_physics_process(false)
	# Only the short port fade uses the scene tree clock. Cinematics below
	# are stepped at several rates, including steps across leg boundaries.
	Engine.time_scale = 5.0
	Pilot.load_into(game)
	voice_bank()
	await belt()
	await ambush()
	await naval("defense")
	await naval("defense", true)
	await naval("patrol")
	await interception(false)
	await interception(true)
	await siege_arrival()
	await detention(false)
	await detention(true)
	await inspection()
	await preload("res://tests/native_render.gd").close_game(game)
	for file in [path, CampaignStore.new(path).named_slot("Inbound").path]:
		if FileAccess.file_exists(file):
			DirAccess.remove_absolute(file)
	print("ENCOUNTER_TRANSIT_FAILURES=", failures)
	quit(failures)

func voice_bank() -> void:
	var voice: ComputerVoice = game.computer_voice
	for event in ["ambush", "mining", "berth", "escort", "escorted", "lost", "patrol", "arrest", "warrant", "blockade"]:
		var last := ""
		for i in 3:
			var id := "%s_%d" % [event, i]
			var clip := load("res://audio/approach/%s.ogg" % id) as AudioStreamOggVorbis
			check(clip != null and not clip.loop and clip.get_length() > 0.5 and clip.get_length() < 2.55,
				"Radio clip fits its caption " + id)
			var line := voice.approach_call(event)
			check(not line.is_empty() and line != last and not voice.policy.speaking, "Muted caption without repeats")
			last = line

func wait_for_leg(leg: String) -> bool:
	for n in 60:
		if game.passage != null:
			break
		await physics_frame
	var ready: bool = game.passage != null and game.mode == game.Mode.TRANSITION and game.sequence == leg
	check(ready, "Expected flight sequence " + leg)
	return ready

func pause_check() -> void:
	var moment: float = game.sequence_time
	var pose: Transform3D = game.camera.global_transform
	game.pause_flight()
	game._physics_process(0.75)
	check(game.mode == game.Mode.PAUSE and game.sequence_time == moment and game.camera.global_transform == pose, "Pause freezes the approach")
	game._open_hold()
	check(game.mode == game.Mode.PAUSE, "Transit cannot change saved cargo")
	game.resume_flight()
	check(game.mode == game.Mode.TRANSITION and game.sequence_time == moment, "Resume continues the same shot")

func complete_leg(fps: int) -> void:
	var leg: Transit = game.passage
	var finish := leg.kind == Transit.RETURN
	var elapsed: float = game.campaign.voyage.board.elapsed
	var clock: float = game.flight.elapsed
	var distance: float = game.flight.distance
	var pose: Transform3D = game.camera.global_transform
	var largest_turn := 0.0
	var largest_step := 0.0
	var bay_speed := 0.0
	for n in ceili(leg.duration * fps) + 1:
		game._physics_process(1.0 / fps)
		if game.passage == null and finish:
			break # The final change to the port camera is under black.
		var next: Transform3D = game.camera.global_transform
		if finish and leg.clock > Transit.BRAKE + 1.0 / fps:
			bay_speed = maxf(bay_speed, next.origin.distance_to(pose.origin) * fps)
		largest_step = maxf(largest_step, next.origin.distance_to(pose.origin))
		largest_turn = maxf(largest_turn, pose.basis.get_rotation_quaternion().angle_to(next.basis.get_rotation_quaternion()))
		pose = next
		if game.passage == null:
			break
	check(absf(leg.clock - leg.duration) < 0.00001 and game.passage == null and game.sequence.is_empty() and not game.hud.in_transit, "Complete exactly once")
	check(largest_turn < 1.0 / fps and largest_step < 360.0 / fps, "Continuous position and attitude through " + leg.kind)
	if finish:
		check(bay_speed > 0 and bay_speed < 49.0, "Return slows below 49 m/s by the bay threshold")
		check(game.station.get_node("StationName").text == game.campaign.voyage.here().port.to_upper(), "Back wall matches the arriving port")
	check(game.campaign.voyage.board.elapsed == elapsed and game.flight.elapsed == clock and game.flight.distance == distance,
		"Cinematics spend no contract time or playable distance")
	check(game.mode == (game.Mode.MARKET if finish else game.Mode.FLIGHT), "Controls handed over to the right screen")

func belt() -> void:
	var dock: StationHangar = game.station
	var origin: Transform3D = game.camera.global_transform
	game._port_order("mining", "", 0)
	if not await wait_for_leg(Transit.LAUNCH):
		return
	var belt_world: MissionWorld = game.mission_world
	var first: Asteroid = game.targets[0]
	var entry: Transform3D = game.director.transition_end
	check(game.passage.terminal == dock and game.camera.global_transform.is_equal_approx(origin) and dock.player_berth_ship == null, "Launch out of the current berth")
	check(saved().voyage.run == "mining", "Mining checkpoint precedes undocking")
	game._physics_process(0.9)
	pause_check()
	game._physics_process(2.5)
	check(not game.hud.radar_contacts.is_empty() and first.visible and belt_world.elapsed == 0, "Real deposit returns before control")
	complete_leg(37)
	check(game.camera.global_transform.is_equal_approx(entry) and game.targets[0] == first and game.mission_world == belt_world, "Same deposits and endpoint at handoff")
	check(belt_world.local_port == dock and not dock.visible, "Keep the original hangar offstage until docking")
	check(belt_world.elapsed == 0 and is_equal_approx(belt_world.visual_time, Transit.DURATIONS[Transit.LAUNCH]) and game.flight.distance == 0, "The entire belt remains playable")
	game.flight.hull = 68
	game.campaign.voyage.add_cargo(game.campaign.ship, "ore", 1)
	game.flight.distance = MissionWorld.MINING_DISTANCE - 0.1
	game.director.frame = game.director.origin * FlightDirector.asteroid_frame(game.flight.distance)
	game._update_camera()
	game._physics_process(1.0 / 60)
	await process_frame
	if not await wait_for_leg(Transit.RETURN):
		return
	var port: StationHangar = game.passage.terminal
	var exit := game.camera.global_transform as Transform3D
	for rock: Dictionary in belt_world.backdrop.rocks:
		var p: Vector3 = exit.affine_inverse() * rock.position
		var margin: float = rock.radius * 1.3 + 20.0
		if absf(p.y) < margin and p.z < margin and p.z > -282 - margin:
			check(false, "Scenery blocks the return lane")
			break
	var checkpoint := saved()
	check(game.world == belt_world and checkpoint.phase == "market" and checkpoint.hull == 68 and checkpoint.voyage.cargo.ore == 1, "Settlement precedes the coast, with cargo and hull preserved")
	game._physics_process(0.85)
	pause_check()
	complete_leg(53)
	check(port == dock and port == game.station and game.mission_world == null and game.campaign.hull == 68 and game.campaign.voyage.cargo.ore == 1, "Keep the arriving station and never apply rescue repairs")
	check(game.camera.global_transform.is_equal_approx(origin), "The next launch starts level at the original berth")

func check_banks(arena: MissionWorld) -> void:
	var port := arena.local_port
	var old_pose := port.global_transform
	for side in [-1, 1]:
		for speed in [12.0, 72.0]:
			var leg := Transit.new(Transit.RETURN, game.campaign, false)
			leg.turn = side
			var flight := FlightDirector.new()
			flight.frame = Transform3D(Basis(Vector3.RIGHT, PI / 2 if side < 0 else PI), Vector3(119, 780, -441))
			leg.begin(flight, arena, speed)
			var smallest_dot := 1.0
			var largest_turn := 0.0
			while leg.clock < leg.duration:
				var previous := flight.frame
				leg.fly(flight, 1.0 / 39)
				var delta := flight.frame.origin - previous.origin
				if delta.length() > 0.05:
					smallest_dot = minf(smallest_dot, -flight.frame.basis.z.dot(delta.normalized()))
				largest_turn = maxf(largest_turn, previous.basis.get_rotation_quaternion().angle_to(flight.frame.basis.get_rotation_quaternion()))
			check(smallest_dot > 0.997 and largest_turn < 0.038, "Bank follows the path even when inverted or climbing vertically")
			check(port.to_local(flight.frame.origin).distance_to(Transit.BERTH) < 0.001, "Arrive at the berth at any throttle")
			leg.streaks.free()
	port.hide()
	port.global_transform = old_pose

func ambush() -> void:
	game.settings.chase_camera = true
	game._port_order("jump", RAID, 0)
	var v = game.campaign.voyage
	var fuel: int = v.fuel
	check(game.mode == game.Mode.JUMP and v.threat == "Pirates" and saved().voyage.fuel == fuel, "Pay for the jump before the ambush")
	game.modal.get_child(0)._process(3.0)
	if not await wait_for_leg(Transit.CONTACT):
		return
	var arena: MissionWorld = game.mission_world
	var wing: Array[EnemyFighter] = game.passage.wing
	var end: Transform3D = game.director.transition_end
	var start_hull: float = game.flight.hull
	var first: EnemyFighter = wing[0]
	var reload := first.cooldown
	var laser := first.laser_cooldown
	check(game.hud.chase_active and game.chase_camera.current and wing.size() == 3, "Respect the pilot's camera on arrival")
	game._physics_process(1.9)
	pause_check()
	check(game.camera.to_local(first.global_position).z < 0 and game.hud.radar_contacts.size() == 3, "The actual wing crosses the bow on radar")
	Input.action_press("primary")
	complete_leg(47)
	check(arena.elapsed == 0 and arena.wave_clock == 0 and game.flight.elapsed == 0 and first.cooldown == reload and first.laser_cooldown == laser and first.age == 0 and game.missiles.is_empty(), "No free attack, wave advance or cooldown cost")
	check(game.camera.global_transform.is_equal_approx(end) and game.chase_camera.current and game.campaign.voyage.fuel == fuel and game.flight.hull == start_hull, "No camera jump, fuel debit or damage on handoff")
	var poses: Array[Transform3D] = []
	for fighter in wing:
		poses.append(fighter.global_transform)
	game._physics_process(1.0 / 60)
	Input.action_release("primary")
	check(game.campaign.stats.shots == 0 and not game.fire_armed, "The approach trigger has to be released first")
	for i in wing.size():
		check(wing[i] == arena.targets[i] and wing[i].global_position.distance_to(poses[i].origin) < 0.6, "Continuous hostile formation at handoff")
	check(not game._phase_complete(), "No timed victory")
	check_banks(arena)
	arena.next_meteor = true
	arena.crossing_clock = 0
	arena._advance_crossings(0.01, game.director.frame) # A crossing is already in progress on the final hit.
	for fighter in wing:
		fighter.receive_hit(fighter.armor)
		arena.register_defeat(fighter)
	game._spawn_burst(game.camera.global_transform * Vector3.FORWARD * 35)
	game._physics_process(1.0 / 60)
	# Also exercise the UI state of a successful retry. The original
	# deferred callback must be harmless if it runs a second time.
	game.mode = game.Mode.SAVE_ERROR
	var hud: FlightHUD = game.hud
	hud.show_notice("RETRY SAVE", "", [])
	game._finish_phase()
	var settled: CampaignState = game.campaign
	await process_frame
	if not await wait_for_leg(Transit.RETURN):
		return
	check(game.mission_world == arena and not game.beams.is_empty() and game.beams[-1].spray != null, "The final impact survives the victory tick")
	check(game.hud.mode == "flight" and not game.hud.menu.visible and game.campaign == settled, "Successful retry closes the notice and settles exactly once")
	var meteor := arena.crossing.global_position
	game._physics_process(0.1)
	check(meteor.distance_to(arena.crossing.global_position) > 4, "A meteor already in flight coasts through the final explosion")
	check(game.chase_camera.current and saved().phase == "market", "Chase view continues over the saved victory")
	game.pause_flight()
	game._open_named_games()
	game._save_named_game("Inbound")
	var named := CampaignStore.new(path).named_slot("Inbound")
	check(named.load_game() == OK and named.state.phase == "market", "Named save during approach is already settled")
	game._close_named_games()
	game.show_title()
	game._continue_campaign()
	check(game.mode == game.Mode.MARKET and game.passage == null and game.campaign.voyage.system_id == RAID and game.campaign.voyage.fuel == fuel, "Interrupting the return resumes at the destination")

func key(code: Key) -> void:
	var press := InputEventKey.new()
	press.physical_keycode = code
	press.pressed = true
	game._unhandled_input(press)

func naval(posting: String, loss := false) -> void:
	game.show_title()
	game.settings.chase_camera = loss
	game.settings.reduced_effects = loss
	Pilot.load_into(game)
	game._port_order("enlist", 0, 0)
	game._port_order("sign", posting, 0)
	game._port_order("jump", game.campaign.voyage.board.target(), 0)
	game.modal.get_child(0)._process(3)
	complete_leg(30)
	var port: StationHangar = game.station
	var job: Dictionary = game.campaign.voyage.board.active
	var wallet: int = game.campaign.credits
	var berth: Transform3D = game.camera.global_transform
	game._port_order("intercept", posting, 0)
	if not await wait_for_leg(Transit.NAVAL):
		return
	var arena: MissionWorld = game.mission_world
	var leg: Transit = game.passage
	var escort := posting == "defense"
	var tender := arena.convoy
	check(leg.terminal == port and port.visible and game.camera.global_transform.is_equal_approx(berth), "Naval flight launches at the current berth")
	check(saved().voyage.encounter == posting and leg.wing.size() == 3 and leg.radio == ("escort" if escort else "patrol"), "Launch the posted wing with its own dispatch")
	check((tender != null) == escort and leg.tender == tender, "Only a defense carries the actual station tender")
	var closest := INF
	var elapsed: float = game.campaign.voyage.board.elapsed
	for tick in 270:
		game._physics_process(1.0 / 40)
		if escort:
			for ship in leg.wing:
				closest = minf(closest, ship.global_position.distance_to(tender.global_position))
		if tick == 170 and escort:
			var local: Vector3 = game.camera.to_local(tender.global_position)
			check(local.x > 0 and local.z > -50 and local.z < -30 and tender.label.visible, "Tender crosses the bow outside the bay")
			pause_check()
	check(not leg.caption.is_empty() and game.hud.radar_contacts.size() == 3 and closest > 10, "Hear the call and pick up the raiders clear of the escort")
	if loss:
		key(KEY_SPACE)
		game._physics_process(1.0 / 60)
	else:
		complete_leg(43)
	check(arena.wave_clock == 0 and arena.remaining_enemies() == 6 and not port.visible and game.campaign.voyage.board.elapsed == elapsed, "Both wings wait for control, including on skip")
	if escort:
		check(tender == game.rescue_convoy and tender.callsign == job.contact and tender.age == 0 and tender.guard_cooldown == 1.0, "Same tender, guard charge and pilot after launch")
		check(tender.global_transform.is_equal_approx(game.director.frame.translated_local(tender.FORMATION)), "Exact combat slot on handoff")
		game.campaign.voyage.defense_damage = 100 if loss else 24
		tender.apply_damage(game.campaign.voyage.defense_damage)
	for wave in 2:
		check(not game._phase_complete() and arena.targets.size() == 3, "Both military waves must be fought")
		for fighter in arena.targets:
			fighter.receive_hit(fighter.armor)
		game._physics_process(1.0 / 60)
	var last_pose: Transform3D = tender.global_transform if escort else Transform3D.IDENTITY
	await process_frame
	if not await wait_for_leg(Transit.RETURN):
		return
	leg = game.passage
	var arrival := saved()
	check(arrival.phase == "market" and arrival.voyage.board.active.is_empty() and arrival.voyage.board.failed == int(loss) and arrival.voyage.board.completed == int(not loss), "Naval outcome precedes docking")
	check(arrival.credits == wallet + (0 if loss else job.pay) and leg.terminal == port and game.mission_world == arena, "Settle exactly once and keep the arena")
	if escort:
		check(leg.radio == ("lost" if loss else "escorted") and leg.objective().contains("LOST" if loss else "76%"), "Approach acknowledges the actual escort outcome")
		check(tender.global_transform.is_equal_approx(last_pose) and tender.visible != loss, "No jump or resurrection on the final kill")
		game._physics_process(3.9)
		check((not tender.visible) if loss else game.camera.to_local(tender.global_position).x < -220, "Only a surviving escort peels off toward port")
	else:
		check(leg.objective().contains("RAIDERS CLEARED"), "Report the tactical outcome independently of contract expiry")
	complete_leg(31)
	check(game.station == port and game.campaign.credits == arrival.credits and game.rescue_convoy == null, "Normal docking after " + posting)

func interception(naval: bool) -> void:
	game.show_title()
	Pilot.load_into(game)
	if naval:
		game._port_order("enlist", 0, 0)
		game.campaign.voyage.board.completed = 3
		game.campaign.voyage.board.service[0] = 4
	game._port_order("jump", Atlas.HOME - 1, 0)
	game.modal.get_child(0)._process(3)
	complete_leg(30)
	game.campaign.voyage.record_crime(1)
	if naval:
		game.campaign.voyage.add_cargo(game.campaign.ship, "narcotics", 1)
	game._port_order("jump", Atlas.HOME - Atlas.WIDTH, 0)
	game.modal.get_child(0)._process(3)
	if naval:
		check(game.campaign.voyage.run == "customs", "Reach the cordon with a warrant and a rival commission")
		game._clearance("run")
	if not await wait_for_leg(Transit.CONTACT):
		return
	var leg: Transit = game.passage
	check(leg.radio == ("blockade" if naval else "warrant"), "The incoming force identifies itself on approach")
	complete_leg(30)
	check(not leg.caption.is_empty() and leg.contact in game.hud.phase_title and leg.contact in game.hud.objective, "Security calls match the HUD at handoff")
	check(saved().voyage.waves() == (4 if naval else 2) and game.flight.impacts == 0 and game.missiles.is_empty(), "No free shots or cordon downgrade")

func siege_arrival() -> void:
	game.show_title()
	Pilot.load_into(game)
	var pilot: CampaignState = game.campaign
	pilot.reward(650)
	check(pilot.purchase("shield").is_empty(), "Basic shields fitted")
	pilot.hull = 82
	pilot.hull_damage = 18
	game._port_order("jump", Atlas.HOME - 1, 0)
	game.modal.get_child(0)._process(3)
	complete_leg(30)
	game._port_order("jump", Atlas.HOME - 2, 0)
	game.modal.get_child(0)._process(3)
	if not await wait_for_leg(Transit.CONTACT):
		return
	var leg: Transit = game.passage
	var arrival := saved()
	check(leg.contact == "SIEGE" and leg.radio == "blockade" and arrival.hull == 82 and arrival.shields == 100,
		"Siege approach saves the incoming hull and deflector")
	complete_leg(60)
	var f: FlightState = game.flight
	for tick in 180:
		game._physics_process(1.0 / 60)
	check(game.mode == game.Mode.FLIGHT and f.hull == 82 and f.shields == 100 and f.impacts == 0,
		"A damaged ship gets three playable seconds to react before the opening salvo")
	for tick in 240:
		game._physics_process(1.0 / 60)
		if f.impacts > 0:
			break
	check(f.impacts == 1 and f.hull == 82 and f.shields < 100 and f.last_impact in ["INTERCEPTOR LASER", "MISSILE IMPACT"],
		"The first weapon hit goes through normal shield absorption")

	# Recreate a pre-fix save with the old discharge still armed. Continue
	# loads straight into combat and must not fire or resave the discharge.
	game.show_title()
	var data := arrival.to_dict()
	data.hull = 1
	data.shields = 0
	data.voyage.shock = true
	data.voyage.defeated = [0, 1, 2, 3]
	var legacy := CampaignState.new()
	check(legacy.restore(data).is_empty() and not legacy.to_dict().voyage.shock, "Discard an old pending discharge")
	game.campaign = legacy
	game._resume_checkpoint()
	for frame in 30:
		if game.mode == game.Mode.FLIGHT:
			break
		await process_frame
	for tick in 90:
		game._physics_process(1.0 / 30)
	check(game.mode == game.Mode.FLIGHT and game.passage == null and game.mission_world.remaining_enemies() == 8
		and game.flight.hull == 1 and game.flight.impacts == 0, "Resume a partial siege with one hull point and all kills intact")

func detention(reload: bool) -> void:
	game.show_title()
	Pilot.load_into(game)
	game._port_order("jump", Atlas.HOME - 1, 0)
	game.modal.get_child(0)._process(3)
	complete_leg(30)
	game.campaign.voyage.add_cargo(game.campaign.ship, "narcotics", 2)
	game.campaign.voyage.add_cargo(game.campaign.ship, "grain", 1)
	game._port_order("jump", Atlas.HOME, 0)
	game.modal.get_child(0)._process(3)
	var arrival := saved()
	var release := arrival.voyage.board.elapsed + arrival.voyage.JAIL_SECONDS
	game._evade_scan()
	var scan := game.modal.get_child(0) as Scan
	scan.advance(2.0, Vector2.RIGHT)
	var prisoner := saved()
	check(scan.results == [false] and prisoner.voyage.run == "jail" and prisoner.voyage.board.elapsed == release,
		"The first beam hit is already a saved arrest, even before the next frame")
	check(prisoner.voyage.cargo == {"grain": 1} and prisoner.voyage.confiscated == {"narcotics": 2} and prisoner.credits == arrival.credits,
		"Customs seizes only restricted cargo")
	if reload:
		game.show_title()
		game._continue_campaign()
	else:
		# Exercise the actual scan lock fade as well as the reload path.
		for n in 120:
			if game.modal.get_child(0) is Jail:
				break
			await physics_frame
	var cell := game.modal.get_child(0) as Jail
	check(cell != null and game.mode == game.Mode.JUMP and game.passage == null, "Enter custody on contact or Continue without a forced fight or another scan")
	if cell == null:
		return
	cell.set_process(false)
	cell.advance(0.6 - cell.elapsed)
	check(not cell.caption.is_empty(), "Arrest is captioned even with muted speech")
	game._clearance("bribe")
	game._evade_scan()
	cell.advance(cell.DURATION - 0.1 - cell.elapsed)
	check(cell == game.modal.get_child(0) and saved().voyage.run == "jail", "No access to the old inspection controls")
	cell.advance(0.2)
	cell.advance(1.0)
	var freed := saved()
	complete_leg(30)
	check(game.mode == game.Mode.MARKET and game.modal == null and game.passage == null and freed.voyage.ready(freed), "Released at the intended port")
	check(freed.voyage.board.elapsed == release and freed.voyage.fuel == arrival.voyage.fuel and freed.voyage.cargo == {"grain": 1}, "Resuming never doubles the sentence or the jump cost")

func inspection() -> void:
	game.settings.reduced_effects = true
	game.settings.pilot_keys = {"secondary": KEY_H}
	Pilot.load_into(game)
	game._port_order("jump", Atlas.HOME - 1, 0)
	game.modal.get_child(0)._process(3)
	check(game.sequence == Transit.RETURN and game.passage.peaceful, "Safe jumps show the approach without inventing combat")
	complete_leg(30)
	game.campaign.voyage.add_cargo(game.campaign.ship, "narcotics", 1)
	game._port_order("jump", Atlas.HOME, 0)
	game.modal.get_child(0)._process(3)
	check(game.campaign.voyage.run == "customs" and game.passage == null, "No ambush before the customs choice")
	game._clearance("run")
	if not await wait_for_leg(Transit.CONTACT):
		return
	check(game.passage.streaks == null and game.campaign.voyage.threat == "Patrol" and game.mission_world.pursuit == null,
		"Breaking a cordon without a warrant keeps the standard patrol")
	var stock: int = game.flight.ammo
	Keys.install(game.settings.pilot_keys)
	key(KEY_SPACE)
	check(not game.passage.skip_requested, "A remapped secondary key also moves Skip")
	key(KEY_H)
	game._physics_process(1.0 / 60)
	check(game.mode == game.Mode.FLIGHT and game.flight.ammo == stock and game.flight.elapsed == 0 and game.director.frame == game.director.transition_end, "Skip gives the same entry and spends no ammunition")
	game.pause_flight()
	game.show_title()
	game._continue_campaign()
	await process_frame
	await process_frame
	check(game.mode == game.Mode.FLIGHT and game.passage == null and game.campaign.voyage.threat == "Patrol", "Continue does not replay the fly-by")
	Keys.install()
	# A finger held across Skip must not be translated to primary fire.
	game.show_title()
	Pilot.load_into(game)
	game._port_order("mining", "", 0)
	if not await wait_for_leg(Transit.LAUNCH):
		return
	var tap := InputEventScreenTouch.new()
	tap.position = Vector2(1700, 84)
	tap.pressed = true
	game.hud.transit_skip = Rect2(tap.position - Vector2(64, 32), Vector2(128, 64))
	tap.canceled = true
	game._unhandled_input(tap)
	check(not game.passage.skip_requested, "Ignore a canceled touch")
	tap.canceled = false
	game._unhandled_input(tap)
	game._physics_process(1.0 / 60)
	tap.pressed = false
	game._unhandled_input(tap)
	game._physics_process(1.0 / 60)
	check(game.mode == game.Mode.FLIGHT and game.campaign.stats.shots == 0, "Skip and release do not fire the guns")
