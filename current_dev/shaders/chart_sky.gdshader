shader_type canvas_item;
render_mode unshaded;

uniform vec2 bearing;
uniform float travel = 0.0;
uniform float stars = 1.0;

float hash(vec2 p) {
	vec3 p3 = fract(p.xyx * vec3(.1031, .1030, .0973));
	p3 += dot(p3, p3.yzx + 33.33);
	return fract((p3.x + p3.y) * p3.z);
}

float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f *= f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + 1.0), f.x), f.y);
}

float dust(vec2 p) {
	float f = 0.0;
	mat2 turn = mat2(vec2(1.5, 1.3), vec2(-1.3, 1.5));
	float a = 0.52;
	for (int i = 0; i < 5; i++) {
		f += noise(p) * a;
		p = turn * p + vec2(2.18, 3.0);
		a *= .52;
	}
	return f;
}

void fragment() {
	vec2 p = (UV - vec2(0.5)) * vec2(1.7, 1.);
	vec2 r = p + vec2(0.13, -0.05) + bearing * 0.11;
	vec2 q = vec2(r.x * .58, r.y + r.x * .42);
	float haze = dust(4.0 * q + 12.2);
	float stream = clamp(1.0 - abs(q.y + .62 * (haze - .48)) * 2.4, 0., 1.);
	float clouds = dust(10. * q + vec2(2., 5.) * haze);
	vec3 gas = mix(vec3(.10,.36,.50), vec3(.49,.26,.22), smoothstep(.25,.82,haze));
	vec3 col = vec3(.009,.023,.051) + gas * pow(stream * (.3 + clouds), 2.) * .54;
	col += vec3(.02, .026, .083) * haze;
	for (int i = 0; i < 3; i++) {
		vec2 field = (p + bearing * (.06 + .016 * float(i))) * (172. - float(i)*45.);
		vec2 cell = floor(field);
		float n = hash(cell);
		vec2 delta = fract(field) - vec2(.15 + .7 * hash(cell + 3.),.15 + .7 * hash(cell + 7.));
		float grain = 1.0 - smoothstep(0.,.17 - .022 * float(i), length(delta));
		col += vec3(.74,.89,1.) * pow(n, 14.) * grain * (.55 + stream) * stars;
	}
	if (travel > 0.0) {
		float a = atan(p.y, p.x + 0.00001);
		float d = length(p) + .008;
		float streak = hash(vec2(floor(a * 640.), 8.));
		float phase = fract(-travel * 1.7 + d * (1. + streak) + streak * 19.);
		float spark = exp(-abs(phase - .5) * 11.) * pow(streak, 8.);
		col += vec3(.38,.73,1.) * (spark * 4. + .085 / (d + .01)) * sin(travel * PI);
	}
	col *= 1.0 - smoothstep(.29, 1.22, length(p)) * .63;
	COLOR = vec4(col, 1.);
}
