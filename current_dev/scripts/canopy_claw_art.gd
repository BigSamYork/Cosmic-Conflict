extends RefCounted

# One cached surface per articulated bone and one continuous flight membrane.
# Vertex channels carry tissue class, local occlusion, wrist weight and
# the transition from flexible skin to the thickened dorsal plates.
const SKIN := 0.0
const SCUTE := 0.32
const HORN := 0.66
const WING := 0.88
const FLESH := 1.0
const SHOULDER := Vector3(-225, 108, -25)
const WRIST := Vector3(28, -25, 8)
const UPPER_LENGTH := 250.0
const FORE_LENGTH := 39.0
static var meshes: Dictionary = {}
static var hide_material: ShaderMaterial

static func part(kind: String, digit := -1) -> MeshInstance3D:
	if hide_material == null:
		hide_material = ShaderMaterial.new()
		hide_material.shader = preload("res://shaders/canopy_hide.gdshader")
	var key := kind + str(digit)
	if not meshes.has(key):
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		match kind:
			"palm": _palm(st)
			"wing": _mantle(st)
			"upper", "fore": _arm(st, kind == "upper")
			"root", "medial", "unguis": _digit(st, kind, digit)
		var mesh := st.commit()
		mesh.surface_set_material(0, hide_material)
		meshes[key] = mesh
	var piece := MeshInstance3D.new()
	piece.mesh = meshes[key]
	return piece

# Parallel-transport the profile through the recurved tips. Recomputing a
# world-space perpendicular at every ring flips the horn at its tightest bend.
static func _loft(st: SurfaceTool, path: PackedVector3Array, widths: PackedVector2Array, kind: float,
		sides := 16, across := Vector3.ZERO, weight := 0.0, scutes := 0) -> void:
	var rings := PackedVector3Array()
	var flexible := PackedFloat32Array()
	for i in path.size():
		var tangent := (path[mini(i+1, path.size()-1)]-path[maxi(i-1, 0)]).normalized()
		across = across.slide(tangent)
		if across.length_squared() < 0.00001:
			across = Vector3.BACK.cross(tangent)
		if across.length_squared() < 0.00001:
			across = Vector3.UP.cross(tangent)
		across = across.normalized()
		var depth := tangent.cross(across)
		var t := float(i)/(path.size()-1)
		for j in sides+1:
			var theta := TAU*j/sides
			var flute := 1.0 + (0.031 if kind == SKIN else 0.018)*cos(theta*7.0+t*7.0+0.42*sin(3*theta))
			var cover := 0.0
			if scutes>0:
				# Grow each row out of the skin. No detached tile edges at
				# the crease when a talon hooks beneath the palm.
				var digit := scutes<=4
				var channel := sin(theta) if digit else cos(6.0*theta+1.36*sin(4.6*t+theta))
				var side := smoothstep(0.37,0.98,channel) if digit else smoothstep(-0.94,0.7,channel)
				var wave := sin(theta*3.0+9.47*t)
				var phase := scutes*t+0.19*channel+0.11*wave+0.12*sin(theta+4.11*t)
				var ridge := smoothstep(0.0,0.35,fposmod(phase,1.0))
				ridge *= 1.0-smoothstep(0.67,1.0,fposmod(phase,1.0))
				var edge := smoothstep(0,0.16,t)*(1.0-smoothstep(0.83,1.0,t))
				cover = edge*side*(0.35+0.65*ridge)
				flute += (0.23 if digit else 0.107)*cover
				if digit:
					flute += 0.199*pow(maxf(0,-channel),4)*sin(PI*t)
			flexible.append(1.0-cover)
			var section := across*widths[i].x*cos(theta) + depth*widths[i].y*sin(theta)
			rings.append(path[i]+section*flute)
	var stride := sides+1
	var first: int = st.get_meta(&"vertex_count", 0)
	st.set_meta(&"vertex_count", first+rings.size()+2)
	for i in path.size():
		var t := float(i)/(path.size()-1)
		for j in sides+1:
			var idx := i*stride+j
			var along := rings[mini(i+1, path.size()-1)*stride+j]-rings[maxi(0, i-1)*stride+j]
			var around := rings[i*stride+(j+1)%sides]-rings[i*stride+posmod(j-1,sides)]
			var normal := around.cross(along).normalized()
			if normal.dot(rings[idx]-path[i]) < 0:
				normal = -normal
			var occlusion := 0.17+0.83*smoothstep(0, 0.32, t) if kind in [SCUTE, HORN] else 0.56+0.44*sin(t*PI)
			st.set_normal(normal)
			st.set_color(Color(kind, occlusion, weight, flexible[idx]))
			st.set_uv(Vector2(float(j)/sides, t))
			st.add_vertex(rings[idx])
			if i < path.size()-1 and j < sides:
				var a := first+idx
				for k in [a, a+stride, a+1, a+1, a+stride, a+stride+1]:
					st.add_index(k)
	for end in 2:
		var i := 0 if end == 0 else path.size()-1
		var tangent := path[i]-path[1 if end == 0 else i-1]
		st.set_normal(tangent.normalized())
		st.set_color(Color(kind, 0.25, weight, 1))
		st.set_uv(Vector2(0.5, float(end)))
		st.add_vertex(path[i])
		for j in sides:
			var a := first+i*stride+j
			st.add_index(first+rings.size()+end)
			st.add_index(a+end)
			st.add_index(a+1-end)

