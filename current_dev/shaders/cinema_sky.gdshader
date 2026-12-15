shader_type sky;
#include "stellar_field.gdshaderinc"

uniform sampler2D panorama : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D weather_map : repeat_enable, filter_linear_mipmap;
uniform vec3 solar_direction = vec3(0.3, 0.5, -0.84);
uniform int elevation = 0; // orbit, launch pad, upper atmosphere, dawn

vec3 orbital_sky(vec3 ray, vec2 uv) {
	// The panorama supplies reflected planetary light. The planet and the sun
	// are placed independently, so leave its painted disc below the horizon.
	vec3 p = texture(panorama, vec2(uv.x, 0.025 + uv.y * 0.195)).rgb;
	vec3 haze = texture(weather_map, uv * vec2(1.0, 1.5)).rgb;
	float altitude = dot(ray, normalize(vec3(0.32, 0.91, 0.23)));
	float dust = exp(-8.0 * abs(altitude + (haze.r - 0.5) * 0.3));
	vec3 color = vec3(0.00058, 0.00145, 0.00355) + p * 0.065;
	color += vec3(0.0041, 0.0053, 0.0073) * dust * smoothstep(0.23, 0.71, haze.g);
	color += star_map(ray, 81.0, 0.032 + dust * 0.033, 5.0) * 0.86;
	color += star_map(ray.yzx, 162.0, 0.049 + dust * 0.076, 19.0) * 0.19;
	return color;
}

// A pair of pixels can span the 1 -> 0 longitude wrap. Use their short
// angular separation for mip selection to avoid a blurred vertical stripe.
vec3 dawn_sample(sampler2D map, vec2 uv) {
	vec2 dx = dFdx(uv);
	vec2 dy = dFdy(uv);
	dx.x -= round(dx.x);
	dy.x -= round(dy.x);
	return textureGrad(map, uv, dx, dy).rgb;
}

vec3 dawn_sky(vec3 ray, vec2 uv, vec3 sun) {
	// At low angles the short wavelengths are scattered out of the sun's
	// direct path. Keep this warm layer thin below the blue overhead sky.
	float h = ray.y + 0.031;
	float cd = clamp(dot(ray, sun), 0.0, 1.0);
	float a = length(ray - sun);
	float band = exp(-abs(h) * 10.8);
	vec3 blue = mix(vec3(0.008, 0.020, 0.053), vec3(0.106, 0.203, 0.322), exp(-max(h, 0.0) * 4.8));
	vec3 rim = mix(vec3(0.554, 0.366, 0.305), vec3(1.68, 0.39, 0.068), pow(cd, 11.0));
	vec3 color = mix(blue, rim, band);
	color += dawn_sample(panorama, uv) * vec3(0.142, 0.107, 0.14);

	// High streaks and a low, more densely packed bank. Offset the shadow
	// sample toward the light for a thin bright edge on the darker clouds.
	// Longitude wraps in the observation window. Both banks must cover a
	// whole number of texture widths across the sky to meet at the meridian.
	vec2 q = vec2(uv.x, 0.31 + h * 0.76);
	vec3 cirrus = dawn_sample(weather_map, q);
	float veil = smoothstep(0.37, 0.76, 0.59 * cirrus.r + 0.41 * cirrus.g);
	vec2 low_uv = vec2(uv.x, 0.575 + h * 1.92 + cirrus.g * 0.004);
	vec3 clouds = dawn_sample(weather_map, low_uv);
	float front = 0.58 * clouds.g + 0.42 * clouds.r;
	float occlusion = smoothstep(0.374, 0.671, front) * exp(-abs(h - 0.059) * 9.6);
	float slope = front - dot(dawn_sample(weather_map, low_uv + vec2(0.0004, -0.0022)).rg, vec2(0.42, 0.58));
	vec3 mist = mix(vec3(0.213, 0.178, 0.225), vec3(0.913, 0.334, 0.125), exp(-abs(h - 0.069) * 6.7));
	color = mix(color, mist, veil * 0.46);
	vec3 deck = mix(vec3(0.053, 0.044, 0.059), mist, clamp(0.183 + slope * 2.13, 0.0, 1.0));
	color = mix(color, deck, occlusion * 0.89);

	float disc = 1.0 - smoothstep(0.0086, 0.0108, a);
	float corona = 0.0012 / (a * a + 0.00078) + 0.085 * pow(cd, 23.0);
	color += vec3(1.00, 0.53, 0.18) * (corona + disc * 12.0) * exp(-1.62 * occlusion);
	vec3 lower = vec3(0.023, 0.037, 0.061) + vec3(0.087, 0.06, 0.053) * clouds.r;
	float glint = pow(max(0.0, dot(ray.xz, sun.xz)), 99.0) * clouds.g;
	lower += vec3(0.92, 0.26, 0.083) * glint;
	return mix(color, lower, 1.0 - smoothstep(-0.007, 0.028, h));
}

