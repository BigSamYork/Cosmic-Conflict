global uniform vec3 sector_ambient;
global uniform float graphics_tier;
global uniform vec3 sector_key;
#include "palette.gdshaderinc"
#include "arrival_detail.gdshaderinc"
render_mode ambient_light_disabled, diffuse_lambert, cull_disabled;

// A broad key and cool reflected light hold the armor's shape in space.
// Real work lights, headlamps and combat flashes add local highlights.
varying vec3 hull_normal;
varying vec3 model_normal;
varying vec3 local_position;
varying vec3 mesh_position;

uniform float pulse_strength : hint_range(0.0, 2.0) = 1.0;
uniform sampler2D hull_grime_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D hull_scars_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D hull_repair_mask_tex : repeat_enable, filter_linear_mipmap;
#include "hull_plating.gdshaderinc"

float surface_grain(vec3 p) {
    vec3 cell = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float base = dot(cell, vec3(1.0, 57.0, 113.0));
    vec4 corners = base + vec4(0.0, 57.0, 113.0, 170.0);
    vec4 values = mix(fract(sin(corners) * 4375.54), fract(sin(corners + 1.0) * 4375.54), f.x);
    return mix(mix(values.x, values.y, f.y), mix(values.z, values.w, f.y), f.z);
}

#ifdef SCENERY_FINISH
#include "scenery_finish.gdshaderinc"
#endif

#include "hangar_lighting.gdshaderinc"

vec4 triplanar_sample(sampler2D tex, vec3 pos, vec3 weights, float scale, vec2 shift) {
    // Align texture Y with ship fore-aft axis (local Z) so oil and soot streak aft.
    vec4 sx = texture(tex, pos.yz * scale + shift);
    vec4 sy = texture(tex, pos.xz * scale + shift * 1.37);
    vec4 sz = texture(tex, pos.xy * scale - shift * 0.73);
    return sx * weights.x + sy * weights.y + sz * weights.z;
}

