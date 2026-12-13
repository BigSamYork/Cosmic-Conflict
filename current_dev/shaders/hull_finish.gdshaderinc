global uniform vec3 sector_ambient;
render_mode ambient_light_disabled, diffuse_lambert, cull_disabled;

// A broad key and cool reflected light hold the armor's shape in space.
// Real work lights, headlamps and combat flashes add local highlights.
varying vec3 hull_normal;
varying vec3 local_position;

uniform float pulse_strength : hint_range(0.0, 1.0) = 1.0;

float surface_grain(vec3 p) {
    vec3 cell = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float base = dot(cell, vec3(1.0, 57.0, 113.0));
    vec4 corners = base + vec4(0.0, 57.0, 113.0, 170.0);
    vec4 values = mix(fract(sin(corners) * 4375.54), fract(sin(corners + 1.0) * 4375.54), f.x);
    return mix(mix(values.x, values.y, f.y), mix(values.z, values.w, f.y), f.z);
}

// Project onto Astra's two banks of overhead work lights in station space.
// The strips have a 16 m pitch and stop at the pressure hull. This also
// works while looking back through the bay and costs no reflection viewport.
vec3 deck_reflection(vec3 p, vec3 ray, float polish) {
    float travel = (23.1 - p.y) / max(ray.y, 0.01);
    vec2 ceiling = p.xz + travel * ray.xz;
    float across = min(abs(abs(ceiling.x) - 25.0), abs(abs(ceiling.x) - 40.0));
    float along = abs(mod(ceiling.y, 16.0) - 8.0);
    float blur = mix(0.095, 0.025, polish) * travel;
    float strip = (1.0 - smoothstep(0.2, 0.8 + blur, across)) *
        (1.0 - smoothstep(3.4, 4.1 + blur, along));
    float inside = 1.0 - smoothstep(75.0, 84.0, abs(ceiling.y));
    vec3 lamp = ceiling.x < 0.0 ? vec3(0.42, 0.78, 1.0) : vec3(1.0, 0.63, 0.31);
    return lamp * strip * inside * smoothstep(0.02, 0.22, ray.y) * (0.54 / (1.0 + blur));
}

void vertex() {
    hull_normal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
    local_position = VERTEX * hull_detail_transform.w + hull_detail_transform.xyz;
    if (living_shell) {
        float breath = sin(TIME * 1.65 + VERTEX.y * 2.0 + float(INSTANCE_ID));
        VERTEX.xz *= 1.0 + 0.018 * breath * pulse_strength;
    }
}

