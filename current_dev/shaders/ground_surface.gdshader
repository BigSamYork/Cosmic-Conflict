shader_type spatial;
global uniform vec3 sector_ambient;
global uniform float graphics_tier;
render_mode cull_disabled, ambient_light_disabled, shadows_disabled;

#include "ground_swatch.gdshaderinc"

void vertex() {
    position_on_course = VERTEX;
    course_normal = NORMAL;
}

void fragment() {
    vec3 eye = normalize(transpose(mat3(MODEL_MATRIX)) * mat3(INV_VIEW_MATRIX) * VIEW);
    vec3 glow;
    float finish;
    vec3 stone = ground_color(position_on_course, eye, glow, finish) * COLOR.rgb;
    // The canyon and glacier wind their triangles in opposite directions.
    NORMAL = faceforward(normalize(NORMAL), -VIEW, NORMAL);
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
    ROUGHNESS = finish;
    SPECULAR = graphics_tier > 1.5 ? 0.52 : 0.31;
    EMISSION = stone * sector_ambient + glow;
    ALBEDO = stone;
}
