shader_type sky;
#include "stellar_field.gdshaderinc"

uniform sampler2D weather : repeat_enable, filter_linear_mipmap;
uniform bool compatibility;
uniform sampler2D planets : source_color, filter_linear_mipmap, repeat_disable;
uniform int sector = -1;

// A distant gas giant beyond the observation lounge. Intersect its rings
// separately so the near arcs cross the disc and the far arcs disappear.
void sky() {
	vec3 ray = EYEDIR;
	vec3 sun = normalize(vec3(-0.68, 0.28, -0.73));
	vec2 uv = ray.xy + vec2(0.52,0.17) * ray.z;
	vec3 dust = texture(weather, uv * 0.48).rgb;
	float cloud = sin(ray.x * 8.0 + ray.z * 4.3) * 0.043 + (dust.r - 0.5) * 0.21;
	float band = exp(-3.0 * abs(ray.y - ray.z * 0.17 + cloud)) * (0.62 + 0.67 * dust.g);
	vec3 col = vec3(0.002, 0.007, 0.012) + vec3(0.025, 0.072, 0.12) * band * band;
	col += 1.8 * star_map(ray, 60.0, 0.084, 7.0) + star_map(ray.yzx, 160.0, 0.088, 27.0);
	vec3 center = normalize(vec3(-0.018, 0.08, 1.0)) * 7.12;
	vec3 pole = normalize(vec3(0.21, 0.94, 0.228));
	float depth = dot(ray, center);
	vec3 q = depth * ray - center;
	float d2 = dot(q, q);
	float limit = 100.0;
	if (depth > 0.0) {
		col += vec3(0.12, 0.21, 0.36) * exp(-8.0 * abs(1.0 - d2));
		if (d2 < 1.0 && sector >= 0) {
			vec2 cell = vec2(float(sector % 3), float(sector / 3));
			vec2 disc = (vec2(-q.x, -q.y) * .48 + .5 + cell) / vec2(3., 2.);
			col = texture(planets, disc).rgb;
			if (compatibility) { col = pow(col, vec3(2.2)); }
		} else if (d2 < 1.0) {
			limit = depth - sqrt(1.0 - d2);
			vec3 normal = normalize(limit * ray - center);
			vec3 storm = texture(weather, vec2(normal.x * 0.19, normal.y * 0.76)).rgb;
			float lat = dot(normal, pole) + 0.014 * sin(normal.x * 7.0) + (storm.g - 0.52) * 0.043;
			float belt = sin(lat * 27.0) + 0.33 * sin(lat * 83.0 + 0.8 * cos(normal.z * 17.0));
			vec3 stripe = mix(vec3(0.28, 0.13, 0.076), vec3(0.92, 0.78, 0.56), 0.53 + 0.22 * belt + 0.21 * (storm.b - 0.5));
			col = stripe * (0.05 + 0.72 * max(dot(normal, sun), 0.0));
			col += vec3(0.06, 0.14, 0.24) * pow(d2, 8.0);
		}
	}
	float t = dot(pole, center) / max(0.001, dot(ray, pole));
	if (t < limit && sector < 0) {
		vec3 pos = t * ray - center;
		float radius = length(pos);
		float rings = smoothstep(1.11, 1.19, radius) * (1.0 - smoothstep(1.73, 1.78, radius));
		rings *= 0.60 + 0.23 * cos(27.0 * radius) + 0.12 * cos(188.0 * radius);
		float shadow = dot(pos, sun) < 0.0 ? smoothstep(0.9, 1.0, length(cross(pos, sun))) : 1.0;
		col = mix(col, vec3(0.76, 0.55, 0.34) * (0.10 + 0.90 * shadow), rings);
	}
	COLOR = compatibility ? pow(col, vec3(1.0 / 2.2)) : col;
}
