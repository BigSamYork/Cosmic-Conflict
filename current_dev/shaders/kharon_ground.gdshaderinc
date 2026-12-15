// Long wind tails run towards +X. Short, forked ripples cross the wind.
vec3 kharon_ground(vec3 stone, vec3 p, vec3 eye, vec3 slope, vec4 deposit, float detail, float t, float motion, out float finish) {
    vec2 along = vec2(0.915, -0.404);
    vec2 across = vec2(-along.y, along.x);
    vec2 bed = vec2(dot(p.xz, along), dot(p.xz, across));
    vec2 bend = vec2(sin(bed.y * 0.047 + bed.x * 0.018), sin(bed.x * 0.031 - bed.y * 0.063));
    float drift = texture(deposits_map, bed * vec2(0.004, 0.006) + bend * 0.061).a;
    float lee = smoothstep(-0.26, 0.36, dot(slope.xz, along));
    float loose = smoothstep(0.14, 0.76, drift * 0.69 + deposit.a * 0.18 + lee * 0.19);

    // Broad apricot crests and iron-rich hollows stay anchored as sand skims overhead.
    vec3 ochre = mix(vec3(0.80, 0.70, 0.65), vec3(1.20, 1.09, 1.00), loose);
    stone *= ochre * mix(1.08, 0.79, lee);
    vec4 fold = texture(deposits_map, bed * vec2(0.057, 0.021));
    float forks = sin(bed.y * 0.275 + 2.6 * deposit.a + bend.x);
    float phase = bed.x * 4.23 + 3.1 * bend.x + 1.6 * forks + 2.4 * fold.a;
    float span = fwidth(phase);
    float resolved = 1.0 - smoothstep(0.57, 2.65, span);
    float harmonic = 1.0 - smoothstep(0.38, 1.26, span);
    float crest = cos(phase) + 0.32 * harmonic * cos(2.0 * phase + 0.61);
    float ripple_field = smoothstep(0.31, 0.72, 0.53 * drift + 0.37 * fold.a + 0.14 * forks);
    // The steeper slip face falls into shadow. Warm, exposed quartz on the
    // windward face catches a broad glint while iron settles in the troughs.
    float relief = ripple_field * loose * resolved * (1.0 - 0.43 * lee);
    float grade = sin(phase) + 0.62 * harmonic * sin(2.0 * phase + 0.61);
    vec3 facet = normalize(slope + vec3(along.x, 0.0, along.y) * grade * relief * 0.23);
    float slip = smoothstep(0.42, 1.26, grade) * relief;
    stone *= 1.0 + crest * 0.084 * relief - slip * 0.17;
    stone *= mix(vec3(1.0), vec3(0.89, 0.76, 0.70), smoothstep(0.0, 0.80, -crest) * relief);
    finish = clamp(0.88 - 0.15 * loose + 0.11 * lee + 0.043 * slip, 0.67, 0.98);
    float quartz = max(0.0, dot(reflect(-eye, facet), normalize(sector_key)));
    float exposure = loose * (0.83 + 0.17 * fold.b) * (1.0 - 0.73 * lee) * (1.0 - slip);
    stone += vec3(0.11, 0.092, 0.068) * pow(quartz, 22.0) * exposure * detail;

    // Sample airborne sand a little above the bed so its narrow streamers separate
    // from the ripple relief at a shallow viewing angle. The veil gathers and thins
    // as individual streamers overtake the slower moving gust.
    float lift = (0.22 + 0.66 * drift) / max(0.16, dot(slope, eye));
    vec2 air = bed + lift * vec2(dot(eye.xz, along), dot(eye.xz, across));
    vec2 lane = air + vec2(-t * 4.0, 1.3 * sin(air.x * 0.044 - t * 0.16 + bend.x));
    float gust = texture(deposits_map, lane * vec2(0.008, 0.023)).a;
    float wisps = texture(deposits_map, vec2(lane.x - t * 2.7, lane.y) * vec2(0.019, 0.112)).a;
    float veil = smoothstep(0.46, 0.84, gust) * smoothstep(0.36, 0.9, wisps);
    float scud = veil * motion * (0.22 + 0.78 * loose) * mix(0.17, 0.37, detail);
    return mix(stone, stone * 0.78 + vec3(0.45, 0.31, 0.17), scud);
}
