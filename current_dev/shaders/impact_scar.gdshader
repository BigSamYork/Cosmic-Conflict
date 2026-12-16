shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
#include "plume.gdshaderinc"

uniform vec4 strikes[3];
uniform vec3 axes[3];
uniform bool organic = false;
uniform bool cold = false;
uniform bool orbital = false;
uniform bool cloaked = false;
uniform float repair_fade : hint_range(0.0, 1.0) = 1.0;
varying vec3 surface;
varying vec3 down;

void vertex() {
	// Live strikes use world metres in the target's frame. Hangar scars
	// are authored directly in the unscaled mesh's local coordinates.
	vec3 scale = vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));
	surface = VERTEX * (cold ? vec3(1.0) : scale);
	down = -vec3(normalize(MODEL_MATRIX[0].xyz).y, normalize(MODEL_MATRIX[1].xyz).y, normalize(MODEL_MATRIX[2].xyz).y);
}

void fragment() {
	if (cloaked) { discard; }
	float distance_to_hit = 8.0;
	float drip = 0.0;
	vec2 plane = vec2(0.0);
	for (int i = 0; i < 3; i++) {
		if (strikes[i].w <= 0.0) { continue; }
		vec3 axis = axes[i];
		vec3 offset = surface - strikes[i].xyz;
		float radius = strikes[i].w * (cold ? 0.57 : 1.0);
		float depth = dot(offset, axis);
		vec3 radial = offset - axis * depth;
		vec3 right = normalize(cross(axis, abs(axis.y) > 0.94 ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 1.0, 0.0)));
		vec2 uv = vec2(dot(radial, right), dot(radial, cross(right, axis))) / radius;
		// A shallow lip should not project onto an engine or another plate
		// behind the contact. Hangar marks originate inside the repair hull.
		float inset = cold ? depth - clamp(depth, -0.4, 2.7) : depth;
		float d = length(vec3(uv * (organic ? vec2(1.0, 1.26) : vec2(1.0)), inset / radius * 1.54));
		if (d < distance_to_hit) {
			distance_to_hit = d;
			plane = uv + vec2(float(i) * 5.34);
		}
		if (organic && !orbital) {
			vec3 tangent = down - axis * dot(down, axis);
			float slope = length(tangent);
			tangent /= max(slope, 0.001);
			float run = clamp(dot(radial, tangent) / radius, 0.0, 1.95 * slope);
			vec3 track = radial / radius - tangent * run;
			track -= cross(axis, tangent) * sin(run * 4.8 + float(i)) * run * 0.033;
			float width = 0.095 - run * 0.031;
			float touch = 1.0 - smoothstep(0.25, 0.88, abs(depth) / radius);
			drip = max(drip, touch * (1.0 - smoothstep(width * 0.44, width + 0.035, length(track))));
		}
	}
	if (distance_to_hit > 1.34 && drip < 0.01) { discard; }
	float warp = plume_noise(plane * 3.75 + surface.yz * 0.33);
	float grain = plume_noise(plane * 13.3 + 0.65 * warp);
	float d = distance_to_hit + (warp - 0.5) * 0.38 + (grain - 0.5) * 0.16;
	vec2 gradient = vec2(dFdx(d), dFdy(d));
	float pixel = max(length(gradient), 0.002);
	float lit = clamp(dot(gradient, vec2(0.6, 0.8)) / pixel, 0.0, 1.0);
	float detail = 1.0 - smoothstep(0.09, 0.52, pixel);
	vec3 stain;
	float opacity;
	if (organic) {
		float lip = 1.0 - smoothstep(0.015, 0.13, abs(d - 0.47));
		float shine = exp(-abs(d - 0.51) * 34.0) * lit * detail;
		stain = mix(vec3(0.016, 0.0007, 0.001), vec3(0.21, 0.006, 0.004), smoothstep(0.09, 0.53, d));
		stain *= 0.62 + 0.38 * grain + 0.72 * lip * warp;
		stain = mix(stain, vec3(0.11, 0.0018, 0.002), drip * smoothstep(0.49, 0.76, d));
		stain += vec3(0.31, 0.18, 0.15) * shine;
		opacity = max(1.0 - smoothstep(0.47, 0.98, d), drip * 0.78);
	} else {
		float rim = exp(-abs(d - 0.49) * 18.0) * detail;
		float rust = smoothstep(0.25, 0.73, d);
		stain = mix(vec3(0.009, 0.008, 0.007), vec3(0.082, 0.059, 0.044), rust * (0.58 + 0.42 * warp));
		stain += vec3(0.32, 0.34, 0.36) * rim * lit * smoothstep(0.27, 0.72, grain);
		if (!cold) {
			float hot = exp(-abs(d - 0.34) * 14.0) * smoothstep(0.50, 0.8, grain) * detail;
			stain += vec3(0.97, 0.24, 0.021) * hot;
		}
		opacity = 1.0 - smoothstep(0.40, 1.04, d);
	}
	ALBEDO = OUTPUT_IS_SRGB ? pow(stain, vec3(1.0 / 2.2)) : stain;
	ALPHA = opacity * 0.95 * repair_fade;
}
