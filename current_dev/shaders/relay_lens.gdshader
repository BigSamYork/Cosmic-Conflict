shader_type canvas_item;
render_mode unshaded;

uniform float age;

// A remote inspection lens cuts through the false clearance. Its shutter
// catches for a fraction of a second before the inner pupil tracks the pilot.
float hash(float n) {
	return fract(sin(n * 31.147) * 4375.13);
}

float ring(float r, float axis, float width) {
	return 1.0 - smoothstep(width, width + 0.008, abs(r - axis));
}

void fragment() {
	float strike = smoothstep(0.55, 0.63, age);
	float decay = 1.0 - smoothstep(0.86, 1.48, age);
	float reveal = smoothstep(0.02, 0.42, age);
	float tear = hash(floor(UV.y * 75.0) + floor(age * 24.0));
	vec2 p = (UV - 0.5) * 2.0;
	p.x += (tear - 0.5) * 0.17 * (1.0 - smoothstep(0.0, 0.14, abs(age - 0.61)));
	float zoom = 0.12 + 0.12 * reveal + 0.71 * strike;
	p /= zoom;
	float r = length(p);
	float a = atan(p.y, p.x);
	float dial = a - age * 0.42;
	float light = 0.55 + 0.45 * cos(a + 2.22);
	float collar = ring(r, 0.85, 0.094);
	float ticks = step(0.62, cos(dial * 96.0)) * ring(r, 0.85, 0.047);
	vec3 metal = vec3(0.27,0.41,0.44) * light * light;
	vec3 col = vec3(0.013,0.02,0.035) + metal * (collar * 0.45 + ticks * 0.8);
	col += vec3(0.82,0.4,0.14) * (ring(r,0.744,0.009) + ring(r,0.922,0.003)) * light;
	col += metal * ring(r,0.955,0.012);
	// Fine, irregular filaments inside an oil-black convex dome.
	vec2 q = p - vec2(0.105,-0.034) * smoothstep(0.63,0.715,age);
	float radius = length(q);
	float angle = atan(q.y,q.x);
	float pupil = 0.295 - 0.14 * smoothstep(0.63,0.72,age) + 0.052 * smoothstep(0.76,1.05,age);
	float fiber = hash(floor(angle * 88.0 + 2.8 * sin(radius * 10.0)));
	float veins = 0.56 + 0.24 * cos(34.0 * angle + radius * 10.0) + 0.2 * cos(81.0 * angle - radius * 28.0);
	float iris = smoothstep(pupil,pupil+0.024,radius) * (1.0 - smoothstep(0.37,0.66,radius));
	vec3 ember = vec3(1.0,0.19,0.04);
	col += iris * (0.34 + fiber * 0.62) * veins * ember;
	col += ember * (ring(radius, pupil + 0.038, 0.013) * 0.74 + ring(radius, 0.42, 0.005) * 0.36);
	// Interlocking aperture blades and reflections of two long service lamps.
	float blade = fract((a + 1.4 * r - strike * 0.65) * 1.91);
	col += metal * (0.16 + 0.62 * blade) * smoothstep(0.43,0.71,r) * (1.0 - smoothstep(0.71,0.73,r));
	vec2 glass = p * (1.0 + 0.8 * r * r);
	float bar = 1.0 - smoothstep(0.025,0.042,abs(glass.y + 0.56 + glass.x * 0.36));
	float lamp = bar * (1.0 - smoothstep(0.22,0.26,abs(glass.x+0.36)));
	col += vec3(0.73,0.9,1.0) * (lamp + 0.55 * exp(-280.0 * dot(q+vec2(0.18,0.21),q+vec2(0.18,0.21))));
	col += vec3(0.33,0.58,0.68) * ring(r,0.688,0.013) * light;
	float scan = 0.91 + 0.09 * sin(FRAGCOORD.y * 2.3);
	float mask = 1.0 - smoothstep(0.89,1.05,r);
	COLOR = vec4(col * scan, mask * reveal * decay * (0.66 + 0.32 * strike));
}
