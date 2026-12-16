extends RefCounted

# Each moving region shares one indexed mesh. The lips have a small strip
# of elastic cheek between jaw and skull, following the actual hinge angle.
# Rest dimensions are shared with tools/fleet/build_glacier_mauler.gd so
# the upper and lower rings coincide on the moving limb.
const BONES := {"upper": 3.95, "lower": 4.16, "thigh": 1.954, "calf": 1.733}
const SKULL_OFFSET := Vector3(0,0.32,0)
const HINGE := Vector3(0,-0.389,0.746)
const MOUTH := Color("#342025")
const LIP := Color("#2d2223")
const ENAMEL := Color("#c7ab87")
const GUM := Color("#673737")
const HIDE := Color("#a69983")
const NOSE := Color("#221f22")
const CLAW := Color("#443936")
const PAD := Color("#403432")

static var cache: Dictionary = {}
static var finish: ShaderMaterial

static func part(parent: Node3D, key: String, material: Material = null) -> MeshInstance3D:
	if finish==null:
		finish = ShaderMaterial.new()
		finish.shader = preload("res://shaders/glacier_mauler_skin.gdshader")
	if not cache.has(key):
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		match key:
			"face": _face(st)
			"jaw": _mandible(st)
			"paw": _paw(st)
			"iris": _irises(st)
		cache[key] = st.commit()
	var part_mesh := MeshInstance3D.new()
	part_mesh.mesh = cache[key]
	part_mesh.material_override = finish if material == null else material
	parent.add_child(part_mesh)
	return part_mesh

# Sweep a closed varying section along a 3D path. The local Y direction
# of each ring is transported perpendicular to the central curve.
static func _sweep(st: SurfaceTool, centres: PackedVector3Array, radii: PackedVector2Array,
		color: Color, wet: float, sides := 18, across := Vector3.RIGHT, kind := "") -> void:
	var points := PackedVector3Array()
	for i in centres.size():
		var along := centres[mini(i+1,centres.size()-1)]-centres[maxi(i-1,0)]
		along = along.normalized()
		if kind in ["nose","muzzle","jowl"]:
			along = Vector3.BACK
		across = across.slide(along)
		if across.length_squared()<0.00001:
			across = Vector3.UP.slide(along)
		across = across.normalized()
		var depth := along.cross(across)
		for j in sides+1:
			var a := TAU*j/sides
			var x := cos(a)
			var y := sin(a)
			if kind=="nose":
				x *= 1.0+0.074*y-0.061*cos(a*4)
				y = y*1.007+0.024*cos(a*2)-0.083*sin(a*3)
			if kind=="muzzle":
				y *= 1.0+0.033*cos(a*4.0)
			var p := centres[i]+across*radii[i].x*x+depth*radii[i].y*y
			if kind=="muzzle" and y>0:
				var saddle := Vector2(p.x/0.391,(p.z-1.63)/0.489)
				p.y += 0.117*exp(-saddle.length_squared())*y
			if kind=="muzzle" and y<0:
				p.y += 0.047*exp(-p.x*p.x*45.0)
			if kind=="nose":
				var d := Vector2((absf(p.x)-0.253)/0.163,(p.y-0.185-0.37*(absf(p.x)-0.233))/0.128)
				var reach := smoothstep(2.52,2.82,p.z)
				p.z -= 0.141*exp(-d.length_squared())*reach
				p.z -= 0.037*exp(-pow(p.x/0.05,2.0))*reach*(1.0-smoothstep(0.016,0.244,p.y))
			if kind=="tongue":
				p.y -= 0.028*exp(-p.x*p.x*34)
			points.append(p)
	var first: int = st.get_meta(&"vertex_count",0)
	st.set_meta(&"vertex_count",first+points.size()+2)
	var stride := sides+1
	var uv_band := 0.0
	if kind in ["jowl","muzzle"]:
		uv_band = 6.0
	elif kind=="nose":
		uv_band = 8.0
	elif kind=="chin":
		uv_band = 10.0
	color.a = wet
	for i in centres.size():
		var t := float(i)/(centres.size()-1)
		for j in sides+1:
			var idx := i*stride+j
			var along := points[mini(i+1,centres.size()-1)*stride+j]-points[maxi(0,i-1)*stride+j]
			var around := points[i*stride+(j+1)%sides]-points[i*stride+posmod(j-1,sides)]
			var normal := around.cross(along).normalized()
			if normal.dot(points[idx]-centres[i])<0:
				normal = -normal
			var pigment := color
			if kind=="tooth":
				pigment = Color("#673f31").lerp(color,smoothstep(0.141,0.762,t))
			if kind=="claw":
				pigment = color.lerp(Color("#a38b6e"),0.61*smoothstep(0.25,1.0,t))
			if kind in ["muzzle","jowl"]:
				var at := points[idx]
				var roots := smoothstep(1.64,2.678,at.z)
				var tear := Vector2((absf(at.x)-0.836)/0.311,(at.y-0.369)/0.243)
				pigment = color.lerp(Color("#cdbfa9"),0.36*maxf(0.0,normal.y))
				pigment = pigment.lerp(Color("#584436"),0.557*exp(-tear.length_squared()))
				pigment = pigment.lerp(Color("#584d45"),roots*0.728)
			if kind=="nose":
				var at := points[idx]
				var groove := Vector2((absf(at.x)-0.264)/0.197,(at.y-0.195)/0.124)
				pigment = pigment.lerp(Color("#070709"),0.876*exp(-groove.length_squared()))
			if kind=="chin":
				var low := smoothstep(0.051,0.279,-points[idx].y)
				pigment = color.lerp(Color("#8e806e"),low*(0.731-0.223*normal.y))
			if kind=="jowl":
				pigment = pigment.lerp(Color("#261f1e"),smoothstep(0.32,0.91,-normal.y))
			pigment.a = wet
			st.set_normal(normal)
			st.set_color(pigment)
			st.set_uv(Vector2(float(j)/sides, t+uv_band))
			st.add_vertex(points[idx])
			if i<centres.size()-1 and j<sides:
				var a := first+idx
				for k in [a,a+stride,a+1,a+1,a+stride,a+stride+1]:
					st.add_index(k)
	for end in 2:
		var i := 0 if end==0 else centres.size()-1
		st.set_normal((centres[i]-centres[1 if end==0 else i-1]).normalized())
		st.set_color(color)
		st.set_uv(Vector2(0.5,float(end)+uv_band))
		st.add_vertex(centres[i])
		for j in sides:
			var a := first+i*stride+j
			st.add_index(first+points.size()+end)
			st.add_index(a+end)
			st.add_index(a+1-end)

