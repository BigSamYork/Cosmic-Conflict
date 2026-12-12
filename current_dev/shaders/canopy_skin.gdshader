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
varying float glow;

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
	float flank = sign(VERTEX.x);
	float tag = UV.y;
	float tension = jaw.y - jaw.z;
	glow = 0.0;
	if (tag < 0.44) {
		// Blender places the four rings at shoulder, elbow, wrist and pad.
		// Fold the wrist first, then rotate the entire chain at the root.
		int bone = int(round(tag * 40.0)) - 1;
		int row = bone / 4;
		int joint = bone % 4;
		vec4 pose = legs[clamp(row + (flank > 0.0 ? 4 : 0),0,7)];
		float j = float(row);
		vec2 elbow = vec2(flank * (0.97 + 0.12*j),0.02);
		vec2 root = vec2(flank * (0.47 + 0.06*sin(j)),-0.08);
		if (joint >= 2) {
			mat2 wrist = turn(flank * (pose.x * 1.8 - pose.w * 1.4));
			VERTEX.xz = elbow + wrist * (VERTEX.xz - elbow);
			NORMAL.xz = wrist * NORMAL.xz;
		}
		mat2 fold = turn(flank * (-pose.x * 1.48 - pose.w * 0.82));
		VERTEX.xz = root + fold * (VERTEX.xz - root);
		NORMAL.xz = fold * NORMAL.xz;
		if (joint == 1 || joint == 2) {
			float spring = joint == 1 ? 1.0 : 0.58;
			VERTEX += spring * pose.z * vec3(-flank * 0.13, 0.20, -0.26);
			VERTEX.y += (1.5 - j) * (pose.x * 0.29 + pose.w * 0.34);
			glow = 0.35 + 0.65 * max(0.0, pose.z);
		}
		if (joint == 3) {
			VERTEX.z += 0.37 * pose.y * (1.0 - pose.w);
		}
	} else if (tag > 0.56 && tag < 0.76) {
		// Propagate a bend down the segmented tail with increasing lag.
		float section = clamp((tag-0.60)/0.14,0.0,1.0);
		float wave = sin(grip_age*5.1 - 4.1*section);
		float flick = activity * (0.24*wave + 0.56*compression + 0.26*tension);
		mat2 curl = turn(0.98*wide_grip + section*flick);
		vec2 pivot = vec2(0.0,-0.76);
		VERTEX.xy = pivot + curl * (VERTEX.xy - pivot);
		VERTEX.z += section * (0.17 + 0.13*wave*activity);
		NORMAL.xy = curl * NORMAL.xy;
		glow = 0.25 + 0.53 * wave * wave;
	} else if (tag > 0.78 && tag < 0.88) {
		// The two crowns counter-rotate. Keep the roots in the gums while
		// their tips flare out to let the tongue through.
		float crown = tag > 0.825 ? -1.0 : 1.0;
		vec2 radial = (VERTEX.xy - vec2(0.0,0.05)) / vec2(1.0,1.72);
		float tooth = smoothstep(0.414,0.474,VERTEX.z);
		float gape = 0.21*jaw.x + 0.17*tension + activity*0.08*sin(grip_age*6.2 + crown);
		mat2 twist = turn(crown * (gape * 0.64 + tooth * 0.13));
		radial = twist * radial * (0.96 + gape * (0.47 + tooth));
		VERTEX.xy = vec2(0.0,0.05) + radial * vec2(1.0,1.72);
		NORMAL.xy = twist * NORMAL.xy;
	} else if (tag > 0.88) {
		float rib = round((tag-0.90)*100.0);
		float wave = sin(grip_age*5.3 - rib*0.77);
		float flare = activity * wave * 0.048 + 0.089*tension;
		VERTEX.x += flank * flare;
		VERTEX.y += (3.5-rib)*0.22*flare;
		VERTEX.z -= 0.57*flare;
		glow = 0.21 + 0.79*pow(0.5+0.5*wave,4.0);
	}
	// Only the two copper sacs below the mouth carry the default body tag.
	if (abs(UV.x-0.32) < 0.01 && abs(tag-0.5) < 0.01) {
		// The pods overlap slightly at the seam. Their outward normals
		// distinguish which pod an inner vertex belongs to.
		float side = sign(VERTEX.x-0.23*NORMAL.x);
		vec3 motion = side < 0.0 ? left_lobe : right_lobe;
		float d = clamp((-0.46-VERTEX.y)/0.61,0.0,1.0);
		float weight = d*d*(3.0-2.0*d);
		float slope = -6.0*d*(1.0-d)/0.61;
		vec3 offset = VERTEX-vec3(side*0.255,-0.46,0.17);
		float narrow = -0.5*motion.y;
		vec3 delta = vec3(motion.x+narrow*offset.x, motion.y*offset.y, motion.z+narrow*offset.z);
		VERTEX += weight*delta;
		// Inverse-transpose of the deformation gradient keeps reflections
		// attached to the changing curvature as the tissue compresses.
		NORMAL.xz /= 1.0+weight*narrow;
		NORMAL.y = (NORMAL.y-slope*dot(NORMAL.xz,delta.xz))/(1.0+weight*motion.y+slope*delta.y);
		NORMAL = normalize(NORMAL);
	}
	float flex = sin(grip_age * 3.8 + VERTEX.y * 3.0);
	VERTEX.z += 0.022 * flex * exp(-3.0 * dot(VERTEX.xy, VERTEX.xy));
	bool pad = tag < 0.44 && int(round(tag * 40.0)) % 4 == 0;
	float foot = pad ? 1.0 : 0.0;
	// Squash about the pad plane. Let the free belly bulge sideways while
	// the eight pads and their suction prints remain locked to the glass.
	float impact = (1.0 - foot) * compression;
	VERTEX.z += (0.49 - VERTEX.z) * 0.39 * impact;
	VERTEX.xy *= 1.0 + 0.17 * impact;
	NORMAL.z *= (1.0 + 0.17 * impact) / (1.0 - 0.39 * impact);
	NORMAL = normalize(NORMAL);
	// Brace the legs toward the pane. Flatten the suction pads against its
	// inner silhouette while letting the abdomen breathe between fixed feet.
	VERTEX.z = mix(VERTEX.z, min(VERTEX.z,0.49), pressure);
	VERTEX.xy *= 1.0 + (0.028*flex*activity + 0.077*tension)*(1.0-foot);
	float brace = pad ? 1.0 : (tag < 0.44 ? smoothstep(0.52,1.37,abs(skin_position.x)) : 0.0);
	VERTEX.xy += wide_grip*brace*vec2(0.345,0.36);
}

