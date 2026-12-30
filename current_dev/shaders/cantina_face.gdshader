shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled;
#include "res://shaders/patron_wear.gdshaderinc"

uniform sampler2D paint : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D tissue : repeat_enable, filter_linear_mipmap;
uniform sampler2D portrait : filter_linear_mipmap, repeat_disable;
uniform vec3 rim : source_color;
uniform mat4 collar;
uniform bool hood = false;
uniform bool flight_cut = false;
uniform float patron_id;
uniform float attention = 0.;
uniform bool hat = false;
uniform bool trunk = false;
uniform float breath;
uniform bool fans = false;
uniform bool match_ears = false;
uniform vec2 ear_turn;
uniform float ear_wave;
varying float fan;
varying float throat;
varying float height;
varying vec3 rest;
varying vec3 neck_normal;

void vertex() {
	height = VERTEX.y;
	rest = VERTEX;
	neck_normal = NORMAL;
	throat = 0.;
	fan = 0.;
	if (hat && UV2.x > .5 && UV2.x < 1.5) {
		float tuck = smoothstep(.04, .076, VERTEX.y);
		VERTEX.xz *= 1. - .28 * tuck;
		VERTEX.y -= .016 * tuck;
	}
	if (fans && UV2.x < .5 && abs(rest.x) > .072) {
		float side = sign(rest.x);
		float reach = abs(rest.x) - .072;
		fan = smoothstep(0., .032, reach);
		float turn = side > 0. ? ear_turn.x : ear_turn.y;
		float theta = fan * (turn + ear_wave * (.96 * rest.y + .78 * reach));
		float c = cos(theta);
		float s = sin(theta);
		VERTEX.x = side * (.072 + reach * c + rest.z * s);
		VERTEX.z = rest.z * c - reach * s;
		VERTEX.y += reach * fan * (.42 * turn + .061 * ear_wave);
		NORMAL.xz = mat2(vec2(c, -side * s), vec2(side * s, c)) * NORMAL.xz;
	} else if (UV2.x < .5) {
		// The under-chin and throat share vertices. Keep the chin free of
		// the chest constraint, feathering the turn down the sides of the neck.
		throat = smoothstep(.070, .116, -height) * smoothstep(-.072, -.044, VERTEX.z);
		vec3 seated = VERTEX;
		seated.x *= .89;
		seated.y -= .036;
		seated.z -= .006;
		VERTEX = mix(VERTEX, (collar * vec4(seated, 1.)).xyz, throat);
		VERTEX.x *= 1. - .085 * smoothstep(.06, .096, -height);
		NORMAL = normalize(mix(NORMAL, mat3(collar) * NORMAL, throat));
		vec3 neck = normalize(vec3(rest.x * 16., -.08, -1.));
		neck_normal = normalize(MODELVIEW_NORMAL_MATRIX * mat3(collar) * neck);
	}
}

