class_name CityTraffic
extends Node3D

var meshes: Array[MultiMesh] = []
var age: float = 0
var poses: Array[Transform3D] = []
const COUNT: int = 80
const STREAM_LENGTH := 5200.0
const PITCH := STREAM_LENGTH / (COUNT / 4.0)
# Start distance, drift phase, natural frequency and cabin size.
var departures := PackedVector4Array()

func _ready() -> void:
	var model: Node3D = VesperaArt.traffic_pod()
	for surface: MeshInstance3D in model.get_children():
		var mesh := MultiMesh.new()
		mesh.transform_format = MultiMesh.TRANSFORM_3D
		mesh.mesh = surface.mesh
		mesh.instance_count = COUNT
		var instance := MultiMeshInstance3D.new()
		instance.multimesh = mesh
		instance.material_override = surface.material_override
		instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(instance)
		meshes.append(mesh)
	model.free()
	var rng := RandomNumberGenerator.new()
	rng.seed = 0x56455350
	for i in COUNT:
		# Keep the same mean spacing, including across the loop boundary.
		# Independent offsets leave at least 86 metres between neighbours.
		var slot := floorf(i / 4.0) * PITCH + (i % 4) * 71.0
		departures.append(Vector4(slot + rng.randf_range(-81.0, 81.0),
			rng.randf_range(0.0, TAU), rng.randf_range(0.32, 0.62), rng.randf_range(0.91, 1.0)))
	advance(0, 0)

func advance(delta: float, pilot_travel: float) -> void:
	age += delta
	poses.clear()
	var visible_count := 0
	var reach: float = [530.0, 860.0, INF][VectorArt.graphics_quality]
	for i in range(COUNT):
		var lane: int = i % 4
		var reverse: bool = lane % 2 == 1
		var track := departures[i]
		var phase := track.y + age * track.z
		var speed := -21.0 if reverse else 26.0
		var distance := track.x + speed * age + 5.91 * sin(phase * 0.67)
		var travel := fposmod(distance - pilot_travel + 1300.0, STREAM_LENGTH) + pilot_travel - 1300.0
		var bend := travel * 0.0035
		var sway := cos(phase * 0.84 + track.y)
		var point := FlightState.rail_point(travel)
		point.x += (-1 if lane < 2 else 1) * (27.0 if reverse else 23.0) + sway * 0.318
		point.y = (39.8 if reverse else 35.0) + sin(phase) * 0.54 + cos(phase * 0.49) * 0.16
		# Follow the curve tangent, roll into the bend, and keep the two
		# opposing streams vertically separated through crossing turns.
		var yaw := -atan(0.056 * cos(bend)) + (PI if reverse else 0.0)
		var pitch := atan2(0.54 * track.z * cos(phase), absf(speed))
		var bank := (-0.074 * sin(bend) - 0.034 * sway) * (-1.0 if reverse else 1.0)
		var attitude := Basis.from_euler(Vector3(pitch, yaw, -bank)).scaled(Vector3.ONE * track.w)
		var pose := Transform3D(attitude, point)
		poses.append(pose)
		# Preserve all four simulated streams, but don't submit the full
		# 5.2 km loop of detailed pods for the short view from the cockpit.
		if absf(travel - pilot_travel) > reach:
			continue
		for mesh in meshes:
			mesh.set_instance_transform(visible_count, pose)
		visible_count += 1
	for mesh in meshes:
		mesh.visible_instance_count = visible_count
