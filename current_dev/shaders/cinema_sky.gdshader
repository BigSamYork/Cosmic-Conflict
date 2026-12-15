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

vec3 aerial_sky(vec3 ray, vec2 uv, vec3 sun) {
	bool dawn = elevation == 3;
	bool high = elevation == 2;
	float altitude = ray.y + (high ? 0.23 : 0.038);
	float front = max(dot(sun, ray), 0.0);
	float sun_haze = pow(front, 5.0);
	float low = exp(-abs(altitude) * (high ? 16.0 : 5.1));
	vec3 zenith = high ? vec3(0.0017, 0.0065, 0.019) : vec3(0.063, 0.122, 0.211);
	vec3 sunset = dawn ? vec3(1.98, 0.766, 0.236) : vec3(0.932, 0.556, 0.288);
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
