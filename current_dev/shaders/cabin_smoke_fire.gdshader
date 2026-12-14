shader_type canvas_item;
render_mode unshaded;

uniform sampler2D smoke_fire_tex : repeat_enable, filter_linear_mipmap;
uniform float damage : hint_range(0.0, 1.0) = 0.0;
uniform float cabin_time = 0.0;
uniform float hit_flash : hint_range(0.0, 1.0) = 0.0;
uniform vec2 sway = vec2(0.0);
uniform bool reduced = false;

float hash1(float n) {
	return fract(sin(n * 127.1) * 43758.5453);
}

// Evaluates one buoyant rising smoke + turbulent cabin fire vent plume.
void eval_vent(
	vec2 p,
	vec2 origin,
	float smoke_onset,
	float fire_onset,
	float scale_w,
	float seed,
	float t,
	inout vec3 out_rgb,
	inout float out_a
) {
	float smoke_lvl = clamp((damage - smoke_onset) / max(0.88 - smoke_onset, 0.1), 0.0, 1.0);
	if (smoke_lvl <= 0.002) {
		return;
	}
	float fire_lvl = clamp((damage - fire_onset) / max(0.95 - fire_onset, 0.1), 0.0, 1.0);

	// Buoyant upward coordinates above vent origin (h >= 0 means above vent)
	float h = origin.y - p.y;
	if (h < -14.0) {
		return;
	}
	float max_smoke_h = mix(145.0, 440.0, smoke_lvl);
	if (h > max_smoke_h) {
		return;
	}

	// Inertial cockpit sway + natural thermal curl meander as plume rises
	float rise_norm = clamp(h / max(max_smoke_h, 1.0), 0.0, 1.0);
	float drift_x = sway.x * (0.28 * h) + sin(h * 0.022 - t * 1.7 + seed) * (8.0 + 26.0 * rise_norm);
	float dx = p.x - (origin.x + drift_x);

	// Plume widens with height
	float smoke_half_w = scale_w * (0.42 + 1.85 * pow(max(h + 10.0, 0.0) / 160.0, 0.78));
	if (abs(dx) > smoke_half_w * 1.45) {
		return;
	}

	// Multi-octave upward-advected GIMP smoke/fire turbulence
	vec2 uv_s1 = vec2((dx + seed * 37.0) / 210.0, (p.y + t * 62.0) / 210.0);
	vec2 uv_s2 = vec2((dx * 1.7 - seed * 19.0) / 135.0 + 0.08 * sin(t * 0.9), (p.y * 1.5 + t * 98.0) / 135.0);
	vec4 s1 = texture(smoke_fire_tex, uv_s1);
	vec4 s2 = texture(smoke_fire_tex, uv_s2);
	// Offset sample above-left for volumetric self-shadow gradient
	vec4 s_lit = texture(smoke_fire_tex, uv_s1 + vec2(-0.035, -0.045));

	float radial_falloff = 1.0 - smoothstep(smoke_half_w * 0.25, smoke_half_w * (1.05 + 0.28 * s1.g), abs(dx));
	float base_in = smoothstep(-12.0, 10.0, h);
	float top_fade = 1.0 - smoothstep(max_smoke_h * 0.48, max_smoke_h, h);

	float turb_smoke = mix(s1.r, s2.g, 0.42);
	float smoke_density = radial_falloff * base_in * top_fade * smoothstep(0.20, 0.72, turb_smoke) * (0.48 + 0.46 * smoke_lvl);

	// Volumetric lighting on the smoke cloud:
	// - Crisp cool cabin/sky rim on upper-left billowing folds so smoke reads against dark space
	// - Console cyan bounce near bottom
	// - Intense flickering orange under-lighting when cabin fire ignites!
	float self_lit = clamp((turb_smoke - s_lit.r) * 2.6 + 0.52, 0.0, 1.0);
	vec3 smoke_dark = mix(vec3(0.08, 0.095, 0.115), vec3(0.04, 0.04, 0.048), fire_lvl);
	vec3 smoke_bright = vec3(0.44, 0.50, 0.56);
	vec3 smoke_col = mix(smoke_dark, smoke_bright, self_lit * 0.74 + rise_norm * 0.22);
	// Console cyan glow at base when no fire yet
	smoke_col += vec3(0.09, 0.26, 0.32) * exp(-max(h, 0.0) / 54.0) * (1.0 - fire_lvl * 0.65);

	float flicker = reduced ? 0.85 : (0.76 + 0.24 * sin(t * 17.0 + seed * 3.0) * cos(t * 29.0 - seed));
	if (fire_lvl > 0.005) {
		float fire_glow_reach = exp(-max(h, 0.0) / (85.0 + 115.0 * fire_lvl)) * exp(-abs(dx) / (scale_w * 1.6));
		smoke_col += vec3(1.0, 0.40, 0.07) * fire_glow_reach * fire_lvl * flicker * 1.35;
	}

	// Blend smoke first
	if (smoke_density > 0.004) {
		float sa = clamp(smoke_density, 0.0, 0.86);
		float new_a = sa + out_a * (1.0 - sa);
		out_rgb = (smoke_col * sa + out_rgb * out_a * (1.0 - sa)) / max(new_a, 0.0001);
		out_a = new_a;
	}

	// Intermittent electrical short-circuit sparks before & during fire (`damage > 0.44`)
	if (!reduced && damage > 0.44 && h >= -4.0 && h < 95.0) {
		float spark_burst = smoothstep(0.76, 0.96, sin(t * 7.3 + seed * 5.1) * cos(t * 11.9 - seed * 2.3)) + hit_flash * 0.8;
		if (spark_burst > 0.05) {
			vec2 uv_sp = vec2((dx + seed * 17.0) / 96.0, (p.y + t * 185.0) / 96.0);
			float sp_tex = texture(smoke_fire_tex, uv_sp).a;
			float sp_env = (1.0 - smoothstep(0.0, scale_w * 0.85, abs(dx))) * (1.0 - smoothstep(18.0, 92.0, h));
			float spark = smoothstep(0.55, 0.92, sp_tex) * sp_env * clamp(spark_burst, 0.0, 1.0);
			if (spark > 0.02) {
				vec3 sp_col = mix(vec3(1.0, 0.68, 0.22), vec3(0.68, 0.92, 1.0), step(0.5, hash1(seed + floor(t * 12.0))));
				out_rgb = mix(out_rgb, sp_col, clamp(spark, 0.0, 0.95));
				out_a = max(out_a, spark * 0.92);
			}
		}
	}

	// Realistic Turbulent Cabin Fire (`fire_lvl > 0.0`)!
	if (fire_lvl > 0.005) {
		float flame_h = mix(42.0, 152.0, fire_lvl) * (0.90 + 0.10 * flicker);
		if (h >= -10.0 && h < flame_h * 1.18) {
			float fh = clamp((h + 8.0) / max(flame_h, 1.0), 0.0, 1.2);
			// Buoyant teardrop flame width: broad at base, tapering to licking tongues at tip
			float fw = scale_w * (0.58 * sin(clamp(fh * 1.35 + 0.22, 0.0, 3.14159)) + 0.14 * (1.0 - fh)) * (0.55 + 0.45 * fire_lvl);
			vec2 uv_f1 = vec2((dx + seed * 23.0) / 108.0, (p.y + t * 156.0) / 118.0);
			vec2 uv_f2 = vec2((dx * 1.9 - seed * 41.0) / 74.0, (p.y * 1.7 + t * 235.0) / 82.0);
			float f_n1 = texture(smoke_fire_tex, uv_f1).b;
			float f_n2 = texture(smoke_fire_tex, uv_f2).b;
			float f_turb = f_n1 * 0.62 + f_n2 * 0.38;

			float core_shape = 1.0 - abs(dx) / max(fw, 2.5);
			// Erode outer & upper edges with upward-licking turbulent flame tongues
			float heat_val = core_shape + (f_turb - 0.48) * (0.75 + 0.85 * fh) - pow(max(fh, 0.0), 1.55) * 0.68;
			float flame_mask = smoothstep(0.04, 0.34, heat_val) * smoothstep(-10.0, 2.0, h);

			if (flame_mask > 0.005) {
				// True blackbody temperature color ramp:
				// deep cherry-red tip -> rich orange body -> incandescent yellow-white core
				float temp = clamp(heat_val * 1.28, 0.0, 1.0);
				vec3 c_red = vec3(0.76, 0.09, 0.015);
				vec3 c_org = vec3(1.00, 0.44, 0.05);
				vec3 c_yel = vec3(1.00, 0.84, 0.34);
				vec3 c_wht = vec3(1.00, 0.98, 0.88);
				vec3 fire_col = mix(c_red, c_org, smoothstep(0.0, 0.36, temp));
				fire_col = mix(fire_col, c_yel, smoothstep(0.36, 0.72, temp));
				fire_col = mix(fire_col, c_wht, smoothstep(0.72, 0.98, temp));

				float fa = clamp(flame_mask * (0.78 + 0.22 * temp), 0.0, 0.97);
				// Additive-leaning emissive blend over dark smoke
				out_rgb = mix(out_rgb, fire_col, fa);
				out_a = max(out_a, fa);
			}

			// Rising incandescent glowing embers carried in the hot updraft
			if (!reduced && h > 8.0) {
				vec2 uv_em = vec2((dx * 0.9 + sin(t * 2.4 + h * 0.05) * 14.0) / 88.0, (p.y + t * 210.0) / 88.0);
				float em = texture(smoke_fire_tex, uv_em).a;
				float ember_m = smoothstep(0.62, 0.94, em) * (1.0 - smoothstep(0.0, scale_w * 0.95, abs(dx))) * (1.0 - fh * 0.85) * fire_lvl;
				if (ember_m > 0.02) {
					out_rgb = mix(out_rgb, vec3(1.0, 0.76, 0.28), clamp(ember_m, 0.0, 1.0));
					out_a = max(out_a, ember_m * 0.95);
				}
			}
		}
	}
}

