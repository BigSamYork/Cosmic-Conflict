shader_type sky;
global uniform vec3 sector_ambient;
global uniform float graphics_tier;
uniform float sun_height = 0.25;
uniform float icy_mix : hint_range(0.0, 1.0) = 0.0;
uniform float city_mix : hint_range(0.0, 1.0) = 0.0;
uniform float swamp_mix : hint_range(0.0, 1.0) = 0.0;
uniform float ocean_mix : hint_range(0.0, 1.0) = 0.0;
uniform float desert_mix : hint_range(0.0, 1.0) = 0.0;
uniform float atmosphere_mix : hint_range(0.0, 1.0) = 0.0;
uniform vec3 horizon_haze = vec3(0.15, 0.22, 0.29);
uniform float weather_time = 0.0;
uniform vec3 storm_direction = vec3(0.0, 1.0, 0.0);
uniform float storm_glow = 0.0;
uniform float surface_time = 0.0;
uniform sampler2D cloud_atlas : hint_default_black, repeat_enable, filter_linear_mipmap;
uniform float planet_visibility : hint_range(0.0, 1.0) = 1.0;

// The title, training flight and standalone material previews keep the
// original projection. A charted flight supplies the local star catalog.
uniform bool charted = false;
uniform mat3 chart_frame;
uniform vec2 chart_offset;
uniform vec3 chart_veil;
uniform vec3 chart_core;
uniform vec4 chart_sun;
uniform vec4 chart_points[12];
uniform vec3 chart_colors[12];

#include "stellar_field.gdshaderinc"
#include "celestial_bodies.gdshaderinc"

vec3 local_stars(vec3 ray, float pixel) {
	vec3 light = vec3(0.0);
	for (int i = 0; i < 12; i++) {
		vec3 delta = ray - chart_points[i].xyz;
		float separation = dot(delta, delta);
		if (separation < 0.00056) {
			float radius = chart_points[i].w;
			float width = radius * radius + pixel * pixel * 0.73;
			float u = separation / width;
			float core = 1.63 * exp(-u) + 0.049 * exp(-0.074 * u);
			light += chart_colors[i] * core * radius * radius / width;
		}
	}
	return light;
}

vec3 deep_space(vec3 ray) {
	// Directional projection keeps the dust continuous across longitude zero
	// and the poles. Denser material hides both stars and the light behind it.
	vec2 sky;
	vec3 field;
	vec3 detail;
	if (charted) {
		// New approaches can look along the old projection plane. Blend in
		// its perpendicular face before gas filaments stretch into lines.
		sky = ray.xy;
		float side = smoothstep(0.50, 0.84, abs(ray.x));
		vec2 fine = -1.91 * chart_offset.yx;
		vec2 a = ray.xy * vec2(0.32, 0.51) + ray.z * 0.091 + chart_offset;
		vec2 b = ray.zy * vec2(0.32, 0.51) + ray.x * 0.091 + chart_offset;
		field = mix(texture(cloud_atlas, a + vec2(0.147, 0.22)).rgb,
			texture(cloud_atlas, b + vec2(0.52, 0.65)).rgb, side);
		detail = mix(texture(cloud_atlas, ray.xy * vec2(0.84, 1.75) + fine + vec2(0.413, 0.761)).rgb,
			texture(cloud_atlas, ray.zy * vec2(0.84, 1.75) + fine + vec2(0.29, 0.14)).rgb, side);
	} else {
		vec3 normal = normalize(vec3(-0.29, 0.90, 0.31));
		vec3 along = normalize(cross(normal, vec3(0.0, 0.0, 1.0)));
		sky = vec2(dot(ray, along), dot(ray, normal));
		field = texture(cloud_atlas, sky * vec2(0.32, 0.51) + ray.z * 0.091 + vec2(0.147, 0.22)).rgb;
		detail = texture(cloud_atlas, sky * vec2(0.84, 1.75) + vec2(0.413, 0.761)).rgb;
	}
	float arch = sky.y + (field.r - 0.5) * 0.18 + (detail.r - 0.5) * 0.062;
	float width = 0.060 + 0.20 * field.b;
	float diffuse = exp(-(arch * arch) / (width * width));
	float core = exp(-abs(arch) * 14.3);
	float dust = smoothstep(0.24, 0.77, field.r * 0.64 + detail.g * 0.36);
	float clear = 1.0 - 0.83 * dust * diffuse;
	float clusters = diffuse * smoothstep(0.30, 0.93, 0.71 * detail.r + 0.29 * field.g);
	vec3 light = mix(vec3(0.004, 0.0072, 0.012), vec3(0.014, 0.0084, 0.0065), detail.b);
	if (charted) {
		light = mix(chart_veil, chart_core, smoothstep(0.19, 0.82, 0.64 * detail.b + 0.36 * field.g));
	}
	vec3 glow = light * (0.41 * diffuse + core * 0.94 + clusters) * (0.33 + field.g) * clear;
	vec3 stars = star_map(ray, 86.0, 0.032 + 0.107 * clusters, 5.0) * 1.72;
	if (graphics_tier > 0.5) {
		stars += star_map(ray.yzx, 169.0, 0.043 + 0.33 * clusters, 19.0) * 0.48;
	}
	if (graphics_tier > 1.5) {
		stars += star_map(ray.zxy, 251.0, 0.082 + clusters * 0.51, 37.0) * 0.15;
	}
	return vec3(0.00065, 0.00137, 0.0031) + glow + stars * clear;
}

