shader_type spatial;
render_mode unshaded, cull_disabled;

instance uniform float grip_age = 0.0;
instance uniform float pressure = 0.0;
instance uniform float compression = 0.0;
instance uniform float wide_grip = 0.0;
instance uniform vec3 left_lobe = vec3(0.0);
instance uniform vec3 right_lobe = vec3(0.0);
uniform vec4 legs[8]; // fold, seal, push, peel
uniform vec3 jaw; // gape, windup, snap
uniform float activity = 1.0;
varying vec3 skin_position;
varying float tooth;
varying float sucker;

mat2 turn(float a) {
	return mat2(vec2(cos(a),sin(a)),vec2(-sin(a),cos(a)));
}

float hash(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.x + p.y) * p.z);
}

float tissue(vec3 p) {
	vec3 cell = floor(p);
	vec3 f = fract(p);
	f *= f * (3.0 - 2.0 * f);
	vec4 base = vec4(hash(cell), hash(cell + vec3(0, 1, 0)), hash(cell + vec3(0, 0, 1)), hash(cell + vec3(0, 1, 1)));
	cell.x += 1.0;
	vec4 next = vec4(hash(cell), hash(cell + vec3(0, 1, 0)), hash(cell + vec3(0, 0, 1)), hash(cell + vec3(0, 1, 1)));
	vec4 x = mix(base, next, f.x);
	return mix(mix(x.x, x.y, f.y), mix(x.z, x.w, f.y), f.z);
}

void vertex() {
	skin_position = VERTEX;
	float tag = UV.y;
	float flank = sign(VERTEX.x);
	float tension = jaw.y - jaw.z;
	float pad = 0.0;
	float brace = smoothstep(0.58,1.39,abs(VERTEX.x));
	float radius = length((VERTEX.xy-vec2(0,0.05))/vec2(1.0,1.65));
	tooth = 0.0;
	sucker = 0.0;
	if (tag < 0.41) {
		// One continuous coordinate from the mantle to the pad, with a
		// short overlap between the two bends instead of rigid joints.
		float row = floor(tag*10.0);
		float u = clamp((tag-0.10*row-0.01)/0.08,0.0,1.0);
		vec4 pose = legs[clamp(int(row)+(flank>0.0?4:0),0,7)];
		float shoulder = smoothstep(0.0,0.28,u);
		float wrist = smoothstep(0.27,0.58,u);
		pad = smoothstep(0.49,0.74,u);
		sucker = smoothstep(0.71,0.97,u);
		vec2 elbow = vec2(flank*(1.08+0.027*row),0.06);
		vec2 root = vec2(flank*0.75,0.0);
		mat2 bend = turn(flank * wrist * (pose.x*1.54 - pose.w*1.23));
		mat2 fold = turn(-flank * shoulder * (pose.x*1.36 + pose.w*0.73));
		VERTEX.xz = elbow + bend*(VERTEX.xz-elbow);
		VERTEX.xz = root + fold*(VERTEX.xz-root);
		NORMAL.xz = fold*bend*NORMAL.xz;
		float load = shoulder*(1.0-pad);
		VERTEX += load*pose.z*vec3(-flank*0.099,0.153,-0.21);
		VERTEX.y += shoulder*(1.5-row)*(pose.x*0.22+pose.w*0.31);
		VERTEX.z += pad*0.37*pose.y*(1.0-pose.w);
		brace = mix(brace,1.0,pad);
	} else if (tag > 0.56 && tag < 0.76) {
		float section = smoothstep(0.60,0.74,tag);
		float wave = sin(grip_age*4.8 - 4.1*section);
		float flick = activity*(0.25*wave + 0.47*compression + 0.18*tension);
		mat2 curl = turn(smoothstep(0.60,0.66,tag)*wide_grip*1.04+section*flick);
		vec2 pivot = vec2(0.0,-1.08);
		VERTEX.xy = pivot + curl*(VERTEX.xy-pivot);
		VERTEX.z += section*(0.17+0.13*wave*activity);
		NORMAL.xy = curl*NORMAL.xy;
	} else if (tag > 0.77) {
		tooth = clamp((tag-0.8)/0.17,0.0,1.0);
	}
	// The contraction propagates through the lip, flanks and arm roots.
	// Every displacement depends on rest position across the shared edges.
	float wave = sin(grip_age*4.8-radius*8.0+skin_position.y*1.9);
	float free_skin = 1.0-pad;
	float oral = (1.0-smoothstep(0.23,0.49,radius))*smoothstep(0.05,0.21,VERTEX.z);
	float gape = oral*(0.34*jaw.x+0.22*tension+0.079*wave*activity-0.13);
	mat2 twist = turn(gape*0.63);
	VERTEX.xy = vec2(0,0.05) + twist*(VERTEX.xy-vec2(0,0.05))*vec2(1.0+gape,1.0+0.54*gape);
	NORMAL.xy = twist*NORMAL.xy;
	VERTEX.z -= 0.13*gape;
	float skirt = smoothstep(0.45,1.08,-skin_position.y)*(1.0-smoothstep(0.34,0.84,abs(skin_position.x)));
	vec3 motion = mix(left_lobe,right_lobe,smoothstep(-0.22,0.22,skin_position.x));
	VERTEX += skirt*vec3(motion.x, motion.y*(skin_position.y+0.46), motion.z);
	float flex = free_skin*(0.033*wave*activity+0.058*tension);
	VERTEX.xy *= 1.0+flex;
	VERTEX.z += flex*0.65;
	float impact = free_skin*compression;
	VERTEX.z += (0.49-VERTEX.z)*0.39*impact;
	VERTEX.xy *= 1.0+0.17*impact;
	NORMAL.z *= (1.0+0.17*impact)/(1.0-0.39*impact);
	NORMAL = normalize(NORMAL);
	VERTEX.z = mix(VERTEX.z,min(VERTEX.z,0.49),pressure);
	VERTEX.xy += wide_grip*brace*vec2(0.345,0.36);
}

