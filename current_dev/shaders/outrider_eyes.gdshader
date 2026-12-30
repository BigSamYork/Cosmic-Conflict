shader_type spatial;
#include "res://shaders/patron_wear.gdshaderinc"

uniform sampler2D dye : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D tissue : filter_linear_mipmap, repeat_enable;
uniform float blink;
uniform vec2 look;
uniform bool arborist = false;
uniform bool cartographer = false;
uniform float voice;

void vertex() {
	if (arborist) {
		float jaw = (1. - smoothstep(.059, .115, VERTEX.y)) * smoothstep(.03, .11, VERTEX.z);
		VERTEX.y -= .014 * voice * jaw;
	}
}

void fragment() {
	vec2 p = (UV - vec2(.875, .833333)) * vec2(4., 3.);
	vec2 d = vec2(abs(p.x) - .1394, p.y + .0212);
	float aperture = 1. - smoothstep(.5, 1., length(d / vec2(.101, .052)));
	vec2 shift = vec2(.0075, .007) * look * aperture;
	vec3 open_eye = texture(dye, UV - shift).rgb;
	vec3 lid = texture(dye, UV - vec2(0., .666667)).rgb;
	float fold = 1. - smoothstep(.7, 1.2, length(d / vec2(.14, .086)));
	float shade = smoothstep(-.24, -.022, p.y);
	float shut = smoothstep(.01, .68, blink);
	vec3 skin = mix(open_eye, lid, shut * fold) * (.36 + .48 * shade);
	if (arborist) {
		float lips = 1. - smoothstep(.52, 1., length((p - vec2(0., .26)) / vec2(.205, .106)));
		skin = mix(mix(open_eye, lid, shut * fold), lid, lips * voice) * .79;
	}
	vec3 blurred = textureLod(dye, UV - shift, 2.1).rgb;
	skin = max(vec3(.001), skin + .31 * (1. - shut) * (open_eye - blurred));
	vec2 portrait = (p + vec2(0., .0212)) * 344.35;
	skin = patron_wear(skin, portrait, cartographer ? 5. : (arborist ? 26. : 6.), false);
	vec3 grain_map = texture(tissue, p * 1.56).rgb;
	vec2 iris = d - vec2(sign(p.x) * shift.x * 4., shift.y * 3.);
	vec2 surface = floor(p * 740.);
	float grain = fract(sin(dot(surface, vec2(127., 31.))) * 45471.);
	float crease = abs(d.y + .041 - 2.85*d.x*d.x);
	float lid_shadow = (1. - smoothstep(.001,.008,crease)) * (1. - smoothstep(.045,.098,abs(d.x)));
	float crow = max(0., abs(portrait.x) - 66.);
	float fold_line = cos(.83*portrait.y + .19*crow + 3.*grain_map.b);
	float wrinkle = smoothstep(0., 16., crow) * (1. - smoothstep(2., 27., abs(portrait.y)));
	skin *= (.73 + .28*grain + .28*grain_map.b) * (1. - .36*lid_shadow + .15*wrinkle*fold_line);
	NORMAL = normalize(NORMAL + vec3(grain_map.rg - .5, 0.) * .078);
	float glint = 1. - smoothstep(.002, .006, length(iris - vec2(.008 * sign(p.x), -.009)));
	float window = 1. - smoothstep(.35, .92, abs(d.y + .04 * d.x) / .031);
	float edge = smoothstep(.020, .031, length(iris));
	float spokes = sin(57. * atan(iris.y, iris.x) + grain);
	vec3 brown = vec3(.044, .023, .009) * (.95 + .3 * spokes) * smoothstep(.011, .017, length(iris));
	skin = mix(skin, brown, (1. - edge) * (1. - shut) * window);
	ALBEDO = skin * .64;
	EMISSION = skin * .25 + vec3(.24, .2, .15) * glint * (1. - smoothstep(.0, .07, blink));
	ROUGHNESS = .78;
	SPECULAR = .07;
}
