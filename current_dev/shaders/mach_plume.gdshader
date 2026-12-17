shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never;

uniform vec3 core_color : source_color = vec3(0.92, 0.99, 1.0);
uniform vec3 plume_color : source_color = vec3(0.18, 0.68, 1.0);
uniform vec3 diamond_color : source_color = vec3(1.0, 0.88, 0.66);
uniform float thrust : hint_range(0.0, 2.0) = 1.0;
uniform float flow = 0.0;
uniform bool resolve_cells = false;
#include "palette.gdshaderinc"

varying flat vec3 port;
varying flat vec3 axis;
varying flat float diameter;

void vertex() {
	port = MODELVIEW_MATRIX[3].xyz;
	axis = MODELVIEW_MATRIX[2].xyz;
	diameter = length(MODELVIEW_MATRIX[0].xyz);
}

// On a long jet, shade the projected compression cones through the core,
// not stripes around the outer mesh. Both faces sample the same shock front.
vec4 plasma(vec3 delta, vec3 view, float along, float edge) {
	vec3 dir = normalize(axis);
	vec3 cross_ray = cross(dir, view);
	float side = max(length(cross_ray), 0.001);
	float t = dot(delta, cross(view, cross_ray)) / (side * side * length(axis));
	float r = abs(dot(delta, cross_ray)) / (side * diameter * 0.53);
	float oblique = smoothstep(0.08, 0.38, side);
	t = clamp(mix(along, t, oblique), 0.0, 1.0);
	r = mix(1.0 - edge, r, oblique);
	float shimmer = sin(48.0 * t - flow * 13.0 + 6.0 * r);
	float cell = abs(fract(t * (4.0 + 0.8 * t) + 0.023 * sin(flow * 7.0)) - 0.5) * 2.0;
	float cone = cell + r * 1.55 + 0.046 * shimmer;
	float shock = (1.0 - smoothstep(0.32, 1.08, cone)) * exp(-1.15 * t);
	float core = exp(-r * r * 4.8 - t * 4.6);
	float shear = exp(-r * r * 2.1) * (0.94 + 0.06 * shimmer);
	float falloff = (1.0 - smoothstep(0.25, 1.0, t)) * smoothstep(0.0, 0.36, edge);
	vec3 color = plume_color * (0.8 + shear) + diamond_color * shock * 1.75 + core_color * core * 1.3;
	float density = (0.40 * shear + 0.76 * shock + 0.6 * core) * falloff * thrust;
	return vec4(color, clamp(density, 0.0, 1.0));
}

vec4 short_jet(float t, float a, float edge) {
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
	vec3 color = OUTPUT_IS_SRGB ? clamp(hdr_col * 0.72, vec3(0.0), vec3(1.0)) : hdr_col;
	return vec4(color, clamp(alpha, 0.0, 1.0) * (OUTPUT_IS_SRGB ? 0.88 : 0.95));
}

void fragment() {
	float t = clamp(UV.y, 0.0, 1.0);
	float edge = abs(dot(normalize(NORMAL), normalize(VIEW)));
	vec4 jet = resolve_cells ? plasma(VERTEX - port, VIEW, t, edge) : short_jet(t, UV.x * 6.283185, edge);
	ALBEDO = jet.rgb;
	ALPHA = jet.a;
}
