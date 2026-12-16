shader_type canvas_item;
render_mode unshaded, blend_mix;

uniform sampler2D cloud_atlas : repeat_enable, filter_linear_mipmap;
uniform vec3 cloud_tint;
uniform vec3 course_position;
uniform mat3 view_rays;
uniform float density;
uniform vec2 offset;
global uniform vec3 sector_ambient;
global uniform float graphics_tier;

// Sample a tilted volume in course coordinates. A pilot crossing the layer
// sees the same banks swell, split and recede even if the camera rolls.
vec4 vapour(vec3 point) {
	vec2 low = point.xz * vec2(0.0015, 0.00123) + point.y * vec2(0.00043, -0.00087);
	vec4 field = texture(cloud_atlas, low + offset, 1.65);
	vec2 wind = vec2(point.x - point.z * 0.52, point.y - point.z * 0.52);
	vec4 curls = texture(cloud_atlas, wind * 0.00281 + field.rg * 0.042 - offset, 1.45);
	float mass = 0.54 * field.a + 0.25 * curls.a + 0.21 * field.r;
	float scatter = 0.71 * field.r + 0.29 * curls.g;
	return vec4(mass, scatter, field.g, curls.r);
}

void fragment() {
	vec3 ray = normalize(view_rays * vec3(UV.x * 2.0 - 1.0, 1.0 - UV.y * 2.0, -1.0));
	// A slanted sightline through the bank traverses more droplets.
	float distance_m = max(0.0, course_position.y - 179.0) / max(0.22, -ray.y);
	float span = 63.0 + 347.0 * (1.0 - exp(-distance_m / 343.0));
	vec4 cloud = vapour(course_position + ray * span);
	if (graphics_tier > 0.5) {
		cloud = mix(cloud, vapour(course_position + ray * (0.36 * span + 25.0)), 0.46);
	}
	float light = clamp(0.85 + 1.22 * (cloud.y - 0.5) + 0.39 * (cloud.w - 0.5) +
			0.32 * ray.y - 0.30 * ray.x, 0.3, 1.38);
	float bright = smoothstep(0.42, 0.77, cloud.z + 0.10 * (cloud.x - 0.5));
	vec3 color = cloud_tint * sector_ambient * (light + 0.17 * bright);
	// The dense centre extinguishes both surfaces. Individual wisps
	// appear first and linger on the far side as the ground resolves.
	float edge = (cloud.x - 0.47) * 3.05 + 0.29 * (1.0 + ray.y);
	float alpha = clamp(density + density * (1.0 - density) * edge, 0.0, 1.0);
	COLOR = vec4(pow(max(color, vec3(0.0)), vec3(1.0 / 2.2)), alpha);
}