vec3 aerial_sky(vec3 ray, vec2 uv, vec3 sun) {
	if (elevation == 3) { return dawn_sky(ray, uv, sun); }
	bool high = elevation == 2;
	float altitude = ray.y + (high ? 0.23 : 0.038);
	float front = max(dot(sun, ray), 0.0);
	float sun_haze = pow(front, 5.0);
	float low = exp(-abs(altitude) * (high ? 16.0 : 5.1));
	vec3 zenith = high ? vec3(0.0017, 0.0065, 0.019) : vec3(0.063, 0.122, 0.211);
	vec3 sunset = vec3(0.932, 0.556, 0.288);
	vec3 horizon = mix(vec3(0.244, 0.373, 0.50), sunset, sun_haze);
	vec3 color = mix(zenith, horizon, low);
	vec3 reference = texture(panorama, uv).rgb;
	color += reference * vec3(0.038, 0.045, 0.065);
	color += vec3(0.004, 0.060, 0.255) * exp(-abs(altitude - 0.044) * 12.0);

	// Look through a shallow layer with a finite horizon. More distant cloud
	// is bluer and lower contrast, near crests cast shadows down the deck.
	float height = high ? -altitude : altitude;
	vec2 p = (ray.xz * vec2(0.5, 1.0)) / sqrt(height * height + 0.007);
	vec2 light_step = normalize(sun.xz + vec2(0.001)) * vec2(0.0008, 0.0016);
	vec2 uv0 = p * (high ? 0.038 : 0.022) + vec2(0.27, 0.54);
	vec3 weather = texture(weather_map, uv0).rgb;
	float front_deck = texture(weather_map, uv0 * 0.47 - 0.14).r;
	float bank = weather.r * 0.46 + weather.g * 0.29 + front_deck * 0.25;
	float shade = dot(texture(weather_map, uv0 + light_step).rg, vec2(0.46, 0.29)) + front_deck * 0.25;
	float high_veil = texture(weather_map, p * vec2(0.037, 0.109) + 0.11).g;
	float cover = smoothstep(high ? 0.33 : 0.47, 0.77, bank);
	float light = clamp(0.53 + 1.28 * (bank - shade) - 0.4 * cover, 0.0, 1.0);
	vec3 edge = mix(vec3(0.66, 0.72, 0.77), sunset, 0.18 + sun_haze * 0.76);
	vec3 shadow = mix(vec3(0.074, 0.118, 0.185), vec3(0.19, 0.162, 0.18), sun_haze);
	vec3 cloud = mix(shadow, edge, light);
	float reach = smoothstep(-0.016, 0.16, height);
	color += edge * 0.11 * smoothstep(0.49, 0.81, high_veil) * reach;
	color = mix(color, cloud, reach * cover * (high ? 0.96 : 0.64));
	if (high) {
		color = mix(color, vec3(0.036, 0.103, 0.192), reach * 0.81 * (1.0 - cover));
	} else {
		color = mix(color, vec3(0.058, 0.060, 0.065), smoothstep(0.0, 0.11, -height));
	}
	float radius = length(ray - sun);
	float disc = 1.0 - smoothstep(0.0062, 0.0084, radius);
	float glare = 0.0057 / (radius * radius + 0.0034) + 0.185 * sun_haze;
	color += vec3(1.0, 0.73, 0.45) * (glare + 6.0 * disc) * exp(-2.5 * cover * reach);
	return color;
}

void sky() {
	vec3 ray = normalize(EYEDIR);
	vec3 c = elevation == 0 ? orbital_sky(ray, SKY_COORDS) :
			aerial_sky(ray, SKY_COORDS, normalize(solar_direction));
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	c = pow(c, vec3(0.454545));
#endif
	COLOR = c;
}
