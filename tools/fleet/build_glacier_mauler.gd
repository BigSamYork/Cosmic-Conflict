extends SceneTree
## Rebuild the compressed, groomed meshes with Godot --headless --path current_dev
## --script <absolute path to this file>. Each body part has one draw surface.
const Art := preload("res://scripts/glacier_mauler_art.gd")
# Radii, guard hair length, number of locks and wet paw coloration.
const PELTS := {
	"haunch": [Vector3(2.71, 2.18, 3.11), 0.58, 2342, false],
	"mane": [Vector3(3.36, 2.32, 2.54), 0.73, 3243, false],
	"skull": [Vector3(1.62, 1.51, 1.68), 0.38, 2177, false],
	"ruff": [Vector3(0.538, 0.838, 0.893), 0.42, 687, false],
	"upper": [Vector3(1.073, 2.131, 1.138), 0.58, 1023, false],
	"lower": [Vector3(0.864, 2.483, 0.927), 0.49, 1223, false],
	"thigh": [Vector3(1.087, 1.386, 1.193), 0.52, 901, false],
	"calf": [Vector3(0.752, 1.242, 0.818), 0.39, 662, false],
	"paw": [Vector3(0.879, 0.521, 0.983), 0.37, 551, true],
	"ear": [Vector3(0.474, 0.606, 0.343), 0.14, 206, false],
}

func _initialize() -> void:
	var library := MeshLibrary.new()
	for key: String in PELTS:
		var recipe: Array = PELTS[key]
		var item := library.get_last_unused_item_id()
		library.create_item(item)
		library.set_item_name(item, key)
		library.set_item_mesh(item, coat(key, recipe[0], recipe[1], recipe[2], recipe[3]))
	var result := ResourceSaver.save(library, "res://assets/ground/glacier_mauler.res", ResourceSaver.FLAG_COMPRESS)
	print("MAULER_PELTS=", library.get_item_list().size(), " SAVE_RESULT=", result)
	quit(int(result != OK))

# Both halves of a limb are parameterised from the joint outwards.
# The upper arm carries most of the mass at the shoulder. The triceps
# sweep down the back of the arm, past the elbow to the flexor crease.
static func _limb(key: String, u: Vector3) -> Vector3:
	var upper := key in ["upper","thigh"]
	var fore := key in ["upper","lower"]
	var direction := 1.0 if upper else -1.0
	var length: float = Art.BONES[key]
	var t := u.y*direction
	var cap := 0.91 if upper else 0.317
	var radial := Vector2(u.x,u.z).normalized()
	var span := length+cap
	var round_cap := maxf(0.0,(t*span-length)/cap)
	var width := Vector2(0.939,0.958) if fore else Vector2(0.794,0.813)
	var lateral := 0.0
	var muscle := smoothstep(0.0,0.52,t)
	match key:
		"upper":
			var broad := smoothstep(0.03,0.63,t)
			width += Vector2(0.36,0.28)*broad
			lateral = -0.102*muscle+0.137*smoothstep(0.47,0.81,t)
		"lower":
			var bulge := smoothstep(0.0,0.26,t)*(1.0-smoothstep(0.34,0.766,t))
			width += Vector2(0.068,0.134)*bulge-Vector2(0.263,0.296)*smoothstep(0.29,0.873,t)
			lateral = -0.147*bulge
		"thigh":
			width += Vector2(0.462,0.532)*muscle
			lateral = 0.147*muscle
		"calf":
			width -= Vector2(0.147,0.213)*smoothstep(0.13,0.863,t)
			lateral = -0.147*smoothstep(0.0,0.57,t)
	var ring := radial*width*sqrt(maxf(0.0,1.0-round_cap*round_cap))
	return Vector3(ring.x,direction*(t*span-length*0.5),ring.y+lateral)

