extends RangeTarget

const STRIDE := 5.8
const YAW := 0.38
const TURN := Basis(Vector3.UP, YAW)
const LINK_LENGTH := 5.45
var chassis: Node3D
var ram: Node3D
var upper: Array[Node3D] = []
var lower: Array[Node3D] = []
var shoes: Array[Node3D] = []
var foot_lifts := PackedFloat32Array()
var foot_loading := PackedFloat32Array()
var contacts: MultiMesh
var body_shadow: MeshInstance3D
var ground_height: Callable
var ram_tip := Vector3.ZERO
var hitboxes: Array[CollisionShape3D] = []
var panels: Array[Node3D] = []
var last_age := 0.0
var disabled_at := -1.0

func _ready() -> void:
	armor = 36
	collision_layer = 2
	collision_mask = 0
	chassis = FleetArt.model("kharon_driver_chassis", "ground")
	ram = FleetArt.model("kharon_driver_ram", "ground")
	add_child(chassis)
	add_child(ram)
	for i in 4:
		var thigh := FleetArt.model("kharon_driver_thigh", "ground")
		var shin := FleetArt.model("kharon_driver_shin", "ground")
		var shoe := FleetArt.model("kharon_driver_shoe", "ground")
		add_child(thigh)
		add_child(shin)
		add_child(shoe)
		upper.append(thigh)
		lower.append(shin)
		shoes.append(shoe)
		foot_lifts.append(0.0)
		foot_loading.append(0.0)
	panels.assign([chassis, ram])
	panels.append_array(upper)
	panels.append_array(lower)
	panels.append_array(shoes)
	var points := PackedVector3Array()
	points.resize(5)
	contacts = StageArt.contacts(self, points, Vector2.ONE, 0.81).multimesh
	body_shadow = StageArt.shadow(self, Vector3.ZERO, Vector2.ONE, 0.31)
	for panel in panels:
		var hitbox := CollisionShape3D.new()
		var mesh: Mesh = panel.get_child(0).mesh
		hitbox.shape = mesh.create_convex_shape()
		add_child(hitbox)
		hitboxes.append(hitbox)

func receive_hit(damage: int = 1) -> bool:
	if destroyed: return false
	armor = maxi(0, armor - damage)
	if armor == 0:
		destroyed = true
		disabled_at = last_age
		collision_layer = 0
	return destroyed

func _pose_link(link: Node3D, a: Vector3, b: Vector3, axle: Vector3) -> void:
	# Use the common knee axle on both links. A separate look_at on each
	# link used to twist the two halves of the hinge past one another.
	var back := (a - b) / 5.0
	link.transform = Transform3D(Basis(axle, back.cross(axle).normalized(), back), a)

func _footprint(at: Vector3) -> Transform3D:
	# Average the grade over the tread so the knuckle rolls smoothly as
	# the toe and heel cross adjoining rendered triangles.
	var dx := TURN.x * 0.92
	var dz := TURN.z * 1.27
	dx.y = (float(ground_height.call(at.x + dx.x, at.z + dx.z))
			- float(ground_height.call(at.x - dx.x, at.z - dx.z))) * 0.5
	dz.y = (float(ground_height.call(at.x + dz.x, at.z + dz.z))
			- float(ground_height.call(at.x - dz.x, at.z - dz.z))) * 0.5
	var normal := dz.cross(dx).normalized()
	var across := dx.normalized()
	at.y = float(ground_height.call(at.x, at.z))
	return Transform3D(Basis(across, normal, across.cross(normal)), at)

