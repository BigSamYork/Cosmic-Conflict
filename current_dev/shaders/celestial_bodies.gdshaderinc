// Angular coordinates in a tangent plane, with +Z facing the viewer. Only
// evaluate the detailed surface when the view ray can intersect the body.
vec2 disc_coords(vec3 ray, vec3 axis, float radius) {
	vec3 right = normalize(cross(axis, vec3(0.0, 1.0, 0.0)));
	vec3 up = cross(right, axis);
	return vec2(dot(ray, right), dot(ray, up)) / (radius * dot(ray, axis));
}

// The intervals are radial in the equatorial plane. Widen narrow divisions
// by the pixel footprint while reducing their contrast on distant arcs.
float ring_opacity(float r, float pixel, float inner, float outer) {
	float u = (r - inner) / (outer - inner);
	float edge = max(pixel, 0.008) / (outer - inner);
	float tape = smoothstep(-edge, 0.12 + edge, u) * (1.0 - smoothstep(0.88 - edge, 1.0 + edge, u));
	float first_gap = 0.86 * (1.0 - smoothstep(0.017, 0.026 + edge, abs(u - 0.672)));
	float second_gap = 0.62 * (1.0 - smoothstep(0.008, 0.013 + edge, abs(u - 0.255)));
	float fine = exp(-48.0 * pixel) * (0.101 * cos(168.0 * u) + 0.082 * sin(303.0 * u + sin(55.0 * u)));
	float density = 0.52 + 0.092 * cos(38.0 * u) + 0.17 * sin(7.5 * u - 1.95) + fine;
	return clamp(tape * density * (1.0 - first_gap) * (1.0 - second_gap), 0.0, 0.94);
}

vec4 solar_disc(vec3 ray, vec3 sun, float pixel, float disc_scale) {
	float radius = (0.015 - 0.0025 * icy_mix - 0.0016 * city_mix - 0.0014 * swamp_mix
		- 0.00375 * ocean_mix + 0.002 * desert_mix) * disc_scale;
	float angle = length(ray - sun);
	float glow = radius * radius / (angle * angle + radius * radius);
	vec3 color = vec3(0.33, 0.248, 0.152) * glow;
	float transmission = 1.0;
	if (angle < 2.4 * radius + pixel) {
		vec2 p = disc_coords(ray, sun, radius);
		float d = length(p);
		float limb = sqrt(max(0.0, 1.0 - d * d));
		float width = clamp(pixel / radius, 0.002, 0.28);
		float face = 1.0 - smoothstep(1.0 - width, 1.0 + width, d);
		vec3 photosphere = vec3(1.99, 1.58, 1.31) - vec3(0.93, 0.96, 1.01) * (1.0 - limb);
		color = mix(color, photosphere, face);
		transmission = 1.0 - face;
		if (desert_mix > 0.0 && disc_scale == 1.0) {
			vec2 tilt = mat2(vec2(0.94, -0.342), vec2(0.342, 0.94)) * p;
			float r = length(vec2(tilt.x, tilt.y / 0.36));
			float dust = ring_opacity(r, width * 1.7, 1.27, 1.96);
			float visible = tilt.y < 0.0 ? 1.0 : 1.0 - face;
			vec3 scatter = vec3(0.55, 0.33, 0.16) * (0.47 + 0.41 * glow);
			color = mix(color, scatter, dust * desert_mix * visible);
			transmission *= 1.0 - dust * desert_mix * visible;
		}
	}
	return vec4(color, transmission);
}

