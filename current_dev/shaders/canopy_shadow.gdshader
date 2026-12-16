shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
uniform float density = 0.0;
uniform vec4 palm;
uniform vec4 wrist;
uniform vec4 elbow;
uniform vec4 joints[20];
varying vec2 position_on_plane;

void vertex() {
	position_on_plane = VERTEX.xz;
}

float penumbra(vec2 p, vec4 a, vec4 b) {
	vec2 ab = b.xy-a.xy;
	float t = clamp(dot(p-a.xy,ab)/max(0.0001,dot(ab,ab)),0.0,1.0);
	vec4 point = mix(a,b,t);
	float gap = max(0.0,point.z-point.w);
	float blur = 0.53+min(8.9,gap*0.128);
	float range = length(p-point.xy)-point.w;
	float density_falloff = 1.0/(1.0+0.042*gap);
	return (1.0-smoothstep(-blur*0.47,blur*1.71,range))*density_falloff;
}

void fragment() {
	vec2 p = position_on_plane;
	float ink = max(penumbra(p,elbow,wrist),penumbra(p,palm,palm));
	for (int i=0; i<5; i++) {
		int k = i*4;
		ink = max(ink,penumbra(p,joints[k],joints[k+1]));
		ink = max(ink,penumbra(p,joints[k+1],joints[k+2]));
		ink = max(ink,penumbra(p,joints[k+2],joints[k+3]));
	}
	vec2 boundary = abs(UV*2.0-1.0);
	ALBEDO = vec3(0.004,0.007,0.006);
	ALPHA = ink*density*(1.0-smoothstep(0.77,1.0,max(boundary.x,boundary.y)));
}
