extends RefCounted
## A short flight either side of a local encounter. The simulation pose
## is the endpoint, so handing over the controls never rebuilds the arena.

const LAUNCH := "belt_launch"
const NAVAL := "naval_launch"
const CONTACT := "ambush"
const RETURN := "port_return"
const DURATIONS := {LAUNCH: 4.8, NAVAL: 7.35, CONTACT: 3.9, RETURN: 15.45}
const RAID_AT := DURATIONS[NAVAL] - DURATIONS[CONTACT]
const CLEAR := 0.85
const LEVEL := 3.55
const BRAKE := 5.85
const THRESHOLD := 256.0
const BAY_SPEED := 48.0
const TURN_SPEED := 310.0
const TURN_SPAN := (LEVEL - CLEAR) * TURN_SPEED / 3.0
const PORT_OFFSET := 948.0
const OUTBOUND := 510.0
const BERTH := Vector3(0, 0, -12)
const Atlas := preload("res://scripts/star_atlas.gd")
const Convoy := preload("res://scripts/rescue_convoy.gd")
const THRUST := preload("res://assets/sfx/transfer_burn.ogg")
const FLYBY := preload("res://assets/sfx/formation_pass.ogg")

var kind: String
var duration: float
var clock := 0.0
var terminal: StationHangar
var entry: Transform3D
var wing: Array[EnemyFighter] = []
var formation: Array[Transform3D] = []
var reduced: bool
var mining: bool
var peaceful: bool
var return_to_planets := false
var encounter: String
var callsign: String
var hull: int
var tender: Convoy
var escort_pose: Transform3D
var system: String
var port: String
var clearance: String
var radio: String
var speaker: String
var contact := "AMBUSH"
var caption: String
var radio_at: float
var cues: Dictionary
var entry_speed: float
var skip_requested := false
var turn: float
var streaks: MultiMeshInstance3D
var travel := 0.0

static func entry_leg(pilot: CampaignState) -> String:
	var v := pilot.voyage
	if v.run == "mining":
		return LAUNCH
	if v.run == "skirmish":
		if v.encounter.is_empty():
			return CONTACT
		if v.encounter in ["defense", "patrol"]:
			return NAVAL
	return ""

static func applies(pilot: CampaignState) -> bool:
	return not entry_leg(pilot).is_empty()

func _init(leg: String, pilot: CampaignState, low_motion: bool) -> void:
	kind = leg
	duration = DURATIONS[leg]
	reduced = low_motion
	var v := pilot.voyage
	system = Atlas.name_for(v.system_id).to_upper()
	port = v.here().port.to_upper()
	mining = v.run == "mining"
	peaceful = v.run.is_empty()
	# The contract settles and its contact clears before the return starts.
	encounter = v.encounter
	callsign = v.callsign.to_upper()
	hull = Convoy.STATION_HULL - v.defense_damage
	clearance = "HOLD %d / %d T" % [v.hold_used(), v.capacity(pilot.ship)]
	turn = 1.0 if (v.system_id + pilot.sortie_id) % 2 == 0 else -1.0

func prepare_entry(director: FlightDirector, dock: StationHangar) -> void:
	if kind in [LAUNCH, NAVAL]:
		terminal = dock
		terminal.show()
		terminal.set_docked_view(true)
		entry = terminal.global_transform * Transform3D(Basis(Vector3.UP, PI), BERTH)
		director.frame = entry.translated_local(Vector3.FORWARD * OUTBOUND)

