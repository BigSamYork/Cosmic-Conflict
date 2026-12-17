shader_type spatial;
render_mode ambient_light_disabled;

uniform sampler2D wear_map : repeat_enable, filter_linear_mipmap;
varying vec3 point;
varying vec3 face;

void vertex() {
    point = VERTEX;
    face = NORMAL;
}

void fragment() {
    vec2 p = abs(face.y) > 0.6 ? point.xz : vec2(point.x + point.z, point.y);
    vec4 grit = texture(wear_map, p * vec2(0.37, 0.07));
    vec4 pits = texture(wear_map, p * 1.53);
    float rust = smoothstep(0.36, 0.64, grit.r) * smoothstep(0.15, 0.55, pits.g);
    vec3 paint = mix(COLOR.rgb, vec3(0.22, 0.067, 0.023), rust * 0.81);
    paint *= 1.17 - 0.56 * grit.g - 0.36 * pits.b;
    vec3 lit = paint * (vec3(0.27, 0.35, 0.44) + 0.22 * face.y);
    if (UV.x > 0.8) {
        lit = COLOR.rgb * (3.6 + 1.6 * abs(dot(NORMAL, VIEW)));
        paint = vec3(0.0);
    }
    EMISSION = OUTPUT_IS_SRGB ? pow(lit, vec3(1.0 / 2.2)) : lit;
    ALBEDO = OUTPUT_IS_SRGB ? pow(paint, vec3(1.0 / 2.2)) : paint;
    METALLIC = mix(0.28, 0.81, step(0.24, UV.x)) * (1.0 - rust);
    ROUGHNESS = 0.30 + 0.34 * grit.a + 0.14 * rust;
}
