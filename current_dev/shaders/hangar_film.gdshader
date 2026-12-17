shader_type spatial;
render_mode unshaded, depth_draw_never, cull_disabled;

#include "screen_reflection.gdshaderinc"
#include "hangar_wear.gdshaderinc"

varying vec3 surface;
varying float up;
uniform vec2 offset;

void vertex() {
    surface = VERTEX;
    up = NORMAL.y;
}

void fragment() {
    vec2 p = surface.xz + offset;
    vec4 film = deck_film(p);
    float fade = 1.0 - smoothstep(49.0, 99.0, length(VERTEX));
    if (up < 0.99 || fade * film.x < 0.035) { discard; }
    vec3 n = normalize(mat3(VIEW_MATRIX) * MODEL_NORMAL_MATRIX *
        vec3((film.w - 0.35) * 0.024, 1.0, (film.y - 0.33) * 0.032));
    float incidence = clamp(dot(VIEW, n), 0.0, 1.0);
    if (incidence < 0.018) { discard; }
    vec3 ray = reflect(-VIEW, n);
    // Do not trace through the receiver at glancing angles.
    vec4 image = reflected_structure(VERTEX + n * 0.06, ray, PROJECTION_MATRIX, INV_PROJECTION_MATRIX,
        2.0, 1.0 - film.x * 0.76);
    float fresnel = 0.15 + 0.64 * pow(1.0 - incidence, 3.0);
    ALBEDO = image.rgb * vec3(0.84, 0.92, 0.97);
    ALPHA = image.a * fresnel * fade * film.x;
}
