vec3 ignis_ground(vec3 scoria, vec3 p, vec3 eye, vec3 slope, vec3 weights, vec4 deposit,
		vec4 broad, float detail, float t, float motion, out vec3 glow, out float finish) {
	// Faults cross the sloping wall on the same metre scale as the floor.
	// The diffuse clasts have a separate scale and a different orientation.
	vec3 v = p / vec3(71.0, 61.0, 79.0);
	vec2 warp = (broad.bg - 0.5) * 0.063;
	vec2 seams = v.xz + warp;
	vec3 fault = texture(deposits_map, seams).rgb * weights.y
		+ texture(deposits_map, v.zy + vec2(0.83, 0.17)).rgb * weights.x
		+ texture(deposits_map, v.xy + vec2(0.12, 0.52)).rgb * weights.z;
	vec3 chip = texture(deposits_map, vec2(p.z - p.y * 0.88, p.x + p.y * 0.51) / 8.7).rgb;
	float grit = mix(0.51, chip.b, detail);
	float porous = smoothstep(0.29, 0.72, (fault.b + broad.b + grit) / 3.0);
	float exposed = smoothstep(0.22, 0.78, 0.42 * broad.b + 0.35 * deposit.g + 0.32 * slope.y);
	float ash = smoothstep(0.48, 0.73, 0.61 * broad.g + 0.29 * deposit.b + 0.23 * grit)
		* smoothstep(0.61, 0.98, slope.y);
	vec3 bank = mix(vec3(0.034, 0.033, 0.039), vec3(0.102, 0.072, 0.062), porous);
	vec3 stone = mix(bank, scoria * vec3(1.01, 0.93, 0.89), exposed * 0.77);
	stone = mix(stone, vec3(0.108, 0.093, 0.094), ash * 0.53);
	stone *= (0.54 + fault.g * 0.85) * (0.79 + 0.41 * grit);
	float joint = fault.r * (1.0 - ash * 0.75);
	stone *= 1.0 - 0.68 * joint;

	// Some faults have cooled completely. Old black glass survives on
	// raised lips, interrupted by vesicles and dust on flat ledges.
	float magma = smoothstep(0.37, 0.66, 0.59 * broad.b + 0.25 * deposit.b + 0.16 * fault.b);
	float glass = smoothstep(0.48, 0.72, fault.g + (grit - 0.51) * 0.16);
	glass *= (1.0 - ash) * (1.0 - joint) * (1.0 - magma * 0.65);
	finish = mix(0.82 + 0.12 * porous, 0.29, glass);
	float grazing = pow(1.0 - clamp(dot(slope, eye), 0.0, 1.0), 2.0);
	stone *= 1.0 - 0.35 * glass;
	stone += vec3(0.023, 0.020, 0.027) * glass * grazing;

	// Advect hot inclusions below the static crust. The aperture mask
	// controls every moving pixel, including the dim reflected red edge.
	vec2 flow = vec2(p.x + 0.37 * p.y, p.z - 0.91 * p.y) / vec2(21.0, 49.0);
	vec3 heat = texture(deposits_map, flow + vec2(0.011, 0.054) * t * motion).rgb;
	float core = smoothstep(0.32, 0.87, joint - 0.17 * (1.0 - grit));
	float temperature = magma * (0.63 + 0.37 * smoothstep(0.23, 0.69, heat.g));
	float molten = smoothstep(0.39, 0.91, 0.69 * core + 0.37 * heat.b) * core;
	float lip = texture(deposits_map, seams, 3.15).r * weights.y * (1.0 - ash);
	glow = vec3(0.41, 0.031, 0.003) * (joint + 0.29 * lip * detail) * magma;
	glow += temperature * (vec3(1.07, 0.17, 0.006) * core
		+ vec3(0.86, 0.53, 0.081) * molten * temperature);
	return stone;
}
