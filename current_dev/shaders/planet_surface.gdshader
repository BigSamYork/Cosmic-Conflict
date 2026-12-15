shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_opaque;
global uniform vec3 sector_ambient;
global uniform float graphics_tier;
#include "palette.gdshaderinc"

uniform int terrain_style = 0;
uniform float reveal : hint_range(0.0, 1.0) = 1.0;
uniform float surface_time = 0.0;
uniform vec3 solar_direction = vec3(-0.3, 0.8, 0.5);
uniform sampler2D weather_map : repeat_enable, filter_linear_mipmap;
varying vec3 surface_direction;

void vertex() {
	surface_direction = normalize(VERTEX);
	NORMAL = surface_direction;
}

// Sample the packed fields on the unit sphere. No longitude seam or pinched
// texture at either pole. The half-width factor matches the 2:1 atlas.
vec3 fields(vec3 p, vec3 weight) {
	vec2 aspect = vec2(0.5, 1.0);
	return texture(weather_map, p.zy * aspect).rgb * weight.x
		+ texture(weather_map, p.xz * aspect + vec2(0.23, 0.56)).rgb * weight.y
		+ texture(weather_map, p.xy * aspect + vec2(0.67, 0.31)).rgb * weight.z;
}

float band(float x, float center, float width, float pixel) {
	float edge = max(0.001, pixel);
	return (1.0 - smoothstep(max(0.0, width - edge), width + edge, abs(x - center))) *
			width / max(width, edge * 0.66);
}

