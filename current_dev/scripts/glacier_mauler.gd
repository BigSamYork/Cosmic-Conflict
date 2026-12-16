extends Node3D

const Art := preload("res://scripts/glacier_mauler_art.gd")
const COAT := preload("res://shaders/glacier_mauler_coat.gdshader")
const DUST := preload("res://shaders/frontier_hazard_dust.gdshader")
const CONTACT := 2.5
const PELTS: MeshLibrary = preload("res://assets/ground/glacier_mauler.res")

var fur := ShaderMaterial.new()
var torso := Node3D.new()
var head := Node3D.new()
var jaw := Node3D.new()
var face: MeshInstance3D
var ground_height: Callable
var contacts: MultiMesh
var belly_shadow: MeshInstance3D
var hind_legs: Array[Node3D] = []
var calves: Array[Node3D] = []
var heels: Array[Node3D] = []
var upper_arms: Array[Node3D] = []
var lower_arms: Array[Node3D] = []
var wrists: Array[Node3D] = []
var breath := MultiMeshInstance3D.new()
var powder := MultiMeshInstance3D.new()
var eyeshine: StandardMaterial3D
var approach_side := 1.0

func _pelt(parent: Node3D, key: String, at: Vector3) -> MeshInstance3D:
	var patch := MeshInstance3D.new()
	patch.mesh = PELTS.get_item_mesh(PELTS.find_item_by_name(key))
	patch.material_override = fur
	patch.position = at
	parent.add_child(patch)
	return patch

func _ready() -> void:
	fur.shader = COAT
	add_child(torso)
	_pelt(torso, "haunch", Vector3(0,0.18,-0.91))
	var mantle := _pelt(torso, "mane", Vector3(0,1.51,1.06))
	mantle.rotation.x = -0.211
	torso.add_child(head)
	head.position = Vector3(0,2.27,3.059)
	_pelt(head, "skull", Art.SKULL_OFFSET)
	head.add_child(jaw)
	jaw.position = Art.HINGE
	face = Art.part(head,"face")
	Art.part(jaw,"jaw")
	eyeshine = StandardMaterial3D.new()
	eyeshine.roughness = 0.209
	eyeshine.albedo_color = Color("#563622")
	eyeshine.emission_enabled = true
	eyeshine.emission = Color("#533219")
	Art.part(head,"iris",eyeshine)
	for side: float in [-1,1]:
		var ear := _pelt(head,"ear",Vector3(side*1.248,1.366,-0.24))
		ear.rotation.z = -side*0.336
		var cheek := _pelt(head,"ruff",Vector3(side*1.159,0.054,0.419))
		cheek.rotation.z = -side*0.053
		cheek.rotation.y = -side*0.139
		hind_legs.append(_limb("thigh"))
		calves.append(_limb("calf"))
		heels.append(_limb("paw"))
		upper_arms.append(_limb("upper"))
		lower_arms.append(_limb("lower"))
		wrists.append(_limb("paw"))
	var at := PackedVector3Array()
	at.resize(4)
	contacts = StageArt.contacts(self,at,Vector2.ONE,0.73).multimesh
	belly_shadow = StageArt.shadow(self,Vector3.ZERO,Vector2.ONE,0.38)
	_setup_vapor(breath, head, 8)
	# The drifting bank stays in the ravine as the beast runs through it.
	_setup_vapor(powder, self, 12)
	advance_event(0, false)

func _setup_vapor(node: MultiMeshInstance3D, anchor: Node3D, count: int) -> void:
	var quad := QuadMesh.new()
	quad.size = Vector2(2, 2)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = quad
	mm.instance_count = count
	node.multimesh = mm
	var vapor := ShaderMaterial.new()
	vapor.shader = DUST
	node.material_override = vapor
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.custom_aabb = AABB(Vector3(-30, -8, -32), Vector3(60, 30, 60))
	anchor.add_child(node)

func _snowbank(age: float, reduced: bool) -> void:
	powder.visible = age < 2.0
	if not powder.visible:
		return
	powder.transform = transform.affine_inverse()
	var mm := powder.multimesh
	mm.visible_instance_count = 4 if reduced else mm.instance_count
	var surge := smoothstep(0.69, 1.59, age)
	var fade := 1.0 - smoothstep(0.88, 2.0, age)
	for i in mm.visible_instance_count:
		var side := -1.0 if i % 2 == 0 else 1.0
		var spread := side * (0.95 + (i % 5) * 1.07 + surge * (3.5 + i * 0.41))
		var at := Vector3(approach_side * 5.0 + spread, 1.5 + (i % 3) * 1.71 + surge * 2.3, -15.0 + sin(4.17 * i) * 1.7)
		var size := Vector3(5.2 + i * 0.22, 4.3 + surge * 1.9, 1.0)
		mm.set_instance_transform(i, Transform3D(Basis.from_scale(size), at))
		mm.set_instance_color(i, Color(0.70, 0.82, 0.91, fade * (0.18 if reduced else 0.43)))

