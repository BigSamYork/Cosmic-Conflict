shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;

global uniform float graphics_tier;
uniform float hit_flash : hint_range(0.0, 1.0) = 0.0;

float hex_grid(vec2 p) {
	const vec2 s = vec2(1.0, 1.7320508);
	vec4 hC = floor(vec4(p, p - vec2(0.5, 1.0)) / s.xyxy) + 0.5;
	vec4 h = vec4(p - hC.xy * s, p - (hC.zw + 0.5) * s);
	vec2 nearest = dot(h.xy, h.xy) < dot(h.zw, h.zw) ? h.xy : h.zw;
	nearest = abs(nearest);
	float dist = 0.5 - max(dot(nearest, s * 0.5), nearest.x);
	return 1.0 - smoothstep(0.02, 0.09, dist);
}

void fragment() {
	vec3 n = normalize(NORMAL);
	vec3 v = normalize(VIEW);
	float facing = abs(dot(n, v));
	float fresnel = pow(1.0 - facing, 2.35);

	// UV.y = 0 at the bow apex, UV.y = 1 at the 2/3 aft wrap boundary.
	float axial = clamp(UV.y, 0.0, 1.0);
	float bow_cap = 1.0 - smoothstep(0.0, 0.22, axial);
	float aft_rim = smoothstep(0.86, 1.0, axial);
	float aft_fade = 1.0 - smoothstep(0.95, 1.0, axial) * 0.35;

	float pulse = 0.5 + 0.5 * sin(TIME * 3.6 - axial * 9.5);
	vec3 base_cyan = vec3(0.10, 0.58, 1.0);
	vec3 rim_glow = vec3(0.40, 0.88, 1.0);
	vec3 col = mix(base_cyan, rim_glow, clamp(fresnel * 0.88 + aft_rim * 0.68 + bow_cap * 0.30, 0.0, 1.0));
	float alpha = (0.05 + 0.36 * fresnel + 0.28 * aft_rim + 0.06 * bow_cap + 0.03 * pulse) * aft_fade;

	if (graphics_tier > 1.5) {
		// High graphics: gossamer-transparent plasma veil so the enemy hull stays clearly visible,
		// accented with delicate hexagonal filaments & chromatic Fresnel rim sheen.
		vec2 hex_uv = vec2(UV.x * 16.0, axial * 8.0);
		float hex = hex_grid(hex_uv);
		float wave = pow(0.5 + 0.5 * sin(TIME * 5.2 - axial * 12.0 + cos(UV.x * TAU * 3.0) * 0.8), 3.0);
		vec3 high_tint = mix(vec3(0.26, 0.86, 1.0), vec3(0.64, 0.56, 1.0), fresnel * 0.50);
		col = mix(col, high_tint * 1.25, clamp(hex * 0.52 + wave * 0.28, 0.0, 1.0));
		col += vec3(0.48, 0.92, 1.0) * (aft_rim * 0.42 + fresnel * wave * 0.24);
		alpha = (0.016 + 0.14 * fresnel + 0.13 * aft_rim + 0.022 * bow_cap + hex * (0.028 + 0.045 * wave)) * aft_fade;
	}

	if (hit_flash > 0.001) {
		float flash_alpha = graphics_tier > 1.5 ? 0.14 : 0.22;
		float max_alpha = graphics_tier > 1.5 ? 0.48 : 0.82;
		col = mix(col, vec3(0.52, 0.93, 1.0) * 1.38, hit_flash * 0.72);
		alpha = clamp(alpha + hit_flash * (flash_alpha + 0.18 * fresnel), 0.0, max_alpha);
	}

	float cap_alpha = graphics_tier > 1.5 ? 0.34 : 0.86;
	ALBEDO = OUTPUT_IS_SRGB ? pow(max(col, vec3(0.0)), vec3(1.0 / 2.2)) : col;
	ALPHA = clamp(alpha, 0.0, hit_flash > 0.001 ? 0.82 : cap_alpha);
}