static func _shape(key: String, u: Vector3, r: Vector3) -> Vector3:
	var p := u*r
	match key:
		"haunch":
			p.x *= 1.0-0.14*u.z
			p.y += 0.39*u.z+0.131*u.x*u.x
		"mane":
			p.x *= 1.0-0.142*u.z+0.096*u.y
			p.y += 0.23*u.z+0.37*u.x*u.x+0.28*maxf(0.0,-u.z)*u.y
			p.z -= 0.43*u.y
		"upper", "lower", "calf", "thigh":
			return _limb(key,u)
		"skull":
			var front := smoothstep(0.07,0.79,u.z)
			var orbit := Vector2((absf(p.x)-0.867)/0.421,(p.y-0.133)/0.307)
			var ridge := Vector2((absf(p.x)-0.774)/0.57,(p.y-0.574)/0.318)
			p.z += front*(0.286*exp(-ridge.length_squared())-0.292*exp(-orbit.length_squared()))
			p.z -= front*0.249*smoothstep(0.0,1.05,-p.y)
			var brow := Vector2(p.x/0.591,(p.y+0.163)/0.441)
			var cheek := Vector2((absf(p.x)-0.967)/0.496,(p.y+0.162)/0.461)
			p.z += front*(0.647*exp(-brow.length_squared())+0.26*exp(-cheek.length_squared()))
			p.x *= 1.0-0.111*front+0.077*u.y
			p.y += 0.127*u.z+0.144*u.x*u.x
		"ruff":
			p.x *= 0.887+0.077*u.y-0.171*u.z
			p.z += 0.123*u.y
		"paw":
			p.x *= 1.0+0.181*u.z
			p.y = maxf(-0.42,p.y-u.z*0.102)
			p.z += 0.197*maxf(0.0,u.z)
		"ear":
			p.x *= 1.0-0.13*u.y
			p.z -= 0.27*pow(maxf(0.0,u.z),4)
	return p

static func _normal(key: String, u: Vector3, radii: Vector3) -> Vector3:
	var x := Vector3.BACK if absf(u.z)<0.87 else Vector3.UP
	x = x.cross(u).normalized()
	var y := u.cross(x)
	var dx := _shape(key,(u+x*0.007).normalized(),radii)-_shape(key,(u-x*0.007).normalized(),radii)
	var dy := _shape(key,(u+y*0.007).normalized(),radii)-_shape(key,(u-y*0.007).normalized(),radii)
	var n := dx.cross(dy).normalized()
	return n if n.length_squared()>0.1 else u

static func _comb(key: String, p: Vector3, n: Vector3) -> Vector3:
	var v := Vector3(0.088*sin(p.z*3.98),-1.0,-0.102)
	match key:
		"haunch","mane":
			v = Vector3(0.31*n.x,-0.94,-0.76-0.71*n.y)
		"skull","ear":
			v = Vector3(0.67*p.x,-0.093+0.73*n.y,-0.918)
		"ruff":
			v = Vector3(0.24*p.x,-0.69,-0.87)
		"paw":
			v = Vector3(0.117*p.x,-0.318,1.0)
	v += Vector3(0.124*sin(p.z*5.73+p.y),0.078*cos(p.x*4.66),0.113*sin(p.y*3.74+p.x*2.93))
	v = v.slide(n)
	if v.length_squared()<0.0001:
		v = (Vector3.RIGHT if absf(n.x)<0.79 else Vector3.UP).slide(n)
	return v.normalized()

static func _trim(key: String, u: Vector3, p: Vector3) -> float:
	match key:
		"haunch", "mane":
			return 1.0-0.23*smoothstep(0.27,0.976,u.z)
		"upper","lower","thigh","calf":
			var foot := key in ["lower","calf"]
			var cap := 1.0-0.64*smoothstep(0.66 if foot else 0.78,0.97,absf(u.y))
			return cap*(0.82+0.18*smoothstep(0.0,0.374,absf(u.y)))
		"skull":
			var face := smoothstep(0.35,0.81,u.z)
			var eye := Vector2((absf(p.x)-0.74)/0.54,(p.y-0.32)/0.38)
			return (1.0-0.684*face)*smoothstep(0.62,1.098,eye.length()+1.0-face)
		"ear":
			return 1.0-smoothstep(0.43,0.81,u.z)
		"ruff":
			return 1.0-0.76*smoothstep(0.29,0.97,u.z)
		"paw":
			return (1.0-smoothstep(0.078,0.61,-u.y))*(1.0-0.74*smoothstep(0.14,0.97,u.z))
	return 1.0