void fragment() {
	vec4 sample_rgba = texture(paint, UV);
	// Skin stores microrelief in alpha; only the other atlas islands use cutouts.
	vec2 slope = vec2(dFdx(sample_rgba.a), dFdy(sample_rgba.a));
	float footprint = length(fwidth(UV) * vec2(textureSize(paint, 0)));
	// Cut out the hair cards in the opaque pass so eyes never sort over bangs.
	if (sample_rgba.a < .36 || (hood && UV2.x > .5 && UV2.x < 1.5)) { discard; }
	vec3 n = normalize(NORMAL);
	if (n.z < 0.) { n.z = -n.z; }
	if (UV2.x < .5 && UV.x < .5) {
		n = normalize(n + vec3(-slope * (.95 / max(1., footprint * .48)), 0.));
	}
	vec3 pigment = sample_rgba.rgb;
	vec4 bounce = texture(portrait, UV * vec2(2., 1.));
	vec2 face_point = UV.yx * 1024. - vec2(491., 293.);
	bool skin = UV2.x < .5 && UV.x < .5;
	if (OUTPUT_IS_SRGB) { pigment = pow(pigment, vec3(2.2)); }
	if (skin) {
		if (flight_cut) {
			pigment = patron_wear(pigment, face_point, patron_id, false);
		}
		// Compress the station paintings' warm pigment range onto the UV island.
		// The alpha channel is grain from Astra, not transparency.
		float fleck = bounce.a - .50;
		float stubble = mod(patron_id, 4.) == 2. ? .73 : mod(patron_id, 4.) == 1. ? .32 : .0;
		float chin = smoothstep(50., 89., face_point.y + .31*abs(face_point.x));
		float socket = length((vec2(abs(face_point.x), face_point.y) - vec2(48., 0.)) / vec2(39., 24.));
		float crease = 1. - smoothstep(.48, 1.4, socket);
		pigment *= mix(vec3(1.), vec3(.63,.51,.46), crease);
		pigment = mix(pigment, pigment*vec3(.44,.56,.63), stubble*chin);
		pigment *= clamp(1. + (.86 + stubble*chin) * fleck, .57, 1.5);
		pigment *= vec3(.94, .86, .78);
	}
	float join = smoothstep(.059, .091, -height) * smoothstep(-.102, -.067, rest.z);
	if (UV2.x < .5) {
		// The throat and the face have separate UV islands. Feather across
		// that boundary using one patch of unmarked skin and a soft jaw shadow.
		vec2 patch = vec2(349., 438.) + vec2(rest.y, rest.x) * 132.;
		vec3 tone = texture(paint, patch / 1024.).rgb;
		if (OUTPUT_IS_SRGB) { tone = pow(tone, vec3(2.2)); }
		pigment = mix(pigment, tone, join);
		n = normalize(mix(n, neck_normal, join));
	}
	float ear = 0.;
	vec3 ear_light = vec3(0.);
	vec3 key_dir = normalize(vec3(-.59, .68, .64));
	vec3 fill_dir = normalize(vec3(.92, .27, .12));
	if (match_ears && UV2.x < .5) {
		// Sample the same side of this speaker's cheek. Keep the auricle's
		// local relief and pigment variations, but remove its baked red cast.
		float side = sign(rest.x);
		ear = smoothstep(.050, .081, abs(rest.x)) * (1. - smoothstep(.033, .065, abs(rest.z)));
		ear *= max(fan, 1. - smoothstep(.035, .061, abs(rest.y + .012)));
		vec2 cheek_uv = vec2(320., 491. + side * 54.);
		vec3 cheek = texture(paint, cheek_uv / 1024.).rgb;
		vec3 reference = texture(paint, vec2(281., 491. + side * 213.) / 1024.).rgb;
		if (OUTPUT_IS_SRGB) {
			cheek = pow(cheek, vec3(2.2));
			reference = pow(reference, vec3(2.2));
		}
		float relief = clamp(dot(pigment, vec3(.25,.60,.15)) / max(.04, dot(reference, vec3(.25,.60,.15))), .48, 1.48);
		pigment = mix(pigment, cheek * mix(1., relief, .55), ear * .92);
		vec3 temple = normalize(vec3(-side * .42, .08, 1.));
		ear_light = vec3(.2, .16, .17) + vec3(1.32, .98, .77) * max(0., dot(temple, key_dir))
			+ rim * max(0., dot(temple, fill_dir)) * .65;
	}
	float key = max(0., dot(n, key_dir));
	float fill = max(0., dot(n, fill_dir));
	float edge = pow(1. - abs(n.z), 2.6);
	float sheen = max(0., dot(n, normalize(vec3(-.31, .36, .88))));
	bool eyes = UV2.x > 1.5 && UV2.x < 2.5 && UV.x > .5;
	vec3 light = vec3(.2, .16, .17) + vec3(1.32, .98, .77) * key + rim * fill * .65;
	if (skin) {
		float ao = smoothstep(.02, .99, bounce.r);
		float lamplight = mix(.26, 1., bounce.g);
		vec3 window = mix(vec3(.30,.56,.73),rim,.19);
		light = vec3(.16,.119,.103)*(.48+.52*ao)
			+ vec3(1.89,1.37,1.03) * pow(key,1.3) * lamplight
			+ window * fill * (.10 + .59*bounce.b);
		light *= .46 + .54*ao;
	} else if (eyes) {
		light *= vec3(.74,.66,.59);
	} else if (UV2.x > 3.5 && UV2.x < 4.5) {
		light *= vec3(.56,.46,.38);
	}
	vec3 col = pigment * light + rim * edge * fill * .32;
	if (skin) {
		float oil = pow(max(0.,dot(n,normalize(vec3(-.44,.47,.81)))),38.);
		float sparkle = smoothstep(.50,.81,bounce.a);
		col += vec3(1.,.70,.43)*oil*(.064 + .185*sparkle)*bounce.g;
		col += vec3(.14,.25,.29)*pow(edge,.74)*bounce.b*max(n.x,0.);
		col += vec3(.82,.38,.08)*pow(edge,.65)*max(-n.x,0.)*bounce.g;
	}
	float jaw = smoothstep(.059, .100, -height + .34 * abs(rest.x));
	float contact = smoothstep(.091, .130, -height);
	col *= (1. - .39 * jaw) * (1. - .43 * join) * (1. - .70 * contact);
	col += pigment * throat * vec3(.05, .031, .017);
	col += vec3(1., .85, .69) * pow(sheen, eyes ? 110. : 27.) * (eyes ? 1.1 : .032);
	if (eyes) {
		col += vec3(.74, .88, 1.) * pow(max(0., dot(n, normalize(vec3(.18, .22, .97)))), 250.);
	}
	if (UV2.x < .5) {
		// Do not let grazing highlights from the underside of the jaw light
		// the throat. The two meet in the same diffuse contact shadow.
		float below_chin = smoothstep(.062, .097, -height + .18 * abs(rest.x));
		float reflected = .112 + .13 * smoothstep(-.052, .05, rest.x) + .18 * throat;
		float tendon = .84 + .16 * cos(112. * rest.x + .7 * sin(rest.y * 45.));
		col = mix(col, pigment * reflected * tendon * vec3(1., .82, .73), below_chin * (1. - ear));
	}
	col = mix(col, pigment * ear_light, ear * .41);
	if (fan > 0.) {
		vec2 p = vec2(abs(rest.x) - .072, rest.y + .014);
		vec3 pores = texture(tissue, rest.xy * 3.4).rgb;
		float rays = atan(p.y, p.x + .011) * 22. + 1.6 * sin(p.x * 95.) + 1.85 * pores.r;
		float vein = pow(max(0., cos(rays)), 32.);
		float capillary = pow(max(0., cos(rays * 2.3 + sin(p.y * 166.))), 22.);
		float thin = smoothstep(.0, .076, p.x);
		vec3 membrane = mix(col, pigment * ear_light, .49);
		membrane += vec3(.028, .012, .007) * thin;
		membrane *= (.78 + .45 * pores.b) * (1. - .29 * vein - .17 * capillary - .18 * pores.g);
		col = mix(col, membrane, fan * .83);
	}
	if (hood) {
		col *= (eyes ? .17 : .044) * (.45 + .55 * smoothstep(-.013, .08, -height));
	}
	if (flight_cut) {
		// The practical is high and left; the soft strip at eye level is
		// reflected by the cornea, not painted onto lids or hair.
		float brow = 1. - smoothstep(.032, .090, abs(height));
		float wrap = max(0., dot(n, normalize(vec3(.16, .22, .96))));
		float soft = (.042 + .073 * attention) * wrap * brow;
		float glancing = pow(1. - abs(n.z), 1.8) * max(n.x, 0.);
		col *= .94;
		col += vec3(.026,.175,.157) * glancing * (hood ? .24 : 1.);
		if (eyes) {
			float bar = pow(max(0., dot(n, normalize(vec3(-.18,.31,.94)))), 75.);
			col += vec3(.92,.78,.49) * bar + vec3(.024,.034,.031) * wrap;
			col += pigment * wrap * (hood ? .37 : .13);
			col *= 1. + .25 * attention;
		} else if (UV2.x < .5) {
			float occlusion = 1. - smoothstep(.054, .10, -height);
			col += (pigment * soft + vec3(.012,.006,.004) * brow * wrap) * occlusion;
			if (hood) { col += pigment * vec3(.11,.078,.048) * wrap * brow; }
		}
	}
	if (trunk && rest.z < -.066 && UV2.x < .5) {
		float shadow = length((rest.xy - vec2(-.006, -.027)) / vec2(.025, .028));
		col *= 1. - .27 * (1. - smoothstep(.46, 1.24, shadow)) * smoothstep(.019, .034, -rest.y);
	}
	if (trunk && UV2.x > 4.5) {
		float u = min(1., UV2.y);
		float wrinkle = fract(19. * u + .21 * sample_rgba.a);
		float band = exp(-pow(abs(wrinkle - .54) * 7., 2.));
		float folds = smoothstep(.03, .22, u) * (1. - smoothstep(.88, 1., u));
		col *= 1. - .38 * folds * band;
		if (UV2.x > 6.4) {
			vec2 pad = UV2 - vec2(7., 2.);
			vec2 gap = vec2(abs(pad.x) - .183, pad.y);
			float hole = length(gap / vec2(.099 + .039 * breath, .195 + .028 * breath));
			col *= .034 + .966 * smoothstep(.67, 1.14, hole);
			col += vec3(.048, .026, .016) * exp(-abs(hole - 1.28) * 6.);
		}
	}
	ALBEDO = OUTPUT_IS_SRGB ? pow(max(col, vec3(0.)), vec3(1. / 2.2)) : col;
}
