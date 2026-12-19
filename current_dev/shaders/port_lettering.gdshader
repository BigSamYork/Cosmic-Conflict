shader_type spatial;
render_mode ambient_light_disabled;
uniform sampler2D stencil : filter_linear_mipmap_anisotropic, repeat_disable;

void fragment() {
    float ink = texture(stencil, UV).r;
    if (ink < 0.23) { discard; }
    vec3 chalk = vec3(0.91, 0.83, 0.66) * mix(0.34, 1.0, ink);
    ALBEDO = chalk;
    EMISSION = chalk * 0.61;
    ROUGHNESS = 0.84;
    SPECULAR = 0.13;
}