# The undercoat holds shadow below the neck and between the haunches.
# The extremities pick up moisture and mud toward the toes.
static func _pigment(key: String, u: Vector3, p: Vector3, n: Vector3, base: Color) -> Color:
	var tones := 0.022*sin(3.03*p.x+1.76*p.z)*cos(2.23*p.y-0.62*p.z)
	var tint := base.darkened(0.026-0.061*n.y+tones)
	match key:
		"skull":
			var front := smoothstep(0.51,0.914,u.z)
			var eye := Vector2((absf(p.x)-0.789)/0.566,(p.y-0.287)/0.386)
			tint = tint.lerp(Color("#665448"),front*0.69*exp(-eye.length_squared()))
			tint = tint.lerp(Color("#96846f"),front*0.29)
		"mane":
			var chest := smoothstep(0.15,0.84,u.z)*(1.0-smoothstep(0.03,0.68,absf(u.x)))
			tint = tint.darkened(0.102*chest+0.087*maxf(0.0,-n.y))
		"haunch":
			tint = tint.darkened(0.148*smoothstep(-0.23,0.73,-u.y))
		"upper", "lower", "calf", "thigh":
			var crease := smoothstep(0.17,0.79,-u.z)*(1.0-smoothstep(0.0,0.54,absf(u.y)))
			tint = tint.darkened(0.127*crease)
			if key in ["lower","calf"]:
				tint = tint.lerp(Color("#867968"),0.52*smoothstep(0.6,0.98,-u.y))
		"paw":
			tint = tint.lerp(Color("#695643"),0.63*smoothstep(0.22,0.79,u.z-0.88*u.y))
		"ear":
			tint = tint.lerp(Color("#665449"),0.59*smoothstep(0.19,0.71,u.z))
	return tint

static func _fibre(st: SurfaceTool, p: Vector3, n: Vector3, along: Vector3, uv: Vector2, color: Color) -> void:
	st.set_normal(n)
	st.set_tangent(Plane(along,1.0))
	st.set_uv(uv)
	st.set_color(color)
	st.add_vertex(p)

static func coat(key: String, radii: Vector3, length: float, count: int, dark: bool) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var base := Color("#aaa190") if dark else Color("#bfb7a6")
	var bright := Color("#d3c6b4") if dark else Color("#f3eede")
	var bone := Art.BONES.has(key)
	var proximal := key in ["upper","thigh"]
	const LAT := 20
	const LON := 36
	for row in LAT+1:
		for col in LON:
			var phi := col*TAU/LON
			var angle := row*PI/LAT
			if bone:
				angle = 0.5*angle+(0.0 if proximal else PI*0.5)
			var u := Vector3(cos(phi)*sin(angle),cos(angle),sin(phi)*sin(angle))
			var p := _shape(key,u,radii)
			var n := _normal(key,u,radii)
			var along := _comb(key,p,n)
			var inner := _pigment(key,u,p,n,base)
			_fibre(st,p,n,along,Vector2(phi/TAU,-1.0-angle/PI),inner)
			if row<LAT:
				var a := row*LON+col
				var b := row*LON+(col+1)%LON
				if row>0 or (bone and not proximal):
					for idx in [a,b,b+LON]:
						st.add_index(idx)
				if row<LAT-1 or (bone and proximal):
					for idx in [a,b+LON,a+LON]:
						st.add_index(idx)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(key)
	var area := 4*PI*(radii.x*radii.y+radii.x*radii.z+radii.y*radii.z)/3
	var spacing := sqrt(area/count)
	var start := (LAT+1)*LON
	const GOLDEN := 2.399963
	for i in count:
		var y := 1.0-2.0*(i+0.5)/count
		if bone:
			y = (y+1.0)*0.5*(1.0 if proximal else -1.0)
		var phi := i*GOLDEN+rng.randf_range(-0.043,0.043)
		var ring := sqrt(maxf(0.0,1-y*y))
		var unit := Vector3(cos(phi)*ring,y,sin(phi)*ring)
		var root := _shape(key,unit,radii)
		var trim := _trim(key,unit,root)
		if trim<0.187:
			continue
		var n := _normal(key,unit,radii)
		var along := _comb(key,root,n)
		var across := n.cross(along)
		var guard := rng.randf()<0.23
		var l := length*trim*rng.randf_range(0.67,1.19)*(1.22 if guard else 1.0)
		var w := minf(spacing*0.348,l*0.133)*rng.randf_range(0.51,1.07)*(0.36 if guard else 1.0)
		var lift := rng.randf_range(0.229,0.451) if guard else rng.randf_range(0.152,0.331)
		var drift := rng.randf_range(-0.096,0.096)
		var foot := root-n*minf(0.031,l*0.16)
		var mid := root+l*(along*0.423+n*lift*0.66+across*drift*0.36)
		var tip := root+l*(along*0.926+n*lift+across*drift+Vector3.DOWN*0.074)
		var shade := 0.39+rng.randf_range(-0.19,0.148)+0.083*n.y
		var tint := _pigment(key,unit,root,n,base).lerp(bright,shade*trim)
		tint.a = trim*(1.0 if guard else 0.64)
		# One buried root splits into three differently groomed groups of
		# guard hairs. Each has an independent tip and a continuous tangent.
		var points: Array[Vector3] = [foot-across*w,foot+across*w,mid-across*w*0.773,mid+n*w*0.18,mid+across*w*0.773]
		for j in 5:
			var end := rng.randf_range(0.77,1.0) if j%2==0 else rng.randf_range(0.051,0.376)
			points.append(mid.lerp(tip,end)+across*w*((j-2)*0.247+rng.randf_range(-0.079,0.079)))
		for j in points.size():
			var u := float(j) if j<2 else (j-2)*0.5 if j<5 else (j-5)*0.25
			var v := 0.0 if j<2 else 0.417 if j<5 else clampf((points[j]-root).length()/l,0.433,1.0)
			var normal := (n+across*(u-0.5)*0.261).normalized()
			_fibre(st,points[j],normal,along,Vector2(u,v),tint)
		for idx in [0,2,3, 0,3,1, 1,3,4, 2,5,6, 2,6,3, 3,6,7, 3,7,8, 8,4,3, 8,9,4]:
			st.add_index(start+idx)
		start += points.size()
	if key=="skull":
		_face_fleece(st,rng,start)
	return st.commit()