# Lay a broad keratin scale over the previous one. The buried base thickens
# into a keel, with the free edge returning towards the adjacent scale.
static func _shield(st: SurfaceTool, base: Vector3, axis: Vector3, normal: Vector3,
		width: float, length: float, depth: float) -> void:
	var path := PackedVector3Array()
	var section := PackedVector2Array()
	for i in 8:
		var t := float(i)/7
		var arch := sin(t*PI)
		path.append(base+axis*length*t+normal*depth*(-0.66+0.59*t+0.55*arch))
		var w := width*(1.25-0.62*t)*(0.04+0.96*pow(maxf(0,arch),0.54))
		section.append(Vector2(w, depth*(0.05+0.77*arch)*(1.13-0.27*t)))
	_loft(st, path, section, SCUTE, 12, axis.cross(normal))

static func _radius(t: float, upper: bool) -> float:
	if upper:
		return lerpf(6.58,13.73,t)+2.32*sin(t*PI)+0.82*sin(t*4.03*PI)
	return 6.55-2.59*t+0.92*sin(t*PI*1.83)+0.38*sin(t*5.0*PI)

static func _centre(t: float, upper: bool) -> Vector3:
	if upper:
		return Vector3(-4.83*sin(t*PI), -UPPER_LENGTH*t, 3.66*sin(t*PI*1.33))
	return Vector3(1.31*sin(t*PI), -FORE_LENGTH*t, 1.24*sin(t*PI*1.47))

static func _arm(st: SurfaceTool, upper: bool) -> void:
	var stations := 106 if upper else 52
	var path := PackedVector3Array()
	var widths := PackedVector2Array()
	var length := UPPER_LENGTH if upper else FORE_LENGTH
	# The opposing ends nest in a thick, rounded elbow. Both sockets extend
	# across its axis so the crease stays closed when the forearm stretches.
	for i in range(-5, stations+4):
		var t := clampf(float(i)/stations,0,1)
		var r := _radius(t,upper)
		var p := _centre(t,upper)
		if i < 0:
			var u := absf(i)/5.0
			p.y = 5.81*u
			r *= sqrt(1.0-0.99*u*u)
		elif i > stations:
			var u := (i-stations)/3.0
			p.y -= u*(6.9 if upper else 2.21)
			r *= sqrt(1.0-0.99*u*u)
		path.append(p)
		widths.append(Vector2(r, r*(0.91+0.08*cos(t*5.72))))
	_loft(st,path,widths,SKIN,46,Vector3.RIGHT,0.0,17 if upper else 8)
	# Broad overlaps at the elbow absorb the shear between these two bones.
	if upper:
		for row in 7:
			var theta := TAU*row/7+0.073*sin(row*2.75)
			var n := Vector3(cos(theta),0,sin(theta))
			var base := _centre(0.019,true)+n*6.03
			_shield(st,base,(Vector3.UP-n*0.126).normalized(),n,2.89,9.42+cos(row)*0.61,1.14)
	# Bound the length of each raised cord to the muscle it crosses.
	for sinew in 3:
		var cord := PackedVector3Array()
		var gauges := PackedVector2Array()
		for i in stations+1:
			var u := float(i)/stations
			var t := 0.012+0.953*u
			var a := -0.33+sinew*0.289+0.16*sin(t*6.41+sinew*1.27)
			var radius := _radius(t,upper)
			var d := Vector3(sin(a),0,cos(a)*(0.91+0.08*cos(t*5.72)))
			cord.append(_centre(t,upper)+d*radius*(0.90+0.095*sin(u*PI)))
			var w := radius*(0.021+0.063*sin(u*PI))
			gauges.append(Vector2(w,w*0.67))
		_loft(st,cord,gauges,FLESH,9)



