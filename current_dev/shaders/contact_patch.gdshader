shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never, shadows_disabled;

uniform float density : hint_range(0.0, 1.0) = 0.56;

void fragment() {
	vec2 local = UV * 2.0 - 1.0;
	float r2 = dot(local, local);
	float near_field = 1.0 - smoothstep(0.0, 0.36, r2);
	float falloff = (1.0 - smoothstep(0.035, 1.0, r2));
	ALBEDO = vec3(0.006, 0.009, 0.014);
	ALPHA = density * (0.38 * near_field + 0.62 * falloff * falloff);
}
