#include "palette.gdshaderinc"
#include "arrival_curve.gdshaderinc"
#include "sea_swell.gdshaderinc"
#include "pursuit_shadow.gdshaderinc"
#ifndef ARRIVAL_FADE
#include "tempest_wake.gdshaderinc"
#endif

uniform sampler2D sea_detail : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D shelf_color : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D cloud_atlas : repeat_enable, filter_linear_mipmap;
uniform float sun_height = 0.25;
uniform vec3 storm_direction = vec3(0.0, 1.0, 0.0);
uniform float storm_glow = 0.0;
uniform vec3 storm_cloud;
uniform vec3 storm_contact;
global uniform float graphics_tier;
global uniform vec3 sector_ambient;

varying vec3 position_on_course;
varying vec2 water_position;
varying vec3 swell; // Course-space height derivatives and crest compression.

void vertex() {
	water_position = VERTEX.xz;
	swell = vec3(0.0);
	if (VERTEX.y > -8.0) {
		vec3 offset = sea_swell(water_position, swell);
		float edge = 1.0 - smoothstep(218.0, 288.0, abs(VERTEX.x));
		VERTEX += offset * edge;
		swell *= edge;
#ifndef ARRIVAL_FADE
		if (wake_drive.x > 0.0 && pursuit_shape.z > 0.0) {
			vec2 q = wake_frame(VERTEX.xz);
			if (q.y > -26.0 && q.y < 116.0 && abs(q.x) < 76.0) {
				VERTEX.y += wake_lift(q);
			}
		}
#endif
	}
	position_on_course = VERTEX;
	VERTEX = arrival_local_position(VERTEX, MODEL_MATRIX);
#ifdef ARRIVAL_FADE
	// The cloud layer hides the transition. Preserve opaque depth for the
	// detailed waves so the lower horizon mesh cannot paint over them.
	if (effect_opacity <= 0.0) { VERTEX = vec3(0.0); }
#endif
}

// The same projected anvil, lower deck and wind as lower_sky in sky.gdshader.
// Sample a broader cone as the surface becomes rougher. Below the horizon
// an intervening swell returns the dark body colour instead of more sky.
vec3 reflected_clouds(vec3 ray, vec3 sun, float roughness, out float exposure) {
	vec2 wind = vec2(0.00056, -0.00024) * wave_time;
	float elevation = max(0.046, ray.y + 0.062);
	vec2 plane = ray.xz * vec2(0.50, 1.0) * inversesqrt(elevation * elevation + 0.0028);
	vec2 upper_uv = plane * 0.024 + wind * 0.35 + vec2(0.48, 0.84);
	vec2 lower_uv = plane * vec2(0.041, 0.044) - wind + vec2(-0.13, 0.24);
	float blur = 1.44 + 5.2 * roughness + 1.8 * (1.0 - smoothstep(0.0, 0.22, ray.y));
	vec4 upper = textureLod(cloud_atlas, upper_uv, blur - 0.5);
	vec4 lower = textureLod(cloud_atlas, lower_uv, blur);
	float mass = 0.67 * lower.a + 0.18 * upper.a + 0.053 * lower.r + 0.132;
	float cover = smoothstep(0.462, 0.654, mass);
	float anvil = smoothstep(0.40, 0.761, 0.71 * upper.a + 0.29 * upper.r + 0.126);
	float haze = exp(-max(0.0, ray.y) / 0.129);
	float veil = max(0.77 * anvil, cover);
	float ahead = graphics_tier > 0.5 ? textureLod(cloud_atlas,
		lower_uv + normalize(sun.xz) * vec2(0.0037, 0.0075), blur).a : lower.a;
	float lit = clamp(0.58 - 0.31 * smoothstep(0.38, 0.84, ahead) -
		0.28 * cover - 0.22 * anvil + (lower.a - ahead) * 0.27, 0.0, 1.0);
	float halo = pow(max(0.0, dot(ray, sun)), 8.0);
	vec3 clear = mix(vec3(0.035, 0.090, 0.18), vec3(0.32, 0.43, 0.48), exp(-3.8 * max(0.0, ray.y)));
	vec3 cloud = mix(vec3(0.024, 0.037, 0.061), vec3(0.61, 0.69, 0.76), lit);
	vec3 sky = mix(clear + 0.084 * halo, cloud, veil);
	sky = mix(sky, vec3(0.0494, 0.122, 0.184), 0.81 * haze);
	exposure = exp(-4.09 * veil - haze) * smoothstep(-0.06, 0.07, sun_height);
	return mix(vec3(0.013, 0.029, 0.035), sky, smoothstep(-0.14, 0.036, ray.y));
}