func begin(director: FlightDirector, arena: MissionWorld, speed: float) -> void:
	entry_speed = speed
	var end := director.frame
	if not reduced and kind in [CONTACT, RETURN]:
		streaks = LaunchApproach.create_streaks()
		arena.add_child(streaks)
	if encounter == "defense" and hull > 0:
		tender = arena.convoy
		escort_pose = end.affine_inverse() * tender.global_transform
	if kind in [NAVAL, CONTACT]:
		for target in arena.targets:
			if target is EnemyFighter:
				# Sample the tactical offset and bank at t=0 without
				# spending a tick of the first wave's attack cooldowns.
				target.advance(0, end.origin, Vector3.ZERO)
				wing.append(target)
				formation.append(end.affine_inverse() * target.global_transform)
	match kind:
		LAUNCH, NAVAL:
			director.frame = entry
			director.begin_transition(end, duration, 0, speed, false)
			cues = {0.0: "station_departure", 0.79: THRUST}
			if kind == NAVAL:
				radio = "escort" if tender != null else "patrol"
				speaker = callsign if tender != null else "NAVAL DISPATCH"
				radio_at = 4.18 if tender != null else 1.1
				cues[RAID_AT] = FLYBY
				cues[RAID_AT + 0.49] = "radar_ping"
			else:
				radio = "mining"
				speaker = "DEPARTURE CONTROL"
				radio_at = 0.68
				cues[3.52] = "belt_transfer"
		CONTACT:
			# Arrive on the same heading the first wave is built around.
			director.frame = end.translated_local(Vector3(0, 0, 236))
			if not reduced:
				director.frame = end * Transform3D(Basis.from_euler(Vector3(-0.07, 0.18, 0.09)), Vector3(35, 16, 236))
			director.begin_transition(end, duration, 126, speed, false)
			radio = "ambush"
			speaker = "LOCAL COMMS"
			if arena.pursuit != null:
				contact = arena.pursuit.title
				var military := arena.pursuit.is_fleet()
				radio = "blockade" if military else "warrant"
				speaker = "WING COMMAND" if military else "PATROL LEADER"
			radio_at = 0.70
			cues = {0.07: FLYBY, 0.49: "radar_ping"}
		RETURN:
			# Place the terminal abeam, outside the pilot's field of view.
			# The bank reveals the entire ring without slicing it on the far
			# plane or flying the ship through the outskirts of the belt.
			terminal = arena.local_port
			# The pilot can finish a dogfight upside down. Build the whole
			# approach in that plane so the bank never snaps to world up.
			var forward := end.basis.x * turn
			var ahead := 155.0 + speed * (CLEAR + (LEVEL - CLEAR) / 3.0)
			var offset := Vector3(turn * PORT_OFFSET, 0, -ahead)
			terminal.global_transform = Transform3D(Basis.looking_at(forward, end.basis.y), end * offset)
			terminal.show()
			director.begin_transition(end.translated_local(Vector3.FORWARD * speed * CLEAR), CLEAR, speed, speed, false)
			radio = "berth"
			speaker = "APPROACH CONTROL"
			radio_at = 2.66
			if encounter == "defense":
				radio = "escorted" if tender != null else "lost"
				speaker = callsign if tender != null else "STATION CONTROL"
				radio_at = 1.05
			cues = {CLEAR: THRUST, 2.31: "station_approach", BRAKE + 1.5: "docking"}
			if not peaceful:
				cues[0.46] = "belt_exit"

func fly(director: FlightDirector, delta: float) -> void:
	# Carry fractional ticks across each change in speed, including on
	# displays where the fixed step is not a divisor of the leg duration.
	var until := minf(clock + delta, duration)
	if kind == RETURN:
		if clock < CLEAR and until >= CLEAR:
			director.advance_transition(CLEAR - clock)
			# The second control point is directly ahead of the pilot.
			# Follow the tangent around the corner, then run straight in.
			var rollout := terminal.global_transform.translated_local(Vector3.BACK * (PORT_OFFSET - TURN_SPAN))
			director.begin_transition(rollout, LEVEL - CLEAR, entry_speed, TURN_SPEED, not reduced, rollout.basis.y)
			clock = CLEAR
		if clock < LEVEL and until >= LEVEL:
			director.advance_transition(LEVEL - clock)
			var gate := terminal.global_transform.translated_local(Vector3.BACK * THRESHOLD)
			director.begin_transition(gate, BRAKE - LEVEL, TURN_SPEED, BAY_SPEED, false)
			clock = LEVEL
		if clock < BRAKE and until >= BRAKE:
			director.advance_transition(BRAKE - clock)
			director.begin_transition(terminal.global_transform.translated_local(BERTH), duration - BRAKE, BAY_SPEED, 0, false)
			clock = BRAKE
	director.advance_transition(until - clock)
	clock = until
	if not reduced and kind == RETURN and clock > CLEAR and clock < LEVEL:
		var progress := (clock - CLEAR) / (LEVEL - CLEAR)
		var roll := turn * deg_to_rad(11) * pow(sin(progress * PI), 2)
		director.frame.basis *= Basis(Vector3.FORWARD, roll)

