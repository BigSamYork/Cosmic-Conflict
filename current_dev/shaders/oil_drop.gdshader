shader_type spatial;
render_mode unshaded;

// xyz in terminal space and the tension remaining at the neck in w.
uniform vec4 station_drop;

void vertex() {
	float y = clamp(NORMAL.y, 0.0, 1.0);
	float pinch = 0.62 * station_drop.w;
	float radius = 1.0 - pinch * smoothstep(0.0, 1.0, y);
	float slope = -6.0 * pinch * y * (1.0 - y);
	VERTEX.xz *= radius;
	NORMAL.y = NORMAL.y * radius - (1.0 - y * y) * slope;
	NORMAL = normalize(NORMAL);
}

void fragment() {
	// Undo the dock rotation without introducing the drop's changing aspect.
	mat3 dock = mat3(normalize(MODEL_MATRIX[0].xyz), normalize(MODEL_MATRIX[1].xyz), normalize(MODEL_MATRIX[2].xyz));
	vec3 n = normalize(NORMAL);
	vec3 ray = transpose(dock) * mat3(INV_VIEW_MATRIX) * reflect(-VIEW, n);
	float rim = 1.0 - clamp(dot(n, VIEW), 0.0, 1.0);
	float fresnel = 0.045 + 0.955 * pow(rim, 5.0);
	// The same banks of ceiling fixtures as the slick. Broaden narrow
	// reflections on the curved drop as they approach pixel size.
	vec2 ceiling = station_drop.xz + ray.xz * (40.7 - station_drop.y) / max(0.04, ray.y);
	vec3 rows = abs(abs(ceiling.x) - vec3(26.0, 52.0, 74.0));
	float width = clamp(fwidth(ceiling.x), 0.8, 7.5);
	float strip = 1.0 - smoothstep(0.3, 1.6 + width, min(rows.x, min(rows.y, rows.z)));
	float fixtures = 1.0 - smoothstep(3.9, 7.6, abs(mod(ceiling.y - 1.75, 16.5) - 8.25));
	strip *= mix(fixtures, 0.67, smoothstep(3.0, 12.0, fwidth(ceiling.y)));
	strip *= smoothstep(0.08, 0.35, ray.y) * (1.0 - smoothstep(148.0, 156.0, abs(ceiling.y)));
	vec3 lamps = mix(vec3(0.49, 0.68, 0.87), vec3(0.90, 0.68, 0.44), step(0.0, ceiling.x));
	vec3 room = mix(vec3(0.038, 0.055, 0.065), vec3(0.21, 0.27, 0.32), smoothstep(-0.18, 0.75, ray.y));
	room += lamps * strip * 7.5 / (1.0 + width * 0.28);
	vec3 oil = vec3(0.004, 0.0025, 0.002) + room * fresnel;
	if (station_drop.y > -12.0) {
		// Repair-bay work lights produce a narrow catchlight under the hull.
		float glint = max(0.0, dot(ray, normalize(vec3(-sign(station_drop.x), 0.46, -0.38))));
		oil += vec3(0.69, 0.84, 0.96) * (1.9 * pow(glint, 54.0) + 0.12 * pow(rim, 2.0));
	}
	ALBEDO = OUTPUT_IS_SRGB ? pow(oil, vec3(1.0 / 2.2)) : oil;
}
