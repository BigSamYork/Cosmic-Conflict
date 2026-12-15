shader_type canvas_item;
render_mode unshaded;

uniform float age = 0.0;
uniform sampler2D contact_field : filter_linear_mipmap, repeat_disable;
uniform vec2 knock = vec2(0.0);

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float fog_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
		mix(hash(i + vec2(0.0, 1.0)), hash(i + 1.0), f.x), f.y);
}

vec3 impression(vec2 p) {
	return texture(contact_field, p * 0.5 + 0.5).rgb;
}

void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	vec2 q = mat2(vec2(0.967, 0.255), vec2(-0.255, 0.967)) * p;
	float beads = hash(floor(p * 259.0));
	float patches = fog_noise(p * 6.2 + 0.61 * fog_noise(p * 4.7 + 14.0));
	float dry = fog_noise(p * 43.0 + patches);
	// An uneven film collects on the colder glass. Individual droplets
	// stay still while the hand slides, exposing streaks beneath the pads.
	float haze = smoothstep(0.055, 0.799, age) * (1.0 - smoothstep(0.87, 2.15, age));
	float radius = length((q - vec2(-0.057, -0.14)) * vec2(1.04, 0.93));
	float film = (1.0 - smoothstep(0.12, 0.99, radius + 0.49 * (0.46 - patches))) * haze;
	float mist = film * (0.071 + 0.127 * dry + 0.056 * beads);
	float drag = smoothstep(1.01, 1.815, age);
	vec2 movement = vec2(0.029 + 0.036 * sin(drag * 2.01), 0.345) * drag;
	vec2 palm = q - movement;
	palm.x += (palm.y + 0.09) * 0.051 * drag;
	vec3 original = impression(q);
	vec3 now = impression(palm);
	// The first two taps leave only a few fingertip contacts. The air
	// trapped under the palm releases across the glass on the third.
	float distal = 1.0 - smoothstep(-0.55, -0.36, q.y);
	float tips = distal * (knock.x * (1.0 - smoothstep(0.07, 0.22, abs(q.x + 0.067))) + knock.y);
	float delay = clamp(0.009 + 0.021 * palm.y, 0.0, 0.018);
	float full = smoothstep(0.754 + delay, 0.795 + delay, age);
	float touch = max(full, tips);
	float pressure = now.g * touch * (0.77 + 0.26 * now.b + 0.12 * dry);
	float presence = touch * (1.0 - smoothstep(0.965, 1.389, age));
	float wrist = 1.0 - smoothstep(0.38, 0.71, palm.y);
	float depth = smoothstep(0.005, 0.31, now.r) * wrist;
	float edge = 1.0 - smoothstep(0.05, 0.83, now.r);
	vec3 skin = mix(vec3(0.203, 0.114, 0.105), vec3(0.72, 0.441, 0.336), pressure);
	skin += vec3(0.09, 0.037, 0.023) * edge * (0.71 + 0.29 * patches);
	skin *= 0.86 + 0.26 * now.b;
	float shadow = depth * presence * (0.40 + pressure * 0.53);
	// Drag a short, broken trace through the condensed film. Residue is
	// strongest at the original pressure point and thins as the hand lifts.
	float streak = hash(vec2(floor((q.x - q.y * 0.146) * 213.0), 4.7));
	float slip = 0.0;
	for (int i = 1; i <= 4; i++) {
		float fraction = float(i) * 0.2;
		vec2 pos = mix(q, palm, fraction);
		slip += impression(pos).g * (0.31 - fraction * 0.18);
	}
	float wipe = slip * drag * (0.24 + streak * 0.91);
	float print_load = original.g * (0.37 + 0.75 * original.b) * (0.49 + 0.27 * beads + 0.25 * dry);
	float residue = full * (print_load * (0.38 + 0.47 * drag) + wipe);
	float salt = pressure * (0.14 + 0.54 * drag) * (0.24 + 0.74 * now.b);
	float knots = pow(max(0.0, beads - 0.58), 2.0) * 1.39;
	vec3 condensed = vec3(0.61, 0.78, 0.827) * (0.76 + 0.26 * dry + knots);
	vec3 color = mix(condensed, skin, presence * depth);
	float deposit = mist * (1.0 - 0.76 * pressure) + residue * 0.697 + salt;
	float alpha = max(deposit, shadow);
	float border = 1.0 - smoothstep(0.895, 0.989, max(abs(p.x), abs(p.y)));
	float evaporate = 1.0 - smoothstep(1.451, 2.382, age + 0.31 * (patches - 0.59));
	COLOR = vec4(color, min(0.96, alpha) * evaporate * border);
}
