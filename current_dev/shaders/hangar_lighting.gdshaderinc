// X is the height of the lamp banks; Y/Z locate the optional roof lantern.
uniform vec3 hall_lights = vec3(40.7, 0.0, 0.0);
vec3 deck_reflection(vec3 p, vec3 ray, float polish) {
    float travel = (hall_lights.x - p.y) / max(ray.y, 0.01);
    vec2 hit = p.xz + travel * ray.xz;
    float x = abs(hit.x);
    float across = min(min(abs(x - 26.0), abs(x - 52.0)), abs(x - 74.0));
    float along = abs(mod(hit.y - 1.75, 16.5) - 8.25);
    float blur = max(0.05, mix(0.092, 0.003, polish) * travel);
    float strip = (1.0 - smoothstep(max(0.0, 0.36 - blur), 0.36 + blur, across)) *
        (1.0 - smoothstep(max(0.0, 4.23 - blur), 4.23 + blur, along));
    float inside = 1.0 - smoothstep(142.0, 149.0, abs(hit.y - 1.75));
    vec3 lamp = hit.x < 0.0 ? vec3(0.61, 0.86, 1.0) : vec3(1.0, 0.84, 0.62);
    vec3 reflection = lamp * strip * inside * smoothstep(0.02, 0.22, ray.y) * (0.62 / (1.0 + blur));
    if (hall_lights.y > 0.0) {
        vec2 glass = p.xz + ray.xz * ((hall_lights.y - p.y) / max(ray.y, 0.01)) - vec2(0.0, hall_lights.z);
        float window = (1.0 - smoothstep(19.0, 21.0, abs(glass.x))) * (1.0 - smoothstep(24.0, 26.0, abs(glass.y)));
        vec2 rail = abs(mod(glass + 2.5, 5.0) - 2.5);
        reflection += vec3(0.12, 0.27, 0.43) * window * smoothstep(0.08, 0.73, min(rail.x, rail.y)) * polish;
    }
    return reflection;
}

#ifdef BERTH_FINISH
// The side gallery and roof are a finite distance from a canopy. Moving
// across a pane changes the reflected bay as well as the viewing direction.
vec3 hangar_glass(vec3 p, vec3 ray, vec3 glass_color, float facing) {
    float roughness = clamp(length(fwidth(ray)) * 9.5, 0.0, 0.8);
    float fresnel = 0.074 + 0.89 * pow(1.0 - facing, 4.5);
    float wall_at = (81.15 - sign(ray.x) * p.x) / max(abs(ray.x), 0.001);
    vec2 wall = p.yz + wall_at * ray.yz;
    float rib = abs(mod(wall.y - 1.75, 16.5) - 8.25);
    float sill = abs(mod(wall.x + 2.4, 18.0) - 9.0);
    float gallery = smoothstep(-20.0, -12.0, wall.x) * (1.0 - smoothstep(22.0, 29.0, wall.x));
    gallery *= 1.0 - smoothstep(143.0, 151.0, abs(wall.y));
    float window = (1.0 - smoothstep(4.0, 6.7, rib)) * (1.0 - smoothstep(1.0, 3.2, sill));
    float mullion = smoothstep(0.0, 0.63 + roughness, abs(mod(rib + 1.45, 2.9) - 1.45));
    float wall_light = gallery * window * mix(0.54, 1.0, mullion);
    // Light enters from the open pier at the positive Z end of the hall.
    float daylight = smoothstep(0.39, 0.88, ray.z) * (1.0 - smoothstep(0.08, 0.42, abs(ray.y - 0.07)));
    vec3 room = mix(vec3(0.035, 0.048, 0.057), vec3(0.14, 0.24, 0.33), smoothstep(-0.48, 0.57, ray.y));
    room += vec3(0.33, 0.44, 0.58) * daylight;
    room += vec3(0.16, 0.245, 0.35) * wall_light;
    float vault = smoothstep(0.3, 0.65, ray.y);
    room += vec3(0.04, 0.068, 0.1) * vault;
    if (graphics_tier > 1.5) {
        // Intersect the reflected sight line with the live bridge plane.
        // A passing girder eclipses the roof lights only inside its span.
        float travel = (23.4 - p.y) / max(0.001, ray.y);
        vec2 hit = p.xz + travel * ray.xz;
        vec3 gaps = abs(hit.y - bridge_z);
        float z = min(gaps.x, min(gaps.y, gaps.z));
        float width = 0.38 + roughness;
        float girder = (1.0 - smoothstep(1.65, 1.65 + width, z)) *
            (1.0 - smoothstep(39.6, 41.0, abs(hit.x))) * step(0.0, travel) * smoothstep(0.0, 0.14, ray.y);
        float flange = 1.0 - smoothstep(0.12, width, abs(z - 1.36));
        vec3 bank = wall_at * ray.x + p.x < 0.0 ? vec3(0.38, 0.69, 0.98) : vec3(1.0, 0.64, 0.29);
        room += bank * wall_light * (0.24 + 0.34 * mullion);
        vec3 rows = deck_reflection(p, ray, 0.97 - roughness * 0.36);
        room += rows * 2.7;
        room = mix(room, vec3(0.047, 0.055, 0.061) + flange * vec3(0.59, 0.27, 0.068), girder);
        return glass_color + room * (0.075 + 0.94 * fresnel) + rows * 0.49 * (1.0 - girder);
    }
    return glass_color + (0.064 + fresnel) * room
        + (0.52 + fresnel * 2.2) * deck_reflection(p, ray, 0.91 - roughness);
}
#endif

