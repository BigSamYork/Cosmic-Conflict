class_name SupplyCrate
extends Node3D

## Corrugated freight container with a roll-away steel tambour cover that winds onto a drum
## housing along its outboard long edge. Origin: centre of the base footprint at deck level. +X is outboard.

const SIZE := Vector3(13.2, 5.4, 17.6)
const FLOOR_Y := 0.35
const WALL := 0.12
const SLAT_W := 0.30         # tambour slat pitch
const SLAT_T := 0.045
const SLATS := 46            # 44 span the opening, the rest stay wound on the drum
const TAPE_Y := SIZE.y + 0.10  # slat centre height, riding on the guide channels
const DRUM_R := 0.42
const HOUSING_R := 0.55
const DRUM_X := SIZE.x * 0.5 + 0.45  # drum axis, outboard of the +X wall

const WOOD_ALBEDO := preload("res://assets/textures/supply_crate_wood_albedo.png")
const WOOD_NORMAL := preload("res://assets/textures/supply_crate_wood_normal.png")
const WOOD_ROUGH := preload("res://assets/textures/supply_crate_wood_rough.png")
const STEEL_ALBEDO := preload("res://assets/textures/supply_crate_steel_albedo.png")
const STEEL_NORMAL := preload("res://assets/textures/supply_crate_steel_normal.png")
const STEEL_ORM := preload("res://assets/textures/supply_crate_steel_orm.png")
const STENCIL := preload("res://assets/textures/supply_crate_stencil.png")

var wood_mat: StandardMaterial3D
var steel_mat: ORMMaterial3D
var cover: Node3D
var slats: Array[MeshInstance3D] = []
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

func _freight_walls() -> void:
	# Fold the sheet inside the original wall envelope. The second UV set
	# projects one continuous stencil across the ridges and recessed flats.
	var sheet := SurfaceTool.new()
	sheet.begin(Mesh.PRIMITIVE_TRIANGLES)
	var frame := IndustrialArt.new()
	var profile := [Vector2(0, 0), Vector2(0.28, 0), Vector2(0.44, 1), Vector2(0.84, 1), Vector2(1, 0)]
	for normal: Vector3 in [Vector3.LEFT, Vector3.RIGHT, Vector3.FORWARD, Vector3.BACK]:
		var horizontal := Vector3.UP.cross(normal)
		var length := SIZE.dot(horizontal.abs()) - 0.30
		var center := normal * (SIZE.dot(normal.abs()) * 0.5)
		var ribs := roundi(length / 0.66)
		var pitch := length / ribs
		var print_width := 9.1 if normal.x != 0 else 7.8
		for i in ribs:
			for k in range(profile.size() - 1):
				var a: Vector2 = profile[k]
				var b: Vector2 = profile[k + 1]
				var slope := (b.y - a.y) * 0.17 / ((b.x - a.x) * pitch)
				for corner in [0, 2, 1, 1, 2, 3]:
					var p := a if corner % 2 == 0 else b
					var u := (i + p.x) * pitch - length * 0.5
					var y := 0.18 if corner < 2 else SIZE.y - 0.12
					sheet.set_normal((normal - horizontal * slope).normalized())
					sheet.set_uv(Vector2(u, -y) * 0.39)
					sheet.set_uv2(Vector2(0.5 + u / print_width, 0.5 - (y - 2.75) * 2.0 / print_width))
					sheet.set_color(Color.WHITE * lerpf(0.64, 1.0, p.y))
					sheet.add_vertex(center + horizontal * u + normal * (-WALL + 0.17 * p.y) + Vector3.UP * y)
		for y: float in [0.26, SIZE.y - 0.22]:
			var rail := center + Vector3.UP * y
			frame.box(rail, horizontal.abs() * length + Vector3.UP * 0.17 + normal.abs() * 0.22, IndustrialArt.IRON, 0.025)
		if normal.z != 0:
			for side: float in [-1, 1]:
				var axis := center + horizontal * side * 4.98 + normal * 0.13
				frame.rod(axis + Vector3.UP * 0.23, axis + Vector3.UP * (SIZE.y - 0.18), 0.064, IndustrialArt.ALLOY, IndustrialArt.STEEL, 12)
				for h: float in [0.46, 1.92, 3.55, 4.96]:
					frame.box(axis + Vector3.UP * h - normal * 0.072, Vector3(0.42, 0.16, 0.32), IndustrialArt.IRON, 0.035)
				frame.box(axis + horizontal * side * 0.36 + Vector3.UP * 1.45, Vector3(0.82, 0.11, 0.14), IndustrialArt.SAFETY, 0.022)
	sheet.generate_tangents()
	var paint := ShaderMaterial.new()
	paint.shader = preload("res://shaders/freight_panel.gdshader")
	paint.set_shader_parameter("steel", STEEL_ALBEDO)
	paint.set_shader_parameter("wear", STEEL_ORM)
	paint.set_shader_parameter("relief", STEEL_NORMAL)
	paint.set_shader_parameter("stencil", STENCIL)
	var walls := MeshInstance3D.new()
	walls.name = "CorrugatedSteel"
	walls.mesh = sheet.commit()
	walls.material_override = paint
	add_child(walls)
	add_child(frame.instance())

