shader_type canvas_item;
render_mode unshaded, blend_premul_alpha;

uniform sampler2D smoke_fire_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D frame_tex : source_color, repeat_disable, filter_linear;
uniform vec2 seal_origin = vec2(157.0, 602.0);
uniform float damage : hint_range(0.0, 1.0) = 0.0;
uniform float cabin_time = 0.0;
uniform float hit_flash : hint_range(0.0, 1.0) = 0.0;
uniform vec2 sway = vec2(0.0);
uniform bool reduced = false;

void over(inout vec4 stack, vec3 tint, float opacity) {
	stack = mix(stack, vec4(tint, 1.0), opacity);
}

float hash(float n) {
	return fract(15.713 * fract(0.194 * n) * (n + 0.321));
}

// Hot wire ejecta follow a short arc. The end of each streak is the
// position a few milliseconds earlier, including the change in velocity.
void sparks(inout vec4 stack, vec2 point, float clock, float seed, float scale) {
	float burst = clock * 0.69 + seed;
	float phase = fract(burst);
	if (phase > 0.28 || point.y < -5.0 || point.y > 126.0 || abs(point.x) > 115.0) { return; }
	float arc = smoothstep(0.0, 0.019, phase) * (1.0 - smoothstep(0.019, 0.083, phase));
	float corona = exp(-length(point * vec2(0.71, 1.4)) * 0.17);
	over(stack, vec3(0.76, 0.9, 1.0), arc * corona * scale * 0.86);
	for (int i = 0; i < 7; i++) {
		float id = seed * 11.0 + float(i) * 8.1 + mod(floor(burst), 23.0);
		float age = phase / 0.69 - 0.057 * hash(id);
		if (age < 0.0 || age > 0.34) { continue; }
		vec2 velocity = vec2((hash(id + 2.1) - 0.5) * 532.0, 210.0 + hash(id + 3.9) * 310.0);
		vec2 head = vec2(5.3 * (hash(id + 5.1) - 0.5), 0.0) + velocity * age;
		head.y -= age * age * 844.0;
		velocity.y -= 1688.0 * age;
		vec2 trace = velocity * min(0.014, age);
		vec2 delta = head - point;
		float along = clamp(dot(delta, trace) / max(0.01, dot(trace, trace)), 0.0, 1.0);
		float d = length(delta - trace * along);
		float fade = 1.0 - smoothstep(0.054, 0.34, age);
		float a = scale * fade * (1.0 - 0.76 * along);
		vec3 tint = mix(vec3(1.0, 0.31, 0.046), vec3(0.86, 0.96, 1.0), fade * fade);
		over(stack, tint, a * (0.87 * (1.0 - smoothstep(0.21, 1.18, d)) + 0.13 * exp(-d * 0.42)));
	}
}

// Embers have much lower inertia. A few hot fragments ride the same
// broad flow as the ash and darken as they travel away from the vent.
void embers(inout vec4 stack, vec2 point, float clock, float seed, float heat, float ash) {
	if (point.y < 0.0 || point.y > 244.0 || abs(point.x) > 122.0) { return; }
	float smoke_age = clamp(point.y / 243.0, 0.0, 1.0);
	float airborne = 1.0 - smoothstep(0.08, 1.0, smoke_age);
	float soot = smoothstep(0.042, 0.25, ash) * airborne * (1.0 - smoothstep(27.0, 98.0, abs(point.x)));
	over(stack, vec3(1.0, 0.51, 0.16), soot * heat * 0.64);
	for (int i = 0; i < 8; i++) {
		float id = float(i) + seed * 4.0;
		float age = fract(clock * (0.54 + hash(id) * 0.7) + hash(id + 1.71));
		float x = (hash(id + 8.8) - 0.5) * (11.0 + 123.0 * age);
		x += age * 12.0 * sin(seed + age * 11.0 + id);
		vec2 drift = vec2(x, age * mix(128.0, 240.0, hash(id + 2.43)));
		float d = length((point - drift) * vec2(1.0, 0.66));
		float life = smoothstep(0.01, 0.08, age) * (1.0 - smoothstep(0.28, 0.91, age));
		vec3 tint = mix(vec3(1.0, 0.74, 0.27), vec3(0.92, 0.15, 0.02), sqrt(age));
		over(stack, tint, heat * life * (1.0 - smoothstep(0.18, 1.59, d)));
	}
}

float tongue(vec2 q, float length_px, float width, float shear, vec2 flow) {
	float y = clamp(q.y / length_px, 0.0, 1.0);
	float bend = shear * y + (flow.y - 0.50) * width * (0.18 + y * 1.68);
	float taper = width * (1.0 - 0.74 * y) * (0.94 + 0.24 * sin(y * PI));
	float shape = 1.0 - abs(q.x - bend) / max(1.0, taper);
	return (shape - y * 0.69 + (flow.x - 0.44) * (0.91 + y)) * (1.0 - smoothstep(0.7, 1.0, y));
}

