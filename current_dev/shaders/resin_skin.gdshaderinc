// One physical cell pitch for the whole nursery, including the work decks.
uniform sampler2D chitin_map : repeat_enable, filter_linear_mipmap_anisotropic;

vec3 resin_deck(vec2 p, float border, inout vec3 paint, inout float polish, inout float relief) {
    vec3 cells = texture(chitin_map, p * vec2(0.027, 0.017)).rgb;
    vec3 pores = texture(chitin_map, p * 0.095 + cells.gb * 0.012).rgb;
    float rib = 0.5 + 0.5 * cos(1.47 * p.y + 0.88 * abs(p.x) + 0.6 * cells.g);
    float vein = cells.b * (0.5 + 0.5 * rib);
    float lip = exp(-abs(border - 0.56) * 2.4);
    vec3 cuticle = mix(vec3(0.085, 0.026, 0.067), vec3(0.034, 0.19, 0.124), cells.r);
    paint = cuticle * (0.48 + 0.56 * cells.g + 0.5 * pores.r + 0.21 * rib);
    polish = 0.67 + 0.21 * pores.r;
    relief = cells.g * 0.13 + 0.027 * pores.g + rib * 0.045;
    return vec3(0.03, 0.67, 0.42) * (vein * 0.57 + lip * 0.64) + vec3(0.09, 0.15, 0.02) * pores.b;
}