func _limb(key: String) -> Node3D:
	var node := Node3D.new()
	add_child(node)
	var pelt := _pelt(node,key,Vector3(0,0.112,0.078) if key=="paw" else Vector3.ZERO)
	if key=="paw":
		Art.part(node,"paw")
	else:
		pelt.extra_cull_margin = 1.5
	return node

# The same lateral axis carries both sections, including when a paw
# passes overhead. Rotating the shared ring through half the flexion
# keeps its vertices and fibre tangents continuous on both meshes.
func _place_leg(upper: Node3D, lower: Node3D, a: Vector3, b: Vector3,
		hint: Vector3, thigh: float, shin: float) -> void:
	var joint := _knee(a,b,hint,thigh,shin)
	var axis := a-b
	var across := axis.cross(hint).normalized()
	if across.is_zero_approx():
		across = axis.cross(Vector3.UP).normalized()
	var up := (a-joint).normalized()
	var down := (joint-b).normalized()
	var bend := up.angle_to(down)*0.5
	_place_section(upper,across,up,a,joint,thigh,bend)
	_place_section(lower,across,down,joint,b,shin,-bend)

func _place_section(node: Node3D, x: Vector3, y: Vector3, a: Vector3, b: Vector3,
		length: float, bend: float) -> void:
	var stretch := a.distance_to(b)/length
	node.transform = Transform3D(Basis(x,y*stretch,x.cross(y)),(a+b)*0.5)
	var pelt := node.get_child(0) as MeshInstance3D
	pelt.set_instance_shader_parameter(&"bend",Vector3(bend,signf(bend)*length*0.5,stretch))

func _knee(a: Vector3, b: Vector3, hint: Vector3, upper: float, lower: float) -> Vector3:
	var length := maxf(a.distance_to(b),0.001)
	var axis := (b-a)/length
	var bend := hint.slide(axis).normalized()
	var chord := clampf((upper*upper-lower*lower+length*length)/(2.0*length),0,upper)
	return a+axis*chord+bend*sqrt(maxf(0,upper*upper-chord*chord))

func _sample_ice(p: Vector3, course: Transform3D) -> Vector3:
	if not ground_height.is_valid():
		return Vector3(p.x,0,p.z)
	var q := course*p
	q.y = ground_height.call(q)
	return course.affine_inverse()*q

func _grade(p: Vector3, course: Transform3D) -> Transform3D:
	var x := Vector3.RIGHT*0.784
	var z := Vector3.BACK*0.961
	var dx := _sample_ice(p+x,course)-_sample_ice(p-x,course)
	var dz := _sample_ice(p+z,course)-_sample_ice(p-z,course)
	var y := dz.cross(dx).normalized()
	return Transform3D(Basis(dx.normalized(),y,dx.normalized().cross(y)),_sample_ice(p,course))

func _plant(paw: Node3D, p: Vector3, angle: Vector3, course: Transform3D, index: int) -> void:
	var ice := _grade(p,course)
	var sole := 0.535/maxf(ice.basis.y.y,0.66)
	var lifted := smoothstep(0.0,1.5,p.y)
	var slope := ice.basis.slerp(Basis.IDENTITY,lifted)
	paw.transform = Transform3D(slope*Basis.from_euler(angle),ice.origin+Vector3.UP*(p.y+sole))
	var shadow := ice
	shadow.origin += ice.basis.y*0.028+ice.basis.z*0.237
	var contact := 1.0-0.997*smoothstep(0.0,1.86,p.y)
	contacts.set_instance_transform(index,shadow.scaled_local(Vector3(1.72*contact,1,2.289*contact)))