// A crater is a depressed floor, a steep shoulder and a broken lip. Give
// each basin its own radius and place smaller impacts on top of the ejecta.
vec2 basin(vec2 p, vec3 sun, float seed, float footprint) {
	vec3 k = field_noise(vec3(floor(p), seed));
	vec2 delta = fract(p) - (0.31 + 0.38 * k.xy);
	float radius = 0.069 + 0.219 * k.z * k.z;
	float r = length(delta) / radius;
	float lip = exp(-45.0 * (r - 1.0) * (r - 1.0));
	float floor_mask = 1.0 - smoothstep(0.63, 1.04, r);
	float slope = 0.33 * exp(-29.0 * (r - 1.12) * (r - 1.12))
			- 0.53 * exp(-17.0 * (r - 0.82) * (r - 0.82));
	float lighting = dot(delta, sun.xy) * slope / radius;
	float weight = 1.0 - smoothstep(0.21, 1.18, footprint / radius);
	return vec2(lighting, 0.16 * lip - 0.123 * floor_mask) * weight;
}

vec3 lunar_rock(vec3 n, vec3 sun, float pixel) {
	vec2 p = n.xy + n.z * vec2(0.17, -0.13);
	float seed = 1.0 + icy_mix + swamp_mix * 2.0 + ocean_mix * 3.0 + desert_mix * 4.0;
	vec2 offset = vec2(0.313, 0.852) * seed;
	vec3 plains = texture(cloud_atlas, 0.206 * p + offset).rgb;
	vec3 breccia = texture(cloud_atlas, 0.789 * p - offset).rgb;
	vec2 terrain = basin(p * 1.85 + offset, sun, seed, pixel * 1.85)
		+ basin(p * 4.35 - offset, sun, seed + 5.0, pixel * 4.35) * 0.81;
	if (graphics_tier > 0.5) {
		terrain += basin(p * 9.6 + offset, sun, seed + 10.0, pixel * 9.6) * 0.53;
		terrain += basin(p * 21.5 - offset, sun, seed + 13.0, pixel * 21.5) * 0.40;
	}
	vec3 base = vec3(0.39, 0.31, 0.259);
	base = mix(base, vec3(0.515, 0.624, 0.687), icy_mix);
	base = mix(base, vec3(0.34, 0.33, 0.27), swamp_mix);
	base = mix(base, vec3(0.29, 0.336, 0.39), ocean_mix);
	base = mix(base, vec3(0.44, 0.38, 0.296), desert_mix);
	float grain = 0.70 + plains.r * 0.33 + plains.g * 0.12 + (breccia.g - 0.5) * 0.29;
	float maria = smoothstep(0.35, 0.71, plains.r + (breccia.r - 0.5) * 0.28);
	float albedo = (grain + terrain.y) * (1.0 - 0.44 * maria);
	float nl = dot(n, sun) + terrain.x + (breccia.r - 0.5) * 0.13;
	float direct = pow(max(nl, 0.0), 0.75);
	return base * albedo * (direct + 0.009 + 0.011 * n.z);
}

vec3 storm_giant(vec3 n, vec3 sun, vec3 pole) {
	// Use the pole of the ring plane for the latitude bands. Near shear
	// boundaries the wind stretches clouds into eddies of unequal sizes.
	float latitude = dot(n, pole);
	vec2 p = vec2(n.x + 0.11 * n.z, latitude);
	vec2 storm = (p - vec2(-0.24, -0.086)) * vec2(4.82, 10.72);
	float distance2 = dot(storm, storm);
	float spin = exp(-distance2 * 0.53);
	vec2 haze = texture(cloud_atlas, p * vec2(0.106, 0.47) + vec2(0.352, 0.65)).rg;
	float warp = 0.057 * (haze.x - 0.5) + 0.009 * haze.y + 0.097 * storm.x * spin;
	float lat = latitude + warp;
	vec2 uv = vec2(p.x * 0.24 + 0.031 * haze.y, lat * 1.94) + vec2(0.075, 0.359);
	vec3 stream = texture(cloud_atlas, uv).rgb;
	float line = texture(cloud_atlas, vec2(n.x * 0.074, lat * 4.65 - 0.076)).r;
	float band = 0.44 + 0.15 * cos(lat * 21.4) + 0.13 * sin(40.7 * lat + haze.x)
		+ 0.25 * (line - 0.5) + 0.28 * (stream.r - 0.5) + 0.13 * (stream.g - 0.5);
	vec3 albedo = mix(vec3(0.167, 0.092, 0.073), vec3(0.85, 0.731, 0.592), clamp(band, 0.0, 1.0));
	albedo = mix(albedo, vec3(0.51, 0.258, 0.125), spin * (0.37 + 0.49 * stream.r));
	float direct = max(0.0, dot(n, sun));
	float rim = pow(1.0 - n.z, 3.7);
	return albedo * (0.019 + 0.90 * direct) + vec3(0.114, 0.149, 0.182) * rim * direct;
}

