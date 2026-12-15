shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never, shadows_disabled;

#include "arrival_curve.gdshaderinc"
uniform float effect_opacity = 1.0;

void vertex() {
	VERTEX = arrival_local_position(VERTEX, MODEL_MATRIX);
}

void fragment() {
	// Geometry follows the underlying triangles. UV carries distance
	// from the footing in units of each local support radius.
	vec2 a = abs(UV);
	float r = mix(length(a), max(a.x, a.y), UV2.y);
	float near_field = 1.0 - smoothstep(0.07, 0.47, r);
	float far_field = 1.0 - smoothstep(0.20, 1.0, r);
	float range = 1.0 - smoothstep(174.0, 305.0, length(VERTEX));
	float alpha = UV2.x * (0.33 * near_field + 0.67 * far_field) * range;
	alpha *= effect_opacity * (1.0 - arrival_curvature);
	if (alpha < 0.003) { discard; }
	ALBEDO = OUTPUT_IS_SRGB ? vec3(0.047, 0.051, 0.057) : vec3(0.0012, 0.0014, 0.0019);
	ALPHA = OUTPUT_IS_SRGB ? 1.0 - pow(1.0 - alpha, 1.0 / 2.2) : alpha;
}
