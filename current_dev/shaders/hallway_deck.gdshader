shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// Four channels per sample are the remaining deposit, original deposit,
// fresh suds and spare padding. The same points are used by the twin pads
// and the inspector display. Tile seams remain visible through wet patches.
uniform sampler2D wear : repeat_enable, filter_linear_mipmap;
uniform sampler2D panels : repeat_enable, filter_linear_mipmap;
uniform sampler2D deposits : repeat_disable, filter_linear;
uniform vec2 footprint;
uniform vec3 centers;
uniform vec3 chemistry;
varying vec2 deck;

void vertex() {
	deck = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

float strip(float d, float half_size, float softness) {
	return 1.0 - smoothstep(half_size, half_size + softness, abs(d));
}

void fragment() {
	vec2 p = deck;
	vec3 scratches = texture(wear, p * 1.16).gbr;
	vec3 noise = texture(wear, p * 0.41).rgb;
	vec3 metal = texture(panels, p * vec2(0.31, 0.5)).rgb;
	float detail = 1.0 - smoothstep(0.008, 0.065, length(fwidth(p)));
	float fleck = (scratches.g - 0.4) * 0.12 * detail;
	vec2 tile = abs(fract((p + vec2(0.0, 1.0)) / vec2(1.6, 2.0)) - 0.5);
	vec2 gap = (vec2(0.5) - tile) * vec2(1.6, 2.0);
	float edge = min(gap.x, gap.y);
	float seam = smoothstep(0.002, 0.014, edge);
	float bevel = strip(edge - 0.017, 0.002, 0.004) * detail;
	float bolt = strip(length(gap - vec2(0.058)) - 0.011, 0.002, 0.003) * detail;
	float gutter = smoothstep(2.86, 2.89, abs(p.x));
	vec3 coating = mix(vec3(0.25, 0.315, 0.37), vec3(0.069, 0.12, 0.16), gutter);
	coating *= (0.58 + metal.r * 0.43 + noise.g * 0.27 + fleck);
	coating *= (0.3 + 0.7 * seam + bevel * 0.26 - 0.58 * bolt);
	float drain = strip(abs(p.x) - 3.23, 0.133, 0.025);
	coating *= 1.0 - drain * (0.32 + 0.5 * strip(fract(p.y * 9.6) - 0.5, 0.18, 0.02));
	float boundary = strip(abs(p.x) - 2.88, 0.038, 0.006);
	coating = mix(coating, vec3(0.83, 0.49, 0.12), boundary * seam * (0.91 + fleck));
	float lane = min(abs(p.y + 4.0), abs(p.y + 12.0));
	float warning = strip(lane - 0.95, 0.107, 0.01);
	float stripe = smoothstep(0.45, 0.52, fract((abs(p.x) - lane * 0.77) * 2.4));
	coating = mix(coating, mix(vec3(0.018, 0.032, 0.054), vec3(0.94, 0.48, 0.075), stripe),
		warning * seam * (0.88 + fleck));
	coating *= 1.0 - 0.24 * strip(lane, 0.79, 0.06);

	// Read one of the three stacked bay maps. Warp only the fringe so
	// the visible stain centre stays registered with the physical pad.
	int bay = int(clamp(floor((4.0 - p.y) / 8.0), 0.0, 2.0));
	vec2 local = (p - vec2(centers[bay], -float(bay) * 8.0)) / footprint + 0.5;
	vec2 warped = local + 0.057 * (scratches.rg - 0.43) + 0.038 * (noise.gb - 0.48);
	vec3 soil = texture(deposits, vec2(warped.x, (warped.y + float(bay)) / 3.0)).rgb;
	soil *= 1.0 - smoothstep(0.448, 0.5, max(abs(local.x - 0.5), abs(local.y - 0.5)));
	float residue = soil.r * (0.87 + 0.36 * scratches.b);
	float dirt = smoothstep(0.025, 0.26, residue);
	float shine = smoothstep(0.018, 0.29, soil.g - soil.r);
	float foam = smoothstep(0.30, 0.84, soil.b * (0.33 + 1.14 * scratches.r));
	float waterline = strip(residue - 0.18, 0.036, 0.094) * detail;
	vec3 pigment = vec3(0.51, 0.118, 0.028) * (0.64 + 0.8 * noise.g);
	if (chemistry[bay] > 1.5) {
		// A thin film of lubricant catches the observation windows.
		float phase = 26.0 * noise.r + 4.8 * scratches.g + 5.0 * VIEW.z;
		vec3 sheen = 0.5 + 0.5 * cos(vec3(phase) + vec3(0.0, 2.5, 4.0));
		pigment = vec3(0.021, 0.012, 0.039) + sheen * (0.026 + 0.11 * waterline);
	} else if (chemistry[bay] > 0.5) {
		pigment = vec3(0.16, 0.49, 0.044) * (0.56 + 0.73 * noise.r);
		vec2 bubble = fract(p * 8.1) - 0.5 + 0.27 * (noise.rb - 0.47);
		pigment += vec3(0.41, 0.64, 0.2) * strip(length(bubble) - 0.16, 0.014, 0.05)
			* smoothstep(0.44, 0.78, noise.b) * detail;
	} else {
		// Alternating boot impressions in clay tracked in from the apron.
		vec2 boot = mat2(vec2(0.86, 0.51), vec2(-0.51, 0.86)) * ((local - 0.5) * footprint);
		boot.x -= mod(floor(boot.y / 0.48), 2.0) * 0.17 - 0.085;
		boot.y = mod(boot.y, 0.48) - 0.24;
		float sole = 1.0 - smoothstep(0.88, 1.02, length(boot * vec2(13.0, 6.3)));
		pigment *= 1.0 - sole * (0.21 + 0.48 * strip(fract((boot.y + abs(boot.x) * 0.42) * 27.0) - 0.5, 0.26, 0.08));
	}
	pigment *= (1.19 - 0.72 * residue + 0.34 * scratches.b) * (0.76 + 0.24 * seam);
	pigment += vec3(0.32, 0.27, 0.18) * waterline;
	coating = mix(coating, pigment, dirt);
	coating = mix(coating, vec3(0.72, 0.89, 0.91), foam);

	// Project the overhead strips and the windows into the polished deck.
	// The reflected light slides with the eye. Its edge sharpens after a pass.
	vec3 ray = reflect(normalize(vec3(p.x, 0.0, p.y) - CAMERA_POSITION_WORLD), vec3(0, 1, 0));
	vec2 ceiling = p + ray.xz * (4.12 / max(0.02, ray.y));
	float frost = (1.0 - shine) * 0.34 + 0.134 + abs(fleck);
	float light = strip(abs(ceiling.x + fleck) - 1.14, 0.078, frost)
		* strip(mod(ceiling.y, 4.0) - 2.0, 1.23, 0.48 + frost);
	float panes = strip(abs(ceiling.x) - 6.4, 1.13, 1.89) * (0.68 + 0.29 * noise.r);
	float grazing = 0.08 + 0.48 * pow(1.0 - ray.y, 2.0) + 0.31 * shine;
	vec3 glow = grazing * (light * vec3(0.52, 0.78, 1.0) + panes * vec3(0.31, 0.51, 0.71));
	glow *= (0.76 + noise.g * 0.46) * (1.0 - 0.83 * dirt) * seam;
	glow += vec3(0.06, 0.28, 0.36) * foam;
	ALBEDO = OUTPUT_IS_SRGB ? pow(coating, vec3(1.0 / 2.2)) * 0.9 : coating;
	EMISSION = OUTPUT_IS_SRGB ? pow(glow, vec3(1.0 / 2.2)) * 0.84 : glow;
	ROUGHNESS = clamp(0.38 + 0.16 * scratches.g - 0.26 * shine - 0.17 * dirt + foam * 0.46, 0.18, 0.8);
	METALLIC = 0.31 * (1.0 - dirt);
	SPECULAR = 0.47;
}
