shader_type spatial;
render_mode unshaded, cull_back, depth_draw_never, fog_disabled;

uniform vec4 air_color : source_color;
uniform float shell_depth = 0.08;
uniform vec3 solar_direction = vec3(-0.3, 0.8, 0.5);
uniform float reveal = 0.0;
varying vec3 shell_position;

void vertex() {
    VERTEX *= 1.0 + shell_depth;
    shell_position = VERTEX;
}

void fragment() {
    // In planet radii, follow the view ray through the air until it meets
    // either solid ground or the far limb. Low, dense air carries most light.
    vec3 eye = normalize(transpose(mat3(MODEL_MATRIX)) * mat3(INV_VIEW_MATRIX) * VIEW);
    float near_length = max(dot(shell_position, eye), 0.0);
    float impact = length(cross(shell_position, eye));
    float path = impact < 1.0 ? near_length - sqrt(max(0.0, 1.0 - impact * impact)) : 2.0 * near_length;
    float step_length = max(path, 0.0) / 10.0;
    vec3 sun = normalize(solar_direction);
    // Sunlight crosses a long layer of aerosols at the twilight boundary.
    // The upper air still catches blue light after the surface goes dark.
    float toward_sun = max(0.0, dot(-eye, sun));
    float forward_scatter = 0.24 * pow(toward_sun, 5.0) + 0.76 * pow(toward_sun, 31.0);
    vec3 air = OUTPUT_IS_SRGB ? pow(air_color.rgb, vec3(2.2)) : air_color.rgb;
    vec3 scattered = vec3(0.0);
    float depth = 0.0;
    for (int i = 0; i < 10; i++) {
        vec3 point = shell_position - eye * (float(i) + 0.5) * step_length;
        float h = clamp((length(point) - 1.0) / shell_depth, 0.0, 1.0);
        float molecular = exp(-14.8 * h);
        float aerosols = exp(-29.0 * h);
        float density = (molecular + 0.35 * aerosols) * step_length / shell_depth;
        float elevation = dot(normalize(point), sun) + 0.53 * sqrt(h * shell_depth);
        float daylight = smoothstep(-0.12, 0.31, elevation);
        float twilight = exp(-17.0 * abs(elevation));
        vec3 low_air = mix(air, vec3(0.84, 0.28, 0.071), twilight * 0.76);
        vec3 cold = mix(vec3(0.049, 0.204, 0.50), air, 0.44);
        vec3 hue = mix(low_air, cold, smoothstep(0.014, 0.28, h));
        vec3 scatter = hue * (0.011 + 0.72 * daylight + 0.38 * twilight);
        scatter += vec3(0.84, 0.77, 0.65) * forward_scatter * daylight * aerosols;
        scattered += density * scatter;
        depth += density;
    }
    vec3 haze = scattered / max(depth, 0.0001);
    ALBEDO = OUTPUT_IS_SRGB ? pow(haze, vec3(1.0 / 2.2)) : haze;
    ALPHA = reveal * (1.0 - exp(-0.68 * depth));
}