func build() -> void:
	name = "AstraSupplyCrate"
	wood_mat = _wood_material()
	steel_mat = _steel_material()
	var hx := SIZE.x * 0.5
	var hz := SIZE.z * 0.5
	# Steel skids and floor; only the removable packing dunnage is timber.
	for bx: float in [-hx + 0.6, 0.0, hx - 0.6]:
		_box(self, Vector3(bx, FLOOR_Y * 0.5 - 0.03, 0.0), Vector3(0.62, FLOOR_Y - 0.06, SIZE.z - 0.2), steel_mat)
	_box(self, Vector3(0.0, FLOOR_Y - 0.04, 0.0), Vector3(SIZE.x, 0.08, SIZE.z), steel_mat, "Floor")
	_freight_walls()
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
	# Roll-away cover: a tambour of ribbed steel slats running in channels on the end rims, wound onto a
	# motorised drum in a housing along the outboard (+X) top edge.
	cover = Node3D.new()
	cover.name = "RollCover"
	add_child(cover)
	var slat_len := SIZE.z - 0.26
	var slat_tool := SurfaceTool.new()
	slat_tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var plate := BoxMesh.new()
	plate.size = Vector3(SLAT_W - 0.012, SLAT_T, slat_len)
	slat_tool.append_from(plate, 0, Transform3D.IDENTITY)
	var rib := BoxMesh.new()
	rib.size = Vector3(0.07, 0.035, slat_len - 0.4)
	slat_tool.append_from(rib, 0, Transform3D(Basis.IDENTITY, Vector3(0.0, SLAT_T * 0.5 + 0.0175, 0.0)))
	var slat_mesh := slat_tool.commit()
	var lead_mesh := BoxMesh.new()
	lead_mesh.size = Vector3(SLAT_W, 0.12, slat_len + 0.1)
	for i in SLATS:
		var slat := MeshInstance3D.new()
		slat.name = "Slat_%d" % i
		slat.mesh = lead_mesh if i == 0 else slat_mesh
		slat.material_override = steel_mat
		cover.add_child(slat)
		slats.append(slat)
	var safety := StandardMaterial3D.new()
	safety.albedo_color = Color("#d9a23a")
	safety.roughness = 0.55
	safety.metallic = 0.35
	# Galvanised slats: the crate steel's normal map for wear, on a cool zinc-grey metal.
	var zinc := StandardMaterial3D.new()
	zinc.albedo_color = Color("#9aa3a9")
	zinc.metallic = 0.82
	zinc.roughness = 0.42
	zinc.normal_enabled = true
	zinc.normal_texture = STEEL_NORMAL
	zinc.normal_scale = 0.6
	zinc.uv1_triplanar = true
	zinc.uv1_triplanar_sharpness = 4.0
	zinc.uv1_scale = Vector3.ONE * 0.5
	zinc.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	for slat in slats:
		slat.material_override = zinc
	# Pull bar across the leading slat.
	var bar := _box(slats[0], Vector3(0.0, 0.09, 0.0), Vector3(0.10, 0.06, slat_len - 1.2), safety)
	bar.name = "PullBar"
	# Guide channels on both end rims, running out to the drum housing.
	var run := DRUM_X - (-hx)
	for sz: float in [-1.0, 1.0]:
		var cz := sz * (hz - 0.08)
		_box(self, Vector3(-hx + run * 0.5, SIZE.y + 0.03, cz), Vector3(run, 0.08, 0.26), steel_mat)
		_box(self, Vector3(-hx + run * 0.5, TAPE_Y + 0.09, cz + sz * 0.06), Vector3(run, 0.04, 0.14), steel_mat)
	# Drum housing (solid shell: the wound slats stay inside it), end caps, brackets and drive motor.
	var housing := MeshInstance3D.new()
	housing.name = "CoverDrumHousing"
	var hm := CylinderMesh.new()
	hm.top_radius = HOUSING_R
	hm.bottom_radius = HOUSING_R
	hm.height = SIZE.z + 0.1
	hm.radial_segments = 32
	housing.mesh = hm
	housing.material_override = zinc
	housing.basis = Basis(Vector3.RIGHT, PI * 0.5)
	housing.position = drum_center()
	add_child(housing)
	# Entry slot: upper and lower lips the slats (and the leading pull bar) pass between.
	for lip_y: float in [TAPE_Y + 0.15, TAPE_Y - 0.09]:
		_box(self, Vector3(drum_center().x - HOUSING_R * 0.62, lip_y, 0.0), Vector3(0.10, 0.05, SIZE.z - 0.1), steel_mat).name = "CoverSlotLip"
	for sz: float in [-1.0, 1.0]:
		var cap := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.top_radius = HOUSING_R + 0.06
		cm.bottom_radius = HOUSING_R + 0.06
		cm.height = 0.12
		cm.radial_segments = 32
		cap.mesh = cm
		cap.material_override = safety
		cap.basis = Basis(Vector3.RIGHT, PI * 0.5)
		cap.position = drum_center() + Vector3(0.0, 0.0, sz * (hz + 0.08))
		add_child(cap)
		_box(self, Vector3(hx + 0.12, SIZE.y - 0.25, sz * (hz - 0.35)), Vector3(0.42, 0.6, 0.3), steel_mat)
	_box(self, drum_center() + Vector3(0.18, -0.1, hz + 0.42), Vector3(0.5, 0.5, 0.6), safety).name = "CoverDriveMotor"
	_box(self, drum_center() + Vector3(0.0, 0.0, hz + 0.2), Vector3(0.28, 0.28, 0.3), steel_mat)
	set_lid_open(0.0)

