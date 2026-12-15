shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;
#include "arrival_curve.gdshaderinc"
#include "palette.gdshaderinc"
#include "plume.gdshaderinc"

uniform float effect_opacity = 1.0;
uniform int medium;
uniform float elapsed = 0.0;
varying flat vec2 seeds;
varying float near_fade;

void vertex() {
	vec4 data = INSTANCE_CUSTOM;
	bool acid = medium == 2;
	float h = UV.y;
	float t = elapsed * (1.97 + data.w * 0.66);
	float arc = data.x * TAU;
	float turn = arc + 0.131 * sin(h * 5.1 + data.w * 6.1 - t * 0.7) + 0.221 * h;
	vec2 radial = vec2(cos(turn), sin(turn));
	vec2 tangent = vec2(-radial.y, radial.x);
	float eddy = sin(h * 13.04 + data.z * 18.8 - t * 3.6) * sin(h * 8.2 - 0.67 * t);
	float spread = (0.24 + data.z * 0.77) * h * (1.28 + h) + eddy * 0.202 * h;
	float radius = acid ? 0.037 + spread * 0.84 : 0.31 + spread * 0.82;
	float width = (acid ? 0.244 : 0.269) * (1.0 + 0.68 * data.y) * (1.0 - 0.56 * h);
	width *= 1.0 + 0.31 * sin(h * 14.4 + t * 3.1 + arc) + 0.27 * eddy;
	float reach = INSTANCE_ID == 0 ? 1.0 : 0.623 + 0.313 * data.z + 0.056 * sin(t + arc);
	if (acid && INSTANCE_ID > 1) {
		reach = 0.342 + 0.571 * data.z + sin(t + arc) * 0.087;
	}
	vec2 pos = radial * radius + tangent * (UV.x * 2.0 - 1.0) * width;
	pos += h * h * vec2(0.74, 0.17);
	if (acid) {
		pos += tangent * h * (0.35 * eddy + 0.53 * (data.w - 0.5));
		h *= 1.32 - 0.32 * h;
	}
	VERTEX = arrival_local_position(vec3(pos.x, h * reach, pos.y), MODEL_MATRIX);
	vec3 eye = (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	near_fade = smoothstep(0.11, 1.41, -eye.z);
	seeds = data.zw;
}

void fragment() {
	float h = UV.y;
	vec2 p = vec2(UV.x * 1.89 + seeds.y * 7.1, h * 12.7 - elapsed * (11.6 + 3.7 * seeds.x));
	float turbulence = plume_noise(p);
	float grain = plume_noise(p * vec2(3.5, 4.1) + turbulence);
	float local = 0.61 * turbulence + 0.39 * grain;
	float d = abs(2.0 * UV.x - 1.0) + (0.49 - local) * h;
	float core = 1.0 - smoothstep(0.06, 0.919, d);
	float breakup = smoothstep(h * 0.66 - 0.19, h * 0.68 + 0.16, local);
	float opacity = (0.4 + 0.58 * core) * (1.0 - smoothstep(0.52, 1.0, d)) * breakup;
	opacity *= (1.0 - smoothstep(0.8, 1.0, h)) * smoothstep(0.0, 0.021, h);
	vec3 shade;
	if (medium == 2) {
		float surface = smoothstep(0.65, 0.82, grain) * 0.69 + exp(-50.0 * abs(d - 0.45)) * 0.42;
		shade = mix(vec3(0.127, 0.232, 0.034), vec3(0.681, 0.774, 0.128), local + 0.1);
		shade += vec3(0.421, 0.479, 0.322) * surface;
	} else {
		float heat = clamp(0.715 * (1.0 - h) + 0.436 * local + 0.29 * core - 0.204 * seeds.y - 0.096, 0.0, 1.0);
		shade = mix(vec3(0.519, 0.067, 0.021), vec3(0.988, 0.352, 0.048), smoothstep(0.0, 0.44, heat));
		shade = mix(shade, vec3(1.0, 0.84, 0.46), smoothstep(0.35, 1.0, heat));
	}
	ALBEDO = palette_to_output(shade);
	ALPHA = opacity * near_fade * effect_opacity;
}