static func _section(st: SurfaceTool, rows: Array, color: Color, wet: float, kind := "") -> void:
	var centres := PackedVector3Array()
	var radii := PackedVector2Array()
	for row in rows:
		centres.append(Vector3(0,row[1],row[0]))
		radii.append(Vector2(row[2],row[3]))
	_sweep(st,centres,radii,color,wet,58 if kind=="nose" else 33,Vector3.RIGHT,kind)

static func _oval(st: SurfaceTool, at: Vector3, size: Vector3, color: Color, wet: float,
		tilt := 0.0, yaw := 0.0) -> void:
	var path := PackedVector3Array()
	var widths := PackedVector2Array()
	var basis := Basis(Vector3.UP,yaw)*Basis(Vector3.BACK,tilt)
	for i in 11:
		var a := 0.055+(PI-0.11)*float(i)/10
		path.append(at-basis.z*size.z*cos(a))
		widths.append(Vector2(size.x,size.y)*sin(a))
	_sweep(st,path,widths,color,wet,18,basis.x)

static func _horn(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3,
		radius: float, claw := false) -> void:
	var path := PackedVector3Array()
	var widths := PackedVector2Array()
	for i in 11:
		var t := float(i)/10
		path.append(a.bezier_interpolate(b,c,d,t))
		var r := radius*(0.098+0.902*(1.0-pow(t,1.52)))
		widths.append(Vector2(r*0.81,r))
	_sweep(st,path,widths,CLAW if claw else ENAMEL,0.29 if claw else 0.44,13,
		Vector3.RIGHT,"claw" if claw else "tooth")

