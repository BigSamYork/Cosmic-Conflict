shader_type spatial;
render_mode diffuse_lambert;
global uniform float graphics_tier;
uniform sampler2D swatch : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D deposits : repeat_enable, filter_linear_mipmap;
uniform vec3 lowland : source_color;
uniform vec3 highland : source_color;
uniform int biome = 0;
varying vec3 point;
varying vec3 slope;

void vertex() {
	point = VERTEX;
	slope = NORMAL;
}

void fragment() {
	// Tile in metres rather than stretching the islands to a single UV.
	// A second oblique projection carries strata across vertical faces.
	vec3 n = normalize(slope);
	vec4 mask = texture(deposits, point.xz / 295.0 + vec2(0.04, 0.13));
	vec2 bend = (mask.bg - 0.5) * 0.14;
	vec2 bed = point.xz + vec2(0.38, -0.81) * point.y;
	vec3 dust = texture(swatch, point.xz * 0.046 + bend).rgb;
	vec3 ledge = texture(swatch, vec2(-bed.y, bed.x) * 0.017 - bend).rgb;
	if (OUTPUT_IS_SRGB) {
		dust = pow(dust, vec3(2.2));
		ledge = pow(ledge, vec3(2.2));
	}
	float steep = 1.0 - smoothstep(0.50, 0.97, n.y);
	float contour = point.y + (mask.g - 0.5) * 106.0;
	float band = smoothstep(-34.0, 102.0, contour + 22.0 * steep);
	float layer = 0.5 + 0.5 * cos(contour * 0.61 + bend.x * 7.5);
	vec3 tone = mix(lowland, highland, band);
	if (OUTPUT_IS_SRGB) {
		tone = pow(tone, vec3(2.2));
	}
	vec3 mineral = mix(dust, ledge, mix(0.15 + 0.32 * mask.a, 0.9, steep));
	float luma = dot(mineral, vec3(0.23, 0.65, 0.12));
	vec3 surface = tone * (0.35 + 1.08 * sqrt(max(luma, 0.0)));
	surface *= 0.51 + 0.64 * mask.b + 0.14 * layer;
	surface *= 1.0 - 0.29 * steep;
	if (biome == 3) {
		surface = mix(surface, vec3(0.037, 0.20, 0.19), 1.0 - smoothstep(-1.0, 4.0, point.y));
	}
	if (biome == 0) {
		vec4 basalt = texture(deposits, bed / 81.0 + bend);
		float fissure = smoothstep(0.52, 0.9, basalt.r) * smoothstep(0.43, 0.78, mask.b);
		EMISSION = vec3(1.4, 0.13, 0.012) * fissure;
	}
	if (graphics_tier > 0.5) {
		vec4 grit = texture(deposits, bed / 6.5);
		float close = 1.0 - smoothstep(0.04, 1.2, length(fwidth(point)));
		surface *= 1.0 + (grit.b - 0.5) * close * 0.62;
		// Derivatives put relief in the same coordinate frame as the
		// coarse height mesh without storing tangents for an entire world.
		vec3 u = cross(dFdy(point), n);
		vec3 v = cross(n, dFdx(point));
		float height = luma * 0.17 + grit.a * 0.029;
		float area = dot(dFdx(point), u);
		vec3 gradient = (u * dFdx(height) + v * dFdy(height)) * sign(area) / max(abs(area), 0.00001);
		n = normalize(n - gradient * (0.44 * close / (1.0 + length(gradient))));
		NORMAL = normalize(mat3(VIEW_MATRIX) * n);
	}
	ALBEDO = OUTPUT_IS_SRGB ? pow(max(surface, vec3(0.0)), vec3(1.0 / 2.2)) * 0.91 : surface;
	ROUGHNESS = (biome == 1 ? 0.52 : 0.84) + 0.11 * steep;
	SPECULAR = (biome == 1 ? 0.52 : 0.21);
}
