extends Node3D

## The hangar uses the same four rigid parts as the opening's Transfer clip,
## but drives the winch and container independently so the box can stay put.
const Fittings := preload("res://scripts/hangar_fittings.gd")
const TRACK_Y := 20.25
const LEG := 30.0
const CARRY := 9.0
const EMPTY := 7.4
# In cargo_gantry.glb the container pivot is the top beam, not the floor.
const SOLE := 3.15
const SOCKET := 0.40
const WINCH := 1.0
const ROPE_LENGTH := 4.0

var rig: Skeleton3D
var carriage: int
var cable: int
var container: int
var head: MeshInstance3D
var locks: Array[MeshInstance3D] = []
var contact: MeshInstance3D
var stops: Vector2
var floor_y: float
var phase: float

func build(side: float, hanger_z: float, lane_z: float, deck: float, offset: float) -> void:
	position = Vector3(side * 35.0, TRACK_Y, lane_z)
	floor_y = deck - TRACK_Y
	phase = offset
	# Aft racks are narrower and start further outboard than the repair pads.
	stops = Vector2(-2.0 if lane_z < 0.0 else -6.0, 6.0) * side
	var hoist := SurfaceRig.model("cargo_gantry")
	add_child(hoist)
	rig = hoist.find_children("*", "Skeleton3D", true, false)[0]
	carriage = rig.find_bone("Carriage")
	cable = rig.find_bone("Cable")
	container = rig.find_bone("Container")
	var dz := hanger_z - lane_z
	StageArt.fitting(self, "underslung_%s" % dz, Fittings.drop_track.bind(dz)).name = "DropTrack"
	head = StageArt.fitting(self, "twistlock_head", Fittings.twistlock_head)
	head.name = "PickupHead"
	for s: float in [-1, 1]:
		var lock := StageArt.fitting(head, "twistlock", Fittings.twistlock)
		lock.position.x = s * 0.86
		locks.append(lock)
	contact = StageArt.shadow(self, Vector3.UP * floor_y, Vector2(2.65, 2.1))
	contact.material_override = contact.material_override.duplicate()
	for x: float in [stops.x, stops.y]:
		StageArt.fitting(self, "transfer_marks", Fittings.transfer_marks).position = Vector3(x, floor_y, 0)

func apply(age: float) -> void:
	var clock := fposmod(age + phase, LEG * 2.0)
	var t := fmod(clock, LEG)
	var slide := smoothstep(24.0, LEG, t)
	var x := lerpf(stops.x, stops.y, slide if clock < LEG else 1.0 - slide)
	var load_y := floor_y + SOLE + CARRY * (1.0 - smoothstep(0.0, 6.0, t) + smoothstep(17.5, 23.5, t))
	var gap := EMPTY * (smoothstep(7.0, 11.5, t) - smoothstep(12.0, 16.5, t))
	head.position = Vector3(x, load_y + SOCKET + gap, 0)
	var release := smoothstep(6.2, 6.8, t) - smoothstep(16.7, 17.3, t)
	for lock in locks:
		lock.rotation.y = release * PI * 0.5
	# Blender's bone-local Z is station up. Both child bones inherit trolley X.
	rig.set_bone_pose_position(carriage, Vector3.RIGHT * x)
	rig.set_bone_pose_position(container, Vector3.BACK * load_y)
	var payout := -WINCH - (head.position.y + 0.48)
	rig.set_bone_pose_scale(cable, Vector3(1, 1, payout / ROPE_LENGTH))
	contact.position.x = x
	var fade := smoothstep(0.0, 5.0, load_y - SOLE - floor_y)
	contact.visible = fade < 1.0
	(contact.material_override as ShaderMaterial).set_shader_parameter("density", 0.76 * (1.0 - fade))