void fragment() {
	if (damage <= 0.18) {
		discard;
	}
	vec2 p = UV * vec2(1376.0, 768.0);
	float t = reduced ? 1.5 : cabin_time;

	// Keep the 6 MFD/combiner screen interiors unobstructed so critical readouts stay legible
	bool in_combiner = p.x > 504.0 && p.x < 871.0 && p.y > 98.0 && p.y < 188.0;
	bool in_lower_screens = p.y > 596.0 && p.x > 240.0 && p.x < 1135.0;
	float screen_guard = in_combiner ? 0.22 : (in_lower_screens ? 0.18 : 1.0);
	// Keep central aiming crosshair clear of thick fire/smoke
	float sight_guard = smoothstep(75.0, 175.0, length(p - vec2(688.0, 384.0)));

	vec3 col = vec3(0.0);
	float alpha = 0.0;

	// Vent 1: Port outer sill / power bus junction (starts smoking at 20% missing hull, ignites at 58%)
	eval_vent(p, vec2(184.0, 616.0), 0.20, 0.58, 62.0, 3.7, t, col, alpha);
	// Vent 2: Starboard outer sill / coolant manifold (starts smoking at 26% missing hull, ignites at 64%)
	eval_vent(p, vec2(1192.0, 612.0), 0.26, 0.64, 64.0, 11.9, t * 1.04, col, alpha);
	// Vent 3: Port inboard weapon shroud seam (starts smoking at 38% missing hull, ignites at 74%)
	eval_vent(p, vec2(436.0, 566.0), 0.38, 0.74, 46.0, 23.4, t * 0.96, col, alpha);
	// Vent 4: Starboard inboard weapon shroud seam (starts smoking at 44% missing hull, ignites at 80%)
	eval_vent(p, vec2(940.0, 566.0), 0.44, 0.80, 44.0, 37.8, t * 1.08, col, alpha);

	// Overhead cabin smoke haze pooling subtly along the upper canopy crown under heavy damage
	if (damage > 0.36 && p.y < 135.0) {
		vec2 uv_top = vec2((p.x + t * 18.0) / 340.0, (p.y - t * 8.0) / 180.0);
		float crown_smoke = texture(smoke_fire_tex, uv_top).r;
		float haze = (1.0 - smoothstep(18.0, 132.0, p.y)) * smoothstep(0.32, 0.82, crown_smoke) * clamp((damage - 0.36) / 0.55, 0.0, 1.0) * 0.36;
		vec3 haze_col = mix(vec3(0.10, 0.12, 0.15), vec3(0.38, 0.20, 0.10), clamp((damage - 0.62) * 2.0, 0.0, 0.65));
		float new_a = haze + alpha * (1.0 - haze);
		if (new_a > 0.0001) {
			col = (haze_col * haze + col * alpha * (1.0 - haze)) / new_a;
			alpha = new_a;
		}
	}

	// Warm flickering firelight spill across the lower console metal rim when cabin fire is burning
	float fire_spill = clamp((damage - 0.60) / 0.35, 0.0, 1.0);
	if (fire_spill > 0.01 && p.y > 540.0 && !in_lower_screens) {
		float flicker = reduced ? 0.8 : (0.72 + 0.28 * sin(t * 19.0) * cos(t * 27.0 + 1.1));
		float d_port = exp(-length(p - vec2(196.0, 588.0)) / 155.0);
		float d_stbd = exp(-length(p - vec2(1176.0, 584.0)) / 155.0);
		float glow = (d_port + d_stbd) * fire_spill * flicker * 0.28;
		float new_a = glow + alpha * (1.0 - glow);
		if (new_a > 0.0001) {
			col = (vec3(1.0, 0.42, 0.08) * glow + col * alpha * (1.0 - glow)) / new_a;
			alpha = new_a;
		}
	}

	alpha *= screen_guard * mix(0.25, 1.0, sight_guard);
	if (alpha < 0.005) {
		discard;
	}
	COLOR = vec4(col, alpha);
}
