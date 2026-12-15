shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;

uniform sampler2D deck_pbr_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D sky_panorama : filter_linear_mipmap;
uniform float reflection_strength : hint_range(0.0, 1.0) = 0.55;

varying vec3 v_local_pos;
varying vec3 v_world_normal;
varying float v_finish;

vec2 dir_to_pano_uv(vec3 dir) {
	vec3 d = normalize(dir);
	float u = atan(d.x, -d.z) / TAU + 0.5;
	float v = acos(clamp(d.y, -1.0, 1.0)) / PI;
	return vec2(fract(u), clamp(v, 0.0, 1.0));
}

void vertex() {
	v_local_pos = VERTEX;
	v_world_normal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	v_finish = UV.x;
}

void fragment() {
	vec2 tile_uv = v_local_pos.xz * 0.14;
	vec4 pbr = texture(deck_pbr_tex, tile_uv);
	float grain = (pbr.r - 0.5);
	float polish_map = pbr.g;
	float tile_bevel = pbr.b;

	vec3 base_col = COLOR.rgb;
	bool is_light = v_finish > 0.80;
	bool is_metal = v_finish > 0.24 && v_finish < 0.36;

	// Micro-surface bump normal from GIMP terrazzo/brushed-alloy map
	vec3 n_world = normalize(v_world_normal + vec3(dFdx(grain) * 0.45, 0.0, dFdy(grain) * 0.45));
	NORMAL = normalize((VIEW_MATRIX * vec4(n_world, 0.0)).xyz);

	vec3 eye = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	vec3 refl_dir = reflect(-eye, n_world);
	float facing = clamp(dot(n_world, eye), 0.0, 1.0);
	float fresnel = 0.04 + 0.96 * pow(1.0 - facing, 4.2);

	vec3 sky_refl = texture(sky_panorama, dir_to_pano_uv(refl_dir)).rgb;

	ALBEDO = base_col * (0.92 + 0.14 * grain) * (0.86 + 0.14 * tile_bevel);
	METALLIC = is_metal ? 0.88 : 0.22;
	ROUGHNESS = clamp((is_metal ? 0.16 : 0.22) + (0.5 - polish_map) * 0.14 + (1.0 - tile_bevel) * 0.18, 0.05, 0.85);
	SPECULAR = 0.65;

	if (is_light) {
		EMISSION = base_col * 2.4;
	} else {
		EMISSION = sky_refl * fresnel * reflection_strength * tile_bevel;
	}
}
