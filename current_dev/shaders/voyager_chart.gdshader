shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;

uniform float progress;
uniform vec2 previous_port;
uniform vec2 last_port;
uniform float tracing;
uniform float return_leg;
varying vec2 chart;

void vertex() {
	chart = VERTEX.xy / vec2(.24, .186) + .5;
}

float segment(vec2 p, vec2 a, vec2 b) {
	vec2 ab = b - a;
	return length(p - a - ab * clamp(dot(p-a, ab) / dot(ab, ab), 0., 1.));
}

void fragment() {
	vec2 p = chart;
	vec2 border = min(p, 1. - p);
	float edge = 1. - smoothstep(.009, .019, min(border.x, border.y));
	vec2 grid = abs(fract(p*vec2(8., 6.) + .5) - .5);
	float guides = 1. - smoothstep(.01, .05, min(grid.x, grid.y));
	vec2 a = vec2(.13,.23);
	vec2 b = vec2(.39,.62);
	vec2 c = previous_port;
	vec2 d = last_port;
	float route = min(segment(p,a,b), min(segment(p,b,c), segment(p,c,d)));
	float port = min(min(distance(p,a), distance(p,b)), min(distance(p,c), distance(p,d)));
	float ink = max(1. - smoothstep(.008,.019,route), 1. - smoothstep(.009,.019,abs(port-.051)));
	float t = 3. * progress;
	vec2 mark = t < 1. ? mix(a,b,t) : t < 2. ? mix(b,c,t-1.) : mix(c,d,t-2.);
	float radius = distance(mix(mark, mix(d,c,return_leg), tracing), p);
	float cursor = max(1. - smoothstep(.029,.055,radius), tracing * (1. - smoothstep(.007,.019,abs(radius-.091))));
	ALBEDO = mix(vec3(.015,.18,.31), vec3(.18,.83,1.), .18*guides + .52*edge);
	ALBEDO = mix(ALBEDO, vec3(.75,1.,1.), ink);
	ALBEDO = mix(ALBEDO, vec3(1.,.59,.12), cursor);
	ALPHA = clamp(.51 + .11*guides + .28*edge + .48*ink + .48*cursor, 0., 1.);
}
