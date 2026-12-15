class_name XyloRovers
extends Node3D

const PATROL_RATE := 0.18

var vehicles: Array[Node3D] = []
var drivetrains: Array[AnimationPlayer] = []
var ages: float = 0
var locations: PackedVector3Array = PackedVector3Array()

func _ready() -> void:
	for i in range(8):
		var travel: float = 350 + i * 450
		var side: float = -1 if i % 2 == 0 or (travel > GroundRoute.FORK and travel < GroundRoute.REJOIN) else 1
		var model: Node3D = XyloArt.rover()
		model.set_meta("xylo_rover", true)
		model.position = XyloArt.floor_point(side * 21, travel)
		add_child(model)
		FleetArt.add_pilot_hull(model)
		vehicles.append(model)
		# One Blender patrol clip covers a complete out-and-back traverse.
		# Match its phase to the chassis so treads stop at each reversal.
		var drive := SurfaceRig.start(model, &"Patrol", 0)
		drive.speed_scale = drive.current_animation_length * PATROL_RATE / TAU
		drive.seek(fposmod(float(i) / TAU, 1.0) * drive.current_animation_length, true)
		drivetrains.append(drive)
		locations.append(model.position)

func advance(delta: float) -> void:
	ages += delta
	for i in range(vehicles.size()):
		if not vehicles[i].visible:
			continue
		drivetrains[i].advance(delta)
		vehicles[i].position = locations[i] + Vector3(0, 0, sin(ages * PATROL_RATE + i) * 2)
		vehicles[i].rotation.y = sin(ages * 0.1 + i) * 0.1
