class_name SupplyCrate
extends Node3D

## Large steel-framed timber shipping crate with a hydraulic lid hinged on its outboard long edge.
## Origin: centre of the base footprint at deck level. +X is the hinge (outboard) side.

const SIZE := Vector3(13.2, 5.4, 17.6)
const FLOOR_Y := 0.35
const WALL := 0.12
const LID_OPEN_ANGLE := 1.74  # ~100 deg: swings just past vertical, clear of the hook envelope

const WOOD_ALBEDO := preload("res://assets/textures/supply_crate_wood_albedo.png")
const WOOD_NORMAL := preload("res://assets/textures/supply_crate_wood_normal.png")
const WOOD_ROUGH := preload("res://assets/textures/supply_crate_wood_rough.png")
const STEEL_ALBEDO := preload("res://assets/textures/supply_crate_steel_albedo.png")
const STEEL_NORMAL := preload("res://assets/textures/supply_crate_steel_normal.png")
const STEEL_ORM := preload("res://assets/textures/supply_crate_steel_orm.png")
const STENCIL := preload("res://assets/textures/supply_crate_stencil.png")

var wood_mat: StandardMaterial3D
var steel_mat: ORMMaterial3D
var lid_pivot: Node3D
var rams: Array[Dictionary] = []
var lid_open_amount := 0.0

static func _wood_material() -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_texture = WOOD_ALBEDO
	m.normal_enabled = true
	m.normal_texture = WOOD_NORMAL
	m.normal_scale = 0.9
	m.roughness_texture = WOOD_ROUGH
	m.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
	m.roughness = 1.0
	m.uv1_triplanar = true
	m.uv1_triplanar_sharpness = 4.0
	m.uv1_scale = Vector3.ONE * 0.25
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return m

static func _steel_material() -> ORMMaterial3D:
	var m := ORMMaterial3D.new()
	m.albedo_texture = STEEL_ALBEDO
	m.orm_texture = STEEL_ORM
	m.normal_enabled = true
	m.normal_texture = STEEL_NORMAL
	m.uv1_triplanar = true
	m.uv1_triplanar_sharpness = 4.0
	m.uv1_scale = Vector3.ONE * 0.5
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return m

func _box(parent: Node3D, center: Vector3, size: Vector3, mat: Material, label: String = "") -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	mi.position = center
	if not label.is_empty():
		mi.name = label
	parent.add_child(mi)
	return mi

func _decal(center: Vector3, normal: Vector3, width: float, height: float) -> void:
	var mi := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(width, height)
	mi.mesh = q
	var m := StandardMaterial3D.new()
	m.albedo_texture = STENCIL
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS
	m.roughness = 0.85
	m.cull_mode = BaseMaterial3D.CULL_BACK
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.basis = Basis.looking_at(-normal, Vector3.BACK if absf(normal.y) > 0.9 else Vector3.UP)
	mi.position = center + normal * 0.012
	add_child(mi)

