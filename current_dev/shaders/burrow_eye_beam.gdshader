shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled;

#include "radiance.gdshaderinc"
uniform bool corona = false;
varying flat vec3 axis;
void vertex() {
	axis = normalize(MODELVIEW_MATRIX[1].xyz);
}

void fragment() {
	// Light at the cockpit fades out before the near plane can slice a
	// nearly head-on cylinder into a screen-sized polygon.
	float distance_fade = smoothstep(3.5, 14.0, -VERTEX.z);
	// The view angle collapses near the axis. Remove its axial component
	// before measuring the ray's distance from the channel centre.
	vec3 sight = VIEW - axis * dot(VIEW, axis);
	float center = max(dot(normalize(NORMAL), sight) / max(length(sight), 0.001), 0.0);
	float profile = center * center;
	float light = corona ? 0.31 * profile * profile : 1.28 * profile;
	float fade = smoothstep(0.0, 0.026, UV.y) * (1.0 - smoothstep(0.965, 1.0, UV.y));
	vec3 hue = corona ? vec3(1.0, 0.018, 0.006) : mix(vec3(1.0, 0.047, 0.012), vec3(1.0, 0.68, 0.43), profile * profile);
	ALBEDO = radiance(hue * light * distance_fade * fade);
	ALPHA = 1.0;
}
