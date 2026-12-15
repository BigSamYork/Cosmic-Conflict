// UV.y marks natural materials in baked scenery. Keep the same surface on the
// approach and on the ground. UV.x is still available to collision and debris.
void scenery_finish(vec3 p, vec3 n, vec3 eye, vec3 tint, vec2 finish,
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
    } else if (finish.y < 0.245) {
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