## Drum axis centre (crate-local); the slat tape runs flat at TAPE_Y and winds on at the drum's underside.
static func drum_center() -> Vector3:
	return Vector3(DRUM_X, TAPE_Y + DRUM_R, 0.0)

## Crate-local x of the cover's leading edge for an open amount (0 closed, 1 fully wound in).
static func cover_edge_x(amount: float) -> float:
	return -SIZE.x * 0.5 + 0.04 + (DRUM_X + 0.36 - (-SIZE.x * 0.5 + 0.04)) * smoothstep(0.0, 1.0, clampf(amount, 0.0, 1.0))

## Crate-local boxes the cover occupies (unwound slats + drum housing), for clearance studies.
static func cover_boxes(amount: float) -> Array[AABB]:
	var hz := SIZE.z * 0.5
	var out: Array[AABB] = []
	var edge := cover_edge_x(amount)
	var housing_in := drum_center().x - HOUSING_R
	if edge < housing_in:
		out.append(AABB(Vector3(edge, SIZE.y - 0.02, -hz), Vector3(housing_in - edge, TAPE_Y + 0.12 - SIZE.y, SIZE.z)))
	out.append(AABB(drum_center() - Vector3(HOUSING_R, HOUSING_R, hz + 0.15), Vector3(HOUSING_R * 2.0, HOUSING_R * 2.0, SIZE.z + 0.3)))
	return out

func set_lid_open(amount: float) -> void:
	lid_open_amount = clampf(amount, 0.0, 1.0)
	var flat_end := DRUM_X
	var q0 := cover_edge_x(lid_open_amount) + SLAT_W * 0.5
	for i in slats.size():
		# Tape coordinate: slat i trails the leading slat by i widths toward the drum.
		var x := q0 + float(i) * SLAT_W
		if x <= flat_end:
			slats[i].transform = Transform3D(Basis.IDENTITY, Vector3(x, TAPE_Y, 0.0))
		else:
			var theta := -PI * 0.5 + (x - flat_end) / DRUM_R
			var p := drum_center() + Vector3(cos(theta), sin(theta), 0.0) * DRUM_R
			slats[i].transform = Transform3D(Basis(Vector3.BACK, theta + PI * 0.5), p)
## Timber dunnage block (crate-local centre/size) supporting packed parts.
func add_dunnage(center: Vector3, size: Vector3) -> MeshInstance3D:
	return _box(self, center, size, wood_mat, "Dunnage")