void flame(inout vec4 stack, vec2 q, float seed, float clock, float heat, float flicker,
		float width, float reach, float lod, float slats) {
	float height = reach * (0.31 + 0.69 * heat) * flicker;
	if (q.y < -2.0 || q.y > height || abs(q.x) > 4.5 * width) { return; }
	vec2 uv = vec2(q.x + seed * 13.7, clock * 173.0 - q.y);
	vec4 fold = textureLod(smoke_fire_tex, uv / vec2(156.0, 204.0), lod + 1.51);
	vec4 tip = textureLod(smoke_fire_tex, uv * vec2(0.0121, 0.0091) + fold.rg * 0.078, lod + 2.57);
	vec2 flow = vec2(0.61 * fold.b + 0.39 * tip.b, fold.r);
	float fuel;
	if (slats > 0.0) {
		// Several smaller jets leave gaps between the grille vanes.
		fuel = tongue(q - vec2(width * 0.48, 0.0), height, width * 0.91, 7.8, flow);
		fuel = max(fuel, tongue(q + vec2(width * 0.59, 0.0), height * 0.57, width * 0.86, -6.0, tip.br));
		fuel = max(fuel, tongue(q - vec2(width * 1.35, 0.0), height * 0.32, width * 0.65, -4.0, fold.bg));
	} else {
		fuel = tongue(q + vec2(width * 0.34, 0.0), height, width, -7.8, flow);
		fuel = max(fuel, tongue(q - vec2(width * 0.85, 0.0), height * 0.67, width * 0.73, 10.0, tip.br));
		fuel = max(fuel, tongue(q + vec2(width * 1.35, 0.0), height * 0.38, width * 0.47, -8.0, fold.bg));
	}
	float veil = smoothstep(0.012, 0.36, fuel) * smoothstep(-1.5, 2.6, q.y);
	veil *= 1.0 - slats * (1.0 - smoothstep(0.0, 8.0, q.y));
	float hot = clamp(fuel * 0.72 - max(q.y, 0.0) / height * 0.11, 0.0, 1.0);
	vec3 color = mix(vec3(0.87, 0.14, 0.025), vec3(1.0, 0.57, 0.13), smoothstep(0.0, 0.41, hot));
	color = mix(color, vec3(1.0, 0.89, 0.52), smoothstep(0.40, 0.78, hot));
	float core = exp(-max(q.y, 0.0) / 17.0) * smoothstep(0.57, 0.89, hot);
	color = mix(color, vec3(1.0, 0.982, 0.87), core);
	over(stack, color, veil * smoothstep(0.0, 0.14, heat) * (0.53 + 0.46 * hot));
}

