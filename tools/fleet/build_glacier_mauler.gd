extends SceneTree
## Rebuild the compressed, groomed meshes with Godot --headless --path current_dev
## --script <absolute path to this file>. Each body part has one draw surface.
# Radii, guard hair length, number of locks and cold-silver undercoat.
const PELTS := {
	"haunch": [Vector3(2.68, 2.06, 3.02), 0.58, 2857, true],
	"mane": [Vector3(3.18, 2.12, 2.49), 0.82, 3683, false],
	"skull": [Vector3(1.62, 1.51, 1.68), 0.43, 2333, false],
	"ruff": [Vector3(0.538, 1.029, 0.898), 0.49, 762, false],
	"upper": [Vector3(1.073, 2.131, 1.138), 0.53, 1093, false],
	"lower": [Vector3(0.864, 2.483, 0.927), 0.56, 1223, true],
	"thigh": [Vector3(1.087, 1.386, 1.193), 0.58, 983, true],
	"calf": [Vector3(0.752, 1.242, 0.818), 0.46, 662, true],
	"paw": [Vector3(0.879, 0.521, 0.983), 0.29, 551, true],
	"ear": [Vector3(0.474, 0.606, 0.343), 0.19, 206, false],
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

# The same shaped envelope defines the dense fleece and the roots of every
# lock. Keep the long bones broad at the joints and taper the flexor side.
static func _shape(key: String, u: Vector3, r: Vector3) -> Vector3:
	var p := u*r
	match key:
		"haunch":
			p.x *= 1.0-0.14*u.z
			p.y += 0.39*u.z+0.171*u.x*u.x
		"mane":
			p.x *= 1.0-0.163*u.z+0.121*u.y
			p.y += 0.36*u.z+0.31*u.x*u.x
			p.z -= 0.43*u.y
		"upper", "lower", "calf", "thigh":
			var proximal := key in ["upper", "thigh"]
			var swell := 0.97+0.168*u.y+0.54*u.y*u.y
			if not proximal:
				swell += 0.197*sin(PI*u.y)
			p.x *= swell
			p.z = p.z*swell+(0.19 if proximal else -0.135)*(1.0-u.y*u.y)
		"skull":
			var front := smoothstep(0.07,0.79,u.z)
			var orbit := Vector2((absf(p.x)-0.797)/0.49,(p.y-0.296)/0.327)
			var ridge := Vector2((absf(p.x)-0.774)/0.57,(p.y-0.574)/0.318)
			p.z += front*(0.393*exp(-ridge.length_squared())-0.153*exp(-orbit.length_squared()))
			p.z -= front*0.317*smoothstep(0.0,1.05,-p.y)
			p.x *= 1.0-0.12*front+0.077*u.y
			p.y += 0.127*u.z+0.144*u.x*u.x
		"ruff":
			p.x *= 1.0+0.23*u.y
			p.z -= 0.13*u.y
		"paw":
			p.x *= 1.0+0.181*u.z
			p.y = maxf(-0.42,p.y-u.z*0.102)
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
	var v := Vector3(0.111*sin(p.z*3.98),-1.0,-0.241)
	match key:
		"haunch","mane":
			v = Vector3(0.24*n.x,-0.81,-0.84-0.52*n.y)
		"skull","ear":
			v = Vector3(0.67*p.x,-0.253+0.611*n.y,-0.891)
		"ruff":
			v = Vector3(0.24*p.x,-1.0,-0.47)
		"paw":
			v = Vector3(0.117*p.x,-0.318,1.0)
	v += Vector3(0.09*sin(p.z*6.73+p.y),0.081*cos(p.x*4.86),0.04*sin(p.y*3.74))
	v = v.slide(n)
	if v.length_squared()<0.0001:
		v = (Vector3.RIGHT if absf(n.x)<0.79 else Vector3.UP).slide(n)
	return v.normalized()

static func _trim(key: String, u: Vector3, p: Vector3) -> float:
	match key:
		"haunch", "mane":
			return 1.0-0.49*smoothstep(0.14,0.916,u.z)
		"upper","lower","thigh","calf":
			return 1.0-0.62*smoothstep(0.48,0.95,absf(u.y))
		"skull":
			var face := smoothstep(0.35,0.81,u.z)
			var eye := Vector2((absf(p.x)-0.74)/0.54,(p.y-0.32)/0.38)
			return (1.0-0.82*face)*smoothstep(0.71,1.283,eye.length()+1.0-face)
		"ear":
			return 1.0-smoothstep(0.43,0.81,u.z)
		"ruff":
			return 1.0-0.76*smoothstep(0.29,0.97,u.z)
		"paw":
			return (1.0-smoothstep(0.078,0.61,-u.y))*(1.0-0.74*smoothstep(0.14,0.97,u.z))
	return 1.0

static func _fibre(st: SurfaceTool, p: Vector3, n: Vector3, along: Vector3, uv: Vector2, color: Color) -> void:
	st.set_normal(n)
	st.set_tangent(Plane(along,1.0))
	st.set_uv(uv)
	st.set_color(color)
	st.add_vertex(p)

static func coat(key: String, radii: Vector3, length: float, count: int, silver: bool) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var base := Color("#969b9e") if silver else Color("#9e9b94")
	var bright := Color("#e0e6e6") if silver else Color("#ebe4d7")
	const LAT := 20
	const LON := 36
	for row in LAT+1:
		for col in LON:
			var phi := col*TAU/LON
			var angle := row*PI/LAT
			var u := Vector3(cos(phi)*sin(angle),cos(angle),sin(phi)*sin(angle))
			var p := _shape(key,u,radii)
			var n := _normal(key,u,radii)
			var along := _comb(key,p,n)
			var inner := base.darkened(0.023-0.069*n.y)
			if key=="skull" and u.z>0.25:
				inner = inner.lerp(Color("#493c35"),0.66*(1.0-_trim(key,u,p)))
			_fibre(st,p,n,along,Vector2(phi/TAU,-1.0-angle/PI),inner)
			if row<LAT:
				var a := row*LON+col
				var b := row*LON+(col+1)%LON
				if row>0:
					for idx in [a,b,b+LON]:
						st.add_index(idx)
				if row<LAT-1:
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
		var w := minf(spacing*0.421,l*0.157)*rng.randf_range(0.59,1.15)*(0.36 if guard else 1.0)
		var lift := rng.randf_range(0.29,0.58) if guard else rng.randf_range(0.21,0.44)
		var drift := rng.randf_range(-0.133,0.133)
		var foot := root-n*minf(0.031,l*0.16)
		var mid := root+l*(along*0.423+n*lift*0.66+across*drift*0.36)
		var tip := root+l*(along*0.926+n*lift+across*drift+Vector3.DOWN*0.074)
		var shade := 0.28+rng.randf_range(-0.14,0.31)+0.15*n.y
		var tint := base.lerp(bright,shade*trim)
		tint.a = trim*(1.0 if guard else 0.64)
		# One buried root splits into three differently groomed groups of
		# guard hairs. Each has an independent tip and a continuous tangent.
		var points: Array[Vector3] = [foot-across*w,foot+across*w,mid-across*w*0.773,mid+n*w*0.18,mid+across*w*0.773]
		for j in 5:
			var end := rng.randf_range(0.71,1.0) if j%2==0 else rng.randf_range(0.14,0.51)
			points.append(mid.lerp(tip,end)+across*w*((j-2)*0.247+rng.randf_range(-0.079,0.079)))
		for j in points.size():
			var u := float(j) if j<2 else (j-2)*0.5 if j<5 else (j-5)*0.25
			var v := 0.0 if j<2 else 0.417 if j<5 else clampf((points[j]-root).length()/l,0.433,1.0)
			var normal := (n+across*(u-0.5)*0.261).normalized()
			_fibre(st,points[j],normal,along,Vector2(u,v),tint)
		for idx in [0,2,3, 0,3,1, 1,3,4, 2,5,6, 2,6,3, 3,6,7, 3,7,8, 8,4,3, 8,9,4]:
			st.add_index(start+idx)
		start += points.size()
	return st.commit()