void fragment() {
	vec3 p = skin_position;
	float mottling = tissue(p * 8.0) + 0.45 * tissue(p * 22.0);
	float capillary = tissue(p * vec3(16, 8, 10) + 1.6 * mottling);
	float vein = 1.0 - smoothstep(0.012, 0.064, abs(capillary - 0.49));
	float grain = tissue(p * 76.0);
	float pores = smoothstep(0.72, 0.85, grain);
	vec3 skin = COLOR.rgb * (0.48 + 0.64 * mottling);
	skin *= mix(vec3(1), vec3(0.63, 0.28, 0.38), vein * (0.2 + 0.56 * mottling));
	skin *= 1.0 - 0.30 * pores;

	// The Blender mesh tags the recessed oral disc with its own finish.
	float disc = 1.0 - smoothstep(0.01, 0.03, abs(UV.x - 0.44));
	vec2 uv = (p.xy - vec2(0, 0.05)) / vec2(0.29, 0.51);
	float angle = atan(uv.y, uv.x + 0.00001);
	float radius = length(uv) + 0.028 * sin(angle * 8.0 + grip_age * 2.0);
	float ridge = 0.5 + 0.5 * sin(40.0 * radius - grip_age * 2.4 + mottling);
	vec3 throat = mix(vec3(0.009, 0.001, 0.004), vec3(0.31, 0.038, 0.062), smoothstep(0.22, 0.84, radius) * (0.4 + 0.6 * ridge));
	// Two nested rings of backward-facing denticles ride the peristaltic
	// ridges. Fade fine teeth where they would resolve below a pixel.
	float aa = max(0.004, fwidth(radius));
	float reach = radius - 0.034 * sin(grip_age * 3.8 + angle * 2.0);
	float row = step(0.57, reach);
	float tooth = abs(fract(angle / TAU * (16.0 + row * 7.0) + 0.35 * row) - 0.5);
	float base = 0.55 + 0.24 * row;
	float point = base - 0.20 + 0.48 * tooth;
	float enamel = smoothstep(point-aa, point+aa, reach) * (1.0 - smoothstep(base-0.035, base+aa, reach));
	enamel *= 1.0 - smoothstep(0.025, 0.085, aa);
	throat = mix(throat, mix(vec3(0.84,0.71,0.48), vec3(0.37,0.095,0.069), smoothstep(base-0.14,base,reach)), enamel);
	skin = mix(skin, throat, disc);
	vec3 n = normalize(NORMAL);
	if (dot(n, VIEW) < 0.0) { n = -n; }
	vec3 key = normalize(vec3(-0.48, 0.69, 0.61));
	// A travelling film pools along the tissue grain and reflects the long
	// cockpit lights as narrow, curved streaks across each rounded segment.
	float film = tissue(p * vec3(34,5,16) + vec3(0,grip_age*0.26,0));
	float rivulet = 1.0-smoothstep(0.025,0.105,abs(film-0.54));
	vec3 polish = normalize(n + 0.038*vec3(film-0.5,grain-0.5,0.0));
	vec3 reflection = reflect(-normalize(VIEW),polish);
	float strip = exp(-55.0*abs(reflection.y-0.51+reflection.x*0.22))*smoothstep(-0.4,0.28,reflection.z);
	float edge = pow(1.0-clamp(dot(polish,normalize(VIEW)),0.0,1.0),3.6);
	float wet = pow(max(0.0, dot(polish, normalize(key + VIEW))), 31.0) * (0.63 + 0.55 * film);
	vec3 color = skin * (0.22 + 0.76 * max(0.0, dot(n, key))) * (0.97-0.16*rivulet);
	color += disc * vec3(0.76,0.52,0.39) * (0.13 * enamel + pow(ridge, 12.0) * 0.14 * smoothstep(0.25, 0.7, radius));
	float backlight = pow(max(0.0,dot(n,normalize(vec3(0.82,-0.42,0.33)))),3.0);
	color += skin * vec3(1.14,0.25,0.21) * backlight;
	color += vec3(0.98,0.79,0.65)*wet*0.63 + vec3(0.48,0.83,1.0)*(strip*(0.28+0.52*rivulet)+edge*0.16);
	if (UV.x > 0.87) {
		vec3 signal = mix(vec3(0.028,0.85,0.62),vec3(1.0,0.19,0.038),jaw.y);
		color = signal * (0.42 + 1.48*glow + 0.71*jaw.z) + wet*0.55;
	}
	ALBEDO = OUTPUT_IS_SRGB ? pow(color, vec3(1.0 / 2.2)) : color;
}