void vertex() {
#ifdef FLEET_MOTION
    vec3 rest = VERTEX;
    if (leviathan_motion.y > 0.0) {
        float side = sign(rest.x);
        float wing = smoothstep(18.0, 22.0, abs(rest.x)) * smoothstep(-32.0, -24.0, rest.z);
        float angle = side * leviathan_motion.x * wing;
        vec2 root = vec2(side * 18.0, 10.0);
        mat2 hinge = mat2(vec2(cos(angle), sin(angle)), vec2(-sin(angle), cos(angle)));
        VERTEX.xy = root + hinge * (rest.xy - root);
        NORMAL.xy = hinge * NORMAL.xy;
        // A travelling wave down the six scutes. Differentiate the
        // displacement so highlights bend with the abdomen.
        float t = clamp((-rest.z - 26.0) / 80.0, 0.0, 1.0);
        float phase = leviathan_motion.y * 0.84 - t * 3.6;
        vec2 sweep = vec2(19.0 * sin(phase), 8.0 * cos(phase));
        VERTEX.xy += sweep * t * t;
        vec2 slope = (2.0 * t * sweep + t * t * vec2(-68.4 * cos(phase), 28.8 * sin(phase))) / 80.0;
        NORMAL.z += dot(NORMAL.xy, slope);
        NORMAL = normalize(NORMAL);
    }
#endif
    hull_normal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
    model_normal = NORMAL;
    local_position = VERTEX * abs(hull_detail_transform.w) + hull_detail_transform.xyz;
    mesh_position = VERTEX;
#ifdef FLEET_MOTION
    if (leviathan_motion.y > 0.0) {
        local_position = rest;
        mesh_position = rest;
    }
#endif
#ifdef BERTH_FINISH
    fixture_point = (bay_from_world * MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
#endif
    if (living_shell) {
        float breath = sin(TIME * 1.65 + VERTEX.y * 2.0 + float(INSTANCE_ID));
        VERTEX.xz *= 1.0 + 0.018 * breath * pulse_strength;
    }
    VERTEX = arrival_detail(VERTEX, MODEL_MATRIX);
}


// Packed masks contain fractions of a surface, not additional light. In particular,
// a grazing view of an old impact should never look like a fresh luminous hit.
void patina(vec3 pos, vec3 axis, float pixel, float finish, float underside, float seam,
        inout vec3 pigment, inout float polish, inout float relief) {
    vec3 w = pow(abs(axis), vec3(4.0));
    w /= max(dot(w, vec3(1.0)), 0.0001);
    float scale = terminal ? 0.029 : 0.142;
    float resolved = 1.0 - smoothstep(0.008, 0.068, pixel * scale);
    vec4 dirt = triplanar_sample(hull_grime_tex, pos, w, scale, vec2(0.13, 0.29));
    float steel = smoothstep(0.24, 0.28, finish);
    float frame = 1.0 - smoothstep(0.004, 0.009, abs(finish - 0.18));
    float recess = clamp(0.22 + 0.53 * frame + 0.32 * underside + 0.18 * steel + 0.50 * seam, 0.0, 1.0);
    float deposit = smoothstep(0.32, 0.61, dirt.r) * resolved;
    float oil = smoothstep(0.45, 0.68, dirt.g) * resolved * recess;
    float rust = smoothstep(0.54, 0.72, dirt.a) * deposit;
    pigment *= 1.0 - 0.38 * recess * deposit - 0.19 * oil;
    pigment *= mix(vec3(1.0), vec3(1.05, 0.77, 0.62), rust * recess);
    polish += oil * 0.24 - deposit * 0.20;
    float abrasion = smoothstep(0.57, 0.83, dirt.b) * resolved;
    pigment = mix(pigment, vec3(0.32, 0.34, 0.36), abrasion * (0.11 + 0.16 * frame));
    relief += (0.0007 * dirt.b - 0.0006 * deposit) * resolved;
    // Maintenance equipment gets age and oil, but no repeated impact marks.
    if (battle_scarred && !terminal && finish < 0.34) {
        // A single projection softens to a neutral value in the coarsest mips.
        // Modulate groups of impacts, rather than repeating the entire stamp.
        vec4 scar = triplanar_sample(hull_scars_tex, pos, w, 0.125, vec2(0.18, 0.72));
        float patch = smoothstep(0.44, 0.78, surface_grain(pos * 0.68 + 1.21));
        float age = resolved * patch * (weathered ? 0.88 : 0.52);
        float pit = smoothstep(0.28, 0.87, scar.r) * age;
        float carbon = smoothstep(0.27, 0.65, scar.b) * age;
        float chip = smoothstep(0.57, 0.96, scar.g) * age * (0.14 + 0.8 * scar.r);
        float oxide = smoothstep(0.58, 0.94, scar.a) * carbon;
        pigment *= vec3(1.0) - vec3(0.33, 0.39, 0.43) * carbon - vec3(0.03, 0.09, 0.11) * oxide;
        pigment = mix(pigment, vec3(0.27, 0.265, 0.25), chip * 0.45);
        pigment = mix(pigment, vec3(0.012, 0.010, 0.009), pit);
        polish += 0.20 * chip - 0.26 * carbon;
        relief += 0.0015 * chip - 0.0045 * pit;
    }
}

void fragment() {
    vec3 n = normalize(hull_normal) * (FRONT_FACING ? 1.0 : -1.0);
    vec3 eye = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
    vec3 key = normalize(sector_key);
    float pixel = length(fwidth(local_position));
#ifdef SCENERY_FINISH
    if (!chitin && !living_shell && UV.y < 0.45 && UV.x < 0.69) {
        scenery_finish(local_position, n, eye, transpose(MODEL_NORMAL_MATRIX),
                COLOR.rgb, UV, EMISSION, ALBEDO, ROUGHNESS, SPECULAR);
    } else {
#endif
    // Ribs behind the intact cardiac seal share the parent mesh and collision.
    float finish = UV.x;
    if (finish > 0.535 && finish < 0.625) {
        if (cardiac_sealed) { discard; }
        finish = 0.14;
    }
    bool tissue = living_shell || chitin;
    bool can_weather = hull_detail_transform.w >= 0.0 && !tissue && finish < 0.4;
    float glass = tissue ? 0.0 : 1.0 - smoothstep(0.01, 0.03, abs(finish - 0.44));
    float metal = smoothstep(0.19, 0.29, finish) * (1.0 - glass);
    float polish = mix(0.39, 0.69, metal);
    float detail = 1.0 - smoothstep(0.024, 0.24, pixel);
    vec3 paint = COLOR.rgb;
    float relief = 0.0;
    float vascular = 0.0;
    vec3 bevel = vec3(0.0);
    float seam = 0.0;
    if (tissue) {
        // Evaluate the pigment before the breathing deformation so the membrane
        // does not slide along the ribs. Capillaries fade before they alias.
        float scale = chitin ? 0.32 : 1.18;
        vec3 p = local_position * scale;
        float coarse = surface_grain(p * 2.1);
        float fiber = surface_grain(p * vec3(8.0, 3.0, 4.2) + coarse);
        float pore = surface_grain(p * vec3(21.0, 10.0, 15.0));
        float visibility = 1.0 - smoothstep(0.026, 0.18, pixel * scale);
        float grit = surface_grain(p * vec3(38.0, 20.0, 34.0) + 1.7 * fiber);
        float branch = surface_grain(p * vec3(14.0, 4.2, 10.0) + 0.48 * coarse + pore * 0.14);
        float trace = abs(0.74 * fiber + 0.20 * pore + 0.06 * grit - 0.49);
        float branch_trace = abs(branch + 0.06 * grit - 0.49);
        float width = fwidth(trace);
        float cut = mix(0.012, 0.032, smoothstep(0.3, 0.74, branch));
        float thin = 1.0 - smoothstep(0.0, cut + 0.7 * width, trace);
        thin *= 1.0 - smoothstep(0.015, 0.085, width);
        float tributary = (1.0 - smoothstep(0.0, 0.044, branch_trace)) *
            (1.0 - smoothstep(0.02, 0.21, trace)) * smoothstep(0.2, 0.66, pore);
        vascular = (thin * (0.41 + 0.52 * pore) + 0.51 * tributary) * visibility;
        paint *= mix(vec3(0.94), vec3(0.72, 0.35, 0.34), vascular);
        paint *= 0.78 + 0.45 * coarse + (pore - 0.5) * 0.29 * visibility;
        polish = mix(0.36, 0.71, vascular) + 0.12 * fiber;
        relief = (0.009 * fiber - 0.004 * thin + 0.001 * pore) * visibility / scale;
    } else if (finish < 0.4) {
#ifdef BERTH_FINISH
        if (nav_tint.a > 0.0 && finish < 0.19) {
            float band = abs(abs(local_position.x) - 1.91 + local_position.z * 0.22);
            float stripe = 1.0 - smoothstep(0.12, 0.15 + pixel, band);
            stripe += 1.0 - smoothstep(0.025, 0.04 + pixel, abs(band - 0.28));
            paint = mix(paint, nav_tint.rgb, clamp(stripe * 0.84 + 0.06, 0.0, 0.96));
        }
#endif
#ifdef FLEET_MOTION
        if (terminal && yard_finish.a > 0.0) {
            float age = yard_finish.a;
            float paint_band = 1.0 - smoothstep(1.1, 1.55, abs(mod(local_position.y + 3.0, 15.0) - 7.5));
            paint *= mix(vec3(1.0), yard_finish.rgb * 1.65, 0.28 + 0.56 * paint_band);
            float grime = age * 0.32;
            if (graphics_tier > 1.5) {
                vec3 coord = local_position * vec3(0.019, 0.006, 0.019);
                vec3 weights = pow(abs(normalize(model_normal)), vec3(4.0));
                weights /= max(0.001, dot(weights, vec3(1.0)));
                vec4 streak = triplanar_sample(hull_grime_tex, coord, weights, 1.0, yard_finish.rg);
                grime += age * smoothstep(0.21, 0.84, streak.r) * 0.52;
                paint *= mix(vec3(1.0), vec3(1.0, 0.63, 0.37), grime * streak.a);
                if (port_exterior) {
                    // Resolve broad replacement plates at fly-by distance,
                    // then the satin skin, recesses and fasteners up close.
                    float satin;
                    panel_response(mesh_position, normalize(model_normal), finish,
                        0.0075, seam, satin, bevel);
                    vec3 plate = triplanar_sample(port_plate_map, mesh_position, weights, 0.006, yard_finish.rg).rgb;
                    float mottling = surface_grain(mesh_position * 0.055 + yard_finish.rgb);
                    float edge = smoothstep(0.35, 0.84, streak.b);
                    paint *= (0.29 + 1.38 * plate.r) * (0.84 + 0.29 * mottling + 0.51 * satin) * (1.0 - 0.64 * seam);
                    paint *= mix(vec3(1.0), vec3(0.79, 0.56, 0.39), smoothstep(0.52, 0.78, plate.b));
                    paint += vec3(0.053, 0.061, 0.067) * edge * seam;
                    polish += 0.37 * satin - 0.28 * seam + edge * 0.08 + (plate.g - 0.51) * 0.62;
                    relief = 0.022 * streak.b - 0.065 * seam + (plate.g - 0.5) * 0.68;
                    bevel *= 0.84;
                }
            }
            paint *= 1.12 - grime;
            polish += 0.14 - grime * 0.54;
        }
#endif
        // Clean factory paint still has a skin. Sample before the wear pass,
        // independently of the per-instance dirt and damage coordinates.
        if (graphics_tier > 1.5 && panel_material(finish)) {
            float scale = terminal ? 0.028 : (battle_scarred ? 0.19 : 0.16);
            float strength = terminal ? 0.34 : (battle_scarred ? 1.0 : 0.64);
            float satin;
            panel_response(mesh_position, normalize(model_normal), finish, scale, seam, satin, bevel);
            bevel *= strength;
            seam *= strength;
            paint *= (1.0 - 0.41 * seam) * (1.0 + 0.32 * satin * strength);
            polish += 0.50 * satin * strength - 0.19 * seam;
        }
        if (graphics_tier > 0.5 && detail > 0.0) {
            float brush = surface_grain(local_position * vec3(3.8, 39.0, 6.7)) - 0.5;
            polish += brush * detail * (0.10 + metal * 0.27);
            paint *= 1.0 + brush * detail * 0.08;
            relief += brush * detail * 0.00048;
        }
        if (can_weather && weathered) {
            float wash = surface_grain(local_position * vec3(0.68, 0.24, 0.67));
            paint *= 0.86 + 0.21 * wash;
            polish -= 0.15 * wash;
        }
        if (can_weather && graphics_tier > 0.5) {
            patina(local_position, normalize(model_normal), pixel, finish,
                max(0.0, -model_normal.y), seam, paint, polish, relief);
        } else if (hull_damage_level > 0.001 && !tissue && finish < 0.38) {
            vec3 clean_paint = paint;
            float clean_polish = polish;
            float clean_relief = relief;
            patina(local_position, normalize(model_normal), pixel, finish,
                max(0.0, -model_normal.y), seam, paint, polish, relief);
            vec3 tw_rep = pow(abs(normalize(model_normal)), vec3(4.0));
            tw_rep /= max(dot(tw_rep, vec3(1.0)), 0.0001);
            vec4 r_mask = triplanar_sample(hull_repair_mask_tex, local_position, tw_rep, 0.16, vec2(0.21, 0.37));
            vec4 extra_scars = triplanar_sample(hull_scars_tex, local_position, tw_rep, 0.14, vec2(0.41, 0.19));
            // Progressive cellular healing: craters & scorch marks clear patch-by-patch as hull_damage_level -> 0!
            float cell_dmg = smoothstep(r_mask.r - 0.16, r_mask.r + 0.10, hull_damage_level * 1.08);
            float scorch = smoothstep(0.22, 0.78, extra_scars.r + extra_scars.b * 0.65) * cell_dmg;
            vec3 damaged_col = mix(paint, vec3(0.025, 0.020, 0.018), scorch * 0.72);
            damaged_col = mix(damaged_col, vec3(0.48, 0.52, 0.56), smoothstep(0.55, 0.92, extra_scars.g) * cell_dmg * 0.55);
            float weld_front = exp(-pow((r_mask.r - hull_damage_level) / 0.055, 2.0)) * step(0.008, hull_damage_level) * step(hull_damage_level, 0.985);
            paint = mix(clean_paint, damaged_col, cell_dmg);
            paint = mix(paint, vec3(0.62, 0.68, 0.76), weld_front * (0.35 + 0.35 * r_mask.b));
            polish = mix(clean_polish, clamp(polish - 0.25 * scorch, 0.06, 0.88), cell_dmg) + weld_front * 0.18;
            relief = mix(clean_relief, relief - 0.0035 * scorch, cell_dmg);
        }
    }
    polish = clamp(polish, 0.06, 0.91);
    if (graphics_tier > 1.5 && finish < 0.4) {
        // Reconstruct the slope in model space. Suppress extreme derivatives at
        // grazing facets and silhouette discontinuities.
        vec3 dx = dFdx(local_position);
        vec3 dy = dFdy(local_position);
        vec3 grad = (dx * dFdx(relief) + dy * dFdy(relief)) /
            max(dot(dx, dx) + dot(dy, dy), 0.000002);
        grad -= model_normal * dot(grad, model_normal);
        float k = min(1.0, 0.18 / max(0.001, length(grad)));
        vec3 slope = (bevel - grad * k) * (FRONT_FACING ? 1.0 : -1.0);
        n = normalize(n + MODEL_NORMAL_MATRIX * slope / max(0.01, length(MODEL_NORMAL_MATRIX * model_normal)));
        NORMAL = normalize(mat3(VIEW_MATRIX) * n);
    }

    float facing = clamp(dot(n, eye), 0.0, 1.0);
    float rim = pow(1.0 - facing, 4.0);
    float daylight = max(0.0, dot(n, key));
    vec3 ray = reflect(-eye, n);
    vec3 half_dir = normalize(eye + key + vec3(0.00001));
    float highlight = max(dot(n, half_dir), 0.0);
    float lobe = pow(highlight, mix(15.0, 154.0, polish * polish));
    float sky = smoothstep(-0.45, 0.74, ray.y);
    float upness = 0.5 + 0.5 * n.y;
    vec3 reflected = mix(vec3(0.068, 0.057, 0.049), vec3(0.24, 0.33, 0.45), sky);
    vec3 bounce = mix(vec3(0.16, 0.135, 0.12), vec3(0.38, 0.455, 0.53), upness);
    vec3 key_light = vec3(1.0, 0.946, 0.86);
    vec3 color = paint * (bounce + key_light * daylight * 0.85);
    vec3 reflection_tint = mix(vec3(1.0), paint * 0.75 + 0.29, metal);
    color += reflection_tint * (key_light * lobe * (0.033 + 0.39 * polish * polish)
        + reflected * (0.023 + 0.128 * metal + 0.38 * rim) * polish);
#ifdef BERTH_FINISH
    vec3 room_ray = normalize(mat3(bay_from_world) * ray);
    float apron = smoothstep(144.0, 162.0, fixture_point.z);
    color *= mix(0.65 + 0.13 * upness, 1.0, apron);
    if (graphics_tier > 0.5 && glass < 0.5) {
        vec3 strips = deck_reflection(fixture_point, room_ray, min(0.9, 0.3 + polish * 0.69));
        color += strips * (1.0 - apron) * (0.075 + metal * 0.29 + 0.86 * rim);
    }
#endif
    if (glass > 0.0) {
        // An absorptive pane over a dark cabin. A narrow glint moves with the
        // key light, while the sky and sill remain broad, dim reflections.
        float fresnel = 0.058 + 0.91 * pow(1.0 - facing, 5.0);
        float glint = pow(max(0.0, dot(key, ray)), 178.0);
        float sill = 1.0 - smoothstep(-0.54, 0.32, ray.y);
        vec3 cabin = mix(vec3(0.004, 0.008, 0.012), paint * vec3(0.042, 0.083, 0.12), 0.52);
        vec3 window = cabin * (0.67 + 0.44 * daylight) + reflected * (fresnel + 0.022);
        window += mix(vec3(0.009, 0.007, 0.005), vec3(0.004, 0.013, 0.021), 1.0 - sill);
        float horizon = ray.y - 0.045 + 0.19 * ray.x - 0.09 * ray.z;
        float blur = max(0.018, fwidth(horizon));
        float limb = 1.0 - smoothstep(0.0, 0.027 + blur, abs(horizon));
        float air = smoothstep(-blur, 0.08 + blur, horizon) * exp(-3.5 * abs(horizon));
        window += (vec3(0.46, 0.67, 0.90) * limb / (1.0 + 28.0 * blur) +
            vec3(0.19, 0.44, 0.77) * air) * (0.21 + 0.79 * fresnel);
        float streak = dot(ray, normalize(vec3(0.52, 0.74, 0.42)));
        window += vec3(0.26, 0.38, 0.48) * pow(max(streak, 0.0), 28.0);
        window += key_light * glint * (0.53 + 0.78 * fresnel);
#ifdef BERTH_FINISH
        if (graphics_tier > 1.5 && seat_crown.w > 0.0 && abs(mesh_position.x - seat_crown.x) < hood_edge.w * 2.0) {
            vec3 look = transpose(mat3(MODEL_MATRIX)) * -eye;
            cabin += cockpit_inset(mesh_position, normalize(look), facing, pixel);
        }
        float open_sky = apron;
        if (graphics_tier > 1.5) {
            open_sky *= smoothstep(-0.76, 0.22, room_ray.z);
            open_sky = max(open_sky, smoothstep(230.0, 295.0, abs(fixture_point.z)));
        }
        window = mix(hangar_glass(fixture_point, room_ray, cabin, facing), window, open_sky);
#endif
        color = mix(color, window, glass);
        paint = mix(paint, cabin, glass);
    } else if (tissue) {
        float back = max(0.0, -dot(n, key));
        if (abs(finish - 0.205) < 0.003) {
            float cosine = abs(dot(n, eye));
            float sheen = pow(1.0 - clamp(cosine, 0.0, 1.0), 2.7);
            float transmission = max(dot(-n, key), 0.0);
            float thin = surface_grain(local_position * vec3(11.0, 3.2, 7.5));
            float strands = smoothstep(0.53, 0.82, surface_grain(local_position * vec3(12.0, 21.0, 68.0))) *
                (1.0 - smoothstep(0.004, 0.043, pixel));
            vec3 film = mix(vec3(0.09, 0.124, 0.18), vec3(0.066, 0.186, 0.179), thin);
            color += film * (0.34 + 0.66 * sheen) * (0.54 + 0.46 * daylight + 0.39 * strands);
            color += vec3(0.137, 0.058, 0.024) * transmission * (1.0 - 0.57 * vascular);
            polish = 0.71 - 0.12 * strands;
        }
        float moist = pow(highlight, 104.0) * (0.076 + 0.22 * vascular);
        color += vec3(0.97, 0.91, 0.78) * moist;
        color += (paint * vec3(0.35, 0.18, 0.14) + vec3(0.04, 0.008, 0.004)) * rim * (0.38 + back);
    }
    if (terminal && finish < 0.69 && abs(local_position.x) < 92.0 &&
            local_position.y < 44.0 && local_position.y > -28.5) {
        float inside = 1.0 - smoothstep(135.0, 195.0, abs(local_position.z - 25.0));
        color *= mix(vec3(1.0), vec3(0.38, 0.44, 0.50), inside);
        if (graphics_tier > 0.5 && local_position.y < 8.0) {
            vec3 local_ray = transpose(mat3(MODEL_MATRIX)) * ray;
            color += deck_reflection(local_position, local_ray, polish) * (0.42 + 0.65 * rim);
            float runway = 1.0 - smoothstep(0.2, 2.7, abs(abs(local_position.x) - 12.5));
            color += vec3(0.12, 0.47, 0.38) * runway * inside * (0.08 + 0.36 * rim);
        }
    }
    if (finish > 0.69 && finish < 0.78) {
        if (parked) { discard; }
        // The opaque nozzle surface represents only the dense flow at the root.
        // Longer plumes are drawn separately in the hangar and cinematic shots.
        float tail = clamp(UV.y, 0.0, 1.0);
        float hot = 1.0 - tail;
        float cells = 0.5 + 0.5 * cos(16.0 * tail - TIME * 4.0 * pulse_strength);
        float attenuation = hot * (1.0 - 0.84 * rim) * (0.79 + 0.21 * cells * hot);
        vec3 gas = mix(vec3(0.09, 0.18, 0.31), paint, hot * 0.63);
        color = gas * attenuation + vec3(0.83, 0.92, 1.0) * hot * hot * attenuation * 1.39;
        // Looking into the nozzle, the thinning gas reveals the incandescent
        // throat behind it. Side views see the taper running out of light.
        float axial = smoothstep(0.24, 0.94, dot(eye, normalize(MODEL_MATRIX[2].xyz)));
        float core = 1.0 - smoothstep(0.015, 0.285, tail);
        float shock = exp(-35.0 * abs(tail - 0.215));
        float warm = smoothstep(0.0, 0.22, paint.r - 2.0 * paint.b);
        vec3 sheath = mix(vec3(0.12, 0.39, 0.69), vec3(0.72, 0.14, 0.045), warm);
        vec3 throat = mix(vec3(0.065, 0.045, 0.034), sheath,
            1.0 - smoothstep(0.19, 0.4, tail));
        throat += (sheath * 0.8 + 0.13) * shock * (0.76 + 0.24 * cells);
        throat = mix(throat, mix(vec3(1.15, 1.31, 1.42), vec3(1.42, 1.24, 1.02), warm), core);
        color = mix(color, throat, axial);
        if (hot < 0.085 && axial < 0.10) { discard; }
        paint *= 0.08;
    } else if (finish > 0.8) {
        if (nav_tint.a > 0.0) { paint = nav_tint.rgb; }
        float flash = 1.0;
        if (finish > 0.9) {
            float cycle = sin(TIME * 2.7 + local_position.z * 0.08);
            flash = mix(1.0, 0.36 + 0.87 * smoothstep(0.68, 0.96, cycle), min(pulse_strength, 1.0));
        }
        color = (paint * (0.87 + 0.36 * facing) + vec3(0.083) * pow(facing, 7.0)) * flash;
#ifdef SCENERY_FINISH
        if (abs(gate_motion.y) > 0.5) {
            // Sweep the focal plane through the eleven real slits. The
            // outboard service lights only show the low-level return.
            float along = mod(local_position.y + 9.0, 2.0) - 1.0 - gate_motion.x;
            float across = local_position.z;
            float energized = smoothstep(0.072, 0.24, max(paint.r, max(paint.g, paint.b)));
            float focus = exp(-along * along * 68.0 - across * across * 139.0) * energized;
            float inside = smoothstep(0.84, 0.928, local_position.x * gate_motion.y);
            float transmission = 0.19 + inside * (0.12 + focus * 1.86);
            color *= transmission;
        }
#endif
        paint *= 0.15;
    } else {
        color *= sector_ambient;
    }
    if (unveil.x > 0.0 && finish < 0.69) {
        vec3 p = local_position / max(unveil.y, 0.001);
        float scatter = surface_grain(p * vec3(5.0, 13.0, 7.0));
        float wave = abs(p.x) + 0.13 * (scatter - 0.5) - 1.15 * (1.0 - unveil.x);
        float band = exp(-abs(wave) * 18.0) * unveil.x;
        color += mix(vec3(0.39, 0.14, 0.055), vec3(0.19, 0.36, 0.48), rim) * band;
        color += vec3(0.15, 0.24, 0.29) * rim * unveil.x * (0.4 + scatter);
    }
#ifdef SCENERY_FINISH
    if (hive_background) {
        color *= 1.0 - 0.62 * smoothstep(85.0, 580.0, length(VERTEX));
    }
#endif
    if (terminal && graphics_tier > 1.5 && abs(mesh_position.x) < 86.0 &&
            abs(mesh_position.y - 7.0) < 35.0 && mesh_position.z > -151.0) {
        workshop_finish(mesh_position, normalize(model_normal), finish, length(VERTEX),
            hull_grime_tex, paint, color, polish);
    }
    color = highlight_rolloff(max(color, vec3(0.0)));
    EMISSION = OUTPUT_IS_SRGB ? pow(color, vec3(1.0 / 2.2)) : color;
    ALBEDO = paint * mix(0.72, 0.38, metal);
    // Imported pigment is linear. Compatibility evaluates real lights in
    // sRGB, so dark metal needs the same conversion as the baked key above.
    if (OUTPUT_IS_SRGB) { ALBEDO = pow(max(vec3(0.0), ALBEDO), vec3(1.0 / 2.2)); }
    ROUGHNESS = mix(0.9 - 0.61 * polish, 0.14, glass);
    SPECULAR = finish < 0.69 ? 0.11 + 0.24 * polish : 0.0;
#ifdef SCENERY_FINISH
    }
#endif
    detail_haze(length(VERTEX), ALBEDO, EMISSION, SPECULAR);
}
