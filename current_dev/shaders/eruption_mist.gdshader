shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;
#include "arrival_curve.gdshaderinc"
#include "palette.gdshaderinc"
#include "plume.gdshaderinc"
#include "eruption_drift.gdshaderinc"

varying flat vec4 state;

void vertex() {
	vec4 data = INSTANCE_CUSTOM;
	vec4 drift = eruption_drift(data);
	bool frost = medium == 1;
	vec3 world = arrival_world_position((MODEL_MATRIX * vec4(drift.xyz, 1.0)).xyz);
	vec3 eye = (VIEW_MATRIX * vec4(world, 1.0)).xyz;
	float extent = (frost ? 0.87 : 1.4) + data.z * 0.73 + drift.w * (frost ? 1.42 : 1.91);
	vec2 p = UV * 2.0 - 1.0;
	float lean = sin(data.w * 6.1 + drift.w * 2.18) * 0.26;
	eye.xy += vec2(p.x + p.y * lean, -p.y * (frost ? 1.74 : 1.24)) * extent;
	float birth = smoothstep(0.0, 0.103, drift.w);
	float death = 1.0 - smoothstep(0.64, 1.034, drift.w);
	state = vec4(data.x, data.z, drift.w, birth * death * smoothstep(0.54, 3.89, -eye.z));
	POSITION = PROJECTION_MATRIX * vec4(eye, 1.0);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	vec2 cloud = plume(p, state.x, state.z * 1.57);
	vec3 shade;
	float opacity;
	if (medium == 1) {
		float powder = smoothstep(0.13, 0.84, cloud.y + state.y * 0.19);
		shade = mix(vec3(0.193, 0.366, 0.553), vec3(0.829, 0.947, 0.998), powder);
		opacity = cloud.x * (0.766 - 0.22 * state.z);
	} else {
		float dust = plume_noise(p * 36.7 + state.x * 21.6);
		float light = smoothstep(0.19, 0.89, cloud.y + 0.29 * dust - state.z * 0.06);
		shade = mix(vec3(0.36, 0.198, 0.106), vec3(0.992, 0.769, 0.278), light);
		opacity = cloud.x * (0.248 + dust * 0.229);
	}
	ALBEDO = palette_to_output(shade);
	ALPHA = opacity * state.w * effect_opacity;
}
