shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;

global uniform float graphics_tier;
uniform float hit_flash : hint_range(0.0, 1.0) = 0.0;
uniform vec3 hit_position;
varying vec3 field_position;

float lattice(vec2 p) {
	// Transverse coordinates avoid a longitude seam or pinched cells at
	// the apex. Fade before one cell becomes smaller than a few pixels.
	const vec2 s = vec2(1.0, 1.7320508);
	vec2 a = mod(p, s) - 0.5 * s;
	vec2 b = mod(p + 0.5 * s, s) - 0.5 * s;
	vec2 q = abs(dot(a, a) < dot(b, b) ? a : b);
	float d = 0.5 - max(dot(q, 0.5 * s), q.x);
	float footprint = max(length(dFdx(p)), length(dFdy(p)));
	float filter_width = max(0.013, 0.72 * footprint);
	return (1.0 - smoothstep(0.0, 0.018 + filter_width, d)) * (1.0 - smoothstep(0.07, 0.24, footprint));
}

void vertex() {
	field_position = VERTEX;
}

void fragment() {
	float facing = abs(dot(normalize(NORMAL), VIEW));
	float fresnel = pow(max(0.0, 1.0 - facing), 1.85);
	float edge = smoothstep(0.73, 0.94, UV.y);
	float fade = 1.0 - smoothstep(0.93, 1.0, UV.y);
	float stress = max(fresnel, 0.81 * edge);
	float impulse = 0.0;
	float compression = 0.0;
	if (hit_flash > 0.0) {
		float distance_to_hit = length(field_position - hit_position);
		float wave = distance_to_hit - 6.2 * (1.0 - hit_flash);
		float front = exp(-wave * wave * 3.8);
		float focus = exp(-distance_to_hit * distance_to_hit * 0.69);
		impulse = hit_flash * (0.56 * focus + 0.58 * front);
		compression = hit_flash * exp(-2.4 * (wave - 0.86) * (wave - 0.86));
	}
	vec3 tint = mix(vec3(0.014, 0.22, 0.64), vec3(0.14, 0.62, 1.0), stress);
	float opacity = 0.038 + 0.24 * stress + 0.047 * edge;
	if (graphics_tier > 1.5) {
		float cell = lattice(field_position.xy * 0.82);
		float glow = cell * clamp(0.22 * stress + 0.92 * impulse, 0.0, 1.0);
		tint += vec3(0.22, 0.31, 0.46) * glow;
		opacity += 0.38 * glow;
	}
	tint = mix(tint, vec3(0.58, 0.89, 1.0), min(1.0, impulse));
	tint = mix(tint, vec3(0.017, 0.13, 0.38), 0.78 * compression);
	opacity = min(0.56, opacity + 0.39 * impulse + 0.18 * compression);
	ALBEDO = OUTPUT_IS_SRGB ? pow(tint, vec3(1.0 / 2.2)) : tint;
	ALPHA = opacity * fade * smoothstep(0.01, 0.21, facing) * smoothstep(0.58, 2.8, -VERTEX.z);
}