# Almond-shaped eye socket. A shallow wet cornea frames the small amber
# reflecting region, which alone brightens through the opening snow cloud.
static func _eyes(st: SurfaceTool, side: float) -> void:
	var eye := Vector3(side*0.791,0.607,1.487)
	var yaw := side*0.293
	_oval(st,eye,Vector3(0.178,0.108,0.106),Color("#211a16"),0.79,side*0.126,yaw)
	# Fold an almond-shaped eyelid into a sloping brow. The outer rings
	# recede beneath the groomed skull rather than resting above the hair.
	const RINGS := 14
	const SIDES := 33
	var points := PackedVector3Array()
	for i in RINGS:
		var t := float(i)/(RINGS-1)
		for j in SIDES+1:
			var a := TAU*j/SIDES
			var x := cos(a)*(0.138+0.658*t)
			var y := sin(a)*(0.073+0.501*t)*(1.0-0.386*cos(a)*cos(a))+0.017*x
			var lid := maxf(0,sin(a))
			var arch := 0.037*lid*exp(-pow((t-0.223)*5.86,2))
			var z := 0.09-0.457*x-1.678*t*t+arch
			z += 0.032*sin(a*3+0.9)*sin(PI*t)
			points.append(eye+Vector3(side*x,y,z))
	var first: int = st.get_meta(&"vertex_count",0)
	st.set_meta(&"vertex_count",first+points.size())
	var stride := SIDES+1
	for i in RINGS:
		var t := float(i)/(RINGS-1)
		for j in SIDES+1:
			var idx := i*stride+j
			var row := i*stride
			var radial := points[mini(i+1,RINGS-1)*stride+j]-points[maxi(i-1,0)*stride+j]
			var around := points[row+(j+1)%SIDES]-points[row+posmod(j-1,SIDES)]
			st.set_normal(radial.cross(around).normalized()*side)
			st.set_uv(Vector2(float(j)/SIDES,4.0+t))
			var coat := Color("#998875").lerp(Color("#aea08d"),maxf(0,sin(TAU*j/SIDES)))
			var pigment := Color("#352b23").lerp(coat,smoothstep(0.079,0.359,t))
			pigment.a = 0.156+0.473*(1.0-smoothstep(0,0.15,t))
			st.set_color(pigment)
			st.add_vertex(points[idx])
			if i<RINGS-1 and j<SIDES:
				var a := first+idx
				var indices := [a,a+1,a+stride,a+1,a+stride+1,a+stride]
				if side<0:
					indices.reverse()
				for k in indices:
					st.add_index(k)
	var pupil := eye+Vector3(side*0.02,0.0,0.105)
	_oval(st,pupil,Vector3(0.052,0.049,0.018),Color("#0c0909"),0.72,0,yaw)
	_oval(st,pupil+Vector3(-0.022,0.021,0.021),Vector3(0.012,0.009,0.006),Color("#bce2ee"),0.89)

static func _irises(st: SurfaceTool) -> void:
	for side: float in [-1,1]:
		_oval(st,Vector3(side*0.811,0.607,1.583),Vector3(0.071,0.067,0.017),
			Color.WHITE,0.83,0.0,side*0.293)

# Upper and lower boundaries of the cheek are buried in the two gumlines.
# The interpolated hinge weight lets the corner fold as the mouth opens.
static func _cheek(st: SurfaceTool, side: float) -> void:
	var first: int = st.get_meta(&"vertex_count",0)
	var rows := 11
	var cols := 12
	st.set_meta(&"vertex_count",first+(rows+1)*(cols+1))
	for i in rows+1:
		var t := float(i)/rows
		for j in cols+1:
			var f := float(j)/cols
			var x := side*(0.624+0.239*f+0.074*sin(PI*t)-0.151*t)
			var y := 0.084-0.692*t-0.116*f
			var z := 0.456+1.162*f-0.146*sin(PI*t)*f
			st.set_color(Color("#210e13").lerp(LIP,smoothstep(0.73,1.0,f)))
			st.set_normal(Vector3(side,0,0))
			st.set_uv(Vector2(f,2.0+t))
			st.add_vertex(Vector3(x,y,z))
			if i<rows and j<cols:
				var a := first+i*(cols+1)+j
				for k in [a,a+1,a+cols+1,a+1,a+cols+2,a+cols+1]:
					st.add_index(k)

