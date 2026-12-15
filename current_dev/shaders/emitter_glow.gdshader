shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, fog_disabled;
#include "radiance.gdshaderinc"

uniform vec4 hue;
uniform float radius;
uniform float flare;
uniform bool axial = false;
uniform bool seated = false;
uniform vec2 exposure = vec2(0.0, 1.0);
varying flat float gain;

void vertex() {
	vec3 source = MODELVIEW_MATRIX[3].xyz;
	float coupling = 1.0;
	if (axial) {
		vec3 ray = -MODELVIEW_MATRIX[2].xyz;
		float reach = max(length(ray), 0.001);
		vec3 axis = ray / reach;
		float projection = dot(-source, axis);
		float miss = length(source + axis * projection);
		coupling = (1.0 - smoothstep(0.0, 1.30, miss))
			* smoothstep(2.0, 6.0, projection)
			* (1.0 - smoothstep(reach, reach + 1.5, projection));
		source += axis * clamp(projection - 9.0, 0.0, reach);
	}
	float distance_to_eye = max(0.0, -source.z);
	float size = max(radius * length(MODELVIEW_MATRIX[0].xyz), distance_to_eye * 0.011);
	size = min(size, distance_to_eye * 0.28);
	vec2 offset = (UV * 2.0 - 1.0) * size;
	if (seated) {
		// A billboard through a tilted aperture cuts off half the emission.
		// Keep this flare in the plane of its lens, even while traversing.
		// At grazing angles the aperture has almost no projected area.
		vec3 normal = normalize(MODELVIEW_MATRIX[2].xyz);
		float grazing = abs(dot(normal, source / max(0.001, length(source))));
		coupling *= smoothstep(0.035, 0.31, grazing);
		source += normalize(MODELVIEW_MATRIX[0].xyz) * offset.x
			+ normalize(MODELVIEW_MATRIX[1].xyz) * offset.y;
	} else {
		source.xy += offset;
	}
	gain = exposure.y * coupling * smoothstep(0.6, 3.0, distance_to_eye);
	if (gain < 0.001) {
		source = vec3(0.0, 0.0, -1.0);
	}
	POSITION = PROJECTION_MATRIX * vec4(source, 1.0);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float rr = dot(p, p);
	float heat = exp(-rr * 105.0);
	float scatter = exp(-rr * 11.0) * 0.22 + exp(-rr * 4.8) * 0.035;
	float glint = exp(-dot(p * vec2(5.2, 510.0), p)) * flare;
	vec3 core = mix(hue.rgb, vec3(1.0), 0.56 * heat);
	vec3 light = hue.rgb * (scatter + glint * 0.4) + core * (heat + glint);
	ALBEDO = radiance(light * gain);
	ALPHA = 1.0 - smoothstep(0.68, 1.0, rr);
}
