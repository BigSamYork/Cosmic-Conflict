shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, fog_disabled;
#include "radiance.gdshaderinc"
#include "plume.gdshaderinc"

uniform int kind = 2; // EMP, shattered mineral, reactor
instance uniform float elapsed = 0.0;
varying vec3 radial;
varying flat float inside;

void vertex() {
	radial = VERTEX;
	float radius = length(MODELVIEW_MATRIX[0].xyz);
	inside = 1.0 - smoothstep(radius * 0.82, radius * 1.1, length(MODELVIEW_MATRIX[3].xyz));
}

void fragment() {
	// Sample on a unit sphere, avoiding an angular seam. Grazing paths
	// receive more light through the shell than a straight traversal.
	vec3 n = normalize(radial);
	n = mat3(vec3(0.7071, 0.4082, 0.5774), vec3(-0.7071, 0.4082, 0.5774), vec3(0.0, -0.8165, 0.5774)) * n;
	vec2 p = vec2(n.x + 0.43 * n.y, n.y + 0.62 * n.z);
	vec2 drift = elapsed * vec2(-0.46, 0.81);
	float eddy = plume_noise(p * 5.1 + drift);
	float curl = plume_noise(n.zx * 14.8 + eddy + drift * 1.5);
	float grain = plume_noise(n.yz * 36.0 + curl * 1.7 - drift);
	float density = eddy * 0.48 + curl * 0.31 + grain * 0.21;
	float incidence = abs(dot(normalize(NORMAL), VIEW));
	float edge = sqrt(max(0.0, 1.0 - incidence * incidence));
	float radius = edge + (density - 0.5) * 0.18;
	float rim = smoothstep(0.69, 0.90, radius) * (1.0 - smoothstep(0.90, 0.99, radius));
	rim *= 1.0 - smoothstep(0.95, 0.999, edge);
	float band = smoothstep(0.39, 0.67, density);
	float vein = abs(density - 0.53);
	float filament = 1.0 - smoothstep(0.004, 0.027 + fwidth(vein), vein);
	vec3 light;
	float fade = 1.0 - smoothstep(0.18, 1.0, elapsed);
	if (kind == 0) {
		vec3 ions = mix(vec3(0.015, 0.29, 0.84), vec3(0.18, 0.88, 1.05), eddy);
		float front = rim * (0.004 + band * (0.31 * grain + 0.19 * filament));
		front += pow(rim, 7.0) * smoothstep(0.47, 0.84, curl) * (0.16 + 0.43 * filament);
		// The pilot starts 24 m behind the source, then sees the filaments
		// from inside. Keep that internal view much fainter than the lip.
		float arc = filament * (0.002 + 0.047 * inside) * smoothstep(0.40, 0.82, curl);
		light = ions * (front + arc + 0.002 * band);
	} else if (kind == 1) {
		vec3 dust = mix(vec3(0.26, 0.20, 0.17), vec3(0.51, 0.37, 0.85), grain);
		float pressure = rim * 0.18;
		light = dust * (0.009 + pressure) * band * band;
		light += vec3(0.25, 0.58, 1.0) * filament * rim * curl * 0.24;
		if (elapsed < 0.0) {
			light = mix(vec3(0.14, 0.65, 0.92), vec3(0.74, 0.14, 0.98), curl);
			float leaks = smoothstep(0.48, 0.76, curl) * (0.29 + 0.71 * grain);
			light *= leaks * (0.13 * filament + 0.21 * rim) * (1.0 + elapsed);
		}
	} else {
		float burn = exp(-elapsed * 3.6);
		vec3 heat = mix(vec3(0.27, 0.36, 0.48), vec3(1.0, 0.53, 0.23), burn);
		light = heat * (0.007 + rim * 0.28) * (0.018 + 0.79 * band) * (0.46 + 0.54 * grain);
		light += vec3(1.0, 0.68, 0.34) * filament * rim * burn * 0.29;
	}
	ALBEDO = radiance(light * fade * smoothstep(0.45, 4.5, length(VERTEX)));
	ALPHA = FRONT_FACING ? 1.0 : mix(0.18, 1.0, inside);
}
