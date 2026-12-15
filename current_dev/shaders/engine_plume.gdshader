shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never;

uniform vec3 core_color : source_color = vec3(0.82, 0.97, 1.0);
uniform vec3 plume_color : source_color = vec3(0.16, 0.68, 1.0);
uniform float thrust : hint_range(0.0, 2.0) = 1.0;

uniform float flow = 0.0;
#include "palette.gdshaderinc"

void fragment() {
	float t = clamp(UV.y, 0.0, 1.0);
	float a = UV.x * 6.283185;
	float shear = sin(a * 3.0 + 17.0 * t - flow * 2.4)
		+ 0.52 * sin(a * 7.0 - 29.0 * t + flow * 3.7);
	float edge = abs(dot(normalize(NORMAL), normalize(VIEW)));
	float falloff = pow(smoothstep(0.065, 1.0, edge), 1.48 + 3.3 * t);
	float loss = smoothstep(0.03, 0.985, t + shear * 0.055 * t);
	float cells = 0.52 + 0.48 * cos((16.0 + 6.0 * t) * t - flow * 2.1 + 0.56 * shear);
	float heat = exp(-4.12 * t) * (0.66 + 0.34 * cells);
	vec3 radiance = mix(plume_color, core_color, heat * (0.68 + 0.29 * edge));
	if (OUTPUT_IS_SRGB) { radiance = pow(radiance, vec3(2.2)); }
	float strength = thrust * falloff * (1.0 - loss) * (0.086 + 0.7 * heat + 0.09 * cells + 0.075 * shear * t);
	vec3 color = highlight_rolloff(radiance * 1.08);
	ALBEDO = OUTPUT_IS_SRGB ? pow(color, vec3(1.0 / 2.2)) : color;
	ALPHA = clamp(strength, 0.0, 1.0) * (OUTPUT_IS_SRGB ? 0.67 : 0.82);
}
