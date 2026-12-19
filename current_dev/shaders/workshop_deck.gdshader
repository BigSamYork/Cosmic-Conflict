shader_type spatial;
render_mode ambient_light_disabled;

#include "hangar_lighting.gdshaderinc"
#include "hangar_wear.gdshaderinc"

uniform vec3 center;
uniform vec2 half_size;
varying vec3 local;

void vertex() {
    local = VERTEX;
}

void fragment() {
    vec2 p = local.xz;
    vec2 bay = p + center.xz;
    vec2 pixel = max(fwidth(p), vec2(0.0001));
    float aa = length(pixel);
    vec4 film = deck_film(bay);
    vec2 d = abs(mod(p, vec2(3.35, 4.25)) - vec2(1.675, 2.125));
    vec2 joint = (1.0 - smoothstep(vec2(0.008), vec2(0.025) + pixel * 0.64, d)) * min(vec2(1.0), 0.04 / pixel);
    float seam = max(joint.x, joint.y);
    float socket = length(d - vec2(0.14));
    float screw = (1.0 - smoothstep(0.025, 0.046 + aa, socket)) * (1.0 - smoothstep(0.03, 0.16, aa));
    vec2 border = half_size - abs(p);
    float lip = min(border.x, border.y);
    float chevron = fract((bay.x + bay.y) * 0.88);
    float warning = smoothstep(0.06, 0.09 + aa, lip) * (1.0 - smoothstep(0.51, 0.55 + aa, lip));
    float lane = (1.0 - smoothstep(0.044, 0.066 + aa, abs(abs(p.x) - 5.34))) *
        (1.0 - smoothstep(0.64, 0.72, fract(p.y * 0.36)));
    float scuff = smoothstep(0.14, 0.39, film.a) * (1.0 - 0.5 * film.b);
    vec3 paint = mix(vec3(0.068, 0.093, 0.115), vec3(0.151, 0.165, 0.168), film.b);
    vec3 caution = mix(vec3(0.018), vec3(0.99, 0.55, 0.08), step(0.48, chevron));
    paint = mix(paint, caution, scuff * warning);
    paint = mix(paint, vec3(0.68, 0.66, 0.55), lane * scuff);
    paint *= 1.0 - seam * 0.79 - screw * 0.76;
    float relief = -seam * 0.011 - screw * 0.013;
    float polish = 0.35;
    vec3 sap = vec3(0.0);
    if (nursery) {
        sap = resin_deck(bay, lip, paint, polish, relief);
    } else {
        work_tracks(bay, film, paint, polish, relief);
        if (yard >= 0) { sap = local_deck(bay, lip, paint, polish, relief); }
    }
    vec2 slope = (dFdx(p) * dFdx(relief) + dFdy(p) * dFdy(relief)) / max(0.00001, dot(pixel, pixel));
    vec3 n = normalize(vec3(-slope.x, 1.0, -slope.y));
    NORMAL = normalize(mat3(VIEW_MATRIX) * MODEL_NORMAL_MATRIX * n);
    vec3 eye = normalize(transpose(mat3(MODEL_MATRIX)) * mat3(INV_VIEW_MATRIX) * VIEW);
    float rim = pow(1.0 - clamp(dot(n, eye), 0.0, 1.0), 3.0);
    vec3 reflected = deck_reflection(center + local, reflect(-eye, n), polish);
    vec3 spill = center.x < 0.0 ? vec3(0.37, 0.59, 0.77) : vec3(0.76, 0.53, 0.34);
    vec3 bounce = paint * (vec3(0.15, 0.19, 0.23) + 0.26 * spill);
    bounce += reflected * (0.13 + 1.45 * rim) * polish + sap;
    bounce += spill * exp(-lip * 1.9) * (0.018 + 0.12 * rim);
    ALBEDO = OUTPUT_IS_SRGB ? pow(paint, vec3(1.0 / 2.2)) : paint;
    EMISSION = OUTPUT_IS_SRGB ? pow(bounce, vec3(1.0 / 2.2)) : bounce;
    METALLIC = nursery ? 0.0 : 0.23;
    SPECULAR = 0.47;
    ROUGHNESS = clamp(0.86 - polish * 0.76 + seam * 0.18, 0.14, 0.94);
}
