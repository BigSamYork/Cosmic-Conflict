shader_type spatial;
render_mode ambient_light_disabled, specular_disabled, cull_back;
#include "palette.gdshaderinc"

global uniform vec3 sector_key;
global uniform vec3 sector_ambient;
uniform sampler2D strata : repeat_enable, filter_linear_mipmap_anisotropic;
varying vec3 local;
varying vec3 axis;

void vertex() {
	local = VERTEX;
	axis = NORMAL;
}

void fragment() {
	vec3 n = normalize(mat3(INV_VIEW_MATRIX) * NORMAL);
	vec3 eye = normalize(mat3(INV_VIEW_MATRIX) * VIEW);
	vec3 key = normalize(sector_key + vec3(0.000001));
	vec3 p = local * vec3(1.14, 0.70, 1.32);
	vec3 bands = pow(abs(axis), vec3(3.0));
	bands /= max(dot(bands, vec3(1.0)), 0.0001);
	vec3 vein = texture(strata, p.yz).rgb * bands.x
		+ texture(strata, p.zx).rgb * bands.y
		+ texture(strata, p.xy).rgb * bands.z;
	float grain = clamp(1.51 * (vein.r - 0.22), 0.0, 1.0);
	float factor = 1.0 - smoothstep(0.013, 0.133, length(fwidth(local)));
	float light = max(dot(n, key), 0.0);
	float normal_view = clamp(dot(n, eye), 0.0, 1.0);
	float edge = pow(1.0 - normal_view, 2.1);
	float reflection = max(dot(n, normalize(eye + key + vec3(0.00001))), 0.0);
	float seam = smoothstep(0.20, 0.78, vein.g) * factor;
	float deposit = smoothstep(0.33, 0.85, grain + 0.27 * sin(local.x * 5.0 + local.y * 3.0));
	float glass = smoothstep(0.28, 0.51, UV.x);
	float tip = smoothstep(0.65, 0.87, UV.x);
	float exposure = smoothstep(-0.54, 0.37, local.y);
	vec3 stone = COLOR.rgb * (0.078 + 0.89 * light) * (0.31 + 1.55 * grain);
	stone *= 0.60 + 0.78 * vein.b;
	vec3 green = COLOR.rgb * (0.57 + 0.49 * grain);
	vec3 quartz = green * (0.26 + 0.63 * light + 0.27 * exposure);
	// Thinner chipped ends transmit the warm primary. Blue return light
	// picks up the broken faces on the dark side of the same formation.
	float trans = 0.17 + 0.66 * tip + 0.44 * edge + 0.15 * exposure;
	quartz += vec3(0.016, 0.27, 0.15) * trans * (0.23 + 0.72 * grain);
	quartz += vec3(0.39, 0.79, 0.72) * edge * (0.09 + 0.24 * deposit);
	quartz += vec3(0.91, 0.98, 1.0) * pow(reflection, 64.0) * 0.56 * factor;
	vec3 color = mix(stone, quartz, glass);
	float inclusions = seam * deposit * (0.68 - 0.38 * tip);
	color = mix(color, vec3(0.86, 0.37, 0.055) * (0.66 + 0.57 * light), inclusions);
	color *= mix(vec3(1.0), sector_ambient, 0.65);
	color = highlight_rolloff(max(color, vec3(0.0)));
	ROUGHNESS = mix(0.96, 0.23, glass);
	ALBEDO = COLOR.rgb * 0.41;
	EMISSION = OUTPUT_IS_SRGB ? pow(color, vec3(1.0 / 2.2)) : color;
}

void light() {
	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * max(dot(NORMAL,LIGHT),0.0) / PI;
}
