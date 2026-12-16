shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never;

uniform vec3 core_color : source_color = vec3(0.92, 0.99, 1.0);
uniform vec3 plume_color : source_color = vec3(0.18, 0.68, 1.0);
uniform vec3 diamond_color : source_color = vec3(1.0, 0.88, 0.66);
uniform float thrust : hint_range(0.0, 2.0) = 1.0;
uniform float flow = 0.0;
#include "palette.gdshaderinc"

void fragment() {
	float t = clamp(UV.y, 0.0, 1.0);
	float a = UV.x * 6.283185;
	float edge = abs(dot(normalize(NORMAL), normalize(VIEW)));
	float radial_core = mix(0.34, 1.0, pow(smoothstep(0.04, 0.96, edge), 1.35 + 1.8 * t));
	float shear = sin(a * 4.0 + 18.0 * t - flow * 4.2) * 0.035 * t;
	float envelope = 1.0 - smoothstep(0.06, 0.98, t + shear);

	// Repeating supersonic Prandtl-Meyer Mach shock diamonds along the jet axis!
	float wave = cos((31.4 + 3.0 * t) * t - flow * 10.5);
	float diamond_axial = pow(max(0.0, wave), 5.0) * exp(-1.65 * t);
	float diamond_core = diamond_axial * mix(0.45, 1.0, pow(edge, 2.2));
	float nozzle_throat = exp(-6.2 * t) * mix(0.55, 1.0, pow(edge, 1.2));

	vec3 col = plume_color * (0.65 + 0.95 * radial_core);
	col = mix(col, core_color * 1.45, clamp(nozzle_throat + diamond_core * 0.92, 0.0, 1.0));
	col += diamond_color * diamond_core * 2.15;
	float alpha = thrust * radial_core * envelope * (0.46 + 0.95 * nozzle_throat + 1.35 * diamond_axial);
	vec3 hdr_col = col * (1.55 + 0.85 * diamond_core);
	ALBEDO = OUTPUT_IS_SRGB ? clamp(hdr_col * 0.72, vec3(0.0), vec3(1.0)) : hdr_col;
	ALPHA = clamp(alpha, 0.0, 1.0) * (OUTPUT_IS_SRGB ? 0.88 : 0.95);
}
