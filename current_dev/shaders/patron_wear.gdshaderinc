// Portrait space: bridge at zero, eyes 96 units apart. Coordinates travel
// with the original UV islands, independent of seat, blink and jaw pose.
float wear_random(vec2 p) {
	vec3 q = fract(p.xyx * vec3(.1031, .1030, .0973));
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float wear_noise(vec2 p) {
	vec2 cell = floor(p);
	vec2 f = smoothstep(vec2(0.), vec2(1.), fract(p));
	return mix(mix(wear_random(cell), wear_random(cell + vec2(1., 0.)), f.x),
		mix(wear_random(cell + vec2(0., 1.)), wear_random(cell + 1.), f.x), f.y);
}

vec3 patron_wear(vec3 skin, vec2 p, float id, bool metal) {
	float seed = wear_random(vec2(id + 1., 13.));
	float cheek = mod(id, 4.) < 2. ? -1. : 1.;
	vec2 q = vec2(cheek * p.x, p.y);
	float face = 1. - smoothstep(.77, 1., length((p - vec2(0., 16.)) / vec2(108., 107.)));
	if (face <= 0.) { return skin; }
	float grain = wear_noise(p * .46 + id);
	float dust = wear_noise(p * .061 + id) * .58 + wear_noise(p * .18 - id) * .24 + grain * .18;
	vec2 smear = q - vec2(56., 31. + 39. * seed);
	smear.y += smear.x * (.90 - 1.85 * seed);
	float smudge = 1. - smoothstep(.22, 1., length(smear / vec2(53., 24.)));
	float ash = (smudge + .34 * smoothstep(55., 87., abs(p.x))) * smoothstep(.24, .72, dust);
	vec3 marked = skin * (1. - ash * vec3(.74, .81, .87));
	marked += vec3(.068, .041, .018) * smudge * smoothstep(.56, .76, dust);

	// Healed seams have a darker channel and one pale, interrupted edge.
	if (metal || mod(id, 3.) < 1. || id == 2. || id == 17.) {
		vec2 seam = q - vec2(61., metal ? -29. : 37. + 15. * seed);
		float angle = .23 + mod(id * .73, 1.27);
		vec2 axis = vec2(-sin(angle), cos(angle));
		float t = .5 + dot(axis, seam) / (33. + mod(id * 17., 38.));
		float taper = smoothstep(0., .22, t) * (1. - smoothstep(.76, 1., t));
		float d = dot(seam, vec2(axis.y, -axis.x));
		d += (metal ? .3 : 1.5) * sin(t * 9.) + (grain - .5) * 2.;
		float cut = 1. - smoothstep(.8, 3.4, abs(d));
		float lip = 1. - smoothstep(.55, 2.8, abs(d - 2.65));
		marked *= 1. - taper * cut * .78;
		marked += (metal ? vec3(.55,.39,.21) : vec3(.41,.225,.149)) * taper * lip * (.55 + .45 * grain);
	}
	if (!metal) {
		// Beauty marks and smaller sun spots are not repeated on both cheeks.
		vec2 mole = q - vec2(-42. - 31. * seed, 23. + mod(id * 13., 43.));
		float size = 2.4 + 2.6 * wear_random(vec2(21., id));
		float spot = 1. - smoothstep(.48, 1.18, length(mole) / size + .15 * grain);
		float catchlight = 1. - smoothstep(.12, .57, length(mole / size + vec2(.31, .34)));
		marked *= 1. - spot * vec3(.72,.82,.87);
		marked += catchlight * vec3(.073,.052,.036);
		vec2 cell = p / 9. + id;
		float speck = wear_random(floor(cell));
		float fleck = length(fract(cell) - vec2(.22 + .5 * speck, .25 + .43 * wear_random(floor(cell) + 9.)));
		float freckles = smoothstep(12., 24., p.y) * (1. - smoothstep(35., 58., p.y));
		marked *= 1. - freckles * smoothstep(.58, .93, speck) * (1. - smoothstep(.035, .26, fleck)) * .62;
		if (id == 12. || id == 15. || id == 16. || id == 18.) {
			vec2 uv = vec2(abs(p.x), p.y);
			float patch = smoothstep(40., 84., uv.x + grain * 7.) * smoothstep(4., 30., uv.y);
			uv.y += .24 * uv.x;
			uv /= vec2(12., 8.);
			uv.x += .5 * mod(floor(uv.y), 2.);
			float rim = fract(uv.y) + .37 * pow(abs(fract(uv.x) * 2. - 1.), 2.);
			marked *= 1. - .68 * patch * smoothstep(.78, 1., rim);
			marked += vec3(.05,.154,.12) * patch * (1. - smoothstep(.04,.22,abs(rim - .74)));
		}
	}
	return mix(skin, marked, face);
}
