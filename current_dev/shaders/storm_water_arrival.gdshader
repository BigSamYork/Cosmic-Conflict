shader_type spatial;
render_mode cull_disabled, ambient_light_disabled, depth_prepass_alpha;
#define ARRIVAL_FADE
uniform float effect_opacity = 1.0;

// Suppress subpixel white water until the stronger underlying value has
// reached the level-flight material. All detail is restored before handoff.
float arriving_detail(float coverage, float curvature) {
	return smoothstep(0.34, 0.99, coverage) * (1.0 - 0.78 * curvature);
}
#include "storm_water_surface.gdshaderinc"
