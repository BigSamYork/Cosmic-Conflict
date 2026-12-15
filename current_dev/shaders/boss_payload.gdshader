shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled;
#include "palette.gdshaderinc"

uniform vec4 hue;
uniform int spectrum;
instance uniform float phase = 0.0;
varying vec3 local;

float grain(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yzx + 33.33);
	return fract((p.x + p.y) * p.z);
}

float mottling(vec3 p) {
	vec3 cell = floor(p);
	vec3 w = fract(p);
	w = w * w * (3.0 - 2.0 * w);
	float a = mix(grain(cell), grain(cell + vec3(1,0,0)), w.x);
	float b = mix(grain(cell + vec3(0,1,0)), grain(cell + vec3(1,1,0)), w.x);
	float c = mix(grain(cell + vec3(0,0,1)), grain(cell + vec3(1,0,1)), w.x);
	float d = mix(grain(cell + vec3(0,1,1)), grain(cell + vec3(1,1,1)), w.x);
	return mix(mix(a, b, w.y), mix(c, d, w.y), w.z);
}

void vertex() {
	local = VERTEX;
}

void fragment() {
	vec3 n = normalize(NORMAL);
	vec3 plane = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
	plane *= dot(plane, n) > 0.0 ? 1.0 : -1.0;
	float facet = spectrum == 1 || spectrum == 2 ? 0.96 : (spectrum == 0 ? 0.65 : 0.17);
	n = normalize(mix(n, plane, facet));
	vec3 key = mat3(VIEW_MATRIX) * normalize(vec3(-0.47, 0.76, 0.39));
	float lit = max(dot(n, key), 0.0);
	float rim = pow(1.0 - clamp(dot(n, VIEW), 0.0, 1.0), 2.3);
	float glint = pow(max(dot(n, normalize(VIEW + key)), 0.0), 52.0);
	float crust = mottling(local * 5.2) * 0.70 + mottling(local * 15.6) * 0.30;
	float fold = abs(crust - 0.53);
	float vein = 1.0 - smoothstep(0.014, 0.046 + 0.20 * fwidth(crust), fold);
	float surface = 0.13 + lit * 0.75;
	vec3 reflected = mat3(INV_VIEW_MATRIX) * reflect(-VIEW, n);
	float horizon = exp(-abs(reflected.y + 0.16) * 15.0);
	float streak = exp(-abs(reflected.x + reflected.y * 0.38 - 0.46) * 48.0);
	streak *= smoothstep(-0.35, 0.44, reflected.y);
	float tip = smoothstep(0.51, 0.99, -local.z);
	float beat = 0.84 + 0.16 * sin(phase * 6.1 + local.z * 2.0);
	vec3 light;
	if (spectrum == 0) {
		// Broken oxidized crust over incandescent slag.
		float faults = abs(dot(local, vec3(0.77, 0.42, -0.32)) + 0.21 * crust);
		float split = abs(dot(local, vec3(-0.46, 0.32, 0.83)) - 0.32 * crust);
		float cracks = 1.0 - smoothstep(0.0, 0.046, min(faults, split));
		float lava = smoothstep(0.47, 0.71, crust + 0.18 * tip);
		float hot = (0.53 * cracks + 0.78 * lava + 0.21 * rim + 0.24 * tip) * beat;
		light = vec3(0.095, 0.034, 0.016) * surface * (0.63 + crust);
		light += vec3(1.65, 0.24, 0.019) * hot + vec3(0.92, 0.70, 0.25) * hot * hot * hot;
	} else if (spectrum == 1) {
		// Dense blue ice under a chipped, light-catching outer rind.
		float frost = smoothstep(0.54, 0.81, crust + 0.24 * rim);
		light = vec3(0.05, 0.26, 0.46) * (0.26 + surface + 0.33 * crust);
		light += hue.rgb * (0.56 * rim + 0.16 * vein + 0.22 * tip);
		light += vec3(0.71, 0.91, 1.0) * (0.44 * frost + glint + 0.43 * streak + 0.1 * horizon);
	} else if (spectrum == 2) {
		// The prism faces reflect different parts of a cool, dark environment.
		light = vec3(0.031, 0.026, 0.076) + hue.rgb * (rim + 0.23 * surface + 0.29 * tip);
		light += vec3(0.39, 0.54, 0.91) * (0.75 * horizon + glint + 0.14 * vein * rim);
	} else if (spectrum == 3) {
		float membrane = 0.26 + 0.74 * crust;
		float fluid = mottling(local * vec3(3.0, 3.0, 4.3) - vec3(0.0, 0.0, phase * 0.8));
		light = vec3(0.079, 0.10, 0.012) * membrane;
		light += hue.rgb * membrane * (0.35 * surface + rim * 0.85 + fluid * 0.33);
		light *= 1.0 - vein * 0.33;
		light *= 0.58 + 0.42 * smoothstep(0.26, 0.82, fluid);
		light += vec3(0.85, 0.93, 0.69) * (1.1 * glint + 0.1 * tip + 0.25 * streak + 0.075 * horizon);
	} else if (spectrum == 4) {
		float ripples = mottling(local * vec3(9.0, 9.0, 4.0) - vec3(0, 0, phase * 2.4));
		light = vec3(0.005, 0.023, 0.044) * (0.9 + surface);
		light += hue.rgb * (0.15 * tip + 0.36 * rim + ripples * (0.11 + rim));
		light += vec3(0.66, 0.92, 1.0) * (glint + 0.61 * streak + 0.13 * horizon + smoothstep(0.68, 0.93, ripples) * beat * rim);
	} else {
		float shoulder = exp(-abs(local.z + 0.375) * 16.0);
		float wear = 0.53 + 0.54 * crust;
		float groove = smoothstep(0.19, 0.9, cos(local.z * 25.0 - 0.43)) * step(0.0, local.z);
		light = mix(vec3(0.21, 0.22, 0.23), vec3(0.29, 0.17, 0.088), shoulder + tip) * surface * wear;
		light += vec3(0.63, 0.64, 0.67) * (glint + 0.15 * rim + 0.27 * horizon + 0.46 * streak) * wear;
		light *= 1.0 - 0.53 * groove;
		light += hue.rgb * (0.48 * shoulder + 0.71 * tip * tip) * wear;
	}
	light = highlight_rolloff(light);
	ALBEDO = OUTPUT_IS_SRGB ? pow(light, vec3(1.0 / 2.2)) : light;
}