vec3 polar_curtain(vec3 ray, float seconds) {
	// Two tilted folds drift independently of the stellar plane. Vertical
	// rays elongate above a narrow green fringe and fade toward violet.
	vec2 drift = vec2(0.0008, -0.00021) * seconds;
	vec2 p = vec2(ray.x * 0.64 + ray.z * 0.37, ray.y * 0.07);
	vec3 sheet = texture(cloud_atlas, p * 0.46 + vec2(0.318, 0.346) + drift).rgb;
	float height = ray.y + 0.15 * ray.x + 0.21 * ray.z;
	float lower = height - 0.152 - (sheet.r - 0.5) * 0.23 - 0.057 * sin(12.0 * p.x + 0.032 * seconds);
	float upper = lower - 0.23 + 0.109 * sin(9.2 * p.x - 0.026 * seconds);
	float fold = exp(-abs(lower) * (lower > 0.0 ? 9.3 : 41.0));
	float arc = fold + 0.63 * exp(-abs(upper) * (upper > 0.0 ? 12.4 : 35.0));
	vec3 filament = texture(cloud_atlas, vec2(p.x * 1.63 - 0.032 * ray.y + 0.021 * sheet.r, p.y) - drift).rgb;
	float wisps = smoothstep(0.29, 0.81, filament.b * 0.68 + sheet.b * 0.32);
	vec3 color = mix(vec3(0.016, 0.225, 0.145), vec3(0.079, 0.043, 0.173), smoothstep(0.014, 0.154, lower));
	return arc * color * (0.15 + wisps * 0.97) * smoothstep(0.18, 0.66, sheet.g + 0.32 * sheet.r);
}