void fragment() {
	vec3 n = normalize(surface_direction);
	vec3 weights = n * n;
	weights *= weights;
	weights /= dot(weights, vec3(1.0));
	vec3 eye = normalize(transpose(mat3(MODEL_MATRIX)) * mat3(INV_VIEW_MATRIX) * VIEW);
	vec3 sun = normalize(solar_direction);
	float mu = dot(n, sun);
	float day = smoothstep(-0.104, 0.13, mu);
	float facing = clamp(dot(n, eye), 0.0, 1.0);
	float grazing = 1.0 - facing;
	float footprint = length(fwidth(n));
	vec3 seed = vec3(0.236, -0.72, 1.1) * float(terrain_style + 1);
	vec3 macro = fields(n * 0.59 + seed, weights);
	vec3 basins = fields(n * 1.26 + seed.yzx + (macro.r - 0.5) * 0.11, weights);
	vec3 crust = fields(n * 4.6 + seed.zxy, weights);
	float altitude = 0.69 * macro.r + 0.22 * basins.r + 0.09 * crust.r;
	float land = smoothstep(0.448, 0.478, altitude);
	float shelf = smoothstep(0.343, 0.474, altitude);
	float ice_cap = smoothstep(0.81, 0.91, abs(n.y) + 0.11 * (basins.r - 0.48));

	// Weather travels independently of the terrain. Zonal shear rolls long
	// water fronts into broken curls before the high clouds are composited.
	float turn = float(terrain_style - 4) * 1.083 + surface_time * 0.0014 + 0.137 * sin(n.y * 5.5 + 0.91) + 0.064 * (macro.r - 0.5);
	vec3 air = n;
	air.xz = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn))) * n.xz;
	// Rotate the projection weights with the air. Otherwise the equator can
	// be projected onto an edge-on plane and stretch into horizontal stripes.
	vec3 air_weights = air * air * air * air;
	air_weights /= dot(air_weights, vec3(1.0));
	vec3 cloud_frame = vec3(0.32, 0.67, 0.09) + (float(terrain_style) - 4.0) * vec3(0.47, 0.19, 0.77);
	vec3 spread = vec3(0.58, 1.17, 0.58);
	vec3 deck = fields(air * spread + cloud_frame, air_weights);
	vec3 cirrus = fields(air * 2.45 + vec3(0.0, 2.5, surface_time * 0.00038), air_weights);
	float billows = clamp(0.82 * deck.r + 0.21 * cirrus.r + 0.062 * (cirrus.b - 0.5), 0.0, 1.0);
	float fronts = smoothstep(0.28, 0.90, deck.g) * smoothstep(0.35, 0.64, billows);
	float clouds = smoothstep(0.496, 0.744, billows) * 0.78 + 0.19 * fronts;
	vec3 cloud_albedo = vec3(0.68, 0.716, 0.728);
	vec3 radiance = vec3(0.0);
	vec3 scattering = vec3(0.057, 0.194, 0.363);
	vec3 base = vec3(0.0);
	float water = 0.0;
	float detail = 1.0 - smoothstep(0.009, 0.038, footprint);

	if (terrain_style == 0) {
		// Faults are confined to volcanic provinces separated by older crust.
		float province = smoothstep(0.47, 0.65, macro.r + 0.082 * basins.g);
		float fault = 0.66 * basins.r + 0.27 * macro.r + 0.07 * crust.r;
		float rift = band(fault, 0.535, 0.009, fwidth(fault));
		float lava = (rift + 0.27 * smoothstep(0.71, 0.98, basins.g) * detail) * province;
		float vent = smoothstep(0.59, 0.79, crust.r) * province;
		base = mix(vec3(0.021, 0.018, 0.022), vec3(0.148, 0.066, 0.037), shelf * basins.r);
		base *= 0.79 + crust.r * 0.49;
		radiance = vec3(1.04, 0.093, 0.013) * (lava * 0.68 + vent * (0.082 + 1.2 * lava));
		cloud_albedo = vec3(0.32, 0.259, 0.221);
		clouds = clouds * 0.48 + 0.17 * smoothstep(0.58, 0.75, deck.r);
		scattering = vec3(0.35, 0.097, 0.045);
	} else if (terrain_style == 1) {
		float frozen = smoothstep(0.42, 0.53, altitude + 0.20 * abs(n.y));
		float crevasse = band(basins.r + crust.r * 0.08, 0.518, 0.012, fwidth(basins.r));
		float deep = smoothstep(0.28, 0.52, altitude);
		base = mix(vec3(0.008, 0.038, 0.069), vec3(0.059, 0.214, 0.306), deep);
		float snow = mix(0.68, 1.07, basins.r) + 0.096 * (crust.b - 0.5) * detail;
		vec3 glacier = mix(vec3(0.183, 0.381, 0.485), vec3(0.724, 0.826, 0.845), snow);
		glacier *= mix(vec3(1.0), vec3(0.25, 0.54, 0.67), crevasse * (1.0 - ice_cap));
		base = mix(base, glacier, frozen);
		water = 1.0 - frozen;
		clouds *= 0.62;
		scattering = vec3(0.112, 0.352, 0.56);
	} else if (terrain_style == 2) {
		float coast = band(altitude, 0.476, 0.035, fwidth(altitude));
		float districts = smoothstep(0.42, 0.665, basins.r) * (0.55 * land + 0.68 * coast);
		float blocks = smoothstep(0.52, 0.81, crust.r + 0.158 * crust.g);
		float corridors = smoothstep(0.70, 0.95, crust.g);
		// Keep the same urban districts as the little point lights merge at distance.
		float lamp = districts * mix(0.21, blocks * 0.62 + corridors * 0.42, detail);
		base = mix(vec3(0.011, 0.024, 0.043), vec3(0.106, 0.08, 0.100), land);
		vec3 hue = mix(vec3(0.95, 0.482, 0.183), vec3(0.232, 0.67, 0.97), smoothstep(0.43, 0.66, macro.r));
		radiance = hue * lamp * (1.0 - 0.82 * day);
		clouds *= 0.85;
		scattering = vec3(0.216, 0.142, 0.36);
		water = 1.0 - land;
	} else if (terrain_style == 3) {
		vec3 lagoon = mix(vec3(0.006, 0.029, 0.047), vec3(0.047, 0.203, 0.174), shelf);
		vec3 forest = mix(vec3(0.052, 0.135, 0.081), vec3(0.112, 0.166, 0.058), basins.r);
		float drainage = smoothstep(0.637, 0.92, basins.g) * (1.0 - smoothstep(0.47, 0.61, altitude));
		base = mix(lagoon, forest * (0.69 + crust.r * 0.57), land * (1.0 - drainage * 0.67));
		clouds += 0.095 * smoothstep(0.28, 0.63, cirrus.r);
		water = max(1.0 - land, drainage);
		scattering = vec3(0.11, 0.298, 0.30);
	} else if (terrain_style == 4) {
		base = mix(vec3(0.005, 0.022, 0.048), vec3(0.015, 0.107, 0.169), altitude);
		base += vec3(0.018, 0.038, 0.04) * smoothstep(0.62, 0.79, basins.r);
		base = mix(base, vec3(0.32, 0.51, 0.65), ice_cap * 0.77);
		clouds = 0.86 * smoothstep(0.476, 0.727, billows) + 0.24 * fronts;
		clouds += 0.10 * smoothstep(0.53, 0.72, cirrus.r);
		water = 1.0 - ice_cap;
	} else {
		vec3 basin = mix(vec3(0.115, 0.056, 0.043), vec3(0.54, 0.297, 0.106), shelf * basins.r);
		float sand = smoothstep(0.384, 0.675, altitude + 0.13 * crust.r);
		float dust = smoothstep(0.34, 0.73, 0.71 * basins.r + 0.29 * deck.r);
		vec3 dunes = vec3(0.58, 0.327, 0.166) * (0.76 + 0.33 * crust.r + 0.15 * basins.b);
		base = mix(basin, dunes, sand);
		base *= 1.0 - 0.32 * smoothstep(0.65, 0.935, macro.g);
		clouds = 0.19 * dust + clouds * 0.47;
		cloud_albedo = vec3(0.707, 0.495, 0.288);
		scattering = vec3(0.458, 0.184, 0.082);
	}

	clouds = clamp(clouds, 0.0, 0.98);
	float light = max(0.0, mu);
	float air_light = smoothstep(-0.17, 0.27, mu);
	float glint = max(0.0, dot(reflect(-eye, n), sun));
	float sun_path = (0.14 * pow(glint, 21.0) + 0.12 * pow(glint, 88.0) * detail) * water;
	base += vec3(0.71, 0.84, 0.96) * sun_path * smoothstep(0.0, 0.1, mu);
	if (graphics_tier > 0.5) {
		// Small parallax between the cloud deck and its shadow on the surface.
		vec3 shadow = fields((air + sun * 0.009) * spread + cloud_frame, air_weights);
		base *= 1.0 - smoothstep(0.46, 0.67, shadow.r) * 0.38 * day;
	}
	cloud_albedo *= 0.57 + 0.63 * cirrus.r + 0.15 * fronts;
	vec3 terrain = base * (0.017 + 0.093 * day + 0.94 * light);
	vec3 vapour = cloud_albedo * (0.010 + 0.095 * air_light + 0.98 * max(0.0, mu + 0.035));
	vec3 color = mix(terrain, vapour, clouds) * sector_ambient;
	color += radiance * (1.0 - clouds * 0.87);
	float twilight = exp(-abs(mu + 0.045) * 12.0);
	vec3 haze = mix(scattering, vec3(0.629, 0.203, 0.063), twilight * 0.70);
	float rim = 0.09 * grazing + 0.31 * pow(grazing, 4.0) + 0.46 * pow(grazing, 18.0);
	color = mix(color, haze * (0.046 + 0.83 * air_light + 0.14 * twilight), rim);
	color = highlight_rolloff(color) * reveal;
	ALBEDO = OUTPUT_IS_SRGB ? pow(color, vec3(1.0 / 2.2)) : color;
}
