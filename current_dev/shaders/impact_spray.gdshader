shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
#include "blood.gdshaderinc"

instance uniform float burst_age = 0.0;
instance uniform bool orbital = false;
instance uniform bool mineral = false;
varying flat vec4 particle;
varying flat float progress;
varying flat float attenuation;

void vertex() {
	particle = INSTANCE_CUSTOM; // Family, half-width, variation, lifespan.
	float seed = particle.z;
	float lag = particle.w * seed * 0.12;
	float t = max(0.0, burst_age - lag);
	progress = clamp(t / max(particle.w - lag, 0.001), 0.0, 1.0);
	bool dust = particle.x < 0.5;
	bool spark = particle.x == 1.0 && seed < 0.76;
	bool blood = particle.x == 2.0;
	bool mist = particle.x > 3.5;
	vec3 velocity = MODELVIEW_MATRIX[1].xyz;
	vec3 gravity = mat3(VIEW_MATRIX) * vec3(0.0, orbital ? 0.0 : dust ? 1.2 : mist ? -1.8 : -8.0, 0.0);
	float drag = 1.0 + t * (orbital ? 0.0 : (dust || mist) ? 3.5 : 0.87);
	vec3 center = MODELVIEW_MATRIX[3].xyz + velocity * t / drag + gravity * (0.5 * t * t);
	vec2 tangent = velocity.xy / (drag * drag) + gravity.xy * t;
	vec2 along = normalize(tangent + vec2(0.0001));
	if (!(blood || spark || mist)) {
		float turn = seed * 29.0 + t * (dust ? 0.7 : 5.0 + seed * 8.0);
		along = vec2(cos(turn), sin(turn));
	}
	float width = particle.y * ((dust || mist) ? 0.51 + progress * 1.95 : 1.0);
	float streak = 1.0;
	if (spark) {
		width *= 0.52;
		streak += min(6.8, length(tangent) * 0.32) * (1.0 - progress);
	} else if (blood) {
		streak += (3.2 + 3.6 * seed) * (1.0 - smoothstep(0.0, 0.42, progress));
	} else if (mist) {
		streak += 0.54 * (1.0 - progress);
	}
	vec2 p = (UV * 2.0 - 1.0) * width;
	center.xy += vec2(along.y, -along.x) * p.x + along * p.y * streak;
	attenuation = smoothstep(0.2, 1.9, -center.z) * smoothstep(0.0, 0.048, progress);
	POSITION = PROJECTION_MATRIX * vec4(center, 1.0);
}

vec4 chip(vec2 p, float k) {
	// A broken outline with three distinct planes. Each speck has its
	// own rotation and catches a short reflection as it turns.
	p.x *= 1.04 + 0.49 * k;
	float split = fract(9.43 * k);
	float face_a = max(dot(p, vec2(1.15, 0.31 - 0.56 * split)), dot(p, vec2(-0.88, 0.67)));
	float face_b = max(dot(p, vec2(-0.64, -1.04)), dot(p, vec2(0.57, -0.94)) + 0.18 * split);
	float broken = max(dot(p, vec2(0.80, 0.95)) + 0.22 * k, p.y + 0.12 * split);
	float edge = max(max(face_a, face_b), broken);
	float ridge = dot(p, vec2(0.83, -0.55));
	float facet = p.y > k - 0.45 ? 0.54 : ridge > -0.04 ? 1.28 : 0.83;
	float glint = pow(max(0.0, cos(18.0 * k + progress * 9.5 + facet)), 12.0);
	vec3 base = mineral ? mix(vec3(0.078, 0.055, 0.042), vec3(0.41, 0.30, 0.23), k)
		: vec3(0.29, 0.30, 0.31);
	vec3 color = facet * base + glint * (mineral ? 0.09 : 0.52);
	return vec4(color, 1.0 - smoothstep(0.69, 0.81, edge));
}

vec4 spark_tail(vec2 p, float k) {
	float heat = exp(-progress * (2.1 + 1.7 * k));
	float head = 1.0 - smoothstep(0.15, 0.96, abs(p.y - 0.36));
	float falloff = (1.0 - smoothstep(0.44, 1.0, abs(p.y))) * (0.56 + 0.44 * p.y);
	float cross_section = exp(-p.x * p.x * (4.4 + 6.0 * (1.0 - head)));
	vec3 light = mix(vec3(0.067, 0.031, 0.017), vec3(1.8, 0.36, 0.045), heat);
	light += vec3(1.0, 0.88, 0.52) * heat * heat * head;
	return vec4(light, cross_section * falloff);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float k = particle.z;
	vec4 result;
	if (particle.x == 0.0) {
		vec2 cloud = plume(p, k, progress);
		vec3 lit = mineral ? vec3(0.45, 0.33, 0.23) : vec3(0.34, 0.36, 0.39);
		vec3 shade = mineral ? vec3(0.071, 0.052, 0.045) : vec3(0.048, 0.051, 0.064);
		vec3 heat = vec3(0.45, 0.12, 0.024) * exp(-progress * 10.0);
		result = vec4(mix(shade, lit, cloud.y) + heat, cloud.x * (mineral ? 0.76 : 0.46));
	} else if (particle.x == 1.0 && k < 0.76) {
		result = spark_tail(p, k);
	} else if (particle.x == 2.0) {
		result = blood_bead(p, k, progress);
	} else if (particle.x == 4.0) {
		result = blood_mist(p, k, progress);
	} else {
		result = chip(p, k);
	}
	ALBEDO = OUTPUT_IS_SRGB ? pow(result.rgb, vec3(1.0 / 2.2)) : result.rgb;
	ALPHA = result.a * attenuation * (1.0 - smoothstep(0.39, 1.0, progress));
}
