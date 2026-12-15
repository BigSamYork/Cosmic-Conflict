// Smoked canopy. Trace only the short path through the empty cockpit.
// Keep the panes in the opaque pass, including on Compatibility.
float cushion(vec3 p, vec3 d, vec3 half_size, float radius, out vec3 normal) {
    vec3 r = mix(vec3(-1.0), vec3(1.0), step(vec3(0.0), d)) / max(vec3(0.001), abs(d));
    vec3 t1 = (-half_size - p) * r;
    vec3 t2 = (half_size - p) * r;
    vec3 lo = min(t1, t2);
    vec3 hi = max(t1, t2);
    float t = max(lo.x, max(lo.y, lo.z));
    float far = min(hi.x, min(hi.y, hi.z));
    normal = vec3(0.0);
    if (far < t || t < 0.0) { return 12.0; }

    // The slab hit is exact on the flat portion. Only the rolled edges
    // need the extra distance to the upholstery.
    vec3 core = half_size - radius;
    for (int i = 0; i < 5; i++) {
        vec3 hit = p + d * t;
        vec3 v = hit - clamp(hit, -core, core);
        float dist = length(v) - radius;
        if (dist < 0.0012) {
            normal = normalize(v);
            return t;
        }
        t += dist;
    }
    return 12.0;
}

vec3 cockpit_inset(vec3 p, vec3 d, float facing, float pixel) {
    float fine = 1.0 - smoothstep(0.008, 0.032, pixel);
    vec3 n;
    // Sloping glare shield. Keep the rear edge slightly higher than
    // the front and roll its lip over the recessed demister vents.
    vec3 hood = p - hood_edge.xyz;
    hood.y -= 0.158 * hood.z;
    vec3 view = d;
    view.y -= 0.158 * d.z;
    vec3 size = vec3(hood_edge.w, 0.12, cabin_size.y * 0.5);
    float dash = cushion(hood + vec3(0.0, size.y, size.z), view, size, 0.075, n);
    vec3 lining = vec3(0.0);
    if (dash < 4.0) {
        vec3 pos = hood + view * dash;
        float across = abs(pos.x) / size.x;
        float bevel = smoothstep(0.46, 0.79, n.y) * (1.0 - smoothstep(0.79, 1.0, n.y));
        float seam = 1.0 - smoothstep(0.001, 0.011, abs(pos.y + 0.115));
        float vent = (1.0 - smoothstep(0.08, 0.15, abs(across - 0.65))) * max(0.0, n.y);
        float slots = smoothstep(-0.5, 0.01, sin(across * 145.0));
        lining = vec3(0.005, 0.007, 0.009) * (0.46 + 1.22 * n.y + 0.21 * n.x + 0.44 * across);
        lining += vec3(0.021, 0.025, 0.028) * bevel;
        lining *= (1.0 - seam * 0.75 * fine) * (1.0 - 0.63 * vent * mix(0.5, slots, fine));
    }

    // Reclined seat with shoulder bolsters and two woven straps.
    vec3 seat = p - seat_crown.xyz;
    seat.z -= 0.2 * seat.y;
    view = d;
    view.z -= 0.2 * d.y;
    float width = seat_crown.w;
    float drop = cabin_size.x;
    float back = cushion(seat + vec3(0.0, drop * 0.91, -0.016), view,
                         vec3(width, drop * 0.58, 0.092), 0.087, n);
    if (back < dash) {
        vec3 pos = seat + view * back;
        float across = abs(pos.x) / width;
        float side = smoothstep(0.66, 0.98, across);
        float belt = 1.0 - smoothstep(0.10, 0.17, abs(across + pos.y * 0.22 - 0.45));
        float roll = 1.0 - fine * 0.34 * smoothstep(-0.78, 0.10, cos(pos.y * 73.0));
        lining = mix(vec3(0.005, 0.004, 0.004) * roll, vec3(0.024, 0.030, 0.035), side);
        lining *= (1.0 - 0.77 * belt) * (1.0 + n.y * 1.13 + n.x * 0.45);
        lining += vec3(0.055, 0.058, 0.065) * smoothstep(0.02, 0.43, n.y) * belt;
    }
    float rest = cushion(seat + vec3(0.0, drop * 0.195, 0.0), view,
                         vec3(width * 0.60, drop * 0.195, 0.074), 0.061, n);
    if (rest < min(back, dash)) {
        vec3 pad = seat + view * rest;
        float seam = 1.0 - smoothstep(0.0, 0.014, abs(pad.y + 0.24 * drop));
        float rim = pow(1.0 - clamp(-dot(n, view), 0.0, 1.0), 2.0);
        lining = vec3(0.014, 0.012, 0.010) * (1.0 - 0.66 * seam * fine);
        lining *= 0.94 + n.y * 0.76 + n.x * 0.39;
        lining += vec3(0.016, 0.019, 0.022) * rim;
    }
    float transmission = smoothstep(0.11, 0.84, facing) * (1.0 - smoothstep(0.037, 0.101, pixel));
    return lining * transmission * smoothstep(-0.37, 0.24, d.z);
}