float satellite_ring(float r, float width, float inner, float outer, bool giant) {
	float opacity = ring_opacity(r, width, inner, outer);
	if (giant) {
		// The inner cloud is tenuous. An outlying belt is separated by
		// a much wider division than the grooves in the ice rings.
		opacity *= 0.46 + 0.59 * smoothstep(1.40, 1.55, r);
		opacity *= 0.06 + 0.94 * smoothstep(0.032, 0.055 + width, abs(r - 1.82));
	}
	return opacity;
}

vec3 lunar_disc(vec3 background, vec3 ray, float pixel) {
	bool giant = city_mix > 0.99;
	vec3 axis = normalize(giant ? vec3(0.34, 0.12, -1.0) : vec3(0.62, 0.3, -1.0));
	if (planet_visibility <= 0.0 || dot(ray, axis) < 0.97) {
		return background;
	}
	float radius = giant || icy_mix > 0.0 || ocean_mix > 0.0 ? 0.093 : 0.071;
	vec2 p = disc_coords(ray, axis, radius);
	float width = pixel / radius;
	float r = length(p);
	float body = 1.0 - smoothstep(1.0 - width, 1.0 + width, r);
	float tilt = giant ? 0.081 : 0.349;
	p = mat2(vec2(cos(tilt), sin(tilt)), vec2(-sin(tilt), cos(tilt))) * p;
	vec3 pole = giant ? vec3(0.0, 0.96461, 0.26368) : vec3(0.0, 0.932952, 0.36);
	vec3 sphere = vec3(p, sqrt(max(0.0, 1.0 - r * r)));
	vec3 sun = normalize(vec3(-0.78, 0.36 + sun_height * 0.42, 0.49));
	sun.xy = mat2(vec2(cos(tilt), sin(tilt)), vec2(-sin(tilt), cos(tilt))) * sun.xy;
	vec3 surface = vec3(0.0);
	if (body > 0.0) {
		surface = giant ? storm_giant(sphere, sun, pole) : lunar_rock(sphere, sun, width);
	}
	vec3 opaque = surface * planet_visibility;
	vec3 color = body >= 1.0 ? opaque : mix(background, opaque, body);
	if (giant || icy_mix > 0.0) {
		float inner = giant ? 1.22 : 1.31;
		float outer = giant ? 2.114 : 1.986;
		float t = -dot(sphere, pole) / max(0.001, dot(sun, pole));
		float shadow = satellite_ring(length(sphere + sun * t), width, inner, outer, giant);
		float ring_mix = giant ? 1.0 : icy_mix;
		color *= 1.0 - body * shadow * step(0.0, t) * 0.67 * ring_mix;
		vec3 ring = vec3(p, -p.y * pole.y / pole.z);
		float opacity = satellite_ring(length(ring), width * 1.6, inner, outer, giant);
		float path = length(cross(ring, sun));
		float lit = 1.0 - 0.83 * step(dot(ring, sun), 0.0) * (1.0 - smoothstep(0.94, 1.05, path));
		float visible = mix(1.0, step(sphere.z, ring.z), body);
		vec3 dust = giant ? vec3(0.52, 0.381, 0.271) : vec3(0.40, 0.52, 0.61);
		color = mix(color, dust * lit * planet_visibility, opacity * visible * ring_mix);
	}
	return color;
}
