vec3 xylo_ground(vec3 stone, vec3 p, vec3 eye, vec3 slope, vec4 deposit, vec4 broad,
		float detail, float t, float motion, out float finish) {
	// Sediment bars interrupt the pools. The intact burrow lip stays
	// above water until it gives way under the serpent.
	vec2 skew = vec2(p.x * 0.88 + p.z * 0.47, p.z * 0.88 - p.x * 0.47);
	float shoal = texture(deposits_map, skew / vec2(146.0, 79.0)).a;
	vec4 silt = texture(deposits_map, p.zx / vec2(16.7, 19.8) + 0.19);
	float shore = 0.47 * shoal + 0.25 * deposit.a + 0.19 * broad.a + 0.089 * silt.a;
	vec2 site = vec2(16.0 * sin(824.0 * 0.0035) + 15.0, -824.0);
	shore -= 0.43 * (1.0 - smoothstep(5.1, 10.6, distance(p.xz, site)));
	float feather = min(0.064, fwidth(shore));
	float pool = smoothstep(0.518 - feather, 0.579 + feather, shore) * smoothstep(0.73, 0.97, slope.y);
	float damp = smoothstep(0.29, 0.53, shore);
	float rim = 1.0 - smoothstep(0.012, 0.059, abs(shore - 0.52));
	vec3 peat = stone * mix(vec3(1.06, 1.06, 0.91), vec3(0.54, 0.59, 0.56), damp);
	peat = mix(peat, vec3(0.097, 0.061, 0.031), rim * (0.15 + 0.24 * silt.a));

	// A light crosswind displaces the reflected canopy. Surface movement
	// fades on the sheltered side of a pool and below a pixel.
	vec2 wind = vec2(0.42, 0.907);
	float phase = dot(p.xz, wind) * 2.19 + silt.a * 2.3 + deposit.r * 1.31;
	float resolved = 1.0 - smoothstep(0.45, 2.6, fwidth(phase));
	float time = t * motion;
	float wave = sin(phase - time * 1.23) * resolved * smoothstep(0.18, 0.76, silt.b);
	vec2 current = texture(deposits_map, skew * vec2(0.034, 0.091) - wind * time * 0.022).rg - 0.5;
	vec2 tilt = (current * 0.084 + wind * 0.024 * wave) * detail * (0.47 + 0.53 * shoal);
	vec3 normal = normalize(slope + vec3(tilt.x, 0.0, tilt.y));
	float facing = clamp(dot(eye, normal), 0.0, 1.0);
	float fresnel = 0.048 + 0.79 * pow(1.0 - facing, 3.0);
	vec3 ray = reflect(-eye, normal);
	vec2 canopy = p.xz + ray.xz * 32.0 / max(0.15, ray.y);
	float opening = smoothstep(0.28, 0.79, texture(deposits_map, canopy / 79.0).a);
	vec3 sky = mix(vec3(0.023, 0.047, 0.031), vec3(0.079, 0.18, 0.17), opening);
	float depth = smoothstep(0.54, 0.81, shore);
	vec3 water = mix(peat * 0.39 + vec3(0.015, 0.026, 0.015), vec3(0.008, 0.024, 0.023), depth);
	water += sky * (0.21 + 0.88 * fresnel) * (0.82 + 0.085 * wave);
	water += vec3(0.006, 0.009, 0.008) * max(0.0, wave) * opening;
	float raft = (1.0 - smoothstep(0.56, 0.65, shore)) * smoothstep(0.49, 0.85, 0.70 * silt.b + 0.30 * silt.a);
	finish = mix(0.93 - 0.34 * damp, 0.19 + 0.51 * raft, pool);
	return mix(peat, mix(water, vec3(0.102, 0.126, 0.032), raft * 0.68), pool);
}