# Bake the short guard hairs against the actual face triangles. Eyelashes
# sweep out of the socket. The hairs under the bridge part around the lips.
static func _face_fleece(st: SurfaceTool, rng: RandomNumberGenerator, start: int) -> void:
	var face := SurfaceTool.new()
	face.begin(Mesh.PRIMITIVE_TRIANGLES)
	Art._face(face)
	var arrays := face.commit().surface_get_arrays(0)
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var uv: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
	var colors: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
	var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	for i in range(0,indices.size(),3):
		var a := indices[i]
		if uv[a].y<4.0 or uv[a].y>7.0:
			continue
		var lid := uv[a].y<5.5
		var b := indices[i+1]
		var c := indices[i+2]
		var area := (points[b]-points[a]).cross(points[c]-points[a]).length()*0.5
		var count := int(area*(677.0 if lid else 322.0)+rng.randf())
		for j in count:
			var r := sqrt(rng.randf())
			var u := r*rng.randf()
			var v := r-u
			var at := points[a]*(1.0-r)+points[b]*u+points[c]*v
			var n := (normals[a]*(1.0-r)+normals[b]*u+normals[c]*v).normalized()
			if at.z < 1.208 or at.y < -0.366 or n.y < -0.67:
				continue
			var fibre_length := 0.127*(1.0-0.719*smoothstep(1.862,2.748,at.z))
			var flow := Vector3(at.x*0.759,at.y-0.055,-0.93)
			if not lid and at.y>0.33:
				fibre_length *= 0.693
				flow.y -= 0.237
			if lid:
				var distance := uv[a].y*(1.0-r)+uv[b].y*u+uv[c].y*v-4.0
				if distance<0.107:
					continue
				fibre_length *= 0.677+0.742*smoothstep(0.16,0.35,distance)
				flow = Vector3(at.x-signf(at.x)*0.785,at.y-0.612,-0.362)
			var along := flow.slide(n).normalized()
			var across := n.cross(along)
			var length := fibre_length*rng.randf_range(0.687,1.167)
			var width := length*rng.randf_range(0.123,0.211)
			var tint := colors[a]*(1.0-r)+colors[b]*u+colors[c]*v
			tint = tint.lightened(rng.randf_range(0.0,0.19))
			tint.a = 0.237
			var root := at-Art.SKULL_OFFSET
			var drift := across*rng.randf_range(-0.139,0.139)
			var tip := root+(along+n*rng.randf_range(0.129,0.356)+drift)*length
			var foot := root-n*0.007
			_fibre(st,foot-across*width,n,along,Vector2(0,0),tint)
			_fibre(st,foot+across*width,n,along,Vector2(1,0),tint)
			_fibre(st,tip,n,along,Vector2(0.5,0.95),tint)
			st.add_index(start)
			st.add_index(start+2)
			st.add_index(start+1)
			start += 3
