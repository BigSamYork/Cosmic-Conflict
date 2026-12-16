shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
#include "plume.gdshaderinc"

// Two opposed relief valves release cold vapour. Small droplets cool
// quickly, slow down and begin to settle before they reach the centre.
uniform float elapsed;
varying flat vec3 puff;

void vertex() {
	vec4 data = INSTANCE_CUSTOM;
	float t = fract(elapsed * (0.81 + data.a * 0.27) + data.g);
	float release = 1.0 - exp(-2.5 * t);
	float drift = sin(3.41 * t + data.b * TAU);
	vec3 offset = vec3(-data.r * (1.08 + data.b * 0.39) * release,
		release * (0.52 + 0.21 * drift) - 0.88 * t * t, 0.33 * t + 0.23 * drift * t);
	vec3 center = (MODELVIEW_MATRIX * vec4(offset, 1.0)).xyz;
	float size = 0.12 + 0.39 * t + 0.23 * release * data.a;
	vec2 p = UV * 2.0 - 1.0;
	center.xy += vec2(p.x * (1.34 - t * 0.31), p.y) * size;
	float opacity = smoothstep(0.0, 0.044, t) * (1.0 - smoothstep(0.21, 1.0, t));
	opacity *= smoothstep(0.8, 3.1, -center.z);
	puff = vec3(t, data.b, opacity);
	if (opacity <= 0.001) {
		center = vec3(0.0, 0.0, -1.0);
	}
	POSITION = PROJECTION_MATRIX * vec4(center, 1.0);
}

void fragment() {
	vec2 cloud = plume(UV * 2.0 - 1.0, puff.y, puff.x * 1.18);
	vec3 color = mix(vec3(0.104, 0.148, 0.182), vec3(0.54, 0.71, 0.78), cloud.y);
	color += vec3(0.036, 0.36, 0.19) * exp(-puff.x * 6.0);
	ALBEDO = OUTPUT_IS_SRGB ? pow(color, vec3(1.0 / 2.2)) : color;
	ALPHA = cloud.x * puff.z * 0.35;
}
