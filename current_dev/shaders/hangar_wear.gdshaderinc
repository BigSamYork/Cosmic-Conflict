// Station-space wear, shared by the opaque plates and their wet reflection pass.
uniform sampler2D apron : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D wear_map : repeat_enable, filter_linear_mipmap_anisotropic;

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
