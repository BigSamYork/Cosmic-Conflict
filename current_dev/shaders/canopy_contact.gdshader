shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;

uniform float squeeze = 0.0;
uniform float residue = 0.0;

instance uniform float pad_index = 0.0;

void fragment() {
	vec2 p = (UV-0.5)*2.0;
	float angle = atan(p.y,p.x+0.00001);
	float phase = 2.39996*pad_index;
	float row = mod(pad_index,4.0);
	float side = pad_index<4.0 ? -1.0 : 1.0;
	float scale = 1.0+0.081*cos(41.0*(0.01+0.1*row)+side);
	float bead = sin(3.0*angle+phase)+0.53*cos(7.0*angle+phase*2.0);
	float r = length(p)/scale - 0.036*bead - squeeze*0.044;
	float aa = max(0.009, fwidth(r));
	float pool = 1.0-smoothstep(0.71,0.88,r);
	float film = smoothstep(0.09,0.93,0.57+0.39*sin(2.0*angle+phase+sin(7.0*angle+phase)));
	float rim = (1.0-smoothstep(0.007, 0.034+aa,abs(r-0.738)))*(0.31+0.69*film);
	float crest = max(dot(p/max(length(p),0.001),vec2(-0.65,-0.76)),0.0);
	float glint = rim*crest;
	float contact = pool*(0.21+0.23*(1.0-smoothstep(0.26,0.66,r)));

	// Wet islands roll off the lower lip. Each footprint retains a unique
	// cluster of occluded bubbles when its cup peels away from the pane.
	float foam = 0.0;
	float shade = 0.0;
	for (int i=0; i<4; i++) {
		float seed = phase+float(i)*3.256;
		float a = 1.49+0.49*cos(2.83*seed)+0.78*sin(1.13*seed);
		float d = 0.648-0.114*cos(4.05*seed);
		vec2 q = p/scale-vec2(cos(a),sin(a))*d;
		float radius = 0.043+0.031*sin(2.61*seed);
		float bubble = length(q)-radius;
		foam = max(foam,(1.0-smoothstep(0.0,0.009+aa,abs(bubble)))*smoothstep(0.0,0.051,-q.y-q.x*0.56));
		shade = max(shade,1.0-smoothstep(-aa,aa,bubble));
	}
	float highlight = rim*0.21+glint*0.52+foam*(1.0-smoothstep(0.04,0.1,aa));
	vec3 stain = mix(vec3(0.025,0.008,0.009),vec3(0.068,0.028,0.018),film);
	vec3 color = mix(stain,vec3(0.74,0.84,0.86),min(1.0,highlight));
	ALBEDO = OUTPUT_IS_SRGB ? pow(color,vec3(1.0/2.2)) : color;
	ALPHA = min(1.0,contact+rim*0.27+glint*0.29+shade*0.19+foam*0.53)*(1.0-residue);
}
