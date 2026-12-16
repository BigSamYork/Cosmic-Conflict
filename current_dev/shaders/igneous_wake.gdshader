shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;
#include "palette.gdshaderinc"
#include "arrival_curve.gdshaderinc"
#include "plume.gdshaderinc"

uniform float phase = 0.0;
uniform bool basalt = false;
uniform float intensity = 1.0;
uniform float effect_opacity = 1.0;
varying flat vec4 packet;

void vertex() {
	// A fixed hot shoulder, freshly stripped gas and a cooling tail.
	float layer = UV2.x;
	float seed = UV2.y;
	float speed = basalt ? 1.92 : 1.37;
	float life = fract(-VERTEX.z + phase * speed * (0.81 + 0.21 * seed));
	float angle = seed * TAU + 0.31 * sin(seed * 24.31 + 7.17 * life);
	float radius = layer < 0.5 ? 0.774 : 0.42 + 0.46 * seed + 0.21 * life;
	float start = layer < 0.5 ? 0.018 : 0.019 + seed * 0.032;
	float length_scale = layer < 0.5 ? 0.091 : (layer < 1.5 ? 0.74 : 1.0);
	float t = start + length_scale * life;
	vec3 local = vec3(radius * cos(angle), radius * sin(angle), -t);
	local.xy += 0.23 * vec2(sin(8.2 * life + seed * 9.7), cos(5.31 * life - seed * 12.6)) * t;
	vec3 world = arrival_world_position((MODEL_MATRIX * vec4(local, 1.0)).xyz);
	vec3 center = (VIEW_MATRIX * vec4(world, 1.0)).xyz;
	vec2 tangent = -MODELVIEW_MATRIX[2].xy;
	vec2 forward = normalize(tangent + vec2(0.001, 0.0));
	vec2 across = vec2(forward.y, -forward.x);
	float width = length(MODEL_MATRIX[0].xyz);
	float spread = layer < 0.5 ? 0.362 : (layer < 1.5 ? 0.51 : 0.773);
	float extent = width * spread * (0.81 + 0.47 * seed) * (1.0 + t * 0.43);
	float stretch = length(tangent) * (layer < 0.5 ? 0.048 : 0.141);
	vec2 p = UV * 2.0 - 1.0;
	center.xy += p.x * across * extent + p.y * forward * (extent + stretch);
	float age = smoothstep(0.0, 0.083, life) * (1.0 - smoothstep(0.54, 1.0, life));
	float near_fade = smoothstep(0.24, max(2.73, 1.06 * extent), -center.z);
	packet = vec4(t, seed, layer, near_fade * age);
	POSITION = PROJECTION_MATRIX * vec4(center, 1.0);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float t = packet.x;
	float seed = packet.y;
	float layer = packet.z;
	vec2 density = plume(p, seed, t * 1.93 + 0.29 * phase);
	float grit = plume_noise(p * vec2(8.19, 5.51) + phase * vec2(1.13, -2.47));
	float heat = clamp(1.0 - 1.83 * t + 0.31 * (density.y - 0.46), 0.0, 1.0);
	float opacity = (layer < 0.5 ? 0.842 : 0.52) * (1.0 - 0.61 * t);
	if (layer > 1.5) {
		heat *= 0.341;
		opacity *= 0.53;
	}
	vec3 hot = basalt ? vec3(0.994, 0.496, 0.123) : vec3(1.0, 0.771, 0.379);
	vec3 cool = basalt ? vec3(0.423, 0.102, 0.069) : vec3(0.241, 0.426, 0.601);
	vec3 shade = mix(cool, hot, heat * heat);
	shade *= 0.71 + 0.42 * density.y + 0.14 * grit;
	ALBEDO = palette_to_output(shade);
	ALPHA = density.x * (0.71 + 0.61 * grit) * opacity * packet.w * intensity * effect_opacity;
}
