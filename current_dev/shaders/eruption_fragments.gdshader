shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;
#include "arrival_curve.gdshaderinc"
#include "palette.gdshaderinc"
#include "eruption_drift.gdshaderinc"

varying vec3 facing;
varying flat vec3 state;

void vertex() {
	vec4 data = INSTANCE_CUSTOM;
	vec4 drift = eruption_drift(data);
	bool frost = medium == 1;
	float t = drift.w;
	float member = mod(float(INSTANCE_ID), 3.0);
	float angle = data.w * 10.1 + member * 2.07 + t * (frost ? 7.82 : 4.33);
	float pitch = sin(11.12 * data.z + t * 5.11) * (0.33 + 1.47 * t);
	float c = cos(angle);
	float s = sin(angle);
	float a = cos(pitch);
	float b = sin(pitch);
	mat3 tumble = mat3(vec3(c, 0.0, -s), vec3(s * b, a, c * b), vec3(s * a, -b, c * a));
	float size = 0.376 + 1.24 * fract(data.z + 0.371 * member);
	vec3 extent = size * vec3(0.65 + data.y, 0.73 + 0.61 * data.w, 1.0);
	vec3 part = tumble * (VERTEX * extent);
	if (frost) {
		drift.xz += vec2(s, c) * (0.18 + t * 0.36);
	} else {
		part += vec3(c, 0.47 * sin(member * 5.13), -s) * (0.43 + 0.53 * data.x);
	}
	part.y /= max(1.0, length(MODEL_MATRIX[1].xyz));
	VERTEX = arrival_local_position(drift.xyz + part, MODEL_MATRIX);
	mat3 axes = mat3(normalize(MODEL_MATRIX[0].xyz), normalize(MODEL_MATRIX[1].xyz), normalize(MODEL_MATRIX[2].xyz));
	facing = axes * tumble * (NORMAL / extent);
	float depth = -(MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).z;
	float fade = smoothstep(0.028, 0.091, t) * (1.0 - smoothstep(0.79, 1.0, t));
	state = vec3(data.w, size, fade * smoothstep(0.34, 1.95, depth));
}

void fragment() {
	vec3 normal = normalize(facing);
	vec3 sun = normalize(vec3(0.37, 0.86, 0.41));
	vec3 eye = mat3(INV_VIEW_MATRIX) * VIEW;
	float edge = pow(1.0 - abs(dot(normal, eye)), 2.71);
	float light = 0.45 + 0.54 * dot(normal, sun);
	vec3 shade;
	float opacity;
	if (medium == 1) {
		float glint = pow(max(0.0, dot(normal, normalize(sun + eye))), 24.0);
		shade = mix(vec3(0.099, 0.288, 0.481), vec3(0.76, 0.951, 0.981), light);
		shade += vec3(0.269, 0.331, 0.349) * (edge + glint);
		opacity = 0.63 + 0.18 * edge;
	} else {
		float back = max(0.0, dot(-sun, eye));
		shade = mix(vec3(0.311, 0.139, 0.073), vec3(0.878, 0.568, 0.216), max(light, 0.0));
		shade += vec3(0.47, 0.398, 0.155) * (edge + back * state.x);
		opacity = 0.71 + 0.13 * edge;
	}
	ALBEDO = palette_to_output(shade);
	ALPHA = opacity * state.z * effect_opacity;
}