static func _jowl(st: SurfaceTool, side: float) -> void:
	# Paired whisker pads wrap the roots of the two upper canines.
	var path := PackedVector3Array()
	var widths := PackedVector2Array()
	for row in [
			[1.141,0.633,0.113,0.543,0.531],[1.482,0.569,0.065,0.551,0.482],
			[1.844,0.526,-0.023,0.517,0.437],[2.118,0.446,-0.083,0.462,0.341],
			[2.323,0.369,-0.114,0.398,0.277],[2.484,0.314,-0.137,0.353,0.232],
			[2.572,0.293,-0.153,0.315,0.202],[2.663,0.257,-0.157,0.265,0.163],
			[2.721,0.221,-0.171,0.214,0.132],[2.746,0.182,-0.162,0.111,0.082],
			[2.76,0.151,-0.15,0.036,0.028]]:
		path.append(Vector3(side*row[1],row[2],row[0]))
		widths.append(Vector2(row[3],row[4]))
	_sweep(st,path,widths,Color("#a69983"),0.194,24,Vector3.RIGHT,"jowl")
	for i in 6:
		var z := 2.057+i*0.094
		var start := Vector3(side*(0.79-i*0.079),-0.154+0.098*sin(i*2.342),z)
		var span := Vector3(side*(0.542+0.063*sin(i*1.41)),-0.13-0.034*i+0.063*cos(side+i*2.41),0.13+i*0.029)
		_sweep(st,[start,start+span*0.43+Vector3.UP*0.085,start+span*0.721+Vector3.UP*0.081,start+span],
			[Vector2.ONE*0.008,Vector2.ONE*0.007,Vector2.ONE*0.004,Vector2.ONE*0.001],
			Color("#aa9e8f"),0.26,6,Vector3.UP)

static func _face(st: SurfaceTool) -> void:
	# Snout and philtrum. The soft upper lip curls against the darker
	# gum line ahead of the canines, below a broad depressed nasal bridge.
	_section(st,[
		[0.58,0.23,1.17,0.787],[0.89,0.209,1.223,0.791],
		[1.28,0.194,1.147,0.688],[1.52,0.184,0.975,0.618],
		[1.783,0.139,0.857,0.536],[2.037,0.103,0.813,0.463],
		[2.241,0.086,0.717,0.421],[2.459,0.07,0.641,0.348],
		[2.581,0.047,0.597,0.309],[2.682,0.031,0.425,0.181],
		[2.718,0.024,0.178,0.119]],HIDE,0.14,"muzzle")
	_section(st,[
		[0.743,-0.256,0.924,0.316],[1.193,-0.258,1.011,0.268],
		[1.678,-0.279,0.964,0.211],[2.037,-0.233,0.843,0.168],
		[2.289,-0.263,0.743,0.176],[2.47,-0.245,0.603,0.159],
		[2.589,-0.198,0.413,0.137]],LIP,0.58)
	_section(st,[
		[2.29,0.181,0.393,0.211],[2.417,0.19,0.527,0.248],
		[2.581,0.202,0.556,0.284],[2.713,0.218,0.534,0.293],
		[2.791,0.214,0.499,0.281],[2.811,0.211,0.437,0.261],
		[2.833,0.209,0.292,0.217],[2.847,0.208,0.194,0.176],
		[2.857,0.196,0.106,0.091],[2.862,0.187,0.023,0.028]],NOSE,0.542,"nose")
	# The pharynx recedes beneath the roof of the mouth and the tongue.
	_oval(st,Vector3(0,-0.415,0.937),Vector3(0.791,0.535,0.326),Color("#1d1013"),0.19)
	# The gum pad envelops the incisor roots and bridges the upper lip.
	_oval(st,Vector3(0,-0.314,1.524),Vector3(0.814,0.201,0.886),MOUTH,0.46)
	_sweep(st,[Vector3(-0.63,-0.314,2.227),Vector3(-0.451,-0.311,2.386),
		Vector3(-0.217,-0.337,2.442),Vector3(0,-0.333,2.457),
		Vector3(0.217,-0.337,2.442),Vector3(0.451,-0.311,2.386),
		Vector3(0.63,-0.314,2.227)], [Vector2(0.084,0.094),Vector2(0.086,0.133),
		Vector2(0.096,0.126),Vector2(0.088,0.128),Vector2(0.096,0.126),
		Vector2(0.086,0.133),Vector2(0.084,0.094)],Color("#4d2f30"),0.430,13,Vector3.UP)

	for side: float in [-1,1]:
		_oval(st,Vector3(side*0.259,0.198,2.673),Vector3(0.151,0.074,0.105),
			Color("#07070a"),0.27,side*0.369,side*0.36)
		_eyes(st,side)
		_cheek(st,side)
		_jowl(st,side)
		_oval(st,Vector3(side*1.241,1.383,-0.058),Vector3(0.203,0.268,0.136),
			Color("#433735"),0.18,-side*0.32,side*0.28)
		_oval(st,Vector3(side*0.665,-0.296,1.931),Vector3(0.194,0.133,0.346),LIP,0.47)
		_horn(st,Vector3(side*0.753,-0.273,1.918),Vector3(side*0.836,-0.513,1.992),
			Vector3(side*0.818,-0.773,1.961),Vector3(side*0.722,-0.911,1.834),0.164)
		for i in 3:
			var x := side*(0.088+0.161*i)
			var z := 2.464-0.031*i*i
			var y := -0.501-0.011*i+0.014*cos(i*3.7+side)
			var p := Vector3(x,-0.349,z)
			_horn(st,p,p+Vector3(0,-0.091,0.054),Vector3(x,y+0.029,z+0.061),Vector3(x+0.009*sin(i+side),y,z+0.015),0.099)

