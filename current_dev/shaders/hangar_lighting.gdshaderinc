// The six banks of luminaires in build_astra_hangar_glb.py are centered
// at Y = 40.81, Z = 142 - 16.5 * bay. Reflect the array in station space.
vec3 deck_reflection(vec3 p, vec3 ray, float polish) {
    float travel = (40.7 - p.y) / max(ray.y, 0.01);
    vec2 hit = p.xz + travel * ray.xz;
    float x = abs(hit.x);
    float across = min(min(abs(x - 26.0), abs(x - 52.0)), abs(x - 74.0));
    float along = abs(mod(hit.y - 1.75, 16.5) - 8.25);
    float blur = max(0.05, mix(0.092, 0.003, polish) * travel);
    float strip = (1.0 - smoothstep(max(0.0, 0.36 - blur), 0.36 + blur, across)) *
        (1.0 - smoothstep(max(0.0, 4.23 - blur), 4.23 + blur, along));
    float inside = 1.0 - smoothstep(142.0, 149.0, abs(hit.y - 1.75));
    vec3 lamp = hit.x < 0.0 ? vec3(0.61, 0.86, 1.0) : vec3(1.0, 0.84, 0.62);
    return lamp * strip * inside * smoothstep(0.02, 0.22, ray.y) * (0.62 / (1.0 + blur));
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
    return glass_color + (0.064 + fresnel) * room
        + (0.52 + fresnel * 2.2) * deck_reflection(p, ray, 0.91 - roughness);
}
#endif