// Astra's steel shell is a single mesh. Runoff is vertical on the galleries
// and pools on horizontal ledges, even when the whole station changes pose.
void workshop_finish(vec3 p, vec3 normal, float finish, float distance_to_eye, sampler2D grime,
        inout vec3 paint, inout vec3 light, inout float polish) {
    vec3 bank = p.x < 0.0 ? vec3(0.47, 0.78, 1.0) : vec3(1.0, 0.66, 0.36);
    if (finish > 0.80) {
        light *= 3.0;
    } else if (abs(finish - 0.44) < 0.03 && abs(p.x) > 78.0) {
        float office = fract(sin(dot(floor(p.yz / vec2(8.0, 2.91)), vec2(4.73, 12.23))) * 471.29);
        float blind = 0.65 + 0.35 * smoothstep(0.06, 0.17, fract(p.y * 1.35));
        light += bank * smoothstep(0.30, 0.98, office) * blind * 0.33;
    } else if (finish < 0.40) {
        vec2 wall = abs(normal.x) > abs(normal.z) ? p.zy : p.xy;
        vec2 plane = abs(normal.y) > 0.6 ? p.xz : wall;
        vec4 grit = texture(grime, plane * vec2(0.040, 0.057));
        vec4 runs = texture(grime, plane * vec2(0.39, 0.026) + 0.018 * grit.rg);
        float soot = smoothstep(0.30, 0.58, grit.r * 0.48 + runs.g * 0.52);
        float oxide = smoothstep(0.37, 0.64, runs.r) * smoothstep(0.27, 0.54, grit.g);
        vec3 stain = mix(vec3(1.0), vec3(1.48, 0.72, 0.34), oxide) * (1.0 - 0.56 * soot);
        paint *= stain;
        light *= stain;
        polish = clamp(polish + runs.b * 0.19 - soot * 0.25, 0.07, 0.9);
        float sill = abs(mod(p.y + 4.1, 18.0) - 9.0);
        float wall_pool = exp(-0.26 * sill) * smoothstep(75.0, 81.0, abs(p.x));
        float strip = abs(mod(p.z - 1.75, 16.5) - 8.25);
        light += bank * wall_pool * (0.045 + 0.11 * grit.a) * (1.0 - smoothstep(3.4, 8.2, strip));
        light += paint * vec3(0.25, 0.29, 0.33) * smoothstep(21.0, 41.0, p.y);
    }
    light = mix(light, vec3(0.055, 0.081, 0.109), 0.32 * smoothstep(18.0, 210.0, distance_to_eye));
}
