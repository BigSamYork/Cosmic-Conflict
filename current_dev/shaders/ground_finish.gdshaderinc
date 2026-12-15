// Shared by the curved arrival and level flight. Vertex color, view and
// normals are supplied explicitly so the two passes use identical inputs.
#include "ground_swatch.gdshaderinc"

void ground_finish(vec3 eye, vec3 tint, out vec3 diffuse, out vec3 radiance,
		out float roughness, out float specular) {
	vec3 glow;
	float finish;
	vec3 stone = ground_color(position_on_course, eye, glow, finish) * tint;
	if (graphics_tier > 1.5) {
		// High tier: wet-rock, glacial-ice, swamp-mire & neon-street grazing sky/environment reflections!
		float smoothness = clamp(1.0 - finish, 0.0, 1.0);
		vec3 n_course = normalize(course_normal);
		float ndotv = clamp(abs(dot(n_course, eye)), 0.0, 1.0);
		float fresnel = pow(1.0 - ndotv, 4.0) * (0.25 + 0.75 * smoothness);
		vec3 ref_tint = surface_id == 2 ? vec3(0.34, 0.18, 0.52) : (surface_id == 1 ? vec3(0.38, 0.68, 0.88) : (surface_id == 3 ? vec3(0.16, 0.42, 0.34) : (surface_id == 0 ? vec3(0.45, 0.18, 0.10) : vec3(0.46, 0.36, 0.22))));
		vec3 ref_ray = reflect(-eye, n_course);
		float sun_spec = pow(clamp(dot(ref_ray, normalize(vec3(-0.40, 0.45, -0.80))), 0.0, 1.0), 48.0) * smoothness;
		glow += (ref_tint * fresnel * 0.48 + vec3(0.95, 0.86, 0.72) * sun_spec * 0.42) * sector_ambient;
	}
	// Let real headlamps and impact lights move across the wet patches.
	roughness = finish;
	specular = graphics_tier > 1.5 ? 0.52 : 0.31;
	radiance = stone * sector_ambient + glow;
	diffuse = stone;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	// The terrain swatches, procedural pigments and emissive cracks are
	// combined in linear light. Compatibility lights and fog consume sRGB.
	diffuse = pow(max(vec3(0.0), diffuse), vec3(1.0 / 2.2));
	radiance = pow(max(vec3(0.0), radiance), vec3(1.0 / 2.2));
#endif
}