// Coaming seam, slatted vent and the narrower instrument brow have
// different cross sections. The lower edge tracks the lip of each.
void vent(inout vec4 stack, vec2 p, vec4 frame, vec2 origin, float pitch,
		vec2 thresholds, vec3 extent, float seed, float clock, float lod) {
	float smoke = clamp((damage - thresholds.x) / (0.89 - thresholds.x), 0.0, 1.0);
	if (smoke <= 0.0) { return; }
	float heat = clamp((damage - thresholds.y) / max(0.1, 0.96 - thresholds.y), 0.0, 1.0);
	vec2 q = vec2(p.x - origin.x, origin.y - p.y);
	q.y += pitch * q.x * (1.0 - smoothstep(6.0, 67.0, abs(q.y)));
	bool brow = pitch == 0.0;
	float width = extent.x;
	float rise = extent.y * (0.52 + 0.48 * smoke);
	float flicker = reduced ? 0.94 : 0.94 + 0.092 * sin(13.3 * clock + seed) * cos(19.1 * clock - seed);
	float h = max(0.0, q.y);
	float t = h / rise;
	if (q.y < -68.0 || t > 1.0 || abs(q.x) > 394.0) { return; }
	float alpha = smoothstep(-1.8, 6.0, q.y);

	if (!brow && frame.a > 0.92 && h < 92.0 && abs(q.x) < 132.0) {
		// Retain the occlusion between grille slats and let exposed
		// bevels reflect more of the fire than recessed rubber.
		float light = dot(frame.rgb, vec3(0.24, 0.63, 0.13));
		float response = clamp(0.23 + 2.05 * light, 0.0, 1.0);
		float spill = exp(-length(q * vec2(0.75, 1.0)) / 36.0);
		spill *= 1.0 - smoothstep(51.0, 67.0, abs(q.y));
		spill *= 1.0 - smoothstep(87.0, 131.0, abs(q.x));
		over(stack, vec3(1.0, 0.465, 0.11), response * spill * heat * 0.94 * flicker);
		if (pitch < 0.4 && abs(q.x) < 32.0 && abs(q.y) < 16.0) {
			// The narrow wiring duct has opened along the rubber seal.
			float lip = q.y + 0.76 * sin(0.7 * q.x) + 0.32 * sin(q.x * 2.4);
			float rim = length(vec2(q.x / 23.0, lip / 4.1));
			float split = 1.0 - smoothstep(0.73, 1.09, rim);
			float cable = (1.0 - smoothstep(0.21, 1.63, abs(lip + 0.2 * q.x))) * split;
			float metal = (1.0 - smoothstep(0.08, 0.26, abs(rim - 1.0))) * smoothstep(0.06, 3.7, -lip);
			vec3 copper = mix(vec3(0.048, 0.036, 0.038), vec3(0.81, 0.32, 0.092), cable);
			copper += vec3(0.45, 0.29, 0.19) * metal;
			over(stack, copper, smoothstep(0.0, 0.19, smoke) * max(split, metal));
		}
	}
	if (q.y < -2.0) { return; }

	// Thermal curl moves more slowly than the flame. Both densities
	// broaden from a fixed opening, then follow flight-induced shear.
	vec2 drift = reduced ? vec2(0.0) : sway;
	float travel = h * (1.0 + 0.26 * drift.y);
	float wobble = sin(travel * 0.016 - clock * 1.4 + seed);
	float side = drift.x * travel * 0.62 + wobble * (0.035 + 0.085 * t) * travel;
	float x = q.x - side;
	float plume = width * 1.35 + travel * (0.21 + 0.086 * t);
	if (abs(x) > max(plume * 1.43, 126.0)) { return; }

	vec2 uv = vec2(x + seed * 61.3, clock * 78.0 - travel) / 279.0;
	vec4 roll = textureLod(smoke_fire_tex, uv, lod + 0.88);
	vec2 fine_uv = uv * vec2(1.74, 1.83) + vec2(0.048, 0.18) * clock + roll.rg * 0.074;
	vec4 edge = textureLod(smoke_fire_tex, fine_uv, lod + 1.84);
	float shade = textureLod(smoke_fire_tex, uv + vec2(-0.023, -0.034), lod + 1.2).r;
	float density = 0.67 * roll.r + 0.19 * edge.g + 0.14 * edge.r;
	float radial = abs(x + (roll.g - 0.5) * plume * 0.61) / plume;
	float volume = (1.0 - smoothstep(0.03, 1.17, radial)) * (1.0 - smoothstep(0.39, 0.98, t));
	float source = exp(-h / 35.0 - abs(x) / (width * 0.82));
	float veil = min(1.0, smoothstep(0.085, 0.76, density) * volume + source * 0.58) * alpha;
	veil *= smoothstep(0.0, 0.35, smoke) * (0.39 + smoke * 0.32);
	float light = clamp(0.44 + 1.62 * (density - shade) + t * 0.34, 0.0, 1.0);
	vec3 grey = mix(vec3(0.067, 0.075, 0.087), vec3(0.48, 0.51, 0.54), light);
	grey *= 1.0 - heat * (0.23 + 0.23 * density);
	float bounce = exp(-h / 105.0 - abs(x) / (2.6 * width)) * heat * flicker;
	grey += vec3(0.97, 0.41, 0.078) * bounce;
	over(stack, grey, veil);

	if (heat > 0.0) {
		vec2 tongue_axis = vec2(q.x - side * 0.61, q.y);
		float slats = pitch > 0.4 ? 0.23 + 0.72 * smoothstep(0.09, 0.26, frame.g) : 0.0;
		flame(stack, tongue_axis, seed, clock, heat, flicker, width, extent.z, lod, slats);
		if (!reduced) {
			embers(stack, vec2(x, q.y), clock, seed, heat, edge.a);
		}
	}
	if (!reduced && damage > 0.44) {
		float ignite = smoothstep(0.44, 0.54, damage);
		sparks(stack, q, clock, seed, ignite);
		if (hit_flash > 0.03) {
			sparks(stack, q, (1.0 - hit_flash) * 0.35, 7.0, hit_flash * ignite);
		}
	}
}

void fragment() {
	if (damage <= 0.18) { discard; }
	vec2 p = UV * vec2(1376.0, 768.0);
	vec2 span = fwidth(p);
	float lod = log2(max(0.16, max(span.x, span.y)));
	// Leave the optics and the six projected readouts clear at all times.
	float side = min(p.x, 1376.0 - p.x);
	vec2 panel = vec2(side, p.y) - vec2(326.5, 660.0);
	vec2 screen = vec2(dot(panel, vec2(0.921, -0.39)), dot(panel, vec2(0.39, 0.921)));
	if (side > 600.0 || (side > 468.0 && p.y < 214.0) ||
			(side > 425.0 && p.y > 607.0) || (abs(screen.x) < 68.0 && abs(screen.y) < 66.0)) {
		discard;
	}
	vec4 frame = texture(frame_tex, UV);
	float time = reduced ? 1.64 : cabin_time;
	vec4 stack = vec4(0.0);
	vent(stack, p, frame, seal_origin, 0.371, vec2(0.18, 0.60),
		vec3(15.7, 496.0, 157.0), 1.36, time, lod);
	vent(stack, p, frame, vec2(1206.0, 668.0), 0.422, vec2(0.32, 0.72),
		vec3(20.6, 447.0, 118.0), 3.85, time * 0.82, lod);
	vent(stack, p, frame, vec2(498.0, 593.0), 0.0, vec2(0.53, 1.0),
		vec3(9.7, 213.0, 0.0), 5.52, time * 0.63, lod);
	stack *= 1.0 - smoothstep(529.0, 600.0, side);
	if (stack.a < 0.004) { discard; }
	COLOR = stack;
}
