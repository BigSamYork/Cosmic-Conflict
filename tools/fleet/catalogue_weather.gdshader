shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled;

// Bake-only pass. Emphasise a single large feature of each arrival world
// that remains recognisable in a 36 px log entry. The normal arrival shader
// underneath still provides relief, city fields, lights and cloud shadows.
uniform int terrain_style = 0;
uniform vec3 sun;
uniform sampler2D weather_map : repeat_enable, filter_linear_mipmap;
varying vec3 direction;

void vertex() {
	direction = normalize(mat3(MODEL_MATRIX) * VERTEX);
}

float trace(float distance, float width) {
	return 1.0 - smoothstep(width * 0.36, width * 1.42, abs(distance));
}

void fragment() {
	vec3 p = normalize(direction);
	if (p.z <= 0.0) { discard; }
	float incident = dot(p, sun);
	float light = max(0.0, incident);
	float day = smoothstep(-0.22, 0.09, incident);
	vec2 local = p.xy * vec2(0.5, 1.0);
	vec3 masses = texture(weather_map, local * 0.357 + vec2(0.79, 0.14)).rgb;
	vec3 shore = texture(weather_map, local * 0.723 + vec2(0.46, 0.21)).rgb;
	vec3 fields = texture(weather_map, local * 1.66 + vec2(0.22, 0.48)).rgb;
	vec3 fine = texture(weather_map, local * 4.24).rgb;
	float relief = 0.79 + 0.33 * fields.r + 0.18 * (fine.r - 0.5);
	float exposure = (0.019 + light + 0.1 * day) * relief;
	float shear = 0.43 * (masses.r - 0.5) + 0.123 * (shore.r - 0.5) + 0.087 * (fields.r - 0.5);
	vec3 ink = vec3(0.0);
	float opacity = 0.0;

	if (terrain_style == 0) {
		// A chain of active vents and a shorter secondary fault.
		float fault = dot(p, vec3(0.64, 0.67, -0.085)) + shear + 0.035 * (fine.r - 0.5);
		float fork = dot(p, vec3(-0.41, 0.78, -0.27)) - shear;
		float province = smoothstep(0.21, 0.57, shore.r + 0.12 * fields.g);
		float vents = trace(fault, 0.022) + trace(fork, 0.013) * smoothstep(-0.43, 0.08, p.x);
		float halo = trace(fault, 0.096) + trace(fork, 0.064) * smoothstep(-0.43, 0.08, p.x);
		float embers = smoothstep(0.57, 0.84, fine.g) * 0.5;
		float heat = clamp(vents * province + halo * province * (0.21 + embers), 0.0, 1.0);
		ink = mix(vec3(0.67, 0.041, 0.004), vec3(1.0, 0.397, 0.074), heat * heat);
		opacity = heat * 0.96;
	} else if (terrain_style == 1) {
		float polar = dot(p, vec3(-0.16, 0.93, 0.17)) + shear * 1.24;
		float shelf = smoothstep(0.38, 0.47, polar);
		float cracks = 0.27 * trace(shore.r + fields.g * 0.19 - 0.63, 0.018);
		ink = mix(vec3(0.021, 0.134, 0.239), vec3(0.758, 0.897, 0.946), shelf - shelf * cracks);
		ink = ink * exposure + vec3(0.002, 0.012, 0.028) * shelf;
		opacity = 0.35 + 0.26 * shelf;
	} else if (terrain_style == 2) {
		// Two concentrations on the night side. Most of the terrain
		// remains free of roads, especially around the sunlit cap.
		float coast = trace(shore.r - 0.482 - 0.31 * (masses.r - 0.5), 0.109);
		float city = max(1.0 - smoothstep(0.04, 0.48, length(p.xy - vec2(0.11, 0.17))),
				1.0 - smoothstep(0.04, 0.34, length(p.xy - vec2(-0.40, -0.49))));
		vec2 streets = mat2(vec2(0.79, -0.61), vec2(0.61, 0.79)) * p.xy;
		streets += 0.062 * (masses.rg - vec2(0.5));
		vec2 block = abs(fract(streets * vec2(18.0, 24.0)) - vec2(0.5));
		float lanes = 1.0 - smoothstep(0.04, 0.19, min(block.x, block.y));
		float grid = smoothstep(0.31, 0.89, fine.g) * 0.44 + smoothstep(0.58, 0.8, fine.r) * 0.75;
		float roads = trace(0.67 * p.x - 0.57 * p.y + shear * 0.32, 0.009) * 0.55;
		float district = (coast + 0.236 * city) * (grid + lanes * 0.48) + roads;
		float lamps = clamp(city * (district + coast * 0.18) * (1.0 - day * 0.74), 0.0, 1.0);
		vec3 haze = vec3(0.094, 0.039, 0.146) * (0.16 + 0.72 * day + light);
		ink = mix(haze, vec3(1.0, 0.518, 0.165), smoothstep(0.0, 0.36, lamps));
		opacity = 0.41 + lamps * 0.49;
	} else if (terrain_style == 3) {
		float river = dot(p, vec3(-0.38, 0.77, 0.03)) + 0.151 * sin(4.7 * p.x) + shear;
		float bough = 0.44 * p.x + 0.72 * p.y - 0.167 + shear;
		float water = max(trace(river, 0.065), trace(bough, 0.044) * smoothstep(-0.15, 0.32, p.y));
		float shallows = trace(river, 0.174) + trace(bough, 0.136) * smoothstep(-0.15, 0.43, p.y);
		vec3 moss = mix(vec3(0.086, 0.167, 0.039), vec3(0.23, 0.319, 0.104), fields.r);
		vec3 water_color = mix(vec3(0.014, 0.028, 0.051), vec3(0.032, 0.097, 0.099), shore.r);
		ink = mix(moss, water_color, water) * exposure;
		opacity = (0.34 + 0.26 * min(1.0, shallows) + 0.27 * water) * (0.84 + fields.g * 0.16);
	} else if (terrain_style == 4) {
		vec2 storm = p.xy - vec2(-0.244, 0.163);
		float angle = atan(storm.y, storm.x + 0.0001);
		float r = length(storm);
		float whirl = 0.5 + 0.5 * cos(2.0 * angle + 14.0 * sqrt(r + 0.04) + 7.8 * shear);
		float spiral = smoothstep(0.25, 0.93, whirl + 0.55 * (fine.r - 0.5)) * (1.0 - smoothstep(0.32, 0.94, r));
		float eyewall = trace(r - 0.082 - 0.044 * (fields.r - 0.5), 0.048);
		float billow = clamp(spiral * smoothstep(0.063, 0.18, r) + eyewall, 0.0, 1.0);
		vec3 cloud = vec3(0.764, 0.819, 0.844) * (0.74 + 0.41 * fine.r);
		ink = mix(vec3(0.013, 0.088, 0.176), cloud, billow) * exposure;
		opacity = 0.42 + 0.38 * billow + 0.22 * (1.0 - smoothstep(0.05, 0.09, r));
	} else {
		float belt = dot(p, vec3(0.42, 0.78, -0.27)) + shear * 0.24;
		float dune = 0.5 + 0.5 * sin(16.0 * belt + masses.r * 1.19 + 0.86 * sin(4.1 * p.x));
		float crest = smoothstep(0.21, 0.92, dune);
		vec3 powder = mix(vec3(0.175, 0.067, 0.034), vec3(0.773, 0.484, 0.194), crest);
		ink = mix(vec3(0.025, 0.022, 0.034), powder * exposure, day);
		opacity = 0.29 + 0.27 * (1.0 - smoothstep(0.16, 0.76, abs(belt)));
	}
	ALBEDO = OUTPUT_IS_SRGB ? pow(max(ink, vec3(0.0)), vec3(1.0 / 2.2)) : ink;
	ALPHA = clamp(opacity * smoothstep(0.08, 0.34, p.z), 0.0, 0.97);
}
