shader_type spatial;
render_mode ambient_light_disabled, cull_disabled;

global uniform float graphics_tier;
uniform sampler2D cladding : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D terrain : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D inlay : repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 port : source_color;
uniform vec3 starboard : source_color;
uniform float wear;
uniform int biome;
uniform float well_z = 0.0;
varying vec3 p;
varying vec3 face;

void vertex() {
    p = VERTEX;
    face = NORMAL;
}

void fragment() {
    vec3 weight = abs(normalize(face));
    vec2 plane = weight.y > max(weight.x, weight.z) ? p.xz : (weight.x > weight.z ? p.zy : p.xy);
    vec3 panel = texture(cladding, plane * 0.038).rgb;
    vec3 mineral = texture(terrain, plane * vec2(0.052, 0.073)).rgb;
    vec3 grain = texture(inlay, plane * vec2(0.125, 0.084)).rgb;
    vec3 lamp = mix(port, starboard, smoothstep(-4.0, 4.0, p.x));
    vec3 base = COLOR.rgb;
    vec3 glow = vec3(0.0);
    float finish = UV.x;
    float metal = 0.38;
    float rough = 0.39;
    float bump = panel.g * 0.065 + grain.g * 0.011;
    float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
    float dirt = smoothstep(0.37, 0.84, grain.b + 0.21 * panel.b) * wear;
    if (finish > 0.8) {
        glow = base * (0.91 + 0.37 * grain.b);
        metal = 0.0;
        base *= 0.12;
    } else if (abs(finish - 0.44) < 0.025) {
        vec2 room = floor(plane * vec2(0.34, 0.19));
        float occupied = fract(sin(dot(room, vec2(25.7, 19.7))) * 1471.3);
        float blinds = smoothstep(0.13, 0.22, fract(p.y * 1.6));
        glow = mix(base, vec3(1.0, 0.76, 0.45), occupied) * step(0.54, occupied) * (0.09 + 0.24 * blinds);
        base *= 0.036;
        rough = 0.12;
        bump = 0.0;
    } else if (abs(finish - 0.57) < 0.025) {
        base *= vec3(1.0, 0.93, 0.81) * (0.36 + 0.72 * grain.r * grain.r);
        metal = 0.02;
        rough = 0.28;
        bump = grain.g * 0.023;
    } else if (abs(finish - 0.29) < 0.025 || biome < 0) {
        base *= 0.45 + 1.07 * panel.r;
        metal = 0.68;
        rough = 0.19 + 0.25 * grain.b;
    } else {
        metal = 0.08;
        bump = mineral.g * 0.09 + grain.g * 0.021;
        if (biome == 0) {
            float fissure = smoothstep(0.86, 1.07, mineral.g + (1.0 - grain.r) * 0.26);
            base = mix(base, vec3(0.088, 0.069, 0.064), 0.45) * (0.28 + 0.72 * mineral.r);
            glow = vec3(1.0, 0.135, 0.012) * (finish > 0.65 ? 0.98 : fissure * 0.28);
            rough = 0.72;
        } else if (biome == 1) {
            float snow = smoothstep(0.44, 0.83, mineral.r + 0.27 * face.y);
            base = mix(base * vec3(0.24, 0.46, 0.56), vec3(0.47, 0.64, 0.82), snow);
            glow = vec3(0.11, 0.56, 0.89) * (rim * 0.39 + 0.17 * (1.0 - grain.r));
            rough = 0.13 + snow * 0.58;
        } else if (biome == 2) {
            base *= 0.15 + panel.r * 0.48;
            metal = 0.68;
            rough = 0.18;
            glow = lamp * (finish > 0.65 ? 1.16 : 0.15 * rim * mineral.r);
            bump = panel.g * 0.036;
        } else if (biome == 4) {
            float lace = smoothstep(0.57, 0.79, mineral.g * 0.72 + grain.r * 0.39);
            base *= vec3(0.24, 0.62, 0.83) * (0.56 + mineral.r);
            glow = vec3(0.035, 0.65, 0.74) * (lace * 0.33 + 0.19 * rim + (finish > 0.65 ? 0.23 : 0.0));
            rough = 0.16;
            bump *= 0.34;
        } else {
            float layer = sin(p.y * 3.6 + 11.0 * mineral.r + grain.g);
            base *= 0.51 + mineral.b * 0.49 + 0.21 * layer;
            rough = 0.76;
            bump += 0.018 * layer;
        }
    }
    base *= 1.0 - 0.42 * dirt;
    vec3 n = normalize(NORMAL);
    if (graphics_tier > 1.5) {
        // Screen-space surface gradient: no UV tangents on the indexed fittings.
        vec3 dx = dFdx(VERTEX), dy = dFdy(VERTEX);
        vec3 u = cross(dy, n), v = cross(n, dx);
        float det = dot(dx, u);
        vec3 grad = dFdx(bump) * u + dFdy(bump) * v;
        n = normalize(n - sign(det) * grad / max(0.00001, abs(det)));
        NORMAL = n;
    }
    float ao = 0.36 + 0.64 * smoothstep(0.0, 3.3, p.y + 25.325);
    float along = abs(mod(p.z - 1.75, 16.5) - 8.25);
    float bank_dist = min(abs(abs(p.x) - 26.0), abs(abs(p.x) - 52.0));
    float pool = exp(-0.013 * bank_dist * bank_dist - 0.023 * along * along);
    float well = well_z > 0.0 ? exp(-0.0011 * pow(abs(p.z - well_z), 2.0) - 0.0017 * p.x * p.x) : 0.0;
    if (p.y < -24.9 && face.y > 0.7) {
        float open = 1.0 - smoothstep(15.0, 69.0, abs(p.x));
        ao = 0.16 + 0.48 * open + 0.21 * pool;
        float seam = min(abs(mod(p.x + 4.0, 8.0) - 4.0), abs(mod(p.z + 8.25, 16.5) - 8.25));
        base *= 0.41 + 0.59 * smoothstep(0.012, 0.065 + fwidth(seam), seam);
        rough = mix(rough, 0.16, smoothstep(0.38, 0.79, grain.b));
        glow *= 0.34;
    }
    float key = 0.5 + 0.5 * dot(face, normalize(vec3(0.35, 0.79, 0.58)));
    vec3 bounce = base * (vec3(0.065, 0.087, 0.12) + 0.22 * key + lamp * (0.11 + 0.29 * pool) + vec3(0.21, 0.37, 0.51) * well) * ao;
    vec3 reflection = reflect(-VIEW, n);
    vec3 local_ray = transpose(mat3(MODEL_MATRIX)) * mat3(INV_VIEW_MATRIX) * reflection;
    float bank = pow(max(0.0, local_ray.y), 8.0);
    vec3 shine = lamp * (rim * 0.15 + 0.21 * bank) * (1.0 - rough) * ao;
    if (graphics_tier > 0.5 && p.y < -24.9 && face.y > 0.7) {
        vec2 hit = p.xz + local_ray.xz * (58.0 / max(0.01, local_ray.y));
        float across = min(abs(abs(hit.x) - 26.0), abs(abs(hit.x) - 52.0));
        float delta = abs(mod(hit.y - 1.75, 16.5) - 8.25);
        shine += lamp * exp(-0.35 * across * across - 0.07 * delta * delta) * (0.22 + rim) * (1.0 - rough);
    }
    base *= 0.42 + 0.58 * ao;
    ALBEDO = OUTPUT_IS_SRGB ? pow(base, vec3(1.0 / 2.2)) : base;
    EMISSION = OUTPUT_IS_SRGB ? pow(bounce + glow + shine, vec3(1.0 / 2.2)) : bounce + glow + shine;
    ROUGHNESS = clamp(rough + dirt * 0.21, 0.09, 0.92);
    METALLIC = metal;
    SPECULAR = 0.46;
}
