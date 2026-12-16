shader_type spatial;
render_mode cull_disabled, ambient_light_disabled, depth_draw_always;

uniform sampler2D scene_color : hint_screen_texture, repeat_disable, filter_linear;
uniform sampler2D scene_depth : hint_depth_texture, repeat_disable, filter_nearest;

// Keep the 12/24 depth tap budget. Hits that barely overlap the depth
// slab, or have little screen area left to sample, fade back to the sky.
vec4 reflected_structure(vec3 surface, vec3 ray, mat4 projection, mat4 inverse_projection,
		float tier, float roughness) {
	float travel = 0.55;
	int steps = tier > 1.5 ? 24 : 12;
	float ratio = tier > 1.5 ? 1.21 : 1.34;
	float limit = tier > 1.5 ? 280.0 : 128.0;
	for (int i = 0; i < 24; i++) {
		if (i >= steps) { break; }
		travel = travel * ratio + 0.65;
		vec3 point = surface + ray * travel;
		vec4 clip = projection * vec4(point, 1.0);
		if (clip.w <= 0.001) { break; }
		vec2 uv = clip.xy / clip.w * 0.5 + 0.5;
		vec2 border = min(uv, 1.0 - uv);
		float clearance = min(border.x, border.y);
		if (clearance <= 0.002) { break; }
		float depth = textureLod(scene_depth, uv, 0.0).r;
		if (depth <= 0.000001) { continue; }
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
		depth = depth * 2.0 - 1.0;
#endif
		vec4 hit = inverse_projection * vec4(uv * 2.0 - 1.0, depth, 1.0);
		if (abs(hit.w) < 0.000001) { continue; }
		float separation = hit.z / hit.w - point.z;
		float thickness = 0.48 + travel * 0.23;
		if (separation >= 0.0 && separation < thickness) {
			float weight = smoothstep(0.004, 0.086 + 0.07 * roughness, clearance);
			weight *= 1.0 - smoothstep(0.42, 1.0, separation / thickness);
			weight *= 1.0 - smoothstep(limit * 0.44, limit, travel);
			vec2 offsets = vec2(0.6, 1.0) * roughness * (2.2 + 0.047 * travel) / vec2(textureSize(scene_color, 0));
			vec3 image = textureLod(scene_color, uv, 0.0).rgb * 0.46;
			image += textureLod(scene_color, uv + offsets, 0.0).rgb * 0.27;
			image += textureLod(scene_color, uv - offsets, 0.0).rgb * 0.27;
			return vec4(image, weight);
		}
	}
	return vec4(0.0);
}

#define RIG_REFLECTION
#include "storm_water_surface.gdshaderinc"
