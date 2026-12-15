// Gradient of a raindrop and its following wave. Both die out before they
// reach the cell edge, so adjacent impacts can have independent timings.
vec2 vespera_drop(vec2 q, float time, float footprint) {
    vec2 cell = floor(q);
    vec3 seed = fract(vec3(cell.x, cell.y, cell.x) * vec3(0.1031, 0.1030, 0.0973));
    seed += dot(seed, seed.yzx + 33.33);
    vec3 jitter = fract((seed.xxy + seed.yzz) * seed.zyx);
    vec2 delta = fract(q) - (0.30 + 0.40 * jitter.xy);
    float radius = length(delta);
    float age = fract(time * (0.65 + 0.4 * jitter.y) + jitter.z);
    float offset = radius - age * 0.29;
    float width = 0.022 + min(0.026, footprint);
    float wave = exp(-abs(offset) / width) - 0.66 * exp(-abs(offset + 0.045) / width);
    return delta / max(radius, 0.012) * wave * smoothstep(0.0, 0.12, age)
        * (1.0 - smoothstep(0.55, 1.0, age)) * (1.0 - smoothstep(0.025, 0.09, footprint));
}

vec3 vespera_ground(vec3 stone, vec3 p, vec3 eye, vec3 slope, vec4 deposit, float detail, float t, float motion, out vec3 glow, out float finish) {
    float time = t * motion;
    float footprint = length(fwidth(p.xz));
    float lateral = p.x - 16.0 * sin(-p.z * 0.0035);
    float coarse = texture(deposits_map, p.xz * vec2(0.011, 0.006) + vec2(0.27, 0.63)).a;
    vec4 grit = texture(deposits_map, p.xz * 0.17);
    // Water collects in worn patches and runs off into slotted steel drains
    // directly under the near pair of guideways.
    float exposed = smoothstep(0.023, 0.075, dot(stone, vec3(0.22, 0.67, 0.11)));
    float hollow = 0.52 * coarse + 0.30 * deposit.a + 0.15 * grit.a
        + 0.054 * smoothstep(2.0, 13.0, abs(lateral));
    float lip = min(0.066, fwidth(hollow));
    float pool = smoothstep(0.48 - lip, 0.606 + lip, hollow - 0.035 * exposed)
        * smoothstep(0.78, 0.97, slope.y);
    float damp = smoothstep(0.25, 0.52, hollow);
    float chipped = smoothstep(0.54, 0.94, grit.b + exposed * 0.26) * detail;
    pool *= 1.0 - 0.37 * chipped;
    vec3 asphalt = stone * vec3(0.88, 0.92, 1.0);
    asphalt *= 1.0 - 0.36 * damp;
    float channel = abs(abs(lateral) - 21.2);
    float drain = (1.0 - smoothstep(0.54, 0.59 + min(footprint, 0.55), channel)) * detail;
    float slot = smoothstep(0.1, 0.42, cos(p.z * 12.0)) * (1.0 - smoothstep(0.27, 0.46, channel));
    slot = mix(slot, 0.31, smoothstep(0.10, 0.32, footprint));
    asphalt = mix(asphalt, vec3(0.075, 0.092, 0.115) * (0.64 + grit.b * 0.68) * (1.0 - slot * 0.94), drain);
    pool *= 1.0 - drain;
    finish = mix(0.78 - 0.27 * damp + 0.10 * exposed - 0.17 * drain, 0.19 + 0.12 * chipped, pool);
    vec2 run = texture(deposits_map, p.xz * vec2(0.22, 0.055) + vec2(0.0, time * 0.029)).rg - 0.5;
    vec2 rings = vespera_drop(p.xz * 0.63, time, footprint * 0.63);
    rings += vespera_drop(p.zx * 0.92 + vec2(0.27, 0.51), time * 1.19, footprint * 0.92).yx * 0.58;
    vec3 normal = normalize(slope + vec3(run.x * 0.12 + rings.x * 0.065, 0.0, run.y * 0.075 + rings.y * 0.065) * detail);
    vec3 ray = reflect(-eye, normal);
    float fresnel = pow(1.0 - clamp(dot(eye, normal), 0.0, 1.0), 2.5);
    vec3 water = asphalt * 0.44 + mix(vec3(0.012, 0.020, 0.032), vec3(0.072, 0.092, 0.14), fresnel);
    // A marker sits halfway along each sixteen-metre rail section. Trace
    // the reflected ray to its actual height and inboard setback. Low
    // grazing angles smear to the wet road's base colour, never a stripe.
    vec3 lights = vec3(0.0);
    float bridge = 0.0;
    float cutoff = smoothstep(0.084, 0.39, ray.y);
    for (int tier = 0; tier < 2; tier++) {
        float level = float(tier);
        vec2 hit = p.xz + ray.xz * ((31.80 + 4.0 * level - p.y) / max(ray.y, 0.078));
        float x = hit.x - 16.0 * sin(-hit.y * 0.0035);
        float rail = 23.0 + 4.0 * level;
        float inset = mix(1.915, 1.400, level);
        float centre = abs(x) - rail;
        float edge = abs(centre + inset);
        float dash = abs(mod(hit.y, 16.0) - 8.0);
        float width = min(2.1, fwidth(hit.y) * 0.38) + (0.8 - 0.54 * pool);
        float halo = 1.0 / (1.0 + edge * edge * (1.38 + 0.83 * pool));
        float marker = 1.0 - smoothstep(0.51, 1.45 + width, dash);
        vec3 lamp = mix(vec3(0.086, 0.27, 0.34), vec3(0.39, 0.167, 0.049), level);
        lights += lamp * halo * marker * cutoff / (1.0 + width * 0.51);
        bridge = max(bridge, (1.0 - smoothstep(1.02, 2.22 + width, abs(centre))) * cutoff);
    }
    // Reflect broken ranks of cool glass and occupied rooms. Cross streets
    // interrupt the row, and no light leaks through a guideway above it.
    float side = ray.x >= 0.0 ? 1.0 : -1.0;
    float facade_distance = (51.0 - side * lateral) / max(abs(ray.x), 0.025);
    vec2 facade = p.zy + ray.zy * clamp(facade_distance, 0.0, 310.0);
    float windows = smoothstep(0.41, 0.77, texture(deposits_map, facade * vec2(0.038, 0.017)).a);
    float block = 0.5 + 0.5 * sin(floor(facade.x * 0.024) * 19.71);
    float street = abs(abs(mod(-facade.x, 128.0) - 64.0) - 40.0);
    float row = 1.0 - smoothstep(9.0, 21.0, street);
    float facade_mask = smoothstep(2.0, 8.0, facade.y) * (1.0 - smoothstep(52.0 + 30.0 * block, 115.0, facade.y))
        * (1.0 - smoothstep(134.0, 301.0, facade_distance)) * row;
    vec2 floors = facade * vec2(0.29, 0.265);
    vec2 gap = smoothstep(vec2(0.051), vec2(0.18), abs(fract(floors) - 0.5));
    vec2 bars = mix(gap, vec2(0.73), smoothstep(vec2(0.12), vec2(0.6), fwidth(floors)));
    vec3 rooms = mix(vec3(0.058, 0.108, 0.169), vec3(0.257, 0.143, 0.059), block);
    lights += rooms * windows * facade_mask * bars.x * bars.y * (1.0 - bridge) * detail;
    water *= 1.0 - 0.43 * facade_mask - 0.29 * bridge;
    float film = (0.12 * damp + 0.21 * drain) * (0.36 + grit.b) * (1.0 - slot * drain);
    glow = lights * mix(film, 0.81, pool) * (0.36 + 0.64 * fresnel);
    water += vec3(0.055, 0.073, 0.092) * max(0.0, dot(rings, vec2(-0.62, 0.78))) * detail;
    return mix(asphalt, water, pool * 0.94);
}
