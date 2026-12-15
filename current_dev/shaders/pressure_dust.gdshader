shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled;
#include "plume.gdshaderinc"

instance uniform float elapsed = 0.0;
instance uniform bool hot = false;
varying flat vec2 state;

void vertex() {
	vec4 data = INSTANCE_CUSTOM;
	float seed = data.w;
	vec3 position = data.xyz * (0.69 + 0.18 * seed);
	vec3 center = (MODELVIEW_MATRIX * vec4(position, 1.0)).xyz;
	float radius = length(MODELVIEW_MATRIX[0].xyz);
	float size = radius * (0.11 + 0.12 * seed + elapsed * 0.12);
	vec2 p = UV * 2.0 - 1.0;
	vec2 outwards = normalize((mat3(MODELVIEW_MATRIX) * position).xy + vec2(0.0001));
	center.xy += (vec2(-outwards.y, outwards.x) * p.x + 0.65 * outwards * p.y) * size;
	float opacity = smoothstep(0.0, 0.063, elapsed) * (1.0 - smoothstep(0.2, 0.98, elapsed));
	opacity *= smoothstep(0.0, max(0.7, size * 2.1), -center.z);
	state = vec2(seed, opacity);
	POSITION = PROJECTION_MATRIX * vec4(center, 1.0);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	vec2 cloud = plume(p, state.x, elapsed);
	vec3 shade = hot ? vec3(0.061, 0.040, 0.028) : vec3(0.068, 0.062, 0.084);
	vec3 lit = hot ? vec3(0.60, 0.43, 0.31) : vec3(0.41, 0.34, 0.47);
	vec3 color = mix(shade, lit, cloud.y);
	if (hot) {
		vec3 cold = mix(vec3(0.029, 0.039, 0.061), vec3(0.24, 0.34, 0.46), cloud.y);
		color = mix(color, cold, smoothstep(0.19, 0.76, elapsed) * 0.92);
	}
	vec3 flash = hot ? vec3(1.0, 0.42, 0.12) : vec3(0.58, 0.23, 0.86);
	color += flash * exp(-elapsed * 5.0) * (1.0 - p.y) * (0.7 + 0.6 * state.x);
	ALBEDO = OUTPUT_IS_SRGB ? pow(color, vec3(1.0 / 2.2)) : color;
	ALPHA = cloud.x * state.y * (hot ? 0.36 : 0.57);
}