void fragment() {
	vec3 p = skin_position;
	vec2 axis = (p.xy-vec2(0,0.05))/vec2(1.0,1.65);
	float angle = atan(axis.y,axis.x+0.00001);
	float r = length(axis);
	float mottle = tissue(p*5.2);
	float grain = tissue(p*71.0);
	float flow = tissue(vec3(p.x*5.0,p.y*12.0,p.z*7.0)+mottle);
	float capillary = tissue(p*vec3(9,16,13)+flow*2.0);
	float vein = 1.0-smoothstep(0.01,0.076,abs(capillary-0.51));
	float grooves = sin(28.0*angle + r*4.0 + flow*3.2);
	float striae = pow(0.5+0.5*grooves,6.0);
	float underside = smoothstep(-0.08,0.32,p.z);
	float mouth = (1.0-smoothstep(0.24,0.51,r))*underside;
	// Cool, oil-dark skin thins to warm flesh at the throat. All pigment
	// and the capillary network run through the webbing in rest space.
	vec3 skin = mix(vec3(0.014,0.017,0.036),vec3(0.155,0.066,0.088),mottle);
	skin = mix(skin,vec3(0.35,0.137,0.091),0.49*underside);
	skin *= 0.36+0.66*flow+0.37*grain+0.23*striae;
	skin *= 1.0-0.43*smoothstep(0.69,0.87,grain);
	// A compression band follows each actual contact surface.
	skin = mix(skin,vec3(0.41,0.139,0.102),0.78*sin(sucker*PI));
	skin *= 1.0-0.68*smoothstep(0.61,0.98,sucker);
	skin *= mix(vec3(1.0),vec3(0.45,0.22,0.34),vein*0.57);
	float throat = smoothstep(0.105,0.31,r);
	vec3 lining = mix(vec3(0.006,0.0007,0.003),vec3(0.39,0.042,0.047),throat);
	lining *= 0.47+0.55*flow+0.24*grooves;
	skin = mix(skin,lining,mouth);
	float enamel = smoothstep(0.11,0.91,tooth);
	skin = mix(skin,vec3(0.92,0.63,0.38),enamel);
	// Capillaries light in sequence as the feeding wave travels outward.
	float blood = pow(0.5+0.5*cos(grip_age*4.8-r*8.0+p.y*1.9),4.0);
	float vascular = smoothstep(0.32,0.61,r)*(1.0-smoothstep(1.38,1.72,r));
	float branch = smoothstep(0.47,0.77,flow)*(0.13+0.87*vein);
	vec3 emission = mix(vec3(0.014,0.47,0.39),vec3(0.86,0.11,0.026),jaw.y);
	emission *= vascular*branch*(0.39+blood*1.69);
	vec3 n = normalize(NORMAL);
	if (dot(n,VIEW)<0.0) { n = -n; }
	// Let the highlights follow the stretching membrane and flattened pads.
	vec3 facet = normalize(cross(dFdx(VERTEX),dFdy(VERTEX)));
	n = normalize(mix(n,dot(facet,VIEW)<0.0 ? -facet : facet,0.33));
	vec3 key = normalize(vec3(-0.48,0.69,0.61));
	float film = tissue(p*vec3(34,5,16)+vec3(0,grip_age*0.26,0));
	vec3 polish = normalize(n+0.107*vec3(film-0.5,grain-0.5,0.0));
	vec3 reflection = reflect(-normalize(VIEW),polish);
	float strip = exp(-41.0*abs(reflection.y-0.51+reflection.x*0.22))*smoothstep(-0.4,0.28,reflection.z);
	float edge = pow(1.0-clamp(dot(polish,normalize(VIEW)),0.0,1.0),3.6);
	float wet = pow(max(0.0,dot(polish,normalize(key+VIEW))),43.0)*(0.4+0.74*film);
	vec3 color = skin*(0.26+0.96*max(0.0,dot(n,key)));
	float backlight = pow(max(0.0,dot(n,normalize(vec3(0.82,-0.42,0.33)))),3.0);
	color += skin*vec3(1.38,0.28,0.21)*backlight;
	color += (vec3(0.98,0.79,0.65)*wet*0.62+vec3(0.36,0.77,0.91)*(strip*0.43+edge*0.24))*smoothstep(0.09,0.31,r);
	color += emission + enamel*vec3(0.18,0.087,0.041);
	ALBEDO = OUTPUT_IS_SRGB ? pow(color,vec3(1.0/2.2)) : color;
}
