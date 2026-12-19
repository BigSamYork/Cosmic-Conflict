// Station-space wear, shared by the opaque plates and their wet reflection pass.
uniform sampler2D apron : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D wear_map : repeat_enable, filter_linear_mipmap_anisotropic;
#include "resin_skin.gdshaderinc"
uniform bool nursery = false;
uniform int yard = -1;
uniform vec3 port_enamel : source_color;

vec3 local_deck(vec2 p, float border, inout vec3 paint, inout float polish, inout float relief) {
    vec3 stone = texture(chitin_map, p * vec2(0.043, 0.018)).rgb;
    vec3 light = vec3(0.0);
    float trim = 1.0 - smoothstep(0.06, 0.18, abs(border - 1.2));
    if (yard == 0) {
        paint *= vec3(0.87, 0.45, 0.32);
        light = vec3(0.91, 0.17, 0.008) * (trim + 0.5 * smoothstep(0.49, 0.73, stone.g));
    } else if (yard == 1) {
        float frost = smoothstep(0.37, 0.83, stone.b + 0.29 * exp(-border * 0.3));
        paint = mix(paint, vec3(0.33, 0.57, 0.69), frost * 0.84);
        polish = 0.90 - 0.44 * frost;
        relief += stone.g * 0.025;
    } else if (yard == 2) {
        paint *= vec3(0.46, 0.31, 0.68);
        polish = 0.86;
        light = (p.x > 0.0 ? vec3(0.03, 0.64, 0.83) : vec3(0.86, 0.035, 0.44)) * trim;
    } else if (yard == 4) {
        paint *= vec3(0.23, 0.77, 0.82);
        polish = 0.92;
        relief += stone.g * 0.053;
        light = vec3(0.025, 0.49, 0.53) * smoothstep(0.34, 0.76, stone.g);
    } else if (yard == 5) {
        paint = mix(paint, vec3(0.38, 0.19, 0.057), stone.r);
        relief += stone.b * 0.03;
        light = vec3(0.79, 0.47, 0.085) * trim * step(0.48, fract(p.y * 0.4));
    } else if (yard == 6) {
        paint = mix(paint, port_enamel, 0.42) * (0.48 + stone.r);
        relief += stone.g * 0.036;
        polish = clamp(polish + 0.29 - stone.b * 0.37, 0.16, 0.89);
    }
    return light;
}

vec4 deck_film(vec2 p) {
    vec4 mottling = texture(apron, p * 0.043);
    vec4 patina = texture(wear_map, p * vec2(0.086, 0.068) + 0.092 * mottling.ra);
    float wet = smoothstep(0.32, 0.54, mottling.g * 0.52 + patina.g * 0.48);
    return vec4(wet, patina.r, mottling.a, patina.b);
}

void work_tracks(vec2 p, vec4 film, inout vec3 paint, inout float polish, inout float relief) {
    vec2 grain = texture(wear_map, p * vec2(0.74, 0.45)).gb;
    float abrasion = smoothstep(0.52, 0.77, grain.y) * smoothstep(0.20, 0.51, film.a);
    float streaks = texture(apron, p * vec2(0.49, 0.034)).a;
    float tread = abs(abs(mod(p.x + 5.0, 10.0) - 5.0) - 1.72);
    float rubber = (1.0 - smoothstep(0.17, 0.39, tread)) * smoothstep(0.16, 0.60, streaks);
    float oxide = smoothstep(0.32, 0.67, film.g) * smoothstep(0.23, 0.54, film.b);
    paint *= mix(vec3(1.0), vec3(1.28, 0.61, 0.31), oxide);
    paint *= (1.20 - 0.41 * film.g - 0.32 * film.b + 0.25 * (grain.x - 0.36));
    paint *= 1.0 - 0.40 * rubber - 0.37 * film.r;
    paint += vec3(0.068, 0.071, 0.074) * abrasion;
    relief += (grain.y * 0.0025 + film.g * 0.004 - oxide * 0.004) * (1.0 - film.r * 0.8);
    polish = clamp(polish + 0.43 * film.r - 0.21 * oxide + 0.13 * streaks, 0.12, 0.95);
}
