shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
uniform sampler2D oil_tex : filter_linear_mipmap, repeat_disable;
uniform float ripple_phase = 2.0;
uniform vec2 incoming_drop = vec2(16.0, 0.06);
uniform float pattern = 0.0;
uniform vec3 station_point;
uniform vec3 bridges;
varying vec3 on_floor;

void vertex() {
	on_floor = station_point + VERTEX;
}

void fragment() {
	vec2 offset = UV - 0.5;
	vec2 d = on_floor.xz - station_point.xz;
	float spin = pattern * 2.4;
	vec2 uv = mat2(vec2(cos(spin), sin(spin)), vec2(-sin(spin), cos(spin))) * offset;
	vec2 curl = vec2(sin(d.x * 7.0 + d.y * 3.2), sin(d.y * 5.8 + d.x * 2.4));
	vec4 film = texture(oil_tex, 0.5 + uv * 1.12 + curl * 0.024);
	float mask = smoothstep(0.17, 0.70, film.a);
	for (int i = 0; i < 6; i++) {
		float a = float(i) * 2.44 + pattern;
		float distance_to_bead = length(uv - vec2(sin(a), cos(a)) * (0.34 + 0.041 * sin(a * 3.7)));
		mask = max(mask, 1.0 - smoothstep(0.004, 0.013 + 0.006 * sin(a), distance_to_bead));
	}
	if (mask < 0.015) { discard; }
	// A moving wavefront, centred on the spout. The floor remains still before
	// impact and beyond the reach of the outgoing wave.
	float r = length(d);
	float x = r - 0.86 * ripple_phase;
	float wave = sin(x * 54.0) * exp(-abs(x) * 12.0 - ripple_phase * 2.1);
	vec2 slope = d / max(r, 0.001) * wave * 0.114 + curl * (0.004 + film.b * 0.015);
	vec3 n = normalize(vec3(slope.x, 1.0, slope.y));
	vec3 eye = normalize(transpose(mat3(MODEL_MATRIX)) * mat3(INV_VIEW_MATRIX) * VIEW);
	vec3 ray = reflect(-eye, n);
	float fresnel = 0.06 + 0.94 * pow(1.0 - clamp(dot(n, eye), 0.0, 1.0), 4.0);
	vec2 ceiling = on_floor.xz + ray.xz * (40.7 - on_floor.y) / max(0.012, ray.y);
	vec3 rows = abs(abs(ceiling.x) - vec3(26.0, 52.0, 74.0));
	float strip = 1.0 - smoothstep(0.28, 1.64, min(rows.x, min(rows.y, rows.z)));
	strip *= 1.0 - smoothstep(3.9, 5.8, abs(mod(ceiling.y - 1.75, 16.5) - 8.25));
	strip *= 1.0 - smoothstep(148.0, 156.0, abs(ceiling.y));
	vec2 overhead = on_floor.xz + ray.xz * (23.4 - on_floor.y) / max(0.012, ray.y);
	vec3 reach = abs(overhead.y - bridges);
	float beam = (1.0 - smoothstep(1.1, 2.4, min(reach.x, min(reach.y, reach.z)))) *
		(1.0 - smoothstep(40.0, 42.0, abs(overhead.x)));
	vec3 lamps = mix(vec3(0.49, 0.68, 0.87), vec3(0.90, 0.68, 0.44), step(0.0, ceiling.x));
	vec3 reflection = mix(lamps * strip + vec3(0.019, 0.035, 0.055), vec3(0.16, 0.084, 0.029), beam);
	vec3 tint = 0.5 + 0.5 * cos(7.7 * film.g + 3.0 * fresnel + vec3(0.0, 2.09, 4.18));
	vec3 oil = vec3(0.006, 0.010, 0.014) + reflection * (0.19 + 0.6 * fresnel);
	oil += (0.012 + 0.052 * fresnel) * tint * film.b * (1.0 - film.r);
	if (station_point.y > -12.0) {
		float crest = abs(wave) * (1.0 - smoothstep(0.5, 1.1, r));
		oil += vec3(0.12, 0.18, 0.21) * crest + 0.035 * tint * film.b;
	}
	// The falling drop blocks the strip reflection just before contact.
	if (incoming_drop.x < 1.2) {
		vec3 center = vec3(-d.x, incoming_drop.x, -d.y);
		float miss = length(center - ray * max(0.0, dot(center, ray)));
		float blur = 0.007 + 0.038 * incoming_drop.x;
		float reflected = 1.0 - smoothstep(incoming_drop.y - blur, incoming_drop.y + blur, miss);
		float contact = exp(-12.0 * (incoming_drop.x - incoming_drop.y) - 110.0 * r * r);
		oil *= (1.0 - 0.62 * reflected * (1.0 - smoothstep(0.1, 1.2, incoming_drop.x))) * (1.0 - 0.7 * contact);
	}
	ALBEDO = OUTPUT_IS_SRGB ? pow(oil, vec3(1.0 / 2.2)) : oil;
	ALPHA = mask * (0.84 + 0.14 * film.r);
}
