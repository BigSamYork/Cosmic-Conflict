shader_type canvas_item;
render_mode unshaded;

uniform sampler2D detail_tex : repeat_enable, filter_linear_mipmap;
uniform float damage : hint_range(0.0, 1.0) = 0.0;
uniform float hit_flash : hint_range(0.0, 1.0) = 0.0;
uniform float ship_style : hint_range(0.0, 4.0) = 0.0;

float hash1(float n) {
	return fract(sin(n * 91.3458) * 47453.5453);
}

vec2 hash2(float n) {
	return fract(sin(vec2(n, n + 1.0) * vec2(43.758, 29.153)) * vec2(31415.9, 27182.8));
}

float seg_dist(vec2 p, vec2 a, vec2 b) {
	vec2 v = b - a;
	float t = clamp(dot(p - a, v) / max(dot(v, v), 0.0001), 0.0, 1.0);
	return length(p - a - v * t);
}

float brow_height(float x) {
	float dx = abs(x - 688.0);
	float base = 576.0;
	float pulse_t = smoothstep(126.0, 156.0, dx) * (1.0 - smoothstep(248.0, 278.0, dx));
	base -= pulse_t * 30.0;
	float hood = smoothstep(268.0, 315.0, dx) * (1.0 - smoothstep(452.0, 495.0, dx));
	float hood_y = 553.0 + 50.0 * clamp((dx - 318.0) / 145.0, 0.0, 1.0);
	base = mix(base, min(base, hood_y), hood);
	float sill_t = smoothstep(455.0, 688.0, dx);
	float sill_end = ship_style > 3.5 ? 556.0 : (ship_style > 2.5 ? 562.0 : (ship_style > 1.5 ? 532.0 : (ship_style > 0.5 ? 548.0 : 540.0)));
	float sill_curve = mix(594.0, sill_end, sill_t) - 10.0 * sin(sill_t * 3.14159);
	return mix(base, sill_curve, smoothstep(452.0, 495.0, dx));
}

float arch_mask(vec2 p) {
	// Frameless canopies (1=hawk, 4=emergency) have no interior arch pillars.
	if (abs(ship_style - 1.0) < 0.4 || abs(ship_style - 4.0) < 0.4) {
		return 0.0;
	}
	vec2 c = vec2(688.0, 556.0);
	vec2 r = vec2(584.0, 636.0);
	float hw = 13.0;
	if (abs(ship_style - 2.0) < 0.4) {
		c = vec2(688.0, 566.0);
		r = vec2(556.0, 642.0);
		hw = 17.0;
	} else if (abs(ship_style - 3.0) < 0.4) {
		c = vec2(688.0, 548.0);
		r = vec2(626.0, 626.0);
		hw = 14.5;
	}
	vec2 e = (p - c) / r;
	float rn = length(e) + 0.0001;
	vec2 g = e / (rn * r);
	float sd = abs(rn - 1.0) / max(length(g), 0.0001);
	return 1.0 - smoothstep(hw - 2.0, hw + 0.5, sd);
}