# A single membrane spans both bones. Blue carries the fraction of the
# elbow-to-wrist vector for each rib and the skin tensioned between ribs.
static func _mantle(st: SurfaceTool) -> void:
	var ribs := [-250.0,-216.8,-180.2,-147.5,-115.1,-84.5,-55.4,-28.8,-12.2,0.0,8.2,16.7,24.6,32.8,39.0]
	var rows := (ribs.size()-1)*7
	var cols := 15
	var points := PackedVector3Array()
	var coordinates := PackedVector2Array()
	var weights := PackedFloat32Array()
	for i in rows+1:
		var bay := mini(floori(i/7.0),ribs.size()-2)
		var b := float(i)/7-bay
		var station := lerpf(ribs[bay],ribs[bay+1],b)
		var upper := station < 0.0
		var t := absf(station)/(UPPER_LENGTH if upper else FORE_LENGTH)
		var radius := _radius(t,upper)
		var weight := 0.0 if upper else t
		var base := SHOULDER*t if upper else WRIST*t
		var arm := -SHOULDER.normalized() if upper else -WRIST.normalized()
		var side := arm.cross(Vector3.BACK).normalized()
		var curve := _centre(t,upper)
		base += curve.x*side + curve.z*side.cross(arm)
		var outward := Vector3(0.392,0.913,0.0).lerp(Vector3(0.68,0.721,0.0),smoothstep(-28.8,31.0,station))
		base += radius*(outward*0.47 + Vector3.FORWARD*0.21)
		var reach := 30.6+42.6*sin(t*1.59) if upper else 30.6*pow(1.0-t,0.73)+0.21*t
		var sag := sin(b*PI)*(0.83+0.17*sin(bay*2.327))
		var wear := 0.026*sin(6.76*b+1.44*bay)+0.017*sin(18.3*b+2.735*bay)
		var length := reach*(1.0-sag*(0.126+wear))
		weights.append(weight)
		var rib := PackedVector3Array()
		var widths := PackedVector2Array()
		for col in cols+1:
			var s := float(col)/cols
			var tension := sin(s*PI)*sag
			var back := (0.31+0.33*s)*s - 0.12*tension + 0.037*sin(4.91*s+station*0.036)*s
			back += 0.67*wear*pow(s,5)*sag
			var p := base + length*(outward*s + Vector3.FORWARD*back)
			points.append(p)
			coordinates.append(Vector2(float(i)/7,s))
			if i%7 == 0 and (t<0.99 or i==0):
				rib.append(p)
				var w := radius*0.118*(1.0-0.948*s)
				widths.append(Vector2(w,w*0.71))
		if not rib.is_empty():
			_loft(st,rib,widths,SCUTE,10,Vector3.ZERO,weight)
	var stride := cols+1
	# Model both sides of the thin membrane. Each catches a distinct reflection.
	for face: int in [1,-1]:
		var first: int = st.get_meta(&"vertex_count",0)
		st.set_meta(&"vertex_count",first+points.size())
		for i in rows+1:
			for j in cols+1:
				var idx := i*stride+j
				var across := points[i*stride+mini(j+1,cols)]-points[i*stride+maxi(j-1,0)]
				var along := points[mini(i+1,rows)*stride+j]-points[maxi(i-1,0)*stride+j]
				st.set_normal(along.cross(across).normalized()*face)
				st.set_uv(coordinates[idx])
				st.set_color(Color(WING,0.13+0.87*coordinates[idx].y,weights[i],1))
				st.add_vertex(points[idx])
				if i<rows and j<cols:
					var a := first+idx
					var tri := [a,a+1,a+stride,a+1,a+stride+1,a+stride]
					if face<0:
						tri.reverse()
					for k in tri:
						st.add_index(k)

