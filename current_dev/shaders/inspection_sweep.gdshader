shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_add, shadows_disabled;

void vertex() {
	VERTEX.x *= 0.045 + 0.955 * VERTEX.y;
}

void fragment() {
	float w = 1.0 - smoothstep(0.41, 0.5, abs(UV.x - 0.5));
	float at_lens = smoothstep(0.918, 1.0, UV.y);
	float at_surface = 1.0 - smoothstep(0.0, 0.011, UV.y);
	float air = (0.032 + 0.061 * UV.y) * (0.92 + 0.08 * cos(39.0 * UV.x));
	vec3 glow = vec3(0.09, 0.73, 0.58) + vec3(0.25, 0.18, 0.15) * at_lens;
	ALBEDO = OUTPUT_IS_SRGB ? pow(glow, vec3(1.0 / 2.2)) : glow;
	ALPHA = w * (air + 0.48 * at_surface + 0.22 * at_lens);
}
