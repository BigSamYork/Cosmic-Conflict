shader_type canvas_item;
render_mode unshaded;

uniform float age;

float hash(vec2 p) {
	vec3 h = fract(vec3(p.xyx) * vec3(0.1031,0.1030,0.0973));
	h += dot(h,h.yzx+33.33);
	return fract((h.x+h.y)*h.z);
}

float finger(vec2 p, vec2 base, vec2 tip, float width) {
	vec2 v = tip - base;
	float t = clamp(dot(p - base, v) / dot(v,v), 0.0, 1.0);
	// Each pad bears more pressure than the two flexion creases.
	float crease = smoothstep(0.008,0.08,min(abs(t-0.33),abs(t-0.72)));
	return length(p-base-v*t) - width * (1.0 - 0.19*t) * (0.87 + 0.13*crease);
}

float print_distance(vec2 p) {
	float hand = length((p - vec2(0.0,0.14)) * vec2(1.0,0.93)) - 0.328;
	hand = min(hand,length((p-vec2(0.11,0.24))*vec2(1.0,0.74))-0.182);
	hand = min(hand,length((p-vec2(-0.19,0.21))*vec2(1.0,0.76))-0.175);
	hand = min(hand,finger(p,vec2(-0.25,0.20),vec2(-0.60,-0.105),0.103));
	hand = min(hand,finger(p,vec2(-0.215,-0.07),vec2(-0.35,-0.69),0.084));
	hand = min(hand,finger(p,vec2(-0.06,-0.13),vec2(-0.064,-0.805),0.085));
	hand = min(hand,finger(p,vec2(0.092,-0.10),vec2(0.211,-0.706),0.078));
	return min(hand,finger(p,vec2(0.235,-0.03),vec2(0.438,-0.486),0.068));
}

void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	float press = smoothstep(0.782,0.83,age);
	float drag = smoothstep(1.03,1.73,age);
	float breathe = smoothstep(0.12,0.79,age) * (1.0-smoothstep(1.05,2.4,age));
	vec2 q = mat2(vec2(0.967,0.255),vec2(-0.255,0.967)) * p;
	float grain = hash(floor(p * 280.0));
	float beads = hash(floor(p * 95.0));
	float mist = (1.0-smoothstep(0.2,1.0,length(p))) * breathe;
	vec2 palm = q - vec2(0.0,0.33)*drag;
	float d = print_distance(palm);
	float first = print_distance(q);
	float trail = hash(vec2(floor(q.x * 146.0),13.0)) * smoothstep(0.0,0.53,drag);
	float contact = press * (1.0 - smoothstep(0.005,0.041,d+0.028*(beads-0.5)));
	float smear = (1.0-smoothstep(-0.02,0.02,first)) * trail;
	// The center of a cupped palm leaves much less condensation than the
	// thumb pad and fingertips. Preserve the three principal palm creases.
	float hollow = length((palm-vec2(0.025,0.116))*vec2(1.0,1.26));
	float pressure = smoothstep(0.025,0.234,hollow) * smoothstep(0.01,0.052,-d);
	float arch = abs(length((palm-vec2(-0.275,0.305))*vec2(1.06,0.86))-0.25);
	float fold = abs(palm.y-0.093-0.40*palm.x-0.52*palm.x*palm.x);
	float crease = min(arch, min(fold, abs(palm.y-0.013+0.20*palm.x-1.04*palm.x*palm.x)));
	float furrow = (1.0-smoothstep(0.002,0.014,crease)) * (1.0-smoothstep(0.22,0.32,hollow));
	float lines = 0.5 + 0.5*sin(287.0*d + 21.0*palm.x + 6.0*sin(palm.y*13.0));
	float trace = max(smear, contact * (0.26 + pressure*0.74)) * (0.50 + 0.28*grain + 0.22*lines);
	trace *= 1.0 - 0.86*furrow;
	float rim = 1.0-smoothstep(0.0,0.022,abs(d));
	float skin = contact * (1.0 - smoothstep(0.97,1.43,age));
	vec3 col = vec3(0.64,0.84,0.85) * (0.76 + 0.24*beads);
	vec3 shadow = vec3(0.048,0.021,0.028) + vec3(0.59,0.19,0.11) * exp(-abs(d)*24.0);
	shadow += vec3(0.42,0.24,0.19) * pressure * (0.44 + 0.22*grain + 0.24*lines + 0.1*beads);
	col = mix(col, shadow * (1.0-0.73*furrow), skin);
	col += vec3(0.25) * rim * press * (1.0-skin);
	float alpha = mist * (0.14 + grain*0.18) + trace * 0.64 + 0.68*skin;
	COLOR = vec4(col, min(0.98,alpha) * (1.0 - smoothstep(1.45,2.4,age)));
}
