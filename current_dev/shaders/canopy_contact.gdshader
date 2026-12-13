shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;

uniform float squeeze = 0.0;
uniform float residue = 0.0;

void fragment() {
	vec2 p = (UV-0.5)*2.0;
	float angle = atan(p.y,p.x+0.00001);
	float r = length(p) + 0.037*sin(3.0*angle) + 0.018*cos(7.0*angle) - squeeze*0.088;
	float pool = 1.0-smoothstep(0.77,0.93,r);
	float aa = max(0.01, fwidth(r));
	float rim = 1.0 - smoothstep(0.0, 0.024 + aa, abs(r-0.82));
	rim *= 0.38 + 0.62*smoothstep(-0.7,0.75,sin(4.0*angle+0.85*sin(7.0*angle)));
	float glint = rim * max(dot(normalize(p+0.001),vec2(-0.65,-0.76)),0.0);
	float contact = (1.0-smoothstep(0.23,0.69,r))*0.43;
	// The wet gasket traps small bubbles along its lower edge, pulling
	// the rim outward as the animal's weight compresses the suction cup.
	float bubbles = abs(length(p - vec2(0.25,0.60)) - 0.088);
	bubbles = min(bubbles, abs(length(p - vec2(0.105,0.68)) - 0.049));
	bubbles = min(bubbles, abs(length(p - vec2(-0.46,0.41)) - 0.059));
	float foam = (1.0 - smoothstep(0.006, 0.015 + aa, bubbles)) * (1.0 - smoothstep(0.035,0.08,aa));
	float stain = pool * smoothstep(0.43,0.63,r);
	ALBEDO = mix(vec3(0.039,0.008,0.018),vec3(0.64,0.85,0.86),min(1.0,rim*0.46+glint*0.54+foam*0.73));
	ALPHA = min(1.0,pool*0.11+contact+rim*0.16+glint*0.47+foam*0.29+stain*0.12);
	ALPHA *= 1.0 - residue;
}
