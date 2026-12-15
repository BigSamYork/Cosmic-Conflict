#include "arrival_curve.gdshaderinc"

uniform float effect_opacity = 1.0;

// Keep the original instancing data, surface finishes and motion for props
// on the approach. Collapse triangles outside the atmosphere, then uncover
// them behind the cloud instead of changing their pigments at the handoff.
vec3 arrival_detail(vec3 point, mat4 model) {
	if (effect_opacity <= 0.0) {
		return vec3(0.0);
	}
	return arrival_local_position(point, model);
}

void detail_haze(float distance_m, inout vec3 diffuse, inout vec3 glow, inout float specular) {
	if (arrival_curvature > 0.0) {
		float amount = arrival_mist(distance_m, effect_opacity);
		diffuse *= 1.0 - amount;
		specular *= 1.0 - amount;
		glow = mix(glow, arrival_scatter(sector_ambient), amount);
	}
}