#ifndef ARRIVAL_FADE
// Return white water and entrained air separately: the submerged bubbles
// scatter green light even in the gaps between rafts of surface foam.
vec2 tempest_wash(vec2 q, vec4 broad, vec4 fine, float footprint, inout vec2 slope) {
	float z = q.y;
	float x = abs(q.x);
	float age = max(0.0, z - 26.0);
	float fade = (1.0 - smoothstep(38.0, 158.0, z)) * smoothstep(-26.0, -15.0, z);
	float power = fade * wake_drive.x;
	float d = x - wake_beam(z) + (broad.a - 0.5) * 2.0;
	float crest = exp(-0.1*d*d);
	float shoulder = 1.0 - smoothstep(0.0, 96.0, z);
	float ridge = d + 8.0 + 1.7 * sin(z * 0.27 + broad.r * 3.0);
	float wave = (crest + 0.55 * exp(-0.13*ridge*ridge)) * shoulder;
	// Each submerged outlet sheds an expanding, sinuous jet. The upstream
	// noise is water-locked; the fine bubbles are carried aft with the flow.
	float eddy = sin(0.38 * z - wave_time * 6.1 + sign(q.x) * 1.7);
	float axis = x - 13.6 + (eddy + 3.0 * (broad.a-0.5)) * (0.74 + age * 0.026);
	float width = 2.5 + age * 0.135;
	float jet = exp(-axis*axis / (width*width)) * smoothstep(22.0, 28.0, z);
	float transom = (1.0 - smoothstep(12.0, 19.0 + age*0.08, x)) * smoothstep(22.0, 32.0, z);
	float crosswave = z * 0.395 + 0.009 * x*x;
	float current = jet + (0.31 + 0.19 * cos(crosswave)) * transom;
	float bubbles = broad.b * 0.65 + fine.b * 0.35;
	vec2 churn = broad.rg - 0.5;
	if (graphics_tier > 0.5) {
		vec2 stream = vec2(q.x + 1.2 * eddy, z - wave_time * 39.0);
		vec4 froth = textureLod(sea_detail, stream / vec2(16.0, 35.0) + churn * 0.071,
			max(0.0, log2(footprint * 15.0)));
		churn += (froth.rg - 0.5) * 0.82;
		bubbles = mix(bubbles, froth.b, 0.43);
		if (graphics_tier > 1.5) {
			vec4 lace = textureLod(sea_detail, stream.yx / vec2(11.0, 6.0) + churn.yx * 0.096,
				max(0.0, log2(footprint * 34.0)));
			bubbles += (lace.b - 0.28) * 0.38;
			churn += (lace.rg - 0.5) * 0.48;
		}
	}
	float broken = 0.44 + 0.72 * broad.a + 0.41 * fine.a;
	float churning = power * (wave + current);
	vec2 aft = pursuit_shadow.zw;
	vec2 outward = vec2(aft.y, -aft.x) * sign(q.x);
	slope += power * (-0.23 * d * crest * shoulder * (outward - aft * 0.354)
		- 0.14 * transom * sin(crosswave) * aft);
	slope += churn * min(1.0, churning) * 0.52;
	float white = smoothstep(0.23, 0.92, churning * broken + 0.94 * bubbles - 0.29);
	return vec2(white * min(1.0, churning * 2.1) * (0.56 + 0.63 * bubbles), min(1.0, churning * broken));
}
#endif

