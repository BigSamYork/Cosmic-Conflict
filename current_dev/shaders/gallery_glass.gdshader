shader_type spatial;
render_mode blend_mix, cull_disabled, depth_draw_never, specular_schlick_ggx, shadows_disabled;

uniform float rib_spacing = 6.8;
varying vec3 point;

void vertex() {
	point = VERTEX;
}

void fragment() {
	// Reflect the darker interior at grazing incidence, with a narrow return
	// from the overhead lamps. Each chord seats on both flanges.
	vec3 n = normalize(NORMAL);
	float grazing = pow(1.0 - abs(dot(n, VIEW)), 4.0);
	vec3 r = mat3(INV_VIEW_MATRIX) * reflect(-VIEW, n);
	float casement = abs(fract(point.x / rib_spacing + 0.5) - 0.5) * rib_spacing;
	float seat = 1.0 - smoothstep(0.22, 0.32, casement);
	float strip = 1.0 - smoothstep(0.006, 0.014, abs(r.y - 0.25));
	ALBEDO = vec3(0.034, 0.081, 0.106);
	ROUGHNESS = 0.085 + seat * 0.24;
	SPECULAR = 0.23;
	EMISSION = vec3(0.021, 0.034, 0.046) + vec3(0.33, 0.26, 0.19) * strip;
	ALPHA = 0.047 + 0.365 * grazing + 0.26 * seat;
	if (OUTPUT_IS_SRGB) {
		ALBEDO = pow(ALBEDO, vec3(0.454545));
		EMISSION = pow(EMISSION, vec3(0.454545));
	}
}
