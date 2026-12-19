shader_type spatial;
render_mode ambient_light_disabled, cull_disabled;
#include "resin_skin.gdshaderinc"
#include "palette.gdshaderinc"
global uniform float graphics_tier;
varying vec3 point;
varying vec3 face;

void vertex() {
    point = VERTEX;
    face = NORMAL;
}

void fragment() {
    // Project in station metres, including on the vertical gallery walls.
    vec3 axis = abs(face);
    vec2 p = axis.y > max(axis.x, axis.z) ? point.xz :
        (axis.x > axis.z ? point.yz : point.xy);
    vec3 paint = vec3(0.0);
    float polish = 0.0;
    float relief = 0.0;
    vec3 sap = resin_deck(p, 20.0, paint, polish, relief);
    vec3 n = normalize(NORMAL);
    if (graphics_tier > 1.5) {
        vec2 slope = vec2(dFdx(relief), dFdy(relief)) / max(vec2(0.015), vec2(length(dFdx(p)), length(dFdy(p))));
        n = normalize(n - vec3(clamp(slope, vec2(-0.24), vec2(0.24)), 0.0));
    }
    float edge = pow(1.0 - clamp(dot(n, VIEW), 0.0, 1.0), 3.0);
    vec3 lit = paint * (0.51 + 0.35 * edge) + sap;
    if (UV.x > 0.8) {
        lit = mix(vec3(0.12, 0.82, 0.55), vec3(0.71, 0.95, 0.59), COLOR.g);
    } else if (abs(UV.x - 0.44) < 0.01) {
        lit = vec3(0.006, 0.037, 0.031) + sap * 0.24 + edge * 0.16;
        paint *= 0.24;
    }
    NORMAL = n;
    EMISSION = OUTPUT_IS_SRGB ? pow(lit, vec3(1.0 / 2.2)) : lit;
    ALBEDO = OUTPUT_IS_SRGB ? pow(paint, vec3(1.0 / 2.2)) : paint;
    SPECULAR = 0.43;
    ROUGHNESS = 0.87 - polish * 0.74;
}