void fragment() {
	vec3 eye = normalize(mat3(INV_VIEW_MATRIX) * VIEW);
	vec3 course_eye = eye * mat3(MODEL_MATRIX);
	float range_m = length(VERTEX);
	vec2 p = water_position;
	if (position_on_course.y < -8.0) {
		// Project the lower horizon mesh onto the mean waterline so its
		// drift field meets the last un-displaced edge of a streamed tile.
		p += (1.0 - arrival_curvature) * 7.2 * course_eye.xz / max(0.026, course_eye.y);
	}
	float footprint = length(fwidth(p));
	float relief = 1.0 - smoothstep(0.70, 5.8, footprint);
	float detail = 1.0 - smoothstep(0.09, 1.16, footprint);
	float approach = 1.0;
	float mist = 0.0;
#ifdef ARRIVAL_FADE
	approach = arriving_detail(effect_opacity, arrival_curvature);
	mist = arrival_mist(range_m, effect_opacity);
#endif
	vec2 drift = wave_time * vec2(0.68, 0.33);
	vec4 roll = texture(sea_detail, (p - 2.2 * drift) / 181.0);
	vec4 broad = texture(sea_detail, (p - drift) / 56.0 + (roll.rg - 0.5) * 0.024);
	vec4 fine = graphics_tier > 0.5 ? texture(sea_detail, (vec2(-p.y, p.x) - drift.yx * 0.62) / 19.0) : broad;
	float shelter = smoothstep(0.09, 0.81, UV.y);
	float slick = 0.49 * broad.a + 0.14 * fine.a + 0.37 * roll.a;
	float film = smoothstep(0.08, 0.71, UV.x) * smoothstep(0.37, 0.63, slick);
	film *= (1.0 - smoothstep(90.0, 237.0, range_m)) * (1.0 - 0.68 * shelter);
	vec2 ripple = (roll.rg - 0.5) * 0.129 + (broad.rg - 0.5) * 0.228 * relief;
	if (graphics_tier > 0.5) {
		ripple += vec2(fine.g - 0.5, 0.5 - fine.r) * 0.098 * detail;
	}
	if (graphics_tier > 1.5) {
		vec2 capillary = texture(sea_detail, (p + drift * 0.31) / 6.7).rg;
		ripple += (capillary - 0.5) * 0.055 * detail;
	}
	vec2 slope = swell.xy / max(0.68, 1.0 - 0.47 * swell.z);
	slope += ripple * (1.0 - 0.76 * film) * mix(0.45, 1.0, approach);
	vec2 trail = vec2(0.0);
#ifndef ARRIVAL_FADE
	if (wake_drive.x > 0.0 && pursuit_shape.z > 0.0 && position_on_course.y > -8.0) {
		vec2 q = wake_frame(position_on_course.xz);
		if (q.y > -26.0 && q.y < 158.0 && abs(q.x) < 78.0) {
			trail = tempest_wash(q, broad, fine, footprint, slope);
		}
	}
#endif
	vec3 normal = normalize(MODEL_NORMAL_MATRIX * vec3(-slope.x, 1.0, -slope.y));
	// The short, steep wake ripples may turn a shading normal behind
	// the visible wave face. Keep its reflection above the grazing limit.
	if (trail.y > 0.0) {
		normal = normalize(normal + eye * max(0.0, 0.025 - dot(eye, normal)));
	}
	vec3 ray = reflect(-eye, normal);
	float facing = clamp(dot(eye, normal), 0.0, 1.0);
	float grazing = 1.0 - facing;
	float fresnel = 0.021 + 0.979 * pow(grazing, 5.0);

	// Compression estimates breaking water independently of height.
	// Foam stays in sheltered wash but not across the whole slick.
	float compression = swell.z + (0.049 * broad.a + 0.038 * roll.a - 0.044);
	float breaking = smoothstep(0.117, 0.214, compression);
	float wash = shelter * (0.28 + 0.39 * broad.a + 0.30 * fine.b);
	float foam = min(1.0, breaking + wash) * (1.0 - 0.69 * film);
	float froth = 0.71 * broad.b + 0.29 * fine.b;
	float bubbles = smoothstep(0.17, 0.71, froth + 0.13 * (broad.a - 0.5));
	foam *= (0.079 + 0.82 * mix(0.17, bubbles, relief)) * approach;
	foam *= 1.0 - smoothstep(94.0, 443.0, range_m);
	foam = max(foam, min(1.0, trail.x));
	float roughness = 0.245 + 0.163 * (1.0 - detail) + 0.083 * abs(swell.z);
	roughness = mix(roughness, 0.115, film) + 0.34 * foam;

	vec3 sun = normalize(vec3(-0.44, sun_height, -1.0));
	float exposure;
	vec3 sky = reflected_clouds(ray, sun, roughness, exposure);
	float key = max(0.0, dot(ray, sun));
	float lobe = mix(53.0, 221.0, detail) * (1.0 + 0.89 * film);
	float sun_glint = (pow(key, lobe) + 0.072 * pow(key, 25.0)) * exposure;
	float transmission = smoothstep(-0.14, 0.21, swell.z);
	float illuminated = 0.62 + 0.38 * max(0.0, dot(sun, normal));
	vec3 body = mix(vec3(0.003, 0.013, 0.023), vec3(0.008, 0.047, 0.063), transmission * illuminated);
	body += vec3(0.007, 0.039, 0.043) * breaking * (0.44 + broad.a) * grazing * approach;
	body += vec3(0.032, 0.172, 0.184) * trail.y * illuminated;
	if (shelter > 0.0 && range_m < 143.0) {
		// Refraction displaces the view, not the bed. Shorter vertical
		// paths reveal shell fragments in the shallows around the piles.
		vec2 bed = (position_on_course.xz - 2.7 * slope - course_eye.xz * 2.1) / 31.0;
		vec3 seabed = textureLod(shelf_color, bed, max(0.0, log2(max(0.001, footprint * 33.0)))).rgb;
		if (OUTPUT_IS_SRGB) { seabed = pow(seabed, vec3(2.2)); }
		float depth = shelter * smoothstep(0.23, 0.84, facing) * (1.0 - smoothstep(54.0, 142.0, range_m));
		body += seabed * vec3(0.042, 0.148, 0.112) * depth * (1.0 - film);
	}

	// A thin, fragmented mineral oil layer damps capillaries. The
	// interference changes only the grazing return, not the deep water.
	float thickness = 1.63 * slick + 0.33 * grazing + 0.075 * fine.g;
	vec3 bands = cos(TAU * (thickness * vec3(0.94, 1.12, 1.37)));
	vec3 sheen = bands * vec3(0.037, 0.022, 0.041) * smoothstep(0.19, 0.78, grazing);
	body = mix(body, vec3(0.008, 0.014, 0.019), film * 0.71);
	float reflectance = (0.074 + 0.78 * fresnel) * (1.0 - 0.26 * roughness);
	vec3 water = mix(body, sky, reflectance) + sheen * film * (0.32 + reflectance);
	water += vec3(1.0, 0.88, 0.70) * sun_glint * (0.22 + 1.64 * fresnel);
	vec3 whitecap = mix(vec3(0.19, 0.26, 0.29), vec3(0.62, 0.70, 0.71), bubbles * illuminated);
	whitecap += vec3(0.28, 0.31, 0.32) * trail.y * illuminated;
	water = mix(water, whitecap, foam);
	vec3 tint = pow(max(sector_ambient, vec3(0.0)), vec3(1.78));
	water = max(vec3(0.0), water) * tint;
	if (storm_glow > 0.0) {
		// Find the point on the finite return channel closest to this
		// wave's reflected ray. Ripples break up the image without a
		// screen-space streak, including when an aircraft intercepts it.
		vec3 surface = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
		vec3 origin = storm_contact - surface;
		vec3 axis = storm_cloud - storm_contact;
		vec3 across = axis - ray * dot(ray, axis);
		float height = clamp(-dot(across, origin) / max(0.001, dot(across, across)), 0.0, 1.0);
		vec3 path = origin + height * axis;
		float gap = max(0.0, 1.0 - dot(ray, path) / max(0.025, length(path)));
		float gloss = mix(384.0, 890.0, film);
		float arc = exp(-gap * gloss) * (0.19 + 0.36 * fresnel) * (1.0 - 0.76 * foam);
		float sheet = exp(-13.0 * max(0.0, 1.0 - dot(ray, storm_direction))) * (0.06 + 0.14 * fresnel);
		float wash = exp(-length(origin) * 0.104) * (0.085 + 0.44 * foam + 0.10 * broad.a);
		water += (vec3(0.71, 0.82, 1.0) * arc + vec3(0.39, 0.59, 1.0) * (sheet + wash)) * storm_glow;
	}
	water = highlight_rolloff(water);
	EMISSION = OUTPUT_IS_SRGB ? pow(water, vec3(1.0 / 2.2)) : water;
	NORMAL = normalize(mat3(VIEW_MATRIX) * normal);
#ifdef RIG_REFLECTION
	float reach = graphics_tier > 1.5 ? 280.0 : 160.0;
	if (range_m < reach) {
		vec4 reflected = reflected_structure(VERTEX, reflect(-VIEW, NORMAL),
			PROJECTION_MATRIX, INV_PROJECTION_MATRIX, graphics_tier, roughness);
		float confidence = (1.0 - smoothstep(0.54 * reach, reach, range_m)) * reflected.a;
		confidence *= (1.0 - foam) * (1.0 - smoothstep(0.15, 0.55, roughness));
		float return_light = 0.16 + 0.58 * fresnel + 0.13 * shelter;
		EMISSION = mix(EMISSION, reflected.rgb, confidence * return_light);
	}
#endif
	ALBEDO = palette_to_output(mix(vec3(0.051, 0.115, 0.142), vec3(0.52, 0.59, 0.59), foam));
	ROUGHNESS = roughness;
	SPECULAR = 0.078;
#ifndef ARRIVAL_FADE
	float contact = pursuit_contact(position_on_course.xz);
	ALBEDO *= contact;
	EMISSION *= contact;
	SPECULAR *= contact;
#endif
#ifdef ARRIVAL_FADE
	EMISSION = mix(EMISSION, arrival_scatter(sector_ambient), mist);
	ALBEDO *= 1.0 - mist;
	SPECULAR *= 1.0 - mist;
#endif
}