func update_stars(pose: Transform3D, step: float, speed: float) -> void:
	if streaks == null:
		return
	var strength := 0.78 * (1.0 - smoothstep(0.0, 1.42, clock)) if kind == CONTACT else 0.22 * smoothstep(100, 280, speed)
	streaks.visible = strength > 0.001
	if streaks.visible:
		travel = fposmod(travel + step * (speed + strength * 350.0), 370.0)
		streaks.global_transform = pose
		streaks.material_override.set_shader_parameter("effect_opacity", strength)
		streaks.material_override.set_shader_parameter("travel", travel)

func fly_formation(frame: Transform3D, speed: float) -> void:
	if tender != null:
		if kind == NAVAL:
			tender.rendezvous(frame, entry.origin.distance_to(frame.origin), clock - duration, reduced)
		else:
			tender.break_away(frame, escort_pose, clock, reduced)
	if wing.is_empty():
		return
	var approach := clock - RAID_AT if kind == NAVAL else clock
	var t := clampf(approach / DURATIONS[CONTACT], 0, 1)
	# Stagger the crossing times. Separate vertical lanes keep all three
	# hulls clear of the pilot and one another before they break abeam.
	for i in wing.size():
		var fighter := wing[i]
		var end := formation[i]
		var side := signf(end.origin.x)
		var u := pow(t, 1.0 + i * 0.29)
		var lane: float = [0.0, 12.0, -13.0][i]
		var start := Vector3(-side * 122, lane + 18, -250)
		var a := Vector3(-side * 60, lane + 3, -10 if not reduced else -78)
		var b := Vector3(side * 72, lane, 17 - end.origin.z / 3.0)
		var path := start.bezier_interpolate(a, b, end.origin, u)
		var bow := start.bezier_derivative(a, b, end.origin, u) + Vector3.FORWARD * speed * DURATIONS[CONTACT]
		if kind == NAVAL:
			# Keep the crossing wing well clear of the rendezvous lane.
			path.z += minf(0.0, approach) * 165.0
			path.y += 26.0 * sin(u * PI)
			bow.y += 26.0 * PI * cos(u * PI)
		var bank := side * sin(u * PI) * (0.15 if reduced else 0.62)
		var attitude := Basis.looking_at(bow.normalized()) * Basis(Vector3.FORWARD, bank)
		attitude = attitude.slerp(end.basis, smoothstep(0.59, 1.0, u))
		fighter.global_transform = frame * Transform3D(attitude, path)

func objective() -> String:
	match kind:
		LAUNCH:
			return "CLEARING THE BAY / " + clearance if clock < 2.65 else "GOLD VEINS AHEAD / SHOOT AND COLLECT ORE"
		NAVAL:
			if clock < 2.25:
				return "CLEARING THE BAY / " + port
			if clock < RAID_AT + 1.0:
				return "RENDEZVOUS / " + callsign if tender != null else "PATROL / SCANNING THE APPROACH"
			return "GUARD " + callsign + " / RAIDERS INBOUND" if tender != null else "PATROL / CLEAR BOTH WINGS"
		CONTACT:
			if clock < 0.65:
				return "HYPERDRIVE IDLE / SCANNING LOCAL SPACE"
			if clock < 2.7:
				return "CONTACTS CROSSING THE BOW"
			return contact + " / CLEAR ALL HOSTILES"
		_:
			if encounter == "defense" and clock < LEVEL:
				return "TENDER LOST / " + callsign if hull == 0 else "%s SAFE / HULL %d%%" % [callsign, hull]
			if encounter == "patrol" and clock < LEVEL:
				# A late wing clear can still miss the contract deadline.
				return "RAIDERS CLEARED / APPROACH SECURE"
			if clock < CLEAR:
				if peaceful:
					return "PORT APPROACH / " + port
				return ("BELT CLEAR / " if mining else "HOSTILES CLEARED / ") + clearance
			return ("BEACON ACQUIRED / " if clock < BRAKE else "DOCKING / ") + port