func advance(age: float) -> void:
	last_age = age
	var slump := 0.0
	if destroyed:
		slump = smoothstep(0, 0.7, age - disabled_at)
		age = disabled_at
	# Each planted foot stays at its last world-space foothold until the next stride.
	# The two diagonal pairs alternate and the chassis stops for the impact.
	var walk_x := -17.0 * (1.0-smoothstep(-0.24,1.96,age)) + 24.0*smoothstep(3.25,5.8,age)
	var squash := smoothstep(2.30,2.50,age)*(1.0-smoothstep(2.53,3.16,age))
	var floor_y := float(ground_height.call(walk_x,0))
	var body_position := Vector3(walk_x, floor_y + 7.7 + 0.25*cos(walk_x*TAU/STRIDE) - squash*1.35,0)
	var pitch := 0.024*sin(walk_x*TAU/STRIDE)*(1.0-slump)
	body_position.y -= slump * 3.8
	var body_basis := TURN * Basis(Vector3.RIGHT,pitch)
	# The vertical guide travels down with the chassis at contact.
	var tip_y := 2.2 + 2.65*smoothstep(0.55,1.86,age)
	tip_y *= 1.0 - smoothstep(2.18,2.5,age)
	tip_y += 2.7*smoothstep(2.78,3.65,age)
	ram_tip = Vector3(walk_x,floor_y+tip_y*(1.0-slump),0)
	ram.transform = Transform3D(TURN,ram_tip)
	var clearance := ram_tip.y-floor_y
	var shadow := _footprint(ram_tip)
	body_shadow.transform = shadow.scaled_local(Vector3(7.03, 1.0, 6.87))
	body_shadow.position += shadow.basis.y * 0.019
	shadow.origin += shadow.basis.y * 0.026
	var spread := lerpf(2.86, 1.46, smoothstep(0.0, 4.6, clearance))
	contacts.set_instance_transform(4, shadow.scaled_local(Vector3(spread, 1.0, spread)))
	var ceiling := INF
	var minimum := ram_tip.y + 2.975
	for i in 4:
		var side := -1.0 if i<2 else 1.0
		var fore := -1.0 if i%2==0 else 1.0
		var phase_offset := 0.5 if i in [0,3] else 0.0
		var stride := walk_x/STRIDE + phase_offset
		var step := fposmod(stride,1)
		foot_loading[i] = step
		var swing := clampf((step-0.53)/0.47,0,1)
		var planted_x := (floorf(stride) - phase_offset + 0.265 + smoothstep(0,1,swing))*STRIDE
		var foot := TURN * Vector3(side*6.4,0,fore*4.08)
		foot.x += planted_x
		foot_lifts[i] = sin(swing*PI) * sin(swing*PI) * 1.05 * (1.0-slump)
		var contact := _footprint(foot)
		var roll := sin(swing*TAU) * 0.22 * foot_lifts[i]
		var pose := contact.basis * Basis(Vector3.BACK, roll)
		shoes[i].transform = Transform3D(pose, contact.origin + Vector3.UP * (foot_lifts[i] - 0.025))
		contact.origin += contact.basis.y * 0.03
		var fade := 1.0 - 0.86*smoothstep(0.0, 0.97, foot_lifts[i])
		contacts.set_instance_transform(i, contact.scaled_local(Vector3(2.61*fade, 1.0, 3.42*fade)))
		# Lower the carriage as the leading pair reach down a bank instead
		# of stretching their armoured links or lifting their heels.
		var socket := body_basis * Vector3(side*3.76, -0.35, fore*2.35)
		var ankle := shoes[i].position + pose.y * 0.95
		var step_xz := Vector2(walk_x + socket.x - ankle.x, socket.z - ankle.z)
		var extension := 2.0 * LINK_LENGTH - 0.10
		ceiling = minf(ceiling, ankle.y - socket.y + sqrt(maxf(0.0, extension*extension - step_xz.length_squared())))
		minimum = maxf(minimum, ankle.y - socket.y + 0.35)
	body_position.y = maxf(minf(body_position.y, ceiling), minf(minimum, ram_tip.y + 8.23))
	chassis.transform = Transform3D(body_basis, body_position)
	for i in 4:
		var side := -1.0 if i<2 else 1.0
		var fore := -1.0 if i%2==0 else 1.0
		var hip := chassis.transform * Vector3(side*3.76,-0.35,fore*2.35)
		var ankle := shoes[i].position + shoes[i].basis.y * 0.95
		var span := ankle - hip
		var length := span.length()
		var axis := span / length
		var outside := TURN * Vector3(side,0,fore*0.20)
		var bend := (outside - axis * outside.dot(axis)).normalized()
		# Two-link inverse kinematics hold the large radial knees outboard beneath the armor.
		var half := length * 0.5
		var reach := maxf(LINK_LENGTH,half+0.05)
		var knee := hip + axis*half + bend*sqrt(reach*reach-half*half)
		var axle := axis.cross(bend).normalized()
		_pose_link(upper[i],hip,knee,axle)
		_pose_link(lower[i],knee,ankle,axle)
	if not destroyed:
		for i in panels.size():
			hitboxes[i].transform = panels[i].transform