func advance_event(age: float, reduced: bool) -> void:
	var step := smoothstep(0.0 if reduced else 0.42, 1.45, age)
	var lift := smoothstep(0.88, 2.09 if reduced else 1.92, age)
	var slam := smoothstep(2.08 if reduced else 2.21, CONTACT, age)
	var crouch := 0.0 if reduced else smoothstep(0.0, 0.45, age) * (1.0 - smoothstep(0.66, 1.18, age))
	var exhale := 0.0 if reduced else smoothstep(0.68, 1.0, age) * (1.0 - smoothstep(1.20, 1.79, age))
	eyeshine.emission_energy_multiplier = 0.41 + 2.16 * crouch + 0.31 * exhale
	var retreat := smoothstep(3.20, 5.5, age)
	var brace := smoothstep(2.85, 3.63, age)
	var stride := sin(age * 12) * ((1 - step) * 0.48 + retreat * 0.90)
	var shake := sin((age - CONTACT) * 18) * exp(-maxf(0, age - CONTACT) * 8) if age >= CONTACT and not reduced else 0.0
	# Set the feet against the surface while the spine and shoulders heave.
	position = Vector3(approach_side * (1.0 - step) * 8 + approach_side * retreat * 25, 0, -6.05 - (1 - step) * 17 - retreat * 33)
	rotation.y = approach_side * ((step - 1) * 0.42 + retreat * 2.43)
	_snowbank(age, reduced)
	torso.position = Vector3(0, 4.07 + lift * 0.72 - slam * 0.77 + 0.39 * brace + stride * 0.30 - 0.33 * shake - 0.44 * crouch, -0.06)
	torso.rotation.x = -0.26 * lift + 0.43 * slam - 0.14 * brace + 0.032 * stride + 0.23 * crouch + 0.10 * shake
	head.rotation.x = 0.10 - 0.27 * lift + 0.29 * slam - 0.14 * brace - 0.31 * crouch - 0.18 * exhale + 0.16 * shake
	head.rotation.y = sin(age * 2.34) * 0.10 + approach_side * 0.34 * crouch
	jaw.rotation.x = 0.021 + 0.66 * (lift - 0.89 * slam) + 0.13 * brace + 0.47 * exhale - 0.106 * shake
	face.set_instance_shader_parameter(&"jaw_angle",jaw.rotation.x)
	var course := transform
	if get_parent() is Node3D:
		course = (get_parent() as Node3D).transform*transform
	var ice := _grade(Vector3.ZERO,course)
	belly_shadow.transform = StageArt.contact_frame(ice.origin,ice.basis.y,Vector2(4.39,5.27))
	torso.position.y += ice.origin.y
	for i in range(2):
		var side: float = -1 if i==0 else 1
		# Alternating hind and fore prints. The lifted body and the closing
		# paw both pivot from their own measured patch of glacial ice.
		var hip := torso.transform*Vector3(side*1.843,-0.831,-1.847)
		var rear := Vector3(side*1.938,maxf(0.0,-side*stride)*0.806,-1.827-side*stride*1.276)
		_plant(heels[i],rear,Vector3(0,side*0.081,0),course,i+2)
		_place_leg(hind_legs[i],calves[i],hip,heels[i].position,Vector3(side*0.364,-0.048,1.0),
			Art.BONES.thigh,Art.BONES.calf)
		var shoulder := torso.transform*Vector3(side*2.864,1.669,1.378)
		var walk := Vector3(side*3.177,maxf(0.0,side*stride)*1.15,3.47+side*stride*1.208)
		var overhead := Vector3(side*3.0,11.565,1.48)
		var hit := Vector3(side*1.45,0.0,6.05)
		var wrist := walk.lerp(overhead,lift).lerp(hit,slam).lerp(walk,brace)
		var angle := Vector3(-0.68*(lift-slam),-side*0.14,side*0.19*(lift-slam))
		_plant(wrists[i],wrist,angle,course,i)
		_place_leg(upper_arms[i],lower_arms[i],shoulder,wrists[i].position,Vector3(side*0.84,0.18,-1.0),
			Art.BONES.upper,Art.BONES.lower)
	fur.set_shader_parameter("age", age)
	fur.set_shader_parameter("wind", 0.25 if reduced else 1.0)
	var mm := breath.multimesh
	mm.visible_instance_count = 3 if reduced else 8
	for i in range(mm.visible_instance_count):
		var u := fposmod(age * 1.08 + i * 0.125, 1.0)
		var radius := 0.13 + u * (0.93 + 0.69 * lift + 0.92 * exhale)
		var mag := 0.5 + 0.5 * sin(age * 4.6)
		var offset := Vector3(sin(i * 2.39) * u * 0.73, 0.05 + u * 0.79, 2.65 + u * (1.9 + lift * 2.5))
		mm.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * radius), offset))
		mm.set_instance_color(i, Color(0.82, 0.88, 0.91, sin(u * PI) * (0.17 + 0.25 * mag)))
