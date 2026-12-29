extends Node3D
## Exterior motion for the title preview. The working deck stays level.

const Architecture := preload("res://scripts/port_architecture.gd")
const EYE := Vector3(940, 425, 1650)
const TARGET := Vector3(420, 170, -14)
const TURN_SECONDS := 270.0

var harbour: MeshInstance3D

class Flyby extends Node3D:
	var exhaust: Node3D
	var phase: float
	var angular_speed: float
	var center: Vector3
	var lateral: Vector3
	var depth: Vector3
	var bank: Basis
	var patrol: bool

	func _init(id: String, span: float, start: float, period: float, radius: float, height: float, rise: float) -> void:
		var ship := FleetArt.model(id)
		ship.scale *= span / FleetArt.mesh_for(id).get_aabb().get_longest_axis_size()
		exhaust = StationHangar.engine_streams(id, 6.0, id == "traffic", true)
		ship.add_child(exhaust)
		add_child(ship)
		patrol = id == "delta"
		phase = start
		angular_speed = TAU / period
		center = Vector3(0, height, -35)
		lateral = Vector3(radius, rise, 0)
		depth = Vector3.FORWARD * radius
		bank = Basis(Vector3.BACK, -signf(period) * (0.62 if patrol else 0.32))

	func advance(age: float) -> void:
		visible = not (patrol and StationHangar.reduced_effects)
		if not visible:
			return
		var angle := phase + angular_speed * age
		var s := sin(angle)
		var c := cos(angle)
		position = center + lateral * s + depth * c
		var velocity := (lateral * c - depth * s) * angular_speed
		basis = Basis.looking_at(velocity) * bank
		exhaust.visible = not StationHangar.reduced_effects
		if exhaust.visible:
			StationHangar.set_exhaust(exhaust, 0.86, age)

func _init(bay: StationHangar) -> void:
	name = "AstraOverview"
	harbour = bay.get_node("AstraHarbour")
	# Anchor the lanes to the original viewing direction so panning and
	# zooming never tow the ships along with the camera.
	transform = Transform3D(Basis.IDENTITY, EYE).looking_at(TARGET)
	# The escort and passenger shuttle cross at different heights. A pair
	# of patrol ships follows on a closer, steeper circuit between passes.
	add_child(Flyby.new("escort", 21, 0.78, -74, 235, -88, 36))
	add_child(Flyby.new("traffic", 18, -0.69, 91, 310, 106, -24))
	add_child(Flyby.new("delta", 11, -3.58, 64, 160, -22, 48))
	add_child(Flyby.new("delta", 11, -3.74, 64, 179, -8, 48))
	advance(bay.age, true)

func advance(age: float, exterior: bool) -> void:
	var spin := Basis(Vector3.BACK, -TAU * age / TURN_SECONDS)
	var hub := Architecture.ASTRA_HUB
	harbour.transform = Transform3D(spin, hub - spin * hub)
	visible = exterior
	if exterior:
		for ship: Flyby in get_children():
			ship.advance(age)

func finish() -> void:
	harbour.transform = Transform3D.IDENTITY
	queue_free()
