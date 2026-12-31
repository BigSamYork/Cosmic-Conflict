extends Node3D
## Transient encounter geometry. Restoring a checkpoint rebuilds this scene
## from the saved departure, not from the age of a disappearing salvage item.
signal radio(number: int)
signal breakup(position: Vector3)
signal notice(text: String)
const Line := preload("res://scripts/sunday_line.gd")
const Tags := preload("res://scripts/flight_tags.gd")
const CROSSING := 3.5
const PICKUP_RANGE := 54.
const WATCH_TIME := 30.
var line: Line
var convoy: Node3D
var pod: Node3D
var cutter: Node3D
var beacon := Marker3D.new()
var marker: Label3D
var age := 0.
var formation := 0.
var distance := PICKUP_RANGE
var tracking := false
var prompt := ""
var quiet := false
var delivery := false
var cleared := false
var second_wave := false
var pickup_time := 0.

func setup(pilot: CampaignState, arena: MissionWorld, frame: Transform3D) -> void:
	line = pilot.voyage.sunday.jo
	convoy = arena.convoy
	add_child(beacon)
	marker = Tags.make("REJOIN")
	beacon.add_child(marker)
	marker.hide()
	quiet = line.watch and line.watches % 3 == 0
	delivery = line.watch and line.watches % 3 == 1
	if line.phase == Line.Phase.RESCUE:
		cutter = FleetArt.model("traffic")
		add_child(cutter)
		cutter.global_transform = frame.translated_local(Vector3(34, 6, -87))
	elif not line.watch:
		notice.emit("SUPPER DELIVERED / PROTECT THE RETURN PICKUP")

func _guide(frame: Transform3D, offset: Vector2, depth: float, label: String) -> void:
	tracking = true
	beacon.global_transform = frame.translated_local(Vector3(offset.x, offset.y, -depth))
	marker.text = label
	marker.show()
	Tags.place(marker, Vector3.UP * 2.6, depth)

func _distress(pilot: CampaignState, frame: Transform3D, flight: FlightState, delta: float) -> void:
	if is_instance_valid(cutter):
		var u := clampf(age / CROSSING, 0., 1.)
		cutter.global_transform = frame.translated_local(Vector3(34. - 51.*u, 6. + sin(PI*u)*6., -87. + 38.*u))
		cutter.rotate_object_local(Vector3.UP, .68*u)
		cutter.rotate_object_local(Vector3.FORWARD, -.7*u - 4.*pow(u, 5.))
		prompt = "GANT / CROSSING JO'S BOW"
		if u < 1.:
			return
		breakup.emit(cutter.global_position)
		cutter.queue_free()
		cutter = null
		pod = MineralPickup._container("capsule")
		add_child(pod)
		notice.emit("GANT / ONE SURVIVOR / CLINIC ONLY")
	if line.role == "guns" and not cleared:
		pod.global_transform = frame.translated_local(Vector3(13., 3., -47.))
		pod.rotate_object_local(Vector3.FORWARD, age*.65)
		prompt = "JO: UNSAFE / BREAK LOCK / DESTROY THE RAIDERS"
		return
	if line.role == "guns":
		distance = move_toward(distance, 0., delta*14.)
		pod.global_position = (frame * Vector3(13., 3., -47.)).lerp(convoy.global_position, 1. - distance / PICKUP_RANGE)
		prompt = "LOCK BROKEN / JO MAKING PICKUP"
		if distance > 0.:
			return
	else:
		distance -= delta * maxf(5., flight.speed*.23)
		pod.global_transform = frame.translated_local(Vector3(Line.POD_OFFSET.x, Line.POD_OFFSET.y, -distance))
		pod.rotate_object_local(Vector3.FORWARD, age*.61)
		_guide(frame, Line.POD_OFFSET, maxf(10., distance), "GANT / SCOOP")
		prompt = "FLY THROUGH POD / RIGHT OF CENTRE / %.0f m" % maxf(0., distance)
		if distance > 1.:
			return
		if flight.offset.distance_to(Line.POD_OFFSET) > Line.RADIUS:
			distance = PICKUP_RANGE
			notice.emit("MISSED POD / COMING AROUND / NO TIME LIMIT")
			return
	line.pickup(pilot)
	if not line.patient.is_empty():
		pod.queue_free()
		pod = null
		tracking = false
		marker.hide()
		pickup_time = age
		radio.emit(28 if line.role == "pod" else 29)

func advance(pilot: CampaignState, flight: FlightState, arena: MissionWorld, frame: Transform3D, delta: float) -> void:
	age += delta
	tracking = false
	marker.hide()
	if arena.convoy.destroyed:
		return
	if not second_wave and arena.wave_index >= 2 and pilot.sector == "cryo" and not line.locked() and not line.watch:
		second_wave = true
		radio.emit(54)
	cleared = arena.orbit_cleared()
	if line.phase == Line.Phase.RESCUE and line.patient.is_empty():
		line.screening = cleared
		_distress(pilot, frame, flight, delta)
		return
	if not cleared:
		prompt = "PROTECT JO / %d RAIDERS / AMBER: HOLD FIRE" % arena.remaining_enemies()
		return
	if quiet and age < WATCH_TIME:
		prompt = "QUIET WATCH / STAY ON CALL / %d s" % ceili(WATCH_TIME - age)
		return
	if not line.screening:
		line.screening = true
		notice.emit("COVER RESTORED / LOCAL CREW TAKING THE RETURN ORDER")
	if delivery and age < 10.:
		prompt = "RUSH FREIGHT / LAUNCH TAKING THE ORDER"
		return
	if not line.patient.is_empty() and age - pickup_time < 3.:
		prompt = "POD SECURE / %s / CLINIC ONLY" % line.patient.to_upper()
		return
	_guide(frame, Line.RENDEZVOUS, 15., "JO / LEFT WING")
	if flight.offset.distance_to(Line.RENDEZVOUS) < Line.RADIUS:
		formation += delta
	else:
		formation = 0.
	prompt = "REJOIN LEFT / HOLD THE RING %.1f s" % maxf(0., Line.HOLD - formation)
	if formation >= Line.HOLD:
		line.covered = true

func project(hud: FlightHUD, view: Camera3D) -> void:
	if tracking:
		hud.track_transfer(view, beacon.global_position, Line.RADIUS, formation / Line.HOLD, formation > 0.)
	if is_instance_valid(pod) and not view.is_position_behind(pod.global_position):
		hud.contacts.append({"screen":view.unproject_position(pod.global_position), "distance":view.global_position.distance_to(pod.global_position),
			"color":VectorArt.AMBER, "label":"GANT / POD", "urgent":true})
