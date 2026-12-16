shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;
#include "arrival_curve.gdshaderinc"
#include "palette.gdshaderinc"
#include "plume.gdshaderinc"

uniform float effect_opacity = 1.0;
uniform int medium;
uniform float elapsed = 0.0;
varying flat vec4 state;

void vertex() {
	vec4 data = INSTANCE_CUSTOM;
	float angle = data.x * TAU + 0.31;
	vec2 outward = vec2(cos(angle), sin(angle));
	float t = fract(elapsed * (0.681 + 0.345 * data.z) + data.y);
	float h = 4.0 * t * (1.0 - t) * (0.27 + 0.729 * data.w);
	float radius = medium == 2 ? 0.019 + t * (0.76 + 1.7 * data.z) : 0.346 + t * (1.13 + 2.63 * data.z);
	vec2 pos = outward * radius + vec2(0.38, 0.11) * t * t;
	vec3 point = vec3(pos.x, h, pos.y);
	vec3 world = arrival_world_position((MODEL_MATRIX * vec4(point, 1.0)).xyz);
	vec3 center = (VIEW_MATRIX * vec4(world, 1.0)).xyz;
	vec3 velocity = mat3(MODELVIEW_MATRIX) * vec3(outward.x * 3.46, 1.94 - t * 3.88, outward.y * 3.46);
	vec2 tangent = normalize(velocity.xy + vec2(0.0001));
	float width = 0.029 + 0.083 * data.z;
	vec2 p = UV * 2.0 - 1.0;
	float extension = width + 0.0053 * length(velocity.xy);
	center.xy += p.x * vec2(tangent.y, -tangent.x) * width + p.y * tangent * extension;
	float fade = smoothstep(0.0, 0.085, t) * (1.0 - smoothstep(0.61, 0.96, t));
	state = vec4(t, data.z, data.w, fade * smoothstep(0.45, 2.13, -center.z));
	POSITION = PROJECTION_MATRIX * vec4(center, 1.0);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float d = dot(p, p);
	float opacity = 1.0 - smoothstep(0.34, 0.89, d);
	vec3 color;
	if (medium == 2) {
		float light = max(0.0, 0.65 - 0.27 * p.y - 0.29 * p.x);
		color = mix(vec3(0.17, 0.287, 0.061), vec3(0.765, 0.851, 0.199), light);
		vec2 highlight = p + vec2(0.25, 0.33);
		color += vec3(0.45, 0.38, 0.62) * exp(-11.0 * dot(highlight, highlight));
	} else {
		float heat = clamp(1.0 - state.x * 0.89 - d * 0.311 + state.y * 0.13, 0.0, 1.0);
		color = mix(vec3(0.739, 0.101, 0.016), vec3(1.0, 0.748, 0.219), heat);
	}
	ALBEDO = palette_to_output(color);
	ALPHA = opacity * state.w * effect_opacity;
}
