uniform sampler2D swatch : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D deposits_map : repeat_enable, filter_linear_mipmap_anisotropic;
uniform int surface_id = 0;
varying vec3 position_on_course;
varying vec3 course_normal;
global uniform float ground_time;
global uniform float ground_motion;

#include "ignis_ground.gdshaderinc"
#include "cryo_ground.gdshaderinc"
#include "vespera_ground.gdshaderinc"
#include "xylo_ground.gdshaderinc"
#include "kharon_ground.gdshaderinc"

vec3 terrain_swatch(vec2 uv) {
	vec3 sample_color = texture(swatch, uv).rgb;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	sample_color = pow(sample_color, vec3(2.2));
#endif
	return sample_color;
}

vec3 ground_color(vec3 p, vec3 eye, out vec3 glow, out float finish) {
	glow = vec3(0.0);
	finish = 0.86;
	vec3 slope = normalize(course_normal);
	float footprint = length(fwidth(p));
	float detail = 1.0 - smoothstep(0.11, 1.9, footprint);

	// Work in course metres across streamed boundaries. An independent
	// rotated projection outlives the small grains in the mip chain.
	vec4 deposit = texture(deposits_map, p.xz / 67.0 + p.y * vec2(0.003, -0.004));
	vec4 broad = texture(deposits_map, p.zx * vec2(-0.0043, 0.0061) + vec2(0.31, 0.07));
	float field = surface_id == 0 ? smoothstep(0.31, 0.76, broad.b) : broad.a;
	vec2 warp = (broad.gb - 0.5) * 0.052;
	float width = surface_id == 1 ? 37.0 : (surface_id == 0 ? 18.0 : 23.0);
	vec3 uv = p / width;
	vec2 rotated = mat2(vec2(0.873, 0.488), vec2(-0.488, 0.873)) * uv.xz;
	vec3 primary = terrain_swatch(uv.xz + warp);
	vec3 secondary = terrain_swatch(rotated * 0.428 + vec2(0.37, 0.81));
	float blend = mix(0.21, 0.66, smoothstep(0.1, 0.93, field));
	vec3 stone = mix(primary, secondary, mix(0.62, blend, detail));

	// Canyon walls and steep ice banks cannot use a top-down projection.
	// The low tier uses the same weights for the macro surface.
	vec3 weights = max(abs(slope) - 0.13, vec3(0.0));
	weights *= weights;
	weights *= weights;
	weights /= max(dot(weights, vec3(1.0)), 0.001);
	if (surface_id < 2 || (surface_id == 5 && graphics_tier > 0.5)) {
		vec3 wall = terrain_swatch(uv.zy + vec2(0.173, 0.84)) * weights.x
			+ terrain_swatch(uv.xy + vec2(0.304, 0.29)) * weights.z;
		stone = wall + stone * weights.y;
	}
	stone *= mix(vec3(0.86, 0.89, 0.94), vec3(1.08, 1.045, 0.98), field);
	if (surface_id == 0) {
		return ignis_ground(stone, p, eye, slope, weights, deposit, broad, detail, ground_time, ground_motion, glow, finish);
	} else if (surface_id == 1) {
		return cryo_ground(stone, p, eye, slope, weights, deposit, broad, detail, ground_time, ground_motion, finish);
	} else if (surface_id == 2) {
		return vespera_ground(stone, p, eye, slope, deposit, detail, ground_time, ground_motion, glow, finish);
	} else if (surface_id == 3) {
		return xylo_ground(stone, p, eye, slope, deposit, broad, detail, ground_time, ground_motion, finish);
	} else if (surface_id == 5) {
		return kharon_ground(stone, p, eye, slope, deposit, detail, ground_time, ground_motion, finish);
	}
	return stone;
}
