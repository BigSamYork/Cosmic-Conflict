shader_type spatial;
render_mode cull_disabled, ambient_light_disabled, diffuse_lambert;
#include "palette.gdshaderinc"
global uniform vec3 sector_key;
global uniform float graphics_tier;
uniform sampler2D tissue_map : repeat_enable, filter_linear_mipmap;
uniform float tide = 0.0;
uniform float flex = 1.0;
instance uniform bool grafted = false;
instance uniform bool root_column = false;
varying vec3 rest;
varying vec3 axis;

void vertex() {
    rest = VERTEX;
    axis = NORMAL;
    // Motion falls to zero at the flight deck. The glowing tips and veins
    // share the limbs' wave field, including when the pilot pauses mid-berth.
    float wing = smoothstep(157.0, 365.0, abs(rest.x)) * flex;
    float leg = smoothstep(108.0, 241.0, -rest.y) * flex;
    float beat = tide * 0.54 - abs(rest.x) * 0.009 + rest.y * 0.004;
    float sweep = tide * 0.67 + rest.y * 0.016 + rest.z * 0.015 + sign(rest.x) * 0.73;
    VERTEX.x += sign(rest.x) * leg * sin(sweep) * 23.0;
    VERTEX.y += wing * sin(beat) * 24.0 + leg * cos(sweep) * 6.0;
    VERTEX.z += wing * cos(beat) * 18.0 + leg * cos(sweep) * 13.0;
}

void fragment() {
    vec3 n = normalize(NORMAL) * (FRONT_FACING ? 1.0 : -1.0);
    vec3 key = normalize(mat3(VIEW_MATRIX) * sector_key);
    float phase = tide * 1.5 - abs(rest.x) * 0.032 - rest.z * 0.021 + rest.y * 0.013;
    float pulse = 0.66 + 0.34 * sin(phase);
    vec3 weights = pow(abs(normalize(axis)), vec3(4.0));
    weights /= max(0.001, dot(weights, vec3(1.0)));
    vec3 p = rest * vec3(0.016, 0.021, 0.011);
    vec3 tissue = texture(tissue_map, p.yz).rgb * weights.x
        + texture(tissue_map, p.xz).rgb * weights.y
        + texture(tissue_map, p.xy).rgb * weights.z;
    float vein = tissue.b;
    if (graphics_tier > 1.5) {
        vec3 pore = texture(tissue_map, (p.xy + p.zy * 0.61) * 3.7).rgb - 0.5;
        vec2 slope = vec2(dFdx(tissue.g), dFdy(tissue.g));
        n = normalize(n + pore * 0.09 - vec3(slope, 0.0) * 0.61);
    }
    float day = max(0.0, dot(n, key));
    float rim = pow(1.0 - max(dot(n, VIEW), 0.0), 2.7);
    float gloss = pow(max(dot(n, normalize(key + VIEW)), 0.0), 54.0);
    vec3 base = grafted ? mix(vec3(0.037, 0.076, 0.053), vec3(0.25, 0.44, 0.13), COLOR.g) : COLOR.rgb;
    vec3 pigment = base * (0.37 + tissue.r * 0.99) * (1.0 - 0.52 * vein);
    vec3 lit = pigment * (vec3(0.32, 0.43, 0.44) + vec3(1.0, 0.89, 0.73) * day);
    lit += vec3(0.21, 0.49, 0.39) * rim * 0.48 + vec3(0.94, 0.98, 0.82) * gloss * 0.48;
    lit += vec3(0.008, 0.21, 0.11) * vein * vein * pulse;
    if (root_column) {
        float center = max(0.0, dot(n, VIEW));
        float sap = (UV.x > 0.6 ? 0.84 : 0.48) + 0.23 * center + 0.12 * pulse;
        lit = vec3(0.075, 1.0, 0.43) * sap * (1.0 - 0.25 * vein);
        lit += vec3(0.19, 0.23, 0.17) * (gloss + 0.44 * rim);
    } else if (grafted) {
        lit += vec3(0.12, 0.83, 0.48) * (UV.x > 0.8 ? 1.0 : vein * 0.25);
    } else if (UV.x > 0.6) {
        float core = pow(max(0.0, dot(n, VIEW)), 2.2);
        lit = COLOR.rgb * (0.26 + pulse * 0.91 + core * 0.81) * (1.0 - vein * 0.51) + vec3(0.52, 0.41, 0.21) * core * pulse;
    } else if (UV.x > 0.3) {
        lit += vec3(0.018, 0.32, 0.23) * (0.15 + vein * pulse) + vec3(0.39, 0.09, 0.23) * rim;
        lit += pigment * max(0.0, -dot(n, key)) * 0.72;
    }
    NORMAL = n;
    lit = highlight_rolloff(lit);
    EMISSION = OUTPUT_IS_SRGB ? pow(lit, vec3(1.0 / 2.2)) : lit;
    ALBEDO = OUTPUT_IS_SRGB ? pow(pigment, vec3(1.0 / 2.2)) : pigment;
    ROUGHNESS = 0.22 + tissue.g * 0.27;
    SPECULAR = 0.41;
}
