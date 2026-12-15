shader_type spatial;
render_mode ambient_light_disabled, diffuse_lambert, cull_disabled;
#include "palette.gdshaderinc"
#include "arrival_curve.gdshaderinc"
#include "plume.gdshaderinc"

global uniform vec3 sector_ambient;
global uniform vec3 sector_key;
global uniform float graphics_tier;
uniform float effect_opacity = 1.0;
uniform bool corrosive = false;
varying vec3 local;
varying vec3 facing;

void vertex() {
	local = VERTEX;
	facing = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	VERTEX = arrival_local_position(VERTEX, MODEL_MATRIX);
}

void fragment() {
	if (effect_opacity < 0.998 && arrival_coverage_sample(FRAGCOORD.xy) > effect_opacity) {
		discard;
	}
	vec3 n = normalize(facing);
	vec3 sun = normalize(sector_key);
	vec3 eye = mat3(INV_VIEW_MATRIX) * VIEW;
	vec2 point = local.xz + vec2(-0.234, 0.286) * local.y;
	float broad = plume_noise(point * 4.27);
	float vein = plume_noise(point * 16.6 + 1.83 * broad);
	float tissue = plume_noise((point + local.y * vec2(0.71, -0.67)) * 9.79 + vein);
	float fissure = abs(0.441 * broad + 0.451 * vein + 0.19 * tissue - 0.532);
	float detail = 1.0 - smoothstep(0.025, 0.083, length(fwidth(local)));
	float crease = (1.0 - smoothstep(0.013, 0.089, fissure)) * detail;
	float grain = 0.49;
	if (graphics_tier > 0.5) {
		grain = mix(grain, plume_noise(point * 56.8 + vein), detail);
	}
	n = normalize(n + vec3(tissue - 0.5, grain - 0.45, vein - 0.44) * 0.21);
	float light = max(dot(n, sun), 0.0);
	float back = pow(max(dot(-eye, sun), 0.0), 2.38);
	float rim = pow(1.0 - abs(dot(eye, n)), 2.9);
	float shine = pow(max(dot(normalize(sun + eye), n), 0.0), 54.0);
	float root = smoothstep(0.014, 0.37, local.y + (tissue - 0.5) * 0.12);
	float gloss = 0.42 * rim + 0.91 * shine;
	float strand = 0.41 + 0.47 * tissue + 0.58 * grain;
	vec3 pigment = COLOR.rgb * strand * (1.0 - 0.52 * crease);
	pigment *= mix(vec3(0.50, 0.29, 0.16), vec3(1.0), smoothstep(0.0, 0.42, vein));
	vec3 scatter = corrosive ? vec3(0.68, 0.89, 0.27) : vec3(0.83, 0.51, 0.19);
	vec3 glint = mix(scatter, vec3(0.78, 0.86, 0.89), 0.72);
	float occlusion = 0.18 + 0.82 * root;
	vec3 lit = pigment * (0.35 + 0.13 * n.y + 0.68 * light);
	lit += glint * gloss * (corrosive ? 0.61 : 0.154) * (0.19 + grain);
	lit += scatter * (0.06 + 0.14 * back) * rim * tissue;
	lit *= sector_ambient * occlusion;
	EMISSION = OUTPUT_IS_SRGB ? pow(max(lit, vec3(0.0)), vec3(1.0 / 2.2)) : lit;
	ALBEDO = pigment * occlusion * 0.55;
	ROUGHNESS = (corrosive ? 0.18 : 0.44) + 0.25 * vein;
	SPECULAR = 0.36;
}
