// Shared by the curved arrival and level flight. Vertex color, view and
// normals are supplied explicitly so the two passes use identical inputs.
#include "ground_swatch.gdshaderinc"

void ground_finish(vec3 eye, vec3 tint, out vec3 diffuse, out vec3 radiance,
		out float roughness, out float specular) {
	vec3 glow;
	vec3 stone = ground_color(position_on_course, eye, glow, roughness);
	vec3 n = normalize(course_normal);
	float footprint = length(fwidth(position_on_course));
	vec3 key = normalize(sector_key);
	float up = clamp(n.y, 0.0, 1.0);
	float smoothness = 1.0 - roughness;
	float pixel_detail = 1.0 - smoothstep(0.055, 0.52, footprint);

	// Convert local changes of reflectance into shallow grain only on
	// opaque, rough ground. The cap prevents a mip or a distant ridge
	// from changing the direction of a whole slope's illumination.
	if (graphics_tier > 0.5) {
		vec3 dx = dFdx(position_on_course);
		vec3 dy = dFdy(position_on_course);
		vec3 sx = cross(dy, n);
		vec3 sy = cross(n, dx);
		float area = dot(dx, sx);
		float height = dot(stone, vec3(0.24, 0.61, 0.15));
		vec3 gradient = (sx * dFdx(height) + sy * dFdy(height)) * sign(area) / max(abs(area), 0.00001);
		gradient *= 0.16 / (1.0 + length(gradient));
		n = normalize(n - gradient * pixel_detail * roughness);
	}
	float sun = clamp(dot(n, key), 0.0, 1.0);
	vec3 bounced = mix(vec3(0.26, 0.25, 0.28), vec3(0.46, 0.51, 0.56), up);
	// Vertex tint carries local sky visibility in a hollow.
	vec3 lit = stone * tint * (bounced + vec3(0.64, 0.59, 0.54) * sun);
	float facing = clamp(abs(dot(n, eye)), 0.0, 1.0);
	float grazing = pow(1.0 - facing, 4.0) * smoothness * smoothness;
	vec3 ray = reflect(-eye, n);
	float sky = smoothstep(-0.09, 0.51, ray.y);
	vec3 reflection = mix(vec3(0.05, 0.057, 0.068), vec3(0.22, 0.31, 0.39), sky);
	if (surface_id == 0) {
		reflection *= vec3(1.23, 0.81, 0.72);
	} else if (surface_id == 3) {
		reflection *= vec3(0.51, 0.79, 0.67);
	}
	float tier = clamp(graphics_tier * 0.5, 0.0, 1.0);
	float spec = pow(max(0.0, dot(ray, key)), mix(15.0, 116.0, smoothness));
	lit += tint * (reflection * grazing * (0.15 + 0.25 * tier)
		+ vec3(0.26, 0.228, 0.203) * spec * sun * smoothness * (0.41 + 0.59 * tier));

	// Fine detail on the outer range disappears into ash, ice haze or
	// suspended quartz. Keep thermal light local to the foreground.
	if (surface_id < 2 || surface_id == 5) {
		float haze = smoothstep(153.0, 431.0, abs(position_on_course.x));
		vec3 dust = surface_id == 5 ? vec3(0.52, 0.33, 0.17)
			: (surface_id == 1 ? vec3(0.42, 0.58, 0.69) : vec3(0.13, 0.082, 0.073));
		lit = mix(lit, dust, haze * 0.46);
		glow *= 1.0 - 0.88 * haze;
	}
	// Retain diffuse headlamp response and bound specular highlights at
	// shallow angles while keeping true thermal and fixture emission.
	roughness = max(roughness, mix(0.38, 0.29, facing));
	specular = (0.14 + 0.21 * smoothness) * (0.79 + 0.16 * tier) * (0.39 + 0.61 * facing);
	diffuse = stone * tint * (0.82 + 0.15 * roughness);
	radiance = lit * sector_ambient + glow;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	// The terrain swatches, procedural pigments and emissive cracks are
	// combined in linear light. Compatibility lights and fog consume sRGB.
	diffuse = pow(max(vec3(0.0), diffuse), vec3(1.0 / 2.2));
	radiance = pow(max(vec3(0.0), radiance), vec3(1.0 / 2.2));
#endif
}
