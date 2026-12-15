shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never, fog_disabled;
#include "energy_clip.gdshaderinc"

uniform int level;
uniform float width;
uniform float halo;
instance uniform vec2 exposure = vec2(0.0, 1.0);
varying vec3 px;
varying flat vec2 profile;

void vertex() {
	vec3 muzzle = MODELVIEW_MATRIX[3].xyz;
	vec3 target = muzzle - MODELVIEW_MATRIX[2].xyz;
	vec2 interval = visible_interval(muzzle, target, -0.30);
	vec4 start = PROJECTION_MATRIX * vec4(mix(muzzle, target, interval.x), 1.0);
	vec4 end = PROJECTION_MATRIX * vec4(mix(muzzle, target, interval.y), 1.0);
	vec2 path = (end.xy / max(end.w, 0.30) - start.xy / max(start.w, 0.30)) * VIEWPORT_SIZE * 0.5;
	float span = length(path);
	vec2 axis = span > 0.0001 ? path / span : vec2(1.0, 0.0);
	vec2 normal = vec2(-axis.y, axis.x);
	vec4 clip = mix(start, end, UV.x);

	// Extend the leading edge of a passing bolt for a round, luminous cap.
	float cap = level == 1 ? width * (2.35 + halo * 1.65) : 0.0;
	float along = mix(-cap, span, UV.x);
	float side = UV.y * width * (2.35 + halo * 1.65);
	clip.xy += (normal * side - axis * cap * (1.0 - UV.x)) * 2.0 * clip.w / VIEWPORT_SIZE;
	float visible = float(min(muzzle.z, target.z) < -0.30);
	POSITION = visible > 0.0 ? clip : vec4(0.0, 0.0, 0.0, 1.0);
	// Cancel perspective interpolation across both triangles. Taper and
	// fade in projected pixels so convergence works at point blank or range.
	px = vec3(along, side, 1.0) * clip.w;
	profile = vec2(max(span, 1.0), visible);
}

void fragment() {
	vec2 pos = px.xy / max(px.z, 0.01);
	float t = clamp(pos.x / profile.x, 0.0, 1.0);
	vec3 light;
	if (level == 0) {
		float radius = width * mix(1.38, 0.60, t);
		float d = pos.y / radius;
		float core = exp(-d * d * 1.08);
		float mist = exp(-d * d * 0.25);
		light = vec3(0.95, 0.59, 0.24) * core + vec3(1.0, 0.29, 0.055) * mist * 0.13 * halo;
		light *= 1.0 - smoothstep(0.83, 1.0, t);
	} else if (level == 1) {
		float radius = width * (1.38 - t * 0.78);
		float d2 = (pos.y * pos.y + min(pos.x, 0.0) * min(pos.x, 0.0)) / (radius * radius);
		float heat = 1.0 - smoothstep(0.50, 0.98, t);
		float core = exp(-d2 * 0.98);
		float bloom = exp(-d2 * 0.22);
		vec3 copper = vec3(1.0, 0.19, 0.037);
		light = mix(copper, vec3(1.54, 1.18, 0.82), heat * (0.53 + 0.47 * core)) * core;
		light += copper * bloom * halo * (0.16 + 0.11 * (1.0 - t));
		light *= 1.0 - smoothstep(0.53, 1.0, t);
	} else {
		float radius = width * mix(1.17, 0.60, t);
		float d = pos.y / radius;
		float core = exp(-d * d * 0.95);
		float blue = exp(-d * d * 0.17);
		light = vec3(1.08, 1.25, 1.50) * core + vec3(0.008, 0.085, 0.25) * blue * halo;
		light *= 1.0 - smoothstep(0.88, 1.0, t);
	}
	light *= exposure.y * profile.y;
	// Keep coloured plasma visible over a sunlit canopy. The opaque core
	// carries its own hue and only the surrounding gas scatters through.
	float energy = clamp(max(max(light.r, light.g), light.b), 0.0, 1.0);
	float outer = length(vec2(min(pos.x, 0.0), pos.y));
	float edge = 1.0 - smoothstep(0.58, 1.0, outer / (width * (2.35 + halo * 1.65)));
	vec3 emission = light / max(energy, 0.001);
	ALBEDO = OUTPUT_IS_SRGB ? pow(emission, vec3(1.0 / 2.2)) : emission;
	ALPHA = edge * (OUTPUT_IS_SRGB ? pow(energy, 1.0 / 2.2) : energy);
}