vec3 lower_sky(vec3 ray, vec3 sun, vec3 space, vec3 direct) {
	float altitude = max(ray.y, 0.0);
	float toward = max(dot(ray, sun), 0.0);
	float dawn = 1.0 - smoothstep(0.01, 0.23, sun_height);
	float night = 1.0 - smoothstep(-0.47, -0.06, sun_height);
	float ignis = max(0.0, 1.0 - icy_mix - city_mix - swamp_mix - ocean_mix - desert_mix);
	vec3 tint = pow(max(sector_ambient, vec3(0.0)), vec3(1.78));
	vec3 horizon = pow(horizon_haze, vec3(2.2));

	// The upper sky loses the red dust and low canopy humidity first.
	// The lower layer is mixed with the same extinction color as the ground.
	float humidity = 0.069 + 0.083 * swamp_mix + 0.06 * ocean_mix + 0.063 * desert_mix;
	float haze = exp(-altitude / humidity);
	vec3 zenith = vec3(0.034, 0.092, 0.18) + vec3(0.046, 0.092, 0.116) * (swamp_mix + icy_mix);
	zenith = mix(zenith, vec3(0.034, 0.046, 0.09), city_mix + ignis);
	vec3 scatter = mix(zenith, vec3(0.35, 0.48, 0.55), 0.73 * exp(-altitude * 3.5));
	scatter = mix(scatter, vec3(0.377, 0.217, 0.125), ignis * exp(-altitude * 2.3));
	scatter = mix(scatter, vec3(0.732, 0.34, 0.108), desert_mix * exp(-altitude * 4.35));
	scatter = mix(scatter, vec3(0.16, 0.123, 0.237), city_mix * 0.72);
	scatter = mix(scatter, vec3(0.238, 0.389, 0.338), swamp_mix * haze);
	float near_sun = pow(toward, 7.0);
	vec3 key = mix(vec3(0.926, 0.934, 1.0), vec3(1.22, 0.518, 0.192), clamp(dawn + ignis * 0.67 + desert_mix * 0.26, 0.0, 1.0));
	scatter += key * near_sun * (0.083 + 0.22 * haze);
	vec3 sky = scatter * tint;
	sky += space * (0.025 + 0.89 * night) * smoothstep(0.02, 0.31, altitude);
	if (icy_mix > 0.0) {
		sky += icy_mix * polar_curtain(ray, surface_time) * (0.116 + 1.15 * night);
	}

	// Project independent layers onto the high anvil and the lower, wind-
	// sheared deck. The finite horizon avoids a singularity at grazing angles.
	float seconds = mix(surface_time, weather_time, ocean_mix);
	vec2 wind = vec2(0.00056, -0.00024) * seconds;
	vec2 flow = vec2(icy_mix * 0.47 + city_mix * 0.23 + swamp_mix * 0.18,
			ocean_mix * 0.37 + desert_mix * 0.61 + swamp_mix * 0.23);
	float elevation = max(0.046, ray.y + 0.062);
	vec2 plane = ray.xz * vec2(0.5, 1.0) * inversesqrt(elevation * elevation + 0.0028);
	vec2 high_uv = plane * 0.024 + wind * 0.35 + vec2(0.48, 0.47) + flow;
	vec4 high = texture(cloud_atlas, high_uv);
	vec2 uv = plane * vec2(0.041, 0.044 + 0.021 * ignis) - wind + flow - 0.13;
	vec4 base = texture(cloud_atlas, uv);
	// Approximate a shallow volume with layers along the same viewing ray.
	// The offset samples receive less light when a thicker bank lies between
	// the near cloud and the sun.
	float detail = graphics_tier > 0.5 ? texture(cloud_atlas, uv * 2.87 + wind * 0.72).a : 0.5;
	float thickness = 0.084 * ocean_mix + 0.052 * city_mix + 0.045 * ignis - 0.091 * desert_mix;
	float mass = 0.67 * base.a + 0.18 * high.a + 0.097 * detail + 0.053 * base.r;
	float cover = smoothstep(0.462, 0.654, mass + thickness);
	float canopy = smoothstep(0.017, 0.122, ray.y);
	float upper = smoothstep(0.40, 0.761, 0.71 * high.a + 0.29 * high.r + ocean_mix * 0.126);
	float overcast = max(0.77 * upper, cover);
	float edge = smoothstep(0.38, 0.50, mass + thickness) * (1.0 - cover);
	vec2 light_offset = normalize(sun.xz) * vec2(0.0011, 0.0022);
	float ahead = texture(cloud_atlas, uv + light_offset).a;
	float behind = graphics_tier > 0.5 ? texture(cloud_atlas, uv + light_offset * 3.4).a : ahead;
	float third = graphics_tier > 1.5 ? texture(cloud_atlas, uv + light_offset * 9.8).a : behind;
	float path = smoothstep(0.378, 0.837, 0.45 * ahead + 0.32 * behind + 0.23 * third);
	float shade = 0.31 * path + 0.28 * cover + 0.22 * upper;
	float lit = clamp(0.71 - shade + (base.a - ahead) * 0.31 - 0.13 * ocean_mix, 0.0, 1.0);
	vec3 shadow = mix(vec3(0.054, 0.085, 0.139), horizon * 0.53 + vec3(0.018, 0.021, 0.033), ignis + city_mix + desert_mix);
	shadow *= 1.0 - ocean_mix * 0.57;
	vec3 bright = mix(vec3(0.661, 0.734, 0.83), vec3(0.35, 0.258, 0.225), ignis);
	bright = mix(bright, key, 0.72 * near_sun);
	vec3 cloud = mix(shadow, bright, lit) * tint;
	vec3 veil = mix(shadow, bright, 0.30 + 0.29 * high.a) * tint;
	sky = mix(sky, veil, upper * 0.74 * canopy);
	sky = mix(sky, cloud, cover * canopy * 0.97);
	sky += key * tint * edge * (0.06 + near_sun * 0.46) * canopy;
	sky = mix(sky, horizon * tint * (0.96 + 0.08 * base.a), haze * 0.81);

	float attenuation = exp(-4.09 * overcast - haze * (1.02 + 1.29 * ignis));
	float direct_power = smoothstep(-0.044, 0.007, ray.y) * (1.0 - night);
	vec3 dust_filter = mix(vec3(1.0), vec3(1.0, 0.419, 0.119), min(1.0, haze + ignis * 0.58 + desert_mix * 0.24));
	sky += direct * dust_filter * direct_power * (attenuation + 0.012) * 1.36;
	float beam = 0.0023 / (dot(ray - sun, ray - sun) + 0.0012);
	sky += key * direct_power * beam * attenuation;
	if (city_mix > 0.0) {
		vec4 city_tex = textureLod(cloud_atlas, ray.xz * vec2(0.29, 0.31) + ray.y * 0.069, 5.3);
		float district = smoothstep(0.26, 0.74, 0.68 * city_tex.a + 0.32 * city_tex.r);
		vec3 city = mix(vec3(0.067, 0.080, 0.152), vec3(0.319, 0.127, 0.059), district);
		sky += city_mix * city * (0.19 + 0.86 * district) * (0.23 + upper * canopy * 0.64) * exp(-6.4 * abs(ray.y)) * (0.41 + night);
	}
	if (ocean_mix > 0.0 && storm_glow > 0.0) {
		float separation = max(0.0, 1.0 - dot(ray, storm_direction));
		// The small return illuminates the underside first. The anvil
		// scatters a lower, broader flash through its uneven thickness.
		float bank = 0.45 * high.a + 0.29 * base.a + 0.26 * detail;
		float scattered = exp(-separation * 13.0) * (0.021 + 0.18 * bank) * (0.19 + cover);
		float lobe = exp(-separation * 56.0) * (0.12 + 0.44 * bank + 0.18 * lit);
		float core = exp(-separation * 290.0) * (0.48 + 0.49 * bank);
		vec3 pulse = vec3(0.29, 0.49, 0.92) * scattered + vec3(0.39, 0.56, 1.0) * lobe;
		pulse += vec3(0.82, 0.89, 1.0) * core;
		pulse *= storm_glow * ocean_mix * canopy;
		sky += max(1.0 - sky, vec3(0.0)) * (1.0 - exp(-pulse));
	}
	return mix(horizon * tint, sky, smoothstep(-0.055, 0.016, ray.y));
}

