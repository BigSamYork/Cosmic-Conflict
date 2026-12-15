// The mist and its embedded fragments move as a common turbulent packet.
// Y is a fraction of the damaging column, horizontal displacement in metres.
uniform int medium;
uniform float elapsed = 0.0;
uniform float effect_opacity = 1.0;

vec4 eruption_drift(vec4 data) {
	bool frost = medium == 1;
	float speed = frost ? 0.81 + 0.47 * data.z : 0.39 + 0.21 * data.w;
	float t = fract(elapsed * speed + data.y);
	float angle = data.x * TAU + 0.83 * t + 0.41 * sin(5.26 * t + data.w * 16.2);
	float outward = frost ? 0.27 + (1.13 + 1.92 * data.w) * t : (0.74 + 0.91 * data.z) * t;
	vec2 pos = outward * vec2(cos(angle), sin(angle)) + vec2(0.87, 0.31) * (t * t);
	float rise = frost ? 1.38 * t - 0.38 * t * t : t * (1.21 - 0.21 * t);
	return vec4(pos.x, rise, pos.y, t);
}
