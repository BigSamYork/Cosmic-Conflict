shader_type spatial;
render_mode unshaded, cull_disabled, blend_add, depth_draw_never;
#include "sea_swell.gdshaderinc"

uniform sampler2D ripples : repeat_enable, filter_linear_mipmap;
uniform vec2 site;
uniform bool at_sea;
uniform float charge = 0.0;
uniform bool quiet = false;

void vertex() {
	if (at_sea) {
		// Hold the warning footprint over the forecast point while the
		// surface below it rides the same five waves as the vessel.
		vec3 gradient;
		vec2 course = site + VERTEX.xz;
		float edge = 1.0 - smoothstep(218.0, 288.0, abs(course.x));
		VERTEX.y += sea_swell(course, gradient).y * edge;
	}
}

void fragment() {
	vec2 p = (UV - 0.5) * 2.62;
	float distance_to_site = length(p);
	if (distance_to_site > 1.28) { discard; }
	float t = quiet ? 0.0 : charge;
	vec4 ripple = texture(ripples, p * 0.23 - vec2(0.11, 0.07) * t);
	vec4 vapor = texture(ripples, p * 0.47 + ripple.rg * 0.024 - vec2(0.04, 0.21) * t);
	float edge = distance_to_site + 0.27 * (ripple.a - 0.5) + 0.095 * (vapor.g - 0.5);
	float arc = smoothstep(0.19, 0.74, 0.74 * ripple.b + 0.50 * vapor.a);
	float ring = (1.0 - smoothstep(0.004, 0.136, abs(edge - 0.948))) * (0.095 + 0.905 * arc);
	float gust = smoothstep(0.29, 0.72, 0.47 * vapor.g + 0.44 * ripple.b + 0.26 * vapor.b);
	float veil = (1.0 - smoothstep(0.06, 1.16, distance_to_site)) * (0.24 + 0.78 * gust);
	float intensity = (0.81 * ring + 0.68 * veil) * (0.71 + 0.44 * charge);
	vec3 discharge = mix(vec3(1.0, 0.36, 0.054), vec3(1.0, 0.81, 0.48), vapor.b * charge);
	ALBEDO = discharge;
	ALPHA = clamp(intensity, 0.0, 1.0);
}
