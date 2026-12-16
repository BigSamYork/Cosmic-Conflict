uniform sampler2D cryo_snow_map : repeat_enable, filter_linear_mipmap_anisotropic;

vec3 cryo_ground(vec3 compacted, vec3 p, vec3 eye, vec3 slope, vec3 weights, vec4 deposit,
		vec4 broad, float detail, float t, float motion, out float finish) {
	mat2 wind_axis = mat2(vec2(0.92, 0.39), vec2(-0.39, 0.92));
	vec2 wind = wind_axis * p.xz;
	vec2 drift_uv = wind / vec2(52.0, 38.0) + (broad.rg - 0.5) * 0.046;
	vec2 drift = texture(cryo_snow_map, drift_uv).rg;
	vec2 scour = texture(cryo_snow_map, drift_uv * vec2(4.7, 5.9) + vec2(0.17, 0.82)).rg;
	float shelter = smoothstep(0.53, 0.99, slope.y - 0.16 * slope.x);
	float snow = smoothstep(0.22, 0.75, 0.49 * drift.g + 0.28 * deposit.a + 0.31 * shelter - 0.069);
	float grazing = pow(1.0 - clamp(dot(eye, slope), 0.0, 1.0), 3.5);

	// Deep cloudy beds run through vertical walls. Harder, fractured blue
	// ice is exposed on the floor and the windward edge of each shelf.
	float bed = p.y * 0.032 + (broad.a - 0.5) * 0.11;
	vec2 z_face = texture(cryo_snow_map, vec2(p.x * 0.018, bed)).rg;
	vec2 x_face = texture(cryo_snow_map, vec2(p.z * 0.019, bed)).rg;
	float inclusion = dot(x_face, vec2(0.29, 0.71)) * weights.x
		+ dot(z_face, vec2(0.29, 0.71)) * weights.z + broad.a * weights.y;
	vec3 wall = mix(vec3(0.052, 0.15, 0.24), vec3(0.30, 0.53, 0.65), inclusion);
	float channel = (1.0 - smoothstep(0.25, 4.7, p.y)) * smoothstep(0.09, 0.68, deposit.a + 0.18 * drift.g);
	float clear_ice = 0.47 + 0.38 * channel + 0.13 * broad.a;
	vec3 ice = mix(wall, compacted * vec3(0.77, 0.89, 0.99), clear_ice);
	vec3 ray = refract(-eye, slope, 0.762);
	vec2 below = vec2(p.z - 0.41 * p.y, p.x + 0.61 * p.y) / 57.0;
	below += vec2(ray.z, ray.x + 0.38 * ray.y) * 0.047;
	float buried = texture(cryo_snow_map, below).g;
	ice *= mix(vec3(0.59, 0.76, 0.89), vec3(1.04, 1.07, 1.04), buried);
	ice += vec3(0.084, 0.135, 0.154) * grazing * (0.66 + 0.34 * inclusion);

	// A broad diffuse cover accumulates in shaded recesses. Preserve
	// blue shadows and dissolve small crystal glints into the roughness.
	float relief = mix(0.578, 0.73 * drift.r + 0.27 * scour.r, detail);
	vec3 powder = mix(vec3(0.26, 0.40, 0.52), vec3(0.84, 0.91, 0.95), relief);
	powder *= (0.83 + 0.14 * shelter) * (0.94 + 0.1 * inclusion);
	float crystal = smoothstep(0.71, 0.83, scour.r) * detail;
	powder += vec3(0.11, 0.13, 0.15) * crystal * (grazing + 0.24);
	float blanket = snow * (0.43 + 0.56 * shelter) * (1.0 - 0.76 * channel);
	finish = mix(0.21 + 0.12 * inclusion, 0.92, blanket);
	vec3 ground = mix(ice, powder, blanket);
	if (motion > 0.0) {
		vec2 suspended = wind_axis * eye.xz * (0.32 / max(dot(eye, slope), 0.17));
		vec2 flow = (wind + suspended) / vec2(53.0, 39.0);
		vec2 drift_speed = vec2(0.056, 0.003) * t;
		float veil = texture(cryo_snow_map, flow - drift_speed).b;
		float wisp = texture(cryo_snow_map, flow * vec2(1.83, 1.52) + vec2(0.34, 0.51) - 2.36 * drift_speed).b;
		float plume = smoothstep(0.071, 0.65, 0.71 * veil + 0.51 * wisp);
		ground = mix(ground, vec3(0.78, 0.86, 0.92), plume * motion * (0.08 + 0.25 * shelter));
	}
	return ground;
}
