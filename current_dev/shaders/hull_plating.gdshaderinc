// Shared by flight, parked craft and the cinematic PBR material. The texture
// holds a joint mask, a satin finish and signed du/dv slopes (including alpha).
uniform sampler2D hull_detail_tex : repeat_enable, filter_linear_mipmap_anisotropic;

// UV.x comes from build_fleet.py. Limit the treatment to paint and ceramic.
// Stripes, seals, glass, solar cells and the exposed metal fittings already
// have geometry or a separate finish at their own scale.
bool panel_material(float finish) {
    return abs(finish - 0.15) < 0.004 || abs(finish - 0.12) < 0.004;
}

void panel_response(vec3 position, vec3 axis, float finish, float scale,
        out float recess, out float satin, out vec3 bevel) {
    vec3 uv = position * scale;
    vec3 pixel = max(fwidth(uv), vec3(0.00001));
    float resolved = 1.0 - smoothstep(0.009, 0.061, length(pixel));
    if (abs(finish - 0.12) < 0.004) {
        // Project the thermal tile joints along the length of the vessel.
        // Reduce coverage on the rounded end caps and at subpixel widths.
        vec3 pitch = vec3(3.8, 3.8, 3.3);
        vec3 tile = position * pitch;
        vec3 footprint = pixel * pitch / scale;
        vec3 border = 0.5 - abs(fract(tile) - 0.5);
        vec3 line = (1.0 - smoothstep(vec3(0.002), 0.009 + footprint * 0.67, border))
                * min(vec3(1.0), 0.014 / footprint)
                * (1.0 - smoothstep(vec3(0.16), vec3(0.56), footprint));
        float side = smoothstep(0.27, 0.73, axis.x * axis.x);
        float cap = 1.0 - smoothstep(0.17, 0.64, abs(axis.z));
        recess = max(mix(line.x, line.y, side), line.z) * cap * 0.72;
        satin = -0.05;
        bevel = vec3(0.0);
    } else {
        // Keep the grain in the part's rest frame. The weighted slope is
        // projected into the actual tangent plane, including on curved hulls.
        vec3 weights = pow(abs(axis), vec3(6.0));
        weights /= max(0.001, dot(weights, vec3(1.0)));
        vec4 x = texture(hull_detail_tex, uv.yz + vec2(0.07, 0.19));
        vec4 y = texture(hull_detail_tex, uv.xz + vec2(0.096, 0.26));
        vec4 z = texture(hull_detail_tex, uv.xy - vec2(0.051, 0.139));
        vec2 plate = x.rg * weights.x + y.rg * weights.y + z.rg * weights.z;
        recess = (1.0 - plate.r) * resolved;
        satin = (plate.g - 0.5) * resolved;
        vec2 dx = x.ba - vec2(128.0 / 255.0);
        vec2 dy = y.ba - vec2(128.0 / 255.0);
        vec2 dz = z.ba - vec2(128.0 / 255.0);
        vec3 slope = vec3(0.0, dx) * weights.x + vec3(dy.x, 0.0, dy.y) * weights.y
                + vec3(dz, 0.0) * weights.z;
        bevel = (slope - axis * dot(slope, axis)) * (resolved * 0.92);
    }
}
