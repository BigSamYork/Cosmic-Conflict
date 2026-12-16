shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, fog_disabled;
#include "radiance.gdshaderinc"
#include "energy_clip.gdshaderinc"

uniform vec4 hue;
uniform float radius;
uniform int shape;
uniform int spectrum;
uniform vec2 exposure = vec2(0.0, 1.0);
varying vec4 path;
varying float extent;
varying flat float visibility;
varying flat float lane;

void vertex() {
	lane = shape >= 5 ? VERTEX.y : 0.0;
	vec3 start = MODELVIEW_MATRIX[3].xyz + lane * MODELVIEW_MATRIX[1].xyz;
	vec3 end = start - MODELVIEW_MATRIX[2].xyz;
	float reach = length(end - start);
	float cut = shape < 2 ? -2.0 : -0.38;
	vec2 interval = visible_interval(start, end, cut);
	float head = interval.x;
	float tail = interval.y;
	vec3 a = mix(start, end, head);
	vec3 b = mix(start, end, tail);
	vec2 axis = b.xy * a.z - a.xy * b.z;
	float axial = length(axis);
	vec2 across = vec2(-axis.y, axis.x) / max(0.0001, axial);
	visibility = float(min(start.z, end.z) < cut) * smoothstep(0.0, 0.05, axial);
	float along = mix(head, tail, UV.x);
	vec3 p = mix(start, end, along);
	float pixels = max(-p.z, 0.1) / max(VIEWPORT_SIZE.y * abs(PROJECTION_MATRIX[1].y), 0.001);
	float minimum = shape == 0 ? 11.5 : (shape == 1 || shape >= 5 ? 8.5 : 6.0);
	float width = clamp(radius, minimum * pixels, 78.0 * pixels);
	p.xy += across * UV.y * width;
	// Interpolate signed separation in metres, then normalize per pixel.
	// The two ends can have different minimum widths in screen space.
	extent = width;
	path = vec4(along, UV.y * width, -p.z, along * reach);
	POSITION = PROJECTION_MATRIX * vec4(p, 1.0);
}

void fragment() {
	float elapsed = exposure.x + lane * 0.061;
	float longitudinal = path.w;
	float field = 0.54 * sin(longitudinal * 1.13 - elapsed * 7.4)
		+ 0.30 * sin(longitudinal * 2.93 - elapsed * 15.2)
		+ 0.16 * sin(longitudinal * 6.24 - elapsed * 23.6);
	float stride = fwidth(longitudinal);
	field *= 1.0 - smoothstep(0.50, 3.5, stride);
	float offset = spectrum == 4 ? 0.096 : 0.018;
	float local_radius = path.y / max(extent, 0.0001);
	float across = local_radius + field * offset;
	float width = 1.0;
	float density = exposure.y;
	float proximity = smoothstep(2.0, 12.0, path.z);
	float edge = 1.0 - smoothstep(0.94, 1.0, path.x);
	if (shape == 1) {
		// A moving low-energy pulse projects the threatened lane. Keep the
		// faint underlying path continuous until the live beam replaces it.
		float wave = 0.5 + 0.5 * cos(longitudinal * 0.73 - elapsed * 11.0);
		density *= 0.14 + 0.46 * mix(wave * wave * wave, 0.32, smoothstep(1.8, 6.0, stride));
		width = 0.86;
	} else if (shape == 2) {
		width = 0.65 + 0.46 * path.x;
		density *= 1.0 - smoothstep(0.02, 1.0, path.x);
		proximity = smoothstep(0.5, 2.5, path.z);
	} else if (shape == 3) {
		width = mix(1.0, 0.7, path.x);
		proximity = smoothstep(0.38, 2.0, path.z);
	} else if (shape == 4) {
		// Diffuse capture envelope narrows into the receiving end.
		width = mix(1.21, 0.49, path.x);
		proximity = smoothstep(0.38, 1.7, path.z);
		edge = 1.0 - smoothstep(0.985, 1.0, path.x);
	}
	if (shape >= 5) {
		// Keep source light throughout the warning. Bursts propagate from
		// the optics towards the corridor and fall away before its edge.
		proximity = smoothstep(0.38, 1.86, path.z);
		float falloff = smoothstep(0.93, 1.0, path.x);
		edge = 1.0 - falloff;
		width = (1.0 - 0.54 * falloff) * (1.0 + 0.31 * exp(-2.4 * longitudinal));
		if (shape == 6) {
			float burst = 0.5 + 0.5 * cos(2.12 * longitudinal - elapsed * 18.0 + 0.18 * field);
			float pulse = mix(burst * burst * burst, 0.26, smoothstep(0.4, 1.2, stride));
			density *= 0.105 + 0.55 * pulse + 0.29 * exp(-longitudinal * 2.2);
			width *= 0.86;
		}
	}
	float r = abs(across) / width;
	float core = exp(-r * r * 79.0);
	float corona = exp(-r * r * (9.2 + field * 2.8));
	if (shape >= 5) {
		core = exp(-r * r * (shape == 5 ? 32.0 : 49.0));
		float scatter = 0.86 + field * 0.21;
		corona = exp(-r * r * (4.1 + field * 1.34)) * scatter * (1.3 + 1.41 * exp(-longitudinal * 1.6));
	}
	if (shape == 2) {
		float fluid = 0.5 + 0.5 * sin(longitudinal * 7.6 - elapsed * 17.0 + across * 4.0 + 2.1 * field);
		core *= 0.46;
		corona *= mix(1.45, 2.8, fluid);
		if (spectrum == 3) {
			corona *= 0.38 + 0.95 * fluid * fluid;
			core *= 0.17;
		} else if (spectrum == 0) {
			float filament = (across - field * 0.4) * 9.0;
			corona += exp(-filament * filament) * fluid;
		}
	}
	if (shape == 4) {
		float flow = 0.5 + 0.5 * sin(longitudinal * 1.71 - elapsed * 16.0 + field);
		core *= 0.19 + 0.18 * flow;
		corona *= 1.16 + 0.48 * flow;
	}
	vec3 hot = mix(hue.rgb, vec3(1.0), (shape == 1 || shape == 6 ? 0.10 : (shape == 5 ? 0.38 : 0.66)) * core);
	vec3 cold = hue.rgb;
	if (spectrum == 2) {
		cold = mix(cold, vec3(0.11, 0.41, 1.0), smoothstep(-0.2, 0.2, across));
	} else if (spectrum == 1) {
		cold = mix(cold, vec3(0.24, 0.49, 1.0), 0.46);
	} else if (spectrum == 3) {
		hot = mix(hue.rgb, vec3(0.82, 1.0, 0.4), 0.26);
	}
	vec3 energy = hot * core * (0.84 + 0.11 * field) + cold * corona * (0.23 + 0.045 * field);
	ALBEDO = radiance(energy * density * edge * proximity * visibility);
	ALPHA = 1.0 - smoothstep(0.72, 1.0, abs(local_radius));
}
