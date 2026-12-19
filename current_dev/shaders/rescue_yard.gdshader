shader_type spatial;
render_mode ambient_light_disabled, cull_disabled;
#include "palette.gdshaderinc"
global uniform vec3 sector_key;
global uniform float graphics_tier;
uniform sampler2D strata : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D cells : repeat_enable, filter_linear_mipmap_anisotropic;
uniform int biome;
uniform float clock;
varying vec3 p;
varying vec3 face;

void vertex() {
    p = VERTEX;
    face = NORMAL;
}

void fragment() {
    vec3 n = normalize(NORMAL);
    vec3 sun = normalize(mat3(VIEW_MATRIX) * sector_key);
    vec3 w = pow(abs(normalize(face)), vec3(4.0));
    w /= max(dot(w, vec3(1.0)), 0.001);
    vec3 q = p * 0.011;
    vec3 layer = texture(strata, q.yz).rgb * w.x + texture(strata, q.xz).rgb * w.y + texture(strata, q.xy).rgb * w.z;
    vec2 uv = q.xy + q.z * vec2(0.71, -0.67);
    float rim = pow(1.0 - clamp(dot(n, VIEW), 0.0, 1.0), 2.4);
    float direct = max(dot(n, sun), 0.0);
    vec3 base = COLOR.rgb;
    vec3 glow = vec3(0.0);
    float smoothness = 0.4;
    if (UV.x > 0.8) {
        glow = base * (0.67 + 0.25 * sin(clock * 1.36 + p.x * 0.06 + p.y * 0.04));
    } else if (biome == 0) {
        vec2 flow = vec2(uv.x, p.y * 0.004 + clock * 0.068);
        float heat = texture(strata, flow + 0.08 * layer.gr).g;
        float crack = texture(cells, 0.53 * uv + layer.rg * 0.04).b;
        float molten = smoothstep(0.31, 0.61, heat + 0.39 * crack);
        base = mix(vec3(0.03, 0.022, 0.024), base, layer.r * 0.56);
        glow = mix(vec3(0.48, 0.023, 0.001), vec3(1.9, 0.74, 0.034), molten) * (0.25 + molten + 0.8 * crack);
    } else if (biome == 1) {
        float shard = texture(cells, uv * 0.39 + 0.053 * layer.rg).b;
        float frost = smoothstep(0.41, 0.84, layer.b + 0.27 * max(face.y, 0.0));
        base = mix(vec3(0.027, 0.17, 0.32), base, frost);
        glow = vec3(0.13, 0.77, 1.0) * (0.09 + 0.39 * rim + 0.58 * shard);
        smoothness = 0.91 - frost * 0.26;
    } else if (biome == 2) {
        float scan = smoothstep(0.76, 0.96, sin(p.y * 2.1 - clock * 3.0));
        base *= 0.05;
        glow = COLOR.rgb * (0.13 + scan * 0.14 + 0.32 * rim);
    } else if (biome == 4) {
        vec2 tide = uv * 0.59 + vec2(0.021, -0.008) * clock;
        float wave = texture(cells, tide + layer.rg * 0.11).b;
        float swell = texture(strata, tide * 1.67 - vec2(0.0, clock * 0.018)).r;
        base = mix(vec3(0.003, 0.021, 0.065), vec3(0.008, 0.32, 0.42), swell);
        glow = vec3(0.042, 0.92, 1.0) * (0.32 * wave * swell + rim * 0.48 + 0.075);
        smoothness = 0.94;
    } else {
        float band = sin(1.5 * p.y + 8.0 * layer.r + 0.023 * p.x);
        base = mix(vec3(0.26, 0.086, 0.025), base, layer.b * 0.83 + 0.14 * band);
        base *= 1.0 - 0.42 * smoothstep(0.46, 0.74, layer.g);
        glow = vec3(0.27, 0.139, 0.044) * rim;
        smoothness = 0.23;
    }
    if (graphics_tier > 1.5) {
        float grain = texture(strata, uv * 5.3).b;
        n = normalize(n - vec3(dFdx(grain), dFdy(grain), 0.0) * 0.21);
        base *= 0.77 + 0.43 * grain;
    }
    float spec = pow(max(0.0, dot(n, normalize(sun + VIEW))), 76.0);
    vec3 color = base * (vec3(0.36, 0.4, 0.51) + direct * 0.82) + glow + spec * smoothness;
    color = highlight_rolloff(color);
    NORMAL = n;
    EMISSION = OUTPUT_IS_SRGB ? pow(color, vec3(1.0 / 2.2)) : color;
    ALBEDO = OUTPUT_IS_SRGB ? pow(base, vec3(1.0 / 2.2)) : base;
    ROUGHNESS = 1.0 - smoothness * 0.88;
    SPECULAR = smoothness * 0.51;
}