static func _palm(st: SurfaceTool) -> void:
	var path := PackedVector3Array()
	var section := PackedVector2Array()
	for i in 19:
		var t := float(i)/18
		var r := (0.033+sin(t*PI))**0.58*(5.53+0.51*t)
		path.append(Vector3(0.37*sin(t*PI),4.62-6.68*t,-0.86+1.33*t))
		section.append(Vector2(r,r*0.903))
	_loft(st,path,section,SKIN,34)
	for i in 9:
		var a := TAU*i/9+0.119*sin(i*2.77)
		var outward := Vector3(cos(a),0,sin(a))
		var anchor := outward*4.47+Vector3.UP*0.61
		_shield(st,anchor,Vector3.UP,outward,1.90,3.11+0.49*cos(a*4),0.69)
	# A callus on the inner palm cushions the converging digits.
	_loft(st,[Vector3(0,-0.83,0),Vector3(0,-1.43,0.22),Vector3(0,-2.01,0.21),Vector3(0,-2.27,0.13)],
		[Vector2(2.47,2.14),Vector2(3.43,2.76),Vector2(2.35,1.96),Vector2(0.71,0.59)],FLESH,23)

# This point also terminates the projected fingertip on the swamp.
static func hook_tip(digit: int) -> Vector3:
	return Vector3(0.18*cos(2.43*digit),-2.31+0.28*sin(2.62*digit),-2.37-0.33*cos(2.88*digit))

static func _digit(st: SurfaceTool, kind: String, digit: int) -> void:
	var girth: float = [0.89,1.02,1.07,0.96,1.18][digit]
	var bend := 0.092*cos(digit*2.34)
	var path := PackedVector3Array()
	var widths := PackedVector2Array()
	if kind == "unguis":
		# The horn emerges from a thick, angled bed and narrows into a
		# flattened, recurved point. Give each digit its own curvature.
		var tip := hook_tip(digit)
		for i in 22:
			var t := float(i)/21
			var p := Vector3(0,0.56,0).bezier_interpolate(Vector3(bend,-1.06,0.07),
					Vector3(bend,-2.83+0.16*digit,-0.89+0.07*digit),tip,t)
			var w := girth*(0.75+0.13*sin(t*PI))*(1.0-pow(t,1.42))+0.012
			path.append(p)
			widths.append(Vector2(w*(0.86-0.18*t),w*(1.07+0.11*sin(t*PI))))
		_loft(st,path,widths,HORN,21,Vector3.RIGHT)
		return
	var length := 4.9 if kind=="root" else 3.7
	var width := (1.30 if kind=="root" else 0.978)*girth
	for i in 35:
		var t := float(i)/34
		var u := clampf(t*1.32-0.18,0.0,1.0)
		var r := width*(1.09-0.28*u-0.193*sin(PI*u)+0.067*cos(u*7.09))
		var crease := 0.046*cos(u*76.19)*pow(absf(2*u-1),5)
		r *= 0.14+(0.86+crease)*smoothstep(0,0.194,t)*(1.0-smoothstep(0.801,1.0,t))
		path.append(Vector3(bend*sin(u*PI),-length*(t*1.32-0.18),0.182*sin(u*PI)))
		widths.append(Vector2(r,r*(1.03-0.056*u)))
	_loft(st,path,widths,SKIN,25,Vector3.RIGHT,0.0,4 if kind=="root" else 3)