static func _mandible(st: SurfaceTool) -> void:
	_section(st,[
		[-0.318,-0.062,0.751,0.421],[0.032,-0.093,0.918,0.482],
		[0.398,-0.185,0.879,0.42],[0.864,-0.233,0.785,0.317],
		[1.318,-0.183,0.723,0.263],[1.491,-0.192,0.692,0.222],
		[1.574,-0.194,0.607,0.181],[1.661,-0.216,0.391,0.123],
		[1.691,-0.207,0.156,0.059]],Color("#302825"),0.238,"chin")
	_oval(st,Vector3(0,-0.071,0.884),Vector3(0.711,0.126,0.687),LIP,0.46)
	_oval(st,Vector3(0,0.027,0.908),Vector3(0.642,0.082,0.579),GUM,0.55)
	_section(st,[
		[0.042,0.085,0.316,0.157],[0.379,0.117,0.443,0.147],
		[0.747,0.132,0.518,0.116],[1.069,0.132,0.437,0.076],
		[1.182,0.121,0.323,0.059],[1.246,0.094,0.176,0.042]],
		Color("#53252a"),0.537,"tongue")
	for side: float in [-1,1]:
		var p := Vector3(side*0.538,0.061,1.292)
		_horn(st,p,p+Vector3(0,0.137,0.023),p+Vector3(0,0.288,0.035),p+Vector3(0,0.398,-0.038),0.101)
		for i in 3:
			var x := side*(0.077+0.137*i)
			var z := 1.379-0.023*i*i
			var at := Vector3(x,0.017,z)
			_horn(st,at,at+Vector3(0,0.119,0.031),at+Vector3(0,0.184,0.039),
				at+Vector3(0,0.171+0.024*i+0.014*sin(1.53*i+side),0.018),0.083)

static func _paw(st: SurfaceTool) -> void:
	# A flat metacarpal pad, five individual digits and a curved claw seated
	# in each knuckle. The lowest load-bearing points lie 0.54 m below the wrist.
	_section(st,[
		[-0.638,-0.21,0.248,0.17],[-0.448,-0.217,0.584,0.251],
		[-0.16,-0.238,0.681,0.304],[0.189,-0.247,0.833,0.292],
		[0.478,-0.213,0.861,0.277],[0.714,-0.236,0.768,0.238],
		[0.862,-0.196,0.558,0.126]],PAD,0.19)
	for i in 5:
		var line := i-2.0
		var x := line*0.339
		var z := 1.013-0.058*line*line+0.027*sin(i*2.7)
		var spread := line*0.061
		var y := -0.142+0.013*sin(i*4.32)
		var p := Vector3(x,y,z)
		_oval(st,p+Vector3(0,-0.157,-0.133),Vector3(0.186,0.233,0.388),PAD,0.21,0,spread)
		_oval(st,p+Vector3(0,0.079,-0.064),Vector3(0.205,0.307,0.462),Color("#898477"),0.14,0,spread)
		_horn(st,p+Vector3(0,0.042,0.303),p+Vector3(0,0.081,0.491),
			p+Vector3(spread,-0.059,0.667),p+Vector3(spread,-0.334,0.702),0.126,true)
