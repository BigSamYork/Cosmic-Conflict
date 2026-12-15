// UV.y marks natural materials in baked scenery. Keep the same surface on the
// approach and on the ground. UV.x is still available to collision and debris.
void scenery_finish(vec3 p, vec3 n, vec3 eye, mat3 world_to_local, vec3 tint, vec2 finish,
        out vec3 emission, out vec3 albedo, out float roughness, out float specular) {
    vec3 key = normalize(sector_key);
    float slope = clamp(n.y, 0.0, 1.0);
    float light = max(dot(n, key), 0.0);
    float sky = 0.5 + 0.5 * n.y;
    float ndv = clamp(abs(dot(n, eye)), 0.0, 1.0);
    float rim = pow(1.0 - ndv, 3.5);
    float pixel = length(fwidth(p));
    float detail = 1.0 - smoothstep(0.055, 0.46, pixel);
    float mass = surface_grain(p * vec3(0.29, 0.38, 0.31));
    float vein = 0.5;
    float grit = 0.5;
    if (graphics_tier > 0.5) {
        vec3 axis = finish.y > 0.245 && finish.y < 0.342
            ? vec3(4.1, 0.47, 4.1) : vec3(0.84, 2.7, 0.78);
        vein = surface_grain(p * axis + mass * 1.7);
        if (detail > 0.01) {
            grit = mix(0.5, surface_grain(p * 14.8 + vein), detail);
        }
    }
    vec3 pigment = tint * (0.72 + 0.43 * mass + 0.12 * vein);
    vec3 scatter = vec3(0.0);
    roughness = 0.89;
    specular = 0.14;
    if (finish.y < 0.165) {
        // Eroded sediment and jointed basalt share weathering, but only the
        // sediment has horizontal bedding and a bleached sun-facing crust.
        bool plaster = finish.y > 0.135;
        float seam = abs(vein + 0.16 * mass - 0.55 + 0.17 * (grit - 0.5));
        float fracture = 1.0 - smoothstep(0.01, 0.065, seam);
        float bed = smoothstep(0.28, 0.78, vein + (mass - 0.5) * 0.32);
        if (plaster) {
            // Fine plaster buries the rock grain. Water streaks remain on
            // the vertical walls, with chalk settling on upward-facing ledges.
            float wash = surface_grain(p * vec3(3.6, 0.61, 3.6) + mass);
            pigment = tint * (0.86 + 0.21 * mass + 0.11 * wash + 0.045 * vein);
            pigment *= mix(vec3(0.87, 0.76, 0.65), vec3(1.07, 1.06, 1.04), smoothstep(0.0, 3.3, p.y));
            pigment *= mix(vec3(1.0), vec3(1.07, 1.11, 1.14), slope);
        } else if (finish.y > 0.09) {
            pigment *= mix(vec3(0.81, 0.73, 0.66), vec3(1.08, 1.03, 0.98), bed);
            pigment *= mix(vec3(1.0), vec3(1.10, 1.15, 1.17), slope * mass);
        }
        float pore = smoothstep(0.12, 0.53, grit);
        float erosion = graphics_tier > 0.5 && !plaster ? fracture * (0.06 + 0.21 * detail) : 0.0;
        pigment *= (1.0 - erosion) * (0.83 + 0.17 * pore) * (0.87 + 0.26 * grit);
        roughness = mix(0.79, 0.97, grit);
    } else if (finish.y < 0.218) {
        // Opaque multiple scattering deepens old blue ice in shadow. Only
        // exposed fracture faces and the unbroken core retain a sharp glint.
        float snow = smoothstep(0.60, 0.97, slope * 0.68 + 0.24 * mass + 0.23 * vein);
        float inclusion = smoothstep(0.58, 0.84, vein + (grit - 0.5) * 0.18);
        pigment = mix(pigment * vec3(0.79, 0.94, 1.0), tint * vec3(1.18, 1.08, 1.03), inclusion);
        pigment = mix(pigment, vec3(0.72, 0.81, 0.87) * (0.83 + 0.25 * grit), snow * 0.76);
        // Cloudy shear seams run diagonally across the ice. They dissolve
        // into the larger shapes in the distance and at the lowest tier.
        float seam = abs(vein + mass * 0.16 + (grit - 0.5) * 0.09 - 0.593);
        float fracture = (1.0 - smoothstep(0.006, 0.032, seam)) * detail;
        float fleck = smoothstep(0.69, 0.956, grit) * detail;
        float frost = graphics_tier > 0.5 ? fracture * 0.12 + fleck * 0.23 : 0.0;
        pigment = mix(pigment, vec3(0.69, 0.84, 0.92), frost * (0.19 + 0.81 * mass));
        float back = pow(max(dot(-eye, key), 0.0), 3.0);
        scatter = tint * vec3(0.17, 0.30, 0.38) * (rim + 0.46 * back) * (1.0 - snow);
        roughness = mix(0.20 + 0.17 * vein, 0.83, snow);
        specular = mix(0.40, 0.13, snow);
    } else if (finish.y < 0.245) {
        // A pressure ridge has a clear core, cloudy beds and a broken skin
        // of wind pack. Look a short distance into the block to shift buried
        // fissures behind the opaque face as the flight path changes.
        vec3 outward = normalize(model_normal);
        vec3 local_eye = normalize(world_to_local * eye);
        vec3 ray = refract(-local_eye, faceforward(outward, -local_eye, outward), 0.764);
        float pack = 0.53 * mass + 0.39 * vein + 0.08 * grit;
        vec3 deep = p + ray * (0.061 + 0.24 * mass);
        float strata = surface_grain(deep * vec3(0.39, 0.77, 0.43) + vec3(7.84, 3.28, 0.62));
        float fold = deep.y + deep.z * 0.59 - deep.x * 0.21 + 1.04 * (strata - 0.5);
        float layer = surface_grain(vec3(deep.x * 0.51, fold * 2.7, deep.z * 0.69));
        float bubbles = smoothstep(0.19, 0.93, 0.20 * layer + 0.47 * strata + 0.33 * mass);
        float depth = 0.88 + 1.46 * (1.0 - bubbles) + 0.45 * (1.0 - ndv);
        vec3 transmission = exp(-vec3(1.22, 0.63, 0.41) * depth);
        vec3 water = vec3(0.019, 0.087, 0.138) + vec3(0.48, 0.65, 0.66) * transmission;
        water = mix(water, vec3(0.52, 0.69, 0.76), bubbles * (0.19 + 0.14 * grit));
        float joints = 0.0;
        float broken = 0.0;
        if (graphics_tier > 0.5 && detail > 0.005) {
            // Two intersecting systems of near-planar faults. A slim, dark
            // cleft is flanked by a scatter of tiny bubbles in the lip.
            vec3 q = p + ray * 0.072;
            float fracture = surface_grain(q * vec3(2.46, 2.14, 2.92) + layer);
            vec2 seam = vec2(dot(q, vec3(-0.32, 0.15, 0.11)), dot(q, vec3(0.16, 0.25, 0.42)));
            seam += vec2(0.12, 0.22) * (strata - 0.5) + 0.046 * (fracture - 0.5) + 0.018 * (grit - 0.5);
            vec2 rupture = abs(fract(seam) - 0.50);
            float gap = min(rupture.x, rupture.y);
            float fault = smoothstep(0.36, 0.67, pack * 0.52 + 0.28 * strata + 0.20 * fracture) * detail;
            float width = 0.0032 + 0.19 * min(0.039, pixel);
            float lip = (1.0 - smoothstep(width, width * 2.3, gap)) * fault;
            joints = (1.0 - smoothstep(0.001, width, gap)) * fault;
            water += vec3(0.176, 0.211, 0.228) * lip * (0.43 + 0.78 * fracture);
            water *= 1.0 - joints * 0.53;
            broken = smoothstep(0.50, 0.86, vein * 0.23 + grit * 0.22 + fracture * 0.55) * detail;
        }
        // Diffuse snow gathers at the root, on the shoulders and in the
        // sheltered breaks between slabs.
        float drift = 1.0 - smoothstep(-0.91, 3.66, p.y + (pack - 0.51) * 5.5);
        float ledge = smoothstep(0.16, 0.71, slope + (pack - 0.5) * 0.79);
        float cover = max(ledge, max(drift, smoothstep(0.17, 0.42, tint.r)));
        cover = max(cover, broken * (0.29 + 0.18 * rim));
        vec3 snow = mix(vec3(0.25, 0.36, 0.46), vec3(0.74, 0.84, 0.95), pack);
        float shade = min(1.0, tint.b * 2.74);
        pigment = mix(water, snow, cover) * (0.14 + 0.88 * shade);
        float back = pow(max(0.0, dot(-eye, key)), 2.3);
        scatter = vec3(0.135, 0.205, 0.242) * (0.37 + rim * 0.94 + 0.61 * back) * (0.11 + 0.46 * bubbles);
        scatter += snow * (0.032 + 0.04 * pack) * cover;
        scatter *= shade * (1.0 - 0.86 * drift);
        pigment *= 1.0 - 0.05 * drift;
        roughness = mix(0.41 + 0.14 * vein + joints * 0.19, 0.91, cover);
        specular = mix(0.23, 0.11, cover);
    } else if (finish.y < 0.315) {
        // Cork creases follow the grain direction and collect damp soil.
        float groove = smoothstep(0.23, 0.55, vein + 0.10 * (grit - 0.5));
        pigment *= mix(vec3(0.49, 0.45, 0.40), vec3(1.13, 1.04, 0.98), groove);
        pigment *= 0.79 + 0.41 * grit;
        roughness = 0.82 + 0.13 * groove;
    } else {
        bool leaf = finish.y > 0.39;
        float thin = smoothstep(0.07, 0.97, vein + 0.38 * (mass - 0.5));
        float back = max(dot(-n, key), 0.0);
        vec3 transmit = leaf ? vec3(0.75, 0.98, 0.57) : vec3(1.0, 0.52, 0.38);
        scatter = tint * transmit * (0.23 * back + 0.12 * rim) * (0.48 + 0.52 * thin);
        pigment *= 0.78 + 0.28 * thin + 0.19 * grit;
        roughness = mix(0.68, leaf ? 0.40 : 0.32, thin);
        specular = 0.21;
        if (finish.y < 0.342) {
            // Bundled fibres run up the stipe and stain towards the roots.
            float fibre = smoothstep(0.41, 0.70, vein + 0.208 * (grit - 0.5));
            pigment *= mix(vec3(0.68, 0.60, 0.55), vec3(1.13, 1.06, 1.03), fibre);
            roughness = 0.77;
        } else if (finish.y > 0.37 && !leaf) {
            float glow = (0.25 + 0.54 * back + 0.24 * rim) * thin;
            scatter += tint * vec3(0.98, 0.63, 0.31) * glow;
            roughness = 0.53 - 0.17 * vein;
        } else if (!leaf && graphics_tier > 0.5) {
            float bloom = smoothstep(0.69, 0.83, grit + 0.29 * (mass - 0.5));
            pigment *= mix(vec3(1.0), vec3(1.41, 1.31, 1.13), bloom * detail);
            roughness = min(0.92, roughness + bloom * 0.21);
        }
    }
    vec3 bounced = mix(vec3(0.20, 0.17, 0.15), vec3(0.42, 0.47, 0.52), sky);
    vec3 lit = (pigment * (bounced + vec3(0.72, 0.68, 0.63) * light) + scatter) * sector_ambient;
    emission = OUTPUT_IS_SRGB ? pow(max(lit, vec3(0.0)), vec3(1.0 / 2.2)) : lit;
    albedo = pigment * 0.70;
}
