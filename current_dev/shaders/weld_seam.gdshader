shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_disabled, diffuse_lambert;

global uniform vec3 sector_key;
uniform sampler2D bead_tex : repeat_enable, filter_linear_mipmap;
uniform float progress : hint_range(0.0, 1.0) = 0.0;
uniform bool active_arc = false;

varying float seam_u;

void vertex() {
	seam_u = UV2.y;
}

void fragment() {
	if (progress <= 0.0005 || seam_u > progress) {
		discard;
	}
	vec4 tex = texture(bead_tex, UV);
	float bead = tex.r;
	float haz = tex.g;
	float spatter = tex.b;
	float alpha = tex.a;
	if (alpha < 0.04) {
		discard;
	}

	// Dark heat-affected oxidation base + straw-gold -> violet -> temper-blue steel tint
	vec3 haz_dark = vec3(0.042, 0.050, 0.062);
	vec3 temper_gold = vec3(0.42, 0.31, 0.16);
	vec3 temper_blue = vec3(0.14, 0.22, 0.36);
	vec3 base_col = mix(haz_dark, temper_blue, smoothstep(0.18, 0.58, haz));
	base_col = mix(base_col, temper_gold, smoothstep(0.55, 0.90, haz) * (1.0 - bead));

	// Stacked-dime brushed titanium-silver weld crown
	float crown = smoothstep(0.08, 0.52, bead);
	vec3 metal_col = mix(vec3(0.46, 0.52, 0.58), vec3(0.88, 0.92, 0.96), smoothstep(0.18, 0.90, bead));
	metal_col *= 0.90 + 0.22 * spatter;
	vec3 col = mix(base_col, metal_col, crown);

	// Perturb view-space normal from stacked-dime ripple height for crisp specular glints
	vec3 dpdx = dFdx(VERTEX);
	vec3 dpdy = dFdy(VERTEX);
	float dhdx = dFdx(bead);
	float dhdy = dFdy(bead);
	vec3 n_view = normalize(NORMAL);
	vec3 grad = (dpdx * dhdx + dpdy * dhdy) / max(dot(dpdx, dpdx) + dot(dpdy, dpdy), 1e-6);
	NORMAL = normalize(n_view - grad * 0.26);

	ALBEDO = col;
	METALLIC = mix(0.35, 0.90, crown);
	ROUGHNESS = mix(0.64, 0.20, crown);
	SPECULAR = 0.72;
	ALPHA = clamp(alpha * smoothstep(progress, max(0.0, progress - 0.008), seam_u + 0.006), 0.0, 1.0);

	// Incandescent molten weld puddle & cooling orange-red tail right behind the active torch,
	// plus subtle ambient sky bounce so fresh titanium weld beads stay crisp even on shadowed facets
	float behind = max(0.0, progress - seam_u);
	float hot_tail = active_arc ? exp(-behind * 34.0) * smoothstep(0.05, 0.45, bead + haz * 0.5) : 0.0;
	float white_core = active_arc ? exp(-behind * 140.0) * crown : 0.0;
	vec3 ambient_sheen = metal_col * (0.14 * crown);
	vec3 glow = ambient_sheen + vec3(1.55, 0.44, 0.06) * hot_tail + vec3(2.2, 1.9, 1.4) * white_core;
	EMISSION = glow;
}