// Evaluates one multi-stage laminated ballistic glass impact crater + spiderweb crack network.
void eval_crater(
	vec2 p,
	vec2 center,
	float onset,
	float full_at,
	float max_reach,
	float seed,
	vec4 detail,
	inout vec3 accum_rgb,
	inout float accum_a
) {
	float stage = clamp((damage - onset) / max(full_at - onset, 0.01), 0.0, 1.0);
	if (stage <= 0.001) {
		return;
	}
	vec2 rel = p - center;
	float dist = length(rel);
	float reach = max_reach * (0.18 + 0.82 * pow(stage, 0.78));
	if (dist > reach + 24.0) {
		return;
	}

	float ang = atan(rel.y, rel.x);
	float craze = (detail.r - 0.5) * 2.0;
	float frost = detail.g;
	float radial_tex = detail.b;
	float soot_tex = detail.a;

	// 1. Pulverized frosted impact bullseye pit
	float core_r = (5.5 + 8.5 * stage) * (1.0 + 0.16 * sin(ang * 7.0 + seed) + 0.12 * craze);
	float pit = 1.0 - smoothstep(core_r * 0.45, core_r, dist);
	float spall_collar = (1.0 - smoothstep(core_r * 0.8, core_r * 1.85, dist)) * smoothstep(core_r * 0.35, core_r * 0.85, dist);

	// 2. Jagged radial crack rays + secondary forked branches + parallax inner-ply shadow
	float crack_outer = 0.0;
	float crack_shadow = 0.0;
	float delamination = 0.0;
	vec2 p_inner = rel - vec2(2.3, 3.0); // Inner glass laminate ply offset

	for (int i = 0; i < 13; i++) {
		float fi = float(i);
		float base_a = (fi + 0.62 * hash1(seed + fi * 3.1)) * TAU / 13.0;
		float ray_len = reach * (0.48 + 0.52 * hash1(seed + fi * 7.7));
		vec2 d0 = vec2(cos(base_a), sin(base_a));
		vec2 n0 = vec2(-d0.y, d0.x);

		vec2 k1 = d0 * (ray_len * 0.34) + n0 * ((hash1(seed + fi * 11.3) - 0.5) * 14.0);
		vec2 k2 = d0 * (ray_len * 0.71) + n0 * ((hash1(seed + fi * 17.9) - 0.5) * 28.0);
		vec2 k3 = d0 * ray_len + n0 * ((hash1(seed + fi * 23.7) - 0.5) * 40.0);

		// Micro-jagged perturbation from GIMP detail map
		vec2 warp = n0 * craze * 1.65;
		float d_seg = min(seg_dist(rel + warp, d0 * (core_r * 0.5), k1), min(seg_dist(rel + warp, k1, k2), seg_dist(rel + warp, k2, k3)));
		float d_sh = min(seg_dist(p_inner + warp, d0 * (core_r * 0.5), k1), min(seg_dist(p_inner + warp, k1, k2), seg_dist(p_inner + warp, k2, k3)));

		// Secondary fork branch off k1 or k2 on heavier fractures
		if (stage > 0.25 && mod(fi, 2.0) < 0.5) {
			float fork_sign = hash1(seed + fi * 31.0) > 0.5 ? 1.0 : -1.0;
			vec2 fork_end = k1 + normalize(k2 - k1 + n0 * fork_sign * 0.58) * (ray_len * 0.42 * stage);
			d_seg = min(d_seg, seg_dist(rel + warp, k1, fork_end));
			d_sh = min(d_sh, seg_dist(p_inner + warp, k1, fork_end));
		}

		float taper = 1.0 - smoothstep(ray_len * 0.65, ray_len, dist);
		float width = 0.65 + 0.85 * taper;
		crack_outer = max(crack_outer, (1.0 - smoothstep(width * 0.35, width + 0.95, d_seg)) * smoothstep(core_r * 0.3, core_r * 0.8, dist));
		crack_shadow = max(crack_shadow, (1.0 - smoothstep(width * 0.5, width + 1.8, d_sh)) * 0.65 * taper);
		delamination = max(delamination, (1.0 - smoothstep(1.5, 9.5, d_seg)) * taper * stage);
	}

	// 3. Concentric Hertzian stress rings connecting radial cracks
	float rings = 0.0;
	for (int r_i = 1; r_i <= 4; r_i++) {
		float fr = float(r_i);
		if (stage < fr * 0.19) {
			continue;
		}
		float sector = floor((ang + PI) / TAU * 13.0);
		float r_target = core_r * 1.2 + fr * fr * 8.2 * (0.82 + 0.34 * hash1(seed + sector * 5.0 + fr * 19.0));
		if (r_target < reach * 0.88) {
			float gap = step(0.18, hash1(seed + sector * 13.0 + fr * 29.0));
			float d_ring = abs(dist - r_target + craze * 1.4);
			rings = max(rings, gap * (1.0 - smoothstep(0.45, 1.55, d_ring)));
		}
	}

	float fracture = clamp(max(crack_outer, rings * 0.88), 0.0, 1.0);
	// Iridescent thin-film delamination rainbow where laminate plies separate
	vec3 newton = 0.5 + 0.5 * cos(6.28318 * (dist * 0.045 + frost * 1.4 + vec3(0.0, 0.33, 0.67)));
	float delam_mask = delamination * smoothstep(0.42, 0.78, frost) * 0.32;

	// Soot & blast scorch ring around heavy impact pit
	float blast_soot = smoothstep(core_r * 0.6, core_r * 1.4, dist) * (1.0 - smoothstep(core_r * 1.4, core_r * 3.4, dist)) * soot_tex * 0.42 * stage;

	// Directional refractive starlight glint on fracture facets
	float light_dir = clamp(dot(normalize(rel + vec2(0.001)), vec2(-0.58, -0.81)) * 0.5 + 0.5, 0.0, 1.0);
	vec3 glass_bright = mix(vec3(0.66, 0.85, 0.96), vec3(0.96, 0.99, 1.0), light_dir * 0.75 + radial_tex * 0.25);
	glass_bright += vec3(1.0, 0.62, 0.28) * hit_flash * 0.75;
	vec3 pit_col = mix(vec3(0.52, 0.66, 0.75), vec3(0.92, 0.97, 1.0), frost * 0.8 + 0.2 * light_dir);

	// Layer composition: dark inner parallax crack -> soot -> delamination sheen -> bright outer fracture & frosted pit
	float a_local = clamp(crack_shadow * 0.48 + blast_soot + delam_mask + spall_collar * 0.52 + fracture * 0.86 + pit * 0.92, 0.0, 0.96);
	vec3 c_local = vec3(0.04, 0.08, 0.12) * (crack_shadow * 0.55 + blast_soot * 0.85);
	c_local = mix(c_local, newton * 0.85, clamp(delam_mask * 1.6, 0.0, 0.65));
	c_local = mix(c_local, pit_col, clamp(spall_collar * 0.65 + pit, 0.0, 1.0));
	c_local = mix(c_local, glass_bright, clamp(fracture * (0.68 + 0.32 * light_dir), 0.0, 1.0));

	// Alpha-over blend
	float out_a = a_local + accum_a * (1.0 - a_local);
	if (out_a > 0.0001) {
		accum_rgb = (c_local * a_local + accum_rgb * accum_a * (1.0 - a_local)) / out_a;
		accum_a = out_a;
	}
}

