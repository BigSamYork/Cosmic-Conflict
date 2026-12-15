shader_type spatial;
render_mode cull_disabled, ambient_light_disabled, specular_disabled;
#include "plume.gdshaderinc"

uniform bool volcanic = false;
uniform vec3 velocity = vec3(0.0, -1.0, 0.0);
uniform float intensity = 1.0;
uniform float shape_seed = 0.0;

void atmospheric_stone(vec3 local_point, vec3 radius, vec3 n, vec3 ore, float grain,
		float seam, float cavity, inout vec3 paint, inout vec3 glow, inout float rough) {
	float leading = max(0.0, dot(velocity, radius));
	float windward = max(0.0, dot(n, velocity));
	vec2 position = local_point.xz + vec2(0.351, -0.579) * local_point.y + shape_seed;
	float lens = plume_noise(position * 2.47);
	float vein = plume_noise(position * 5.13 + lens);
	float grit = clamp(0.713 * grain + 0.35 * vein, 0.0, 1.0);
	if (volcanic) {
		// Cooled stone remains dark between individual pockets of melt.
		float sheet = abs(vein * 0.418 + lens * 0.529 + ore.b * 0.256 - 0.552);
		float fracture = 1.0 - smoothstep(0.011, 0.05, sheet);
		float pocket = smoothstep(0.477, 0.72, lens + 0.19 * seam - 0.09 * grain);
		float melt = (fracture * 0.69 + seam * 0.61) * pocket;
		float heat = melt * (0.47 + 0.83 * grit) + 0.14 * windward * leading;
		vec3 hot = mix(vec3(0.74, 0.062, 0.004), vec3(1.28, 0.396, 0.048), grit);
		paint *= vec3(0.521, 0.453, 0.414);
		rough = 0.947 - 0.41 * melt;
		glow = hot * heat * intensity;
	} else {
		// Stagnation heating follows the direction of flight as the pitted
		// iron turns beneath it. Sheltered hollows stay much cooler.
		float front = smoothstep(0.581, 0.953, leading + (lens - 0.5) * 0.16);
		float heat = front * (0.23 + 0.47 * windward + 0.39 * grit) * (0.31 + 0.69 * cavity);
		vec3 metal = mix(vec3(0.016, 0.021, 0.027), vec3(0.241, 0.244, 0.23), grit);
		paint = mix(metal, vec3(0.198, 0.069, 0.029), smoothstep(0.59, 0.91, lens) * cavity);
		paint *= 0.44 + 0.59 * cavity;
		rough = 0.776 - 0.339 * ore.g;
		glow = mix(vec3(0.996, 0.201, 0.028), vec3(1.41, 0.711, 0.281), heat) * heat * intensity;
	}
}

#define ENTRY_HEAT
#include "regolith_surface.gdshaderinc"