void sky() {
	vec3 ray = normalize(EYEDIR);
	vec3 sun = normalize(vec3(-0.44, sun_height, -1.0));
	float pixel = clamp(length(fwidth(ray)) * 0.56, 0.00008, 0.014);
	vec3 bearing = charted ? chart_frame * ray : ray;
	vec3 space = deep_space(bearing);
	vec4 solar = solar_disc(ray, sun, pixel, 1.0);
	if (charted) {
		space += local_stars(bearing, pixel);
		solar.rgb *= chart_sun.rgb;
		if (chart_sun.w > 0.0) {
			vec3 companion = normalize(vec3(-0.44 + chart_sun.w, sun_height + chart_sun.w * 0.31, -1.0));
			vec4 second = solar_disc(ray, companion, pixel, 0.73);
			solar.rgb = solar.rgb * second.a + second.rgb * vec3(0.39, 0.74, 1.56);
			solar.a *= second.a;
		}
	}
	vec3 color = space * solar.a + solar.rgb;
	if (atmosphere_mix > 0.0) {
		color = mix(color, lower_sky(ray, sun, space, solar.rgb), atmosphere_mix);
	}
	// The sky body occludes background stars throughout the reveal, even
	// when the first visible part of it is a nearly unlit silhouette.
	color = lunar_disc(color, ray, pixel);
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	color = pow(max(color, vec3(0.0)), vec3(1.0 / 2.2));
#endif
	COLOR = color;
}