void fragment() {
	if (damage <= 0.005) {
		discard;
	}
	vec2 p = UV * vec2(1376.0, 768.0);
	float brow = brow_height(p.x);
	bool in_combiner = p.x > 490.0 && p.x < 886.0 && p.y > 64.0 && p.y < 194.0;
	float on_arch = arch_mask(p);
	bool on_console = p.y >= brow;
	bool on_glass = !on_console && !in_combiner && on_arch < 0.25;

	// Protect the central aiming reticle zone and the 6 instrument screens
	float center_clear = smoothstep(96.0, 168.0, length(p - vec2(688.0, 384.0)));
	vec4 detail = texture(detail_tex, p / 256.0);

	vec3 col = vec3(0.0);
	float alpha = 0.0;

	if (on_glass && center_clear > 0.01) {
		// 1. Progressive Micrometeorite & Shrapnel Chips (appear early from 3% damage upward!)
		const vec2 chip_sites[12] = vec2[12](
			vec2(168.0, 278.0), vec2(1214.0, 312.0), vec2(312.0, 446.0), vec2(1062.0, 228.0),
			vec2(262.0, 162.0), vec2(1118.0, 474.0), vec2(428.0, 294.0), vec2(948.0, 282.0),
			vec2(134.0, 448.0), vec2(1248.0, 198.0), vec2(468.0, 442.0), vec2(896.0, 456.0)
		);
		for (int i = 0; i < 12; i++) {
			float fi = float(i);
			float thresh = 0.03 + fi * 0.055;
			float c_amt = clamp((damage - thresh) / 0.12, 0.0, 1.0);
			if (c_amt <= 0.0) {
				continue;
			}
			vec2 d_v = p - chip_sites[i];
			float r_c = length(d_v);
			float rad = (2.4 + 3.8 * hash1(fi * 13.7)) * (0.65 + 0.35 * c_amt);
			if (r_c < rad * 3.2) {
				float ang_c = atan(d_v.y, d_v.x);
				float jag = rad * (0.82 + 0.28 * sin(ang_c * 5.0 + fi) + 0.22 * (detail.r - 0.5));
				float pit_m = 1.0 - smoothstep(jag * 0.35, jag, r_c);
				float rim_glint = (1.0 - smoothstep(0.0, 1.4, abs(r_c - jag * 0.85))) * clamp(dot(normalize(d_v + 0.001), vec2(-0.6, -0.8)), 0.0, 1.0);
				// Tiny 2-ray micro-nick on larger chips
				float nick = (1.0 - smoothstep(0.3, 1.1, abs(d_v.x * sin(fi) + d_v.y * cos(fi)))) * (1.0 - smoothstep(jag, jag * 2.4, r_c)) * c_amt;
				float ca = clamp(pit_m * 0.78 + rim_glint * 0.85 + nick * 0.55, 0.0, 0.92);
				vec3 cc = mix(vec3(0.45, 0.62, 0.72), vec3(0.95, 0.99, 1.0), clamp(detail.g * 0.65 + rim_glint, 0.0, 1.0));
				alpha = ca + alpha * (1.0 - ca);
				col = mix(col, cc, ca / max(alpha, 0.001));
			}
		}

		// 2. Four Progressive Ballistic Impact Craters & Spiderweb Crack Networks
		eval_crater(p, vec2(226.0, 348.0), 0.22, 0.56, 205.0, 11.3, detail, col, alpha);
		eval_crater(p, vec2(1154.0, 372.0), 0.35, 0.72, 215.0, 29.7, detail, col, alpha);
		eval_crater(p, vec2(386.0, 158.0), 0.52, 0.88, 165.0, 47.1, detail, col, alpha);
		eval_crater(p, vec2(1008.0, 456.0), 0.66, 0.96, 155.0, 73.9, detail, col, alpha);

		alpha *= center_clear;
	}

	// 3. Physical Ballistic Dents & Gouges on Canopy Arches, Brow & Side Sills!
	bool on_frame_rim = (on_arch > 0.35) || (on_console && p.y < brow + 34.0 && (abs(p.x - 688.0) > 125.0));
	if (on_frame_rim && damage > 0.12) {
		const vec2 dent_sites[8] = vec2[8](
			vec2(182.0, 566.0), vec2(1192.0, 564.0), vec2(468.0, 552.0), vec2(906.0, 550.0),
			vec2(142.0, 312.0), vec2(1234.0, 336.0), vec2(292.0, 134.0), vec2(1084.0, 142.0)
		);
		for (int i = 0; i < 8; i++) {
			float fi = float(i);
			float thresh = 0.14 + fi * 0.095;
			float d_amt = clamp((damage - thresh) / 0.16, 0.0, 1.0);
			if (d_amt <= 0.0) {
				continue;
			}
			// Arch dents (i >= 4) apply only when an arch exists at that pixel
			if (i >= 4 && on_arch < 0.45) {
				continue;
			}
			vec2 dv = p - dent_sites[i];
			// Elongated gouge dent
			float ang_g = 0.35 * sin(fi * 2.7);
			vec2 rot_d = mat2(vec2(cos(ang_g), sin(ang_g)), vec2(-sin(ang_g), cos(ang_g))) * dv;
			rot_d.x *= 0.62;
			float r_d = length(rot_d);
			float drad = (7.5 + 5.0 * hash1(fi * 9.1)) * (0.6 + 0.4 * d_amt) + (detail.r - 0.5) * 2.2;
			if (r_d < drad * 1.9) {
				float bowl = 1.0 - smoothstep(drad * 0.25, drad * 0.95, r_d);
				float rim_ring = (1.0 - smoothstep(0.0, 2.6, abs(r_d - drad * 0.96)));
				// 3D normal lighting: upper-left inner wall shadowed, lower-right inner wall + buckled rim lit bare aluminum!
				float bevel_lit = clamp(dot(normalize(dv + 0.001), vec2(0.55, 0.83)), -1.0, 1.0);
				float bare_metal = rim_ring * clamp(-bevel_lit * 0.6 + 0.5, 0.0, 1.0) + bowl * clamp(bevel_lit, 0.0, 1.0) * 0.55;
				float scorch = smoothstep(drad * 0.5, drad * 1.7, r_d) * (1.0 - smoothstep(drad * 1.1, drad * 1.9, r_d)) * detail.a;
				vec3 dent_col = mix(vec3(0.035, 0.042, 0.052), vec3(0.76, 0.83, 0.90), clamp(bare_metal * 1.15, 0.0, 1.0));
				float da = clamp((bowl * 0.84 + rim_ring * 0.76 + scorch * 0.45) * d_amt, 0.0, 0.92);
				alpha = da + alpha * (1.0 - da);
				col = mix(col, dent_col, da / max(alpha, 0.001));
			}
		}
	}

	if (alpha < 0.006) {
		discard;
	}
	COLOR = vec4(col, alpha);
}