void fragment() {
    vec3 n = normalize(hull_normal);
    vec3 eye = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
    vec3 key = vec3(-0.46, 0.81, 0.36);
    float facing = clamp(dot(n, eye), 0.0, 1.0);
    float rim = pow(1.0 - facing, 3.0);
    float finish = UV.x;
    // The open wound and its inner ribs are part of the same collision mesh as
    // the carapace. The intact hull panels cover them until the interlock fails.
    if (finish > 0.535 && finish < 0.625) {
        if (cardiac_sealed) { discard; }
        finish = 0.14;
    }
    float glass = 1.0 - smoothstep(0.01, 0.03, abs(finish - 0.44));
    float metal = smoothstep(0.19, 0.29, finish);
    float pixel = length(fwidth(local_position));
    float detail = 1.0 - smoothstep(0.025, 0.22, pixel);
    float polish = mix(0.47, 0.79, metal);
    float highlight = clamp(dot(n, normalize(eye + key)), 0.0, 1.0);
    vec3 reflect_dir = reflect(-eye, n);
    float sky_band = smoothstep(-0.12, 0.08, reflect_dir.y) * (1.0 - smoothstep(0.28, 0.57, reflect_dir.y));
    vec3 paint = COLOR.rgb;
    bool tissue = living_shell || chitin;
    if (tissue) {
        // The larger creatures need larger vascular structures. Filter the
        // dark capillaries when their spacing drops below a screen pixel.
        vec3 p = local_position * (chitin ? 0.22 : 1.0);
        float fleck = surface_grain(p * 6.5);
        float membrane = surface_grain(p * vec3(5.0, 1.6, 4.0) + 0.7 * fleck);
        float vein = 1.0 - smoothstep(0.012, 0.072, abs(membrane - 0.48));
        float resolved = 1.0 - smoothstep(0.15, 0.9, pixel * (chitin ? 1.0 : 4.5));
        paint *= mix(vec3(0.92), (0.68 + 0.54 * fleck) * mix(vec3(1.0), vec3(0.64, 0.24, 0.32), vein), resolved);
        polish = mix(0.80, 0.52 + 0.46 * membrane, resolved);
    } else if (finish > 0.11 && finish < 0.4 && detail > 0.0) {
        // Abrasion follows the alloy's rolling direction. Painted panels
        // keep a softer highlight than exposed steel and copper.
        float brushed = surface_grain(local_position * vec3(2.4, 16.0, 5.3)) - 0.5;
        polish += brushed * detail * 0.42;
        paint *= 1.0 + brushed * detail * 0.13;
    }
    if (finish > 0.8 && nav_tint.a > 0.0) {
        paint = nav_tint.rgb * 1.85;
    }
    if (weathered && !tissue && finish < 0.40) {
        float deposit = surface_grain(local_position * vec3(2.6, 0.68, 2.6));
        float coarse = surface_grain(local_position * 0.75);
        polish *= 1.0 - 0.50 * deposit;
        paint *= 0.77 + 0.42 * coarse;
        paint *= mix(1.0, 0.75 + 0.40 * deposit, detail);
    }
    // glTF COLOR_0 is linear. Compatibility writes its unshaded result to sRGB.
    float shine = pow(highlight, mix(14.0, 112.0, polish * polish));
    vec3 color = paint * (0.30 + 0.80 * max(0.0, dot(n, key)) + 0.14 * max(n.y, 0.0));
    vec3 reflected = mix(vec3(0.66, 0.82, 0.97), vec3(0.43) + paint, metal * (1.0 - glass));
    color += reflected * (shine * (0.08 + 0.51 * polish) + rim * (0.018 + 0.065 * polish));
    // A narrow cold source behind the ship catches only the clearcoat.
    float edge = clamp(dot(reflect_dir, vec3(0.62, 0.31, -0.72)), 0.0, 1.0);
    color += vec3(0.28, 0.69, 1.0) * pow(edge, 54.0) * polish * (0.19 + rim);
    color += sky_band * paint * metal * 0.19;
    if (glass > 0.0 && !tissue) {
        float horizon = 1.0 - smoothstep(0.0, 0.045, abs(reflect_dir.y - 0.065));
        float fresnel = 0.26 + 0.74 * rim;
        color *= 0.74;
        color += fresnel * (sky_band * vec3(0.14, 0.52, 0.76) +
            horizon * vec3(0.53, 0.86, 1.0) + vec3(0.06, 0.13, 0.22));
    } else if (tissue) {
        float wet = pow(highlight, 171.0) + 0.14 * sky_band * rim;
        color += vec3(0.86, 0.95, 0.82) * wet * polish + vec3(0.092, 0.013, 0.008) * rim;
    }
    // Lubricant gathers in frame recesses and on bare steel. Local coordinates
    // keep leaks attached to moving turrets, parked ships and station equipment.
    bool frame = abs(finish - 0.18) < 0.008;
    if (!tissue && (frame || abs(finish - 0.29) < 0.008)) {
        float residue = surface_grain(local_position * vec3(1.3, 0.27, 1.3));
        float grains = surface_grain(local_position * 0.38);
        float film = smoothstep(0.59, 0.74, residue * 0.66 + grains * 0.34);
        vec3 interference = 0.5 + 0.5 * cos(6.283 * (residue * 1.9 + facing * 0.46 + vec3(0.07, 0.40, 0.73)));
        color = mix(color, color * 0.52 + (interference * 0.074 + vec3(0.011)) * (0.25 + rim + 0.6 * sky_band) + shine * 0.31, film);
    }
    if (terminal && finish < 0.69 && abs(local_position.x) < 48.0 &&
            local_position.y < 23.5 && local_position.y > -16.1) {
        float inside = 1.0 - smoothstep(63.0, 88.0, abs(local_position.z));
        color *= mix(vec3(1.0), vec3(0.52, 0.64, 0.73), inside);
        vec3 ray = transpose(mat3(MODEL_MATRIX)) * reflect_dir;
        if (local_position.y < 4.0 && ray.y > 0.02) {
            color += deck_reflection(local_position, ray, polish) * (0.35 + rim);
        }
    }
    if (finish > 0.69 && finish < 0.78) {
        if (parked) {
            discard;
        }
        float tail = clamp(UV.y, 0.0, 1.0);
        float flow = TIME * pulse_strength;
        float cells = 0.5 + 0.5 * cos(tail * (21.0 + tail * 6.0) - flow * 6.0);
        float shock = cells * cells * cells * (1.0 - tail);
        vec3 plasma = mix(vec3(0.09, 0.32, 0.80), paint, (1.0 - tail) * 0.9);
        color = plasma * (0.38 + cells * 0.5 + 0.43 * rim);
        color += vec3(0.77, 0.88, 1.0) * (1.65 * pow(1.0 - tail, 3.0) + 0.92 * shock);
    } else if (finish > 0.8) {
        float phase = local_position.x * 1.7 + local_position.z * 0.8;
        float pulse = sin(TIME * 3.4 + phase) * 0.09;
        if (finish > 0.9) {
            pulse = -0.38 + 0.6 * smoothstep(0.76, 0.97, sin(TIME * 2.7 + phase * 0.1));
        }
        color = paint * (1.45 + pulse * pulse_strength);
    }
    if (finish < 0.69) { color *= sector_ambient; }
    // The collapsed cloak vents from the spine towards both wing tips.
    // Keep this on the solid hull so the silhouette and hit marks agree.
    if (unveil.x > 0.0) {
        vec3 p = local_position / unveil.y;
        float wave = abs(p.x) + 0.035 * sin(14.0 * p.z + 7.0 * p.y) - 1.2 * (1.0 - unveil.x);
        color += vec3(1.0, 0.082, 0.023) * unveil.x * (0.44 * rim + exp(-8.0 * abs(wave)));
        color += vec3(0.64, 0.81, 0.98) * unveil.x * (1.0 - smoothstep(0.0, 0.041, abs(wave)));
    }
    EMISSION = OUTPUT_IS_SRGB ? pow(max(color, vec3(0.0)), vec3(1.0 / 2.2)) : color;
    ALBEDO = paint;
    ROUGHNESS = mix(0.84 - 0.56 * polish, 0.21, glass);
    SPECULAR = finish < 0.69 ? 0.11 + 0.26 * polish : 0.0;
}
