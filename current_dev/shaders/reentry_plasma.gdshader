shader_type canvas_item;
render_mode unshaded, blend_add;

uniform sampler2D flow_map : repeat_enable, filter_linear_mipmap;
uniform vec4 ion_tint : source_color = vec4(1.0);
uniform float heat = 0.0;
uniform float flight_time = 0.0;
global uniform float ground_motion;

// Give the upper and lower sheets different shear. A broad heated layer
// feeds a handful of finer streamers, which cool as they curl aft.
vec3 shock_layer(vec2 p, float t, float sign_x, float depth) {
	float along = p.x - 0.33 * p.y;
	float curve = p.y + 0.41 * p.x + 0.98 * p.x * p.x;
	vec2 phase = vec2(sign_x * 0.327, depth * 0.731 + sign_x * 0.183);
	vec2 slip = vec2(along * 0.58 - t * (0.246 + 0.079 * depth), curve);
	vec4 billows = texture(flow_map, slip * vec2(0.81, 1.21) + phase);
	float bend = 0.103 * (billows.a - 0.5) + 0.034 * (billows.r - 0.5);
	vec2 ribbon_uv = vec2(slip.x + phase.x, (curve + bend) * 2.88 + phase.y);
	vec4 gas = texture(flow_map, ribbon_uv);
	vec4 plasma = texture(flow_map, ribbon_uv * vec2(1.34, 2.37) - vec2(t * 0.091, 0.13));
	float front = p.x + 0.32 * p.y + 0.83 * p.y * p.y - 0.507 + heat * 0.12;
	front += bend + (gas.a - 0.5) * 0.042 + sign_x * 0.014 + depth * 0.056;
	float crest = exp(-abs(front) * (79.0 - depth * 24.0));
	float hot = smoothstep(0.38, 0.78, gas.r * 0.46 + plasma.a * 0.36 + billows.a * 0.18);
	float sparks = smoothstep(0.49, 0.91, gas.g * 0.50 + plasma.g * 0.33 + plasma.r * 0.17);
	float lee = smoothstep(-0.077, 0.060, front);
	float cool = exp(-6.5 * max(front, 0.0));
	float glint = (0.14 + sparks * 1.47 + 0.36 * hot) * crest;
	vec3 burn = mix(vec3(0.38, 0.068, 0.027), vec3(1.0, 0.29, 0.061), hot);
	vec3 color = (0.082 + hot * 0.52 + sparks * 0.50) * burn * lee;
	color += vec3(1.0, 0.58, 0.241) * (glint + hot * sparks * lee);
	color += mix(ion_tint.rgb, vec3(0.48, 0.65, 0.94), 0.31) * (crest * 0.51 + 0.15 * plasma.a * lee);
	return color * cool;
}

void fragment() {
	vec2 p = UV - vec2(0.5, 0.465);
	p.x *= clamp(SCREEN_PIXEL_SIZE.y / SCREEN_PIXEL_SIZE.x, 1.0, 2.6) / 1.77778;
	float side = sign(p.x);
	p.x = abs(p.x);
	float t = flight_time * ground_motion;
	float edge = smoothstep(0.17, 0.37, p.x + 0.18 * p.y) * smoothstep(0.015, 0.31, p.x + p.y * 0.64);
	float clearance = smoothstep(0.10, 0.24, p.x);
	vec3 light = shock_layer(p, t, side, 0.0);
	if (ground_motion > 0.0) {
		light += shock_layer(p, t, side, 1.0) * 0.59;
	}
	COLOR = vec4(light, heat * edge * clearance * mix(0.19, 0.84, ground_motion));
}