func build() -> void:
	name = "AstraSupplyCrate"
	wood_mat = _wood_material()
	steel_mat = _steel_material()
	var hx := SIZE.x * 0.5
	var hz := SIZE.z * 0.5
	var wall_h := SIZE.y - FLOOR_Y
	# Base: three long timber bearers under a planked floor.
	for bx: float in [-hx + 0.6, 0.0, hx - 0.6]:
		_box(self, Vector3(bx, FLOOR_Y * 0.5 - 0.03, 0.0), Vector3(0.62, FLOOR_Y - 0.06, SIZE.z - 0.2), wood_mat)
	_box(self, Vector3(0.0, FLOOR_Y - 0.04, 0.0), Vector3(SIZE.x, 0.08, SIZE.z), wood_mat, "Floor")
	# Planked walls with external battens every ~2.2m.
	var wy := FLOOR_Y + wall_h * 0.5
	for sx: float in [-1.0, 1.0]:
		_box(self, Vector3(sx * (hx - WALL * 0.5), wy, 0.0), Vector3(WALL, wall_h, SIZE.z), wood_mat)
		for k in range(1, 8):
			var bz := -hz + SIZE.z * float(k) / 8.0
			_box(self, Vector3(sx * (hx + 0.05), wy, bz), Vector3(0.10, wall_h - 0.5, 0.24), wood_mat)
	for sz: float in [-1.0, 1.0]:
		_box(self, Vector3(0.0, wy, sz * (hz - WALL * 0.5)), Vector3(SIZE.x - 2.0 * WALL, wall_h, WALL), wood_mat)
		for k in range(1, 6):
			var bx2 := -hx + SIZE.x * float(k) / 6.0
			_box(self, Vector3(bx2, wy, sz * (hz + 0.05)), Vector3(0.24, wall_h - 0.5, 0.10), wood_mat)
	# Diagonal braces on the long faces.
	for sx: float in [-1.0, 1.0]:
		for k in 4:
			var z0 := -hz + SIZE.z * (float(k) + 0.1) / 4.0
			var z1 := -hz + SIZE.z * (float(k) + 0.9) / 4.0
			var a := Vector3(sx * (hx + 0.06), FLOOR_Y + 0.35, z0)
			var b := Vector3(sx * (hx + 0.06), SIZE.y - 0.45, z1)
			var brace := _box(self, (a + b) * 0.5, Vector3(0.08, (b - a).length(), 0.20), wood_mat)
			brace.basis = Basis(Vector3.RIGHT, -atan2(b.z - a.z, b.y - a.y))
	# Steel corner posts, top/bottom rims, ISO corner castings and lifting lugs.
	for sx: float in [-1.0, 1.0]:
		for sz: float in [-1.0, 1.0]:
			_box(self, Vector3(sx * (hx - 0.05), SIZE.y * 0.5, sz * (hz - 0.05)), Vector3(0.26, SIZE.y, 0.26), steel_mat)
			for cy: float in [0.18, SIZE.y - 0.18]:
				_box(self, Vector3(sx * (hx - 0.02), cy, sz * (hz - 0.02)), Vector3(0.36, 0.36, 0.36), steel_mat)
			_box(self, Vector3(sx * (hx - 0.9), SIZE.y + 0.12, sz * (hz - 0.4)), Vector3(0.16, 0.24, 0.42), steel_mat)
		for ry: float in [0.12, SIZE.y - 0.08]:
			_box(self, Vector3(sx * (hx + 0.02), ry, 0.0), Vector3(0.16, 0.18, SIZE.z), steel_mat)
	for sz: float in [-1.0, 1.0]:
		for ry: float in [0.12, SIZE.y - 0.08]:
			_box(self, Vector3(0.0, ry, sz * (hz + 0.02)), Vector3(SIZE.x, 0.18, 0.16), steel_mat)
	# Stencilled markings on both long faces and the ends.
	for sx: float in [-1.0, 1.0]:
		_decal(Vector3(sx * (hx + 0.10), FLOOR_Y + wall_h * 0.52, -1.2), Vector3(sx, 0.0, 0.0), 8.4, 4.2)
	for sz: float in [-1.0, 1.0]:
		_decal(Vector3(0.0, FLOOR_Y + wall_h * 0.52, sz * (hz + 0.10)), Vector3(0.0, 0.0, sz), 6.6, 3.3)
	# Lid: planked deck in a steel frame, hinged along the outboard (+X) top edge.
	lid_pivot = Node3D.new()
	lid_pivot.name = "LidHinge"
	lid_pivot.position = Vector3(hx, SIZE.y, 0.0)
	add_child(lid_pivot)
	var lid := Node3D.new()
	lid.name = "Lid"
	lid_pivot.add_child(lid)
	_box(lid, Vector3(-hx, 0.10, 0.0), Vector3(SIZE.x, 0.14, SIZE.z), wood_mat, "LidDeck")
	for sz: float in [-1.0, 1.0]:
		_box(lid, Vector3(-hx, 0.20, sz * (hz - 0.08)), Vector3(SIZE.x, 0.16, 0.18), steel_mat)
	for lx: float in [-SIZE.x + 0.08, -0.08]:
		_box(lid, Vector3(lx, 0.20, 0.0), Vector3(0.18, 0.16, SIZE.z), steel_mat)
	for k in range(1, 5):
		_box(lid, Vector3(-hx, 0.21, -hz + SIZE.z * float(k) / 5.0), Vector3(SIZE.x - 0.2, 0.12, 0.22), steel_mat)
	_decal(Vector3(-hx, 0.29, 0.0), Vector3.UP, 9.0, 4.5)
	# Piano hinge and two hydraulic rams (cylinder on the wall, rod on the lid).
	var hinge := MeshInstance3D.new()
	var hc := CylinderMesh.new()
	hc.top_radius = 0.09
	hc.bottom_radius = 0.09
	hc.height = SIZE.z - 0.6
	hinge.mesh = hc
	hinge.material_override = steel_mat
	hinge.basis = Basis(Vector3.RIGHT, PI * 0.5)
	lid_pivot.add_child(hinge)
	# Two hydraulic rams outside the end walls lift the lid by side brackets on its edge frame.
	for sz: float in [-1.0, 1.0]:
		var rz := sz * (hz + 0.28)
		_box(lid, Vector3(-3.2, 0.12, rz - sz * 0.12), Vector3(0.36, 0.30, 0.30), steel_mat)
		var cyl := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.top_radius = 0.12
		cm.bottom_radius = 0.12
		cm.height = 1.0
		cyl.mesh = cm
		cyl.material_override = steel_mat
		add_child(cyl)
		var rod := MeshInstance3D.new()
		var rm := CylinderMesh.new()
		rm.top_radius = 0.06
		rm.bottom_radius = 0.06
		rm.height = 1.0
		rod.mesh = rm
		var chrome := StandardMaterial3D.new()
		chrome.albedo_color = Color("#d6dadd")
		chrome.metallic = 1.0
		chrome.roughness = 0.18
		rod.material_override = chrome
		add_child(rod)
		_box(self, Vector3(hx - 1.2, 1.4, rz - sz * 0.1), Vector3(0.42, 0.5, 0.22), steel_mat)
		rams.append({"cyl": cyl, "rod": rod, "base": Vector3(hx - 1.2, 1.4, rz), "lid_pt": Vector3(-3.2, 0.18, rz)})
	set_lid_open(0.0)

func set_lid_open(amount: float) -> void:
	lid_open_amount = clampf(amount, 0.0, 1.0)
	lid_pivot.rotation = Vector3(0.0, 0.0, -LID_OPEN_ANGLE * smoothstep(0.0, 1.0, lid_open_amount))
	for r in rams:
		var base: Vector3 = r["base"]
		var tip: Vector3 = lid_pivot.transform * (r["lid_pt"] as Vector3)
		var axis := tip - base
		var length := axis.length()
		var up := axis / length
		var side := up.cross(Vector3.BACK)
		if side.length_squared() < 1e-6:
			side = Vector3.RIGHT
		side = side.normalized()
		var fwd := side.cross(up).normalized()
		var cyl_len := minf(length, 2.1)
		(r["cyl"] as Node3D).transform = Transform3D(Basis(side, up * cyl_len, fwd), base + up * cyl_len * 0.5)
		(r["rod"] as Node3D).transform = Transform3D(Basis(side, up * length, fwd), base + up * length * 0.5)

## Timber dunnage block (crate-local centre/size) supporting packed parts.
func add_dunnage(center: Vector3, size: Vector3) -> MeshInstance3D:
	return _box(self, center, size, wood_mat, "Dunnage")
