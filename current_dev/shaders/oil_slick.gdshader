shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;

global uniform float graphics_tier;
uniform sampler2D oil_tex : filter_linear_mipmap;
uniform vec2 drop_uv = vec2(0.5, 0.5);
uniform float ripple_phase = 0.0;

void fragment() {
	vec4 tex = texture(oil_tex, UV);
	float mask = tex.a;
	if (mask < 0.02) {
		discard;
	}
	float depth = tex.r;
	float swirl = tex.g;
	float meniscus = tex.b;

	// Concentric expanding surface-tension ripples from dripping oil impacts
	vec2 d_uv = UV - drop_uv;
	float r_drop = length(d_uv);
	float wave_env = exp(-r_drop * 7.5) * exp(-ripple_phase * 2.2);
	float ring = sin(r_drop * 58.0 - ripple_phase * 18.0) * wave_env;
	vec2 ripple_grad = (r_drop > 0.001 ? d_uv / r_drop : vec2(0.0)) * ring * 0.24;

	// Perturbed world-space puddle normal (nearly flat mirror with meniscus & drip ripples)
	vec2 film_grad = vec2(dFdx(swirl), dFdy(swirl)) * 3.5 + ripple_grad;
	vec3 world_n = normalize(vec3(film_grad.x, 1.0, film_grad.y));
	vec3 eye = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	vec3 refl = reflect(-eye, world_n);
	float facing = clamp(dot(world_n, eye), 0.0, 1.0);
	float fresnel = 0.08 + 0.92 * pow(1.0 - facing, 4.0);

	// Crisp mirror reflection of Astra Hangar's overhead cyan/amber light strips & bridge cranes
	vec3 world_p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float travel = max(0.0, (38.0 - world_p.y) / max(refl.y, 0.025));
	vec2 ceil_xz = world_p.xz + refl.xz * travel;
	float strip_x = min(min(abs(abs(ceil_xz.x) - 24.0), abs(abs(ceil_xz.x) - 44.0)), abs(ceil_xz.x));
	float strip_z = abs(mod(ceil_xz.y + TIME * 0.4, 18.0) - 9.0);
	float strip_hit = (1.0 - smoothstep(0.6, 2.4, strip_x)) * (1.0 - smoothstep(4.2, 6.2, strip_z));
	vec3 ceil_col = mix(vec3(0.36, 0.84, 1.0), vec3(1.0, 0.68, 0.32), smoothstep(-12.0, 12.0, ceil_xz.x));

	// Crane girder reflection band sweeping slowly overhead
	float girder_band = 1.0 - smoothstep(1.2, 3.2, abs(mod(ceil_xz.y + sin(TIME * 0.22) * 24.0, 76.0) - 38.0));
	vec3 crane_refl = vec3(0.92, 0.62, 0.22) * girder_band * 0.38;

	// Thin-film rainbow petroleum interference (cyan-magenta-gold-emerald)
	float phase = swirl * 9.5 + facing * 3.2 + ring * 1.6;
	vec3 iridescence = 0.5 + 0.5 * cos(phase + vec3(0.0, 2.094, 4.188));

	vec3 base_oil = vec3(0.012, 0.015, 0.020);
	vec3 reflected_light = ceil_col * strip_hit * 1.55 + crane_refl + vec3(0.09, 0.16, 0.22) * fresnel;
	vec3 col = base_oil + iridescence * (0.14 + 0.26 * fresnel) * depth + reflected_light * (0.42 + 0.58 * fresnel);
	col += vec3(0.24, 0.36, 0.44) * meniscus * fresnel * 0.55;

	ALBEDO = OUTPUT_IS_SRGB ? pow(max(col, vec3(0.0)), vec3(1.0 / 2.2)) : col;
	ALPHA = clamp(mask * (0.82 + 0.16 * depth), 0.0, 0.96);
}
