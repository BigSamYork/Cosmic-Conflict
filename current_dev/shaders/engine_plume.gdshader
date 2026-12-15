shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never;

uniform vec3 core_color : source_color = vec3(0.82, 0.97, 1.0);
uniform vec3 plume_color : source_color = vec3(0.16, 0.68, 1.0);
uniform float thrust : hint_range(0.0, 2.0) = 1.0;

void fragment() {
	// UV.y: 0.0 at engine nozzle -> 1.0 at exhaust tail tip
	// UV.x: 0.0..1.0 around circumference (or across crossed ribbon)
	float axial = clamp(UV.y, 0.0, 1.0);
	vec3 n = normalize(NORMAL);
	vec3 v = normalize(VIEW);
	float edge_soft = pow(abs(dot(n, v)), 1.35);

	float taper = (1.0 - smoothstep(0.08, 1.0, axial));
	float nozzle_hot = 1.0 - smoothstep(0.0, 0.28, axial);
	// Supersonic Mach shock diamonds pulsing rapidly down the plasma stream
	float diamonds = pow(max(0.0, cos(axial * 26.0 - TIME * 38.0)), 4.0) * (1.0 - axial * 0.75);
	float flicker = 0.88 + 0.12 * sin(TIME * 47.0 + axial * 13.0);

	vec3 col = mix(plume_color, core_color * 1.45, clamp(nozzle_hot * 0.85 + diamonds * 0.65, 0.0, 1.0));
	float intensity = (taper * taper * 0.95 + nozzle_hot * 0.75 + diamonds * 0.48) * edge_soft * thrust * flicker;

	ALBEDO = (OUTPUT_IS_SRGB ? pow(max(col, vec3(0.0)), vec3(1.0 / 2.2)) : col) * intensity;
	ALPHA = clamp(intensity, 0.0, 1.0);
}
