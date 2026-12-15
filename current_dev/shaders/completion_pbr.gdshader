shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;

global uniform float graphics_tier;
uniform sampler2D deck_pbr_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D hull_detail_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D sky_panorama : filter_linear_mipmap;
uniform float reflection_strength : hint_range(0.0, 1.0) = 0.55;
uniform float hull_detail_scale : hint_range(0.02, 1.5) = 0.22;
uniform bool is_ship_hull = false;

varying vec3 v_local_pos;
varying vec3 v_local_normal;
varying vec3 v_world_normal;
varying float v_finish;

vec2 dir_to_pano_uv(vec3 dir) {
	vec3 d = normalize(dir);
	float u = atan(d.x, -d.z) / TAU + 0.5;
	float v = acos(clamp(d.y, -1.0, 1.0)) / PI;
	return vec2(fract(u), clamp(v, 0.0, 1.0));
}

vec4 triplanar_pbr(sampler2D tex, vec3 pos, vec3 nrm, float scale, vec2 shift) {
	vec3 w = pow(abs(normalize(nrm)), vec3(4.0));
	w /= max(w.x + w.y + w.z, 0.0001);
	return texture(tex, pos.yz * scale + shift) * w.x
		+ texture(tex, pos.xz * scale + shift * 1.37) * w.y
		+ texture(tex, pos.xy * scale - shift * 0.73) * w.z;
}

void vertex() {
	v_local_pos = VERTEX;
	v_local_normal = NORMAL;
	v_world_normal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	v_finish = UV.x;
}

void fragment() {
	vec3 tw = pow(abs(normalize(v_local_normal)), vec3(4.0));
	tw /= max(tw.x + tw.y + tw.z, 0.0001);

	vec4 pbr = is_ship_hull
		? triplanar_pbr(deck_pbr_tex, v_local_pos, v_local_normal, hull_detail_scale * 0.55, vec2(0.11, 0.23))
		: texture(deck_pbr_tex, v_local_pos.xz * 0.14);
	float grain = (pbr.r - 0.5);
	float polish_map = pbr.g;
	float tile_bevel = pbr.b;

	vec3 base_col = COLOR.rgb;
	if (!is_ship_hull && base_col.r > 0.95 && base_col.g > 0.95 && base_col.b > 0.95) {
		base_col = vec3(0.14, 0.18, 0.22);
	}
	bool is_light = v_finish > 0.80;
	bool is_glass = abs(v_finish - 0.44) < 0.04;
	bool is_metal = v_finish > 0.24 && v_finish < 0.36;

	float seam_ao = 0.0;
	float aztec_var = 0.0;
	vec3 bevel_model = vec3(0.0);
	if (is_ship_hull && graphics_tier > 1.5 && !is_light && !is_glass) {
		float mesh_px = length(fwidth(v_local_pos));
		float hi_fade = 1.0 - smoothstep(0.06, 0.72, mesh_px);
		vec4 sx_d = texture(hull_detail_tex, v_local_pos.yz * hull_detail_scale + vec2(0.07, 0.19));
		vec4 sy_d = texture(hull_detail_tex, v_local_pos.xz * hull_detail_scale + vec2(0.096, 0.26));
		vec4 sz_d = texture(hull_detail_tex, v_local_pos.xy * hull_detail_scale - vec2(0.051, 0.139));
		vec4 hd = sx_d * tw.x + sy_d * tw.y + sz_d * tw.z;

		seam_ao = clamp((1.0 - hd.r) * hi_fade, 0.0, 1.0);
		aztec_var = (hd.g - 0.50) * hi_fade;

		vec2 bx = (sx_d.ba - 0.5) * 2.0;
		vec2 by = (sy_d.ba - 0.5) * 2.0;
		vec2 bz = (sz_d.ba - 0.5) * 2.0;
		bevel_model = (
			vec3(0.0, bx.x, bx.y) * tw.x +
			vec3(by.x, 0.0, by.y) * tw.y +
			vec3(bz.x, bz.y, 0.0) * tw.z
		) * hi_fade * 0.48;
	}

	vec3 base_world_n = normalize(v_world_normal) * (FRONT_FACING ? 1.0 : -1.0);
	vec3 n_world = normalize(base_world_n + MODEL_NORMAL_MATRIX * bevel_model);
	NORMAL = normalize((VIEW_MATRIX * vec4(n_world, 0.0)).xyz);

	vec3 eye = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	vec3 refl_dir = reflect(-eye, n_world);
	float facing = clamp(dot(n_world, eye), 0.0, 1.0);
	float fresnel = 0.04 + 0.96 * pow(1.0 - facing, 4.2);

	vec3 sky_refl = texture(sky_panorama, dir_to_pano_uv(refl_dir)).rgb;

	vec3 hull_albedo = base_col * (0.94 + 0.10 * grain + aztec_var * 0.34) * (0.88 + 0.12 * tile_bevel) * (1.0 - 0.46 * seam_ao);

	ALBEDO = hull_albedo;
	METALLIC = clamp((is_metal ? 0.88 : 0.26) + max(0.0, aztec_var) * 0.24, 0.0, 0.95);
	ROUGHNESS = clamp((is_metal ? 0.16 : 0.22) + (0.5 - polish_map) * 0.12 - aztec_var * 0.14 + seam_ao * 0.30, 0.05, 0.86);
	SPECULAR = 0.68;

	if (is_light) {
		EMISSION = base_col * 2.4;
	} else {
		EMISSION = sky_refl * fresnel * reflection_strength * (is_ship_hull ? (1.0 - 0.45 * seam_ao) : tile_bevel);
	}
}
