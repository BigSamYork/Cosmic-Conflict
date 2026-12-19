shader_type spatial;
render_mode ambient_light_disabled, diffuse_lambert, cull_disabled;

global uniform float graphics_tier;
#include "hangar_wear.gdshaderinc"
varying vec3 bay_position;
varying vec3 surface_normal;
#include "hangar_lighting.gdshaderinc"

void vertex() {
    bay_position = VERTEX;
    surface_normal = NORMAL;
}

void fragment() {
    vec2 p = bay_position.xz;
    vec2 pixel = max(fwidth(p), vec2(0.0001));
    float footprint = length(pixel);
    vec3 paint = COLOR.rgb;
    float polish = 0.40;
    float relief = 0.0;
    vec3 sap = vec3(0.0);
    vec2 edge = abs(p);
    bool marking = edge.x < 0.12 && paint.r > 0.21;
    if (nursery && !marking) {
        sap = resin_deck(p, 11.8 - edge.x, paint, polish, relief);
    } else if (graphics_tier > 0.5) {
        // Long scuffs follow the traffic lane. Separate the occasional
        // dark seal mark from the lighter, fine abrasive grain.
        vec4 worn = texture(wear_map, p * vec2(0.057, 0.012));
        vec4 scuff = texture(wear_map, p * vec2(0.12, 0.049) + worn.ag * 0.052);
        vec4 grain = texture(wear_map, (p.yx + 0.13 * scuff.ba) * vec2(0.73, 0.84));
        float lane = 1.0 - smoothstep(0.49, 1.74, abs(edge.x - 3.12));
        float wear = smoothstep(0.24, 0.68, scuff.g) * (0.39 + lane * (0.25 + 0.42 * worn.g));
        float sand = (grain.b - 0.36) * (1.0 - smoothstep(0.025, 0.104, footprint));
        paint *= 0.92 - 0.34 * wear + 0.42 * sand + 0.36 * (scuff.r - 0.34) + 0.34 * (worn.a - 0.50);
        polish += 0.28 * wear + 0.15 * lane + 0.35 * sand;
        if (marking) {
            paint *= 1.0 - smoothstep(0.46, 0.66, grain.g) * 0.77;
        }
        // Deck modules are eight metres long. Carry their service joints
        // into the base metal without breaking the painted center line.
        if (edge.x < 11.8 && !marking && surface_normal.y > 0.5) {
            vec2 delta = abs(mod(p + vec2(0.0, -2.0), vec2(5.6, 8.0)) - vec2(2.8, 4.0));
            vec2 seam = (1.0 - smoothstep(vec2(0.008), vec2(0.021) + pixel * 0.65, delta))
                    * min(vec2(1.0), vec2(0.026) / pixel);
            float joint = max(seam.x, seam.y);
            paint *= 1.0 - 0.71 * joint;
            if (graphics_tier > 1.5) {
                vec2 offsets = abs(delta - vec2(0.23, 0.24));
                float d = length(offsets);
                float aa = max(0.003, footprint * 0.54);
                float resolve = 1.0 - smoothstep(0.04, 0.2, footprint);
                float boss = (1.0 - smoothstep(0.063 - aa, 0.067 + aa, d)) * resolve;
                float socket = (1.0 - smoothstep(0.031 - aa, 0.035 + aa, d)) * resolve;
                paint *= 1.0 + boss * 0.65 - socket * 1.4;
                polish += 0.15 * boss;
                relief = -0.009 * joint - socket * 0.017 + sand * 0.0024;
            }
        }
    }
    vec3 view_ray = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
    vec3 eye = normalize(transpose(mat3(MODEL_MATRIX)) * view_ray);
    vec3 n = normalize(surface_normal);
    if (yard >= 0 && graphics_tier <= 1.5 && !marking && n.y > 0.5) {
        sap = local_deck(p, 11.8 - edge.x, paint, polish, relief);
    }
    if (graphics_tier > 1.5 && n.y > 0.5) {
        vec4 film = deck_film(p);
        float shoulder = abs(edge.x - 10.4);
        float stripe = 1.0 - smoothstep(0.1, 0.15 + pixel.x, shoulder);
        float chip = smoothstep(0.19, 0.36, film.a);
        paint = mix(paint, vec3(0.74, 0.45, 0.10), stripe * chip * 0.87);
        if (!nursery) { work_tracks(p, film, paint, polish, relief); }
        if (yard >= 0 && !marking) { sap = local_deck(p, 11.8 - edge.x, paint, polish, relief); }
        vec2 slope = (dFdx(p) * dFdx(relief) + dFdy(p) * dFdy(relief))
                        / max(0.00001, dot(pixel, pixel));
        n = normalize(n - vec3(slope.x, 0.0, slope.y));
        NORMAL = normalize(mat3(VIEW_MATRIX) * MODEL_NORMAL_MATRIX * n);
    }
    float grazing = pow(1.0 - clamp(dot(n, eye), 0.0, 1.0), 4.0);
    vec3 shine = vec3(0.0);
    if (graphics_tier > 0.5) {
        vec3 reflected = reflect(-eye, n);
        shine = deck_reflection(bay_position, reflected, polish) * (0.16 + 1.28 * grazing);
        float strip = abs(edge.x - 12.5);
        float aperture = abs(mod(p.y + 4.0, 8.0) - 4.0);
        float pool = exp(-1.37 * strip - 0.38 * max(aperture - 0.92, 0.0));
        shine += vec3(0.05, 0.24, 0.21) * pool * (0.39 + 0.65 * grazing);
    }
    vec3 color = max(vec3(0.0), paint * vec3(0.54, 0.60, 0.68) + shine);
    if (graphics_tier > 1.5) {
        color += shine * (0.7 + polish);
        color *= 0.79;
    }
    color += sap;
    EMISSION = OUTPUT_IS_SRGB ? pow(color, vec3(1.0 / 2.2)) : color;
    ALBEDO = OUTPUT_IS_SRGB ? pow(max(paint, vec3(0.0)), vec3(1.0 / 2.2)) * 0.56 : paint;
    SPECULAR = graphics_tier > 1.5 ? 0.43 : 0.24;
    ROUGHNESS = graphics_tier > 1.5 ? clamp(0.87 - polish * 0.74, 0.16, 0.9) : clamp(0.85 - polish * 0.44, 0.35, 0.9);
}
