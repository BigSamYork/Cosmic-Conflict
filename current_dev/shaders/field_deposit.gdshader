shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;
#include "arrival_curve.gdshaderinc"
#include "palette.gdshaderinc"
#include "plume.gdshaderinc"

uniform float effect_opacity = 1.0;
uniform float strength = 1.0;
uniform float proximity = 0.0;
uniform int kind;
uniform vec3 pores[5];
varying vec2 ground;

void vertex() {
	ground = VERTEX.xz;
	VERTEX = arrival_local_position(VERTEX, MODEL_MATRIX);
}

void fragment() {
	float n = plume_noise(ground * 2.93);
	float grit = plume_noise(ground * 12.71 + n);
	bool impact = kind >= 4;
	vec3 color;
	float alpha;
	if (UV.y > 1.5) {
		float d = UV.x + (n - 0.5) * 0.13;
		float stain = 1.0 - smoothstep(0.72, 1.023, d);
		if (impact) {
			color = kind == 4 ? vec3(0.106, 0.186, 0.254) : vec3(0.175, 0.089, 0.056);
			float penumbra = mix(0.521, 0.127, proximity);
			float shape = UV.y - 2.0 + 0.129 * (grit - 0.5);
			float umbra = 1.0 - smoothstep(0.91 - penumbra, 1.0 + penumbra, shape);
			float disturbance = 0.18 * (0.59 + 0.47 * n + 0.49 * grit);
			alpha = stain * (disturbance + umbra * (0.376 + 0.329 * proximity));
		} else {
			if (kind == 1) {
				color = mix(vec3(0.083, 0.20, 0.27), vec3(0.69, 0.84, 0.90), grit);
			} else if (kind == 2) {
				color = mix(vec3(0.103, 0.147, 0.047), vec3(0.56, 0.58, 0.144), grit * n);
			} else {
				color = mix(vec3(0.139, 0.073, 0.086), vec3(0.344, 0.218, 0.11), n);
			}
			alpha = stain * (0.57 + 0.36 * n);
			if (kind == 1) {
				alpha *= 0.39 + 0.393 * strength;
			} else {
				float closest = 9.0;
				for (int i = 0; i < 5; i++) {
					closest = min(closest, length(ground - pores[i].xz));
				}
				float shade = 1.0 - smoothstep(0.481, 1.358, closest + 0.327 * (grit - 0.5));
				color *= (0.916 + 0.084 * strength) * (1.0 - 0.69 * shade);
				alpha = mix(alpha * 0.85, 0.962, shade);
			}
		}
	} else {
		if (strength < 0.006 && !impact) {
			discard;
		}
		float radius = max(0.0, abs(UV.x) - 0.024);
		float fracture = abs(UV.x + (n - 0.5) * 0.34 + (grit - 0.5) * 0.13);
		float aa = min(0.25, fwidth(UV.x));
		float width = impact ? 0.36 : 0.045 + n * 0.095;
		float core = 1.0 - smoothstep(width, width + aa + 0.065, impact ? radius : fracture);
		float glow = exp(-radius * 3.5) * (0.48 + grit * 0.57);
		vec3 light = vec3(1.0, 0.622, 0.168);
		vec3 soil = vec3(0.148, 0.068, 0.052);
		if (impact) {
			light = kind == 4 ? vec3(0.983, 0.47, 0.076) : vec3(1.0, 0.763, 0.19);
			soil = kind == 4 ? vec3(0.058, 0.099, 0.142) : vec3(0.187, 0.073, 0.021);
		}
		if (kind == 1) {
			light = vec3(0.592, 0.915, 1.0);
			soil = vec3(0.065, 0.207, 0.331);
		} else if (kind == 2) {
			light = vec3(0.852, 0.951, 0.183);
			soil = vec3(0.216, 0.286, 0.063);
		} else if (kind == 3) {
			light = vec3(1.0, 0.649, 0.199);
			soil = vec3(0.321, 0.109, 0.042);
		}
		float boundary = smoothstep(0.0, impact ? 0.097 : 0.035 + 0.21 * (1.0 - grit), min(UV.y, 1.0 - UV.y));
		color = mix(soil, light, core * 0.70 + glow * 0.37) * strength;
		if (kind == 0) {
			color *= vec3(1.0, 0.86, 0.68) * (0.79 + 0.31 * n);
		}
		float radius_noise = impact ? radius * 0.893 : min(1.0, radius * (0.87 + n * 0.394));
		alpha = boundary * (1.0 - smoothstep(0.17, 1.0, radius_noise)) * (0.563 + 0.437 * core);
	}
	ALBEDO = palette_to_output(max(color, vec3(0.0)));
	ALPHA = alpha * effect_opacity;
}
