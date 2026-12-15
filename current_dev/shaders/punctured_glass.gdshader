shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
uniform float seed = 5.0;
instance uniform float opening = 1.0;
instance uniform float shard_time = 0.7;

float noise1(float x) { return fract(sin(x*31.173+seed)*4375.19); }
// Retain the displacement to the closest edge as well as its distance.
// Opposite faces of each split catch and extinguish the same reflection.
vec3 nearest_split(vec3 nearest, vec2 p, vec2 a, vec2 b, float depth) {
	vec2 v = b-a;
	float t = clamp(dot(p-a,v)/max(dot(v,v),0.0000001),0.0,1.0);
	vec2 d = p-a-v*t;
	if (dot(d,d)<dot(nearest.xy,nearest.xy)) {
		return vec3(d,depth*(1.0-0.21*t));
	}
	return nearest;
}

void fragment() {
	vec2 p = (UV-0.5)*2.0;
	float ang = atan(p.y,p.x+0.000001);
	float radial = length(p);
	float aa = max(fwidth(radial),0.002);
	float tooth = (ang+PI)*23.0/TAU + 0.271*sin(9.0*ang);
	float k0 = mod(floor(tooth),23.0);
	float k1 = mod(k0+1.0,23.0);
	float a0 = noise1(k0+17.0);
	float a1 = noise1(k1+17.0);
	float facet = mix(a0,a1,fract(tooth));
	float shelf = 0.237+0.027*sin(ang*3.0)+0.021*cos(ang*5.0+seed);
	float edge = radial - (shelf+0.057*facet);
	vec3 nearest = vec3(1.0,1.0,0.0);
	for (int i=0; i<9; i++) {
		float k = float(i);
		float theta = (k+0.93*noise1(k))*TAU/9.0;
		vec2 dir = vec2(cos(theta),sin(theta));
		vec2 perp = vec2(-dir.y,dir.x);
		float reach = noise1(k+27.0);
		vec2 a = dir*0.18;
		vec2 b = dir*(0.32+0.11*reach)+perp*(noise1(k+19.0)-0.5)*0.15;
		vec2 c = dir*(0.44+0.26*reach)+perp*(noise1(k+49.0)-0.5)*0.26;
		vec2 d = c + dir*(0.049+0.24*reach)+perp*(noise1(k+62.0)-0.5)*0.156;
		vec2 fork = b+(c-b)*0.51+perp*(noise1(k+65.0)-0.5)*0.38;
		nearest = nearest_split(nearest,p,a,b,0.91);
		nearest = nearest_split(nearest,p,b,c,0.76);
		nearest = nearest_split(nearest,p,c,d,0.45);
		nearest = nearest_split(nearest,p,b,fork,0.62);
	}
	float aperture = 1.0-smoothstep(opening-0.04,opening,radial);
	float rim = 1.0-smoothstep(0.002,0.009+aa,abs(edge));
	float thickness = 0.011+0.051*noise1(k0+53.0);
	float chip = smoothstep(-aa,aa,edge)*(1.0-smoothstep(thickness-aa,thickness+aa,edge));
	float flash = 0.04+0.79*abs(a1-a0);
	float fresh = 1.0-smoothstep(0.007,0.007+aa,abs(edge-thickness));
	float distance_to_split = length(nearest.xy);
	float light = clamp(0.38-dot(nearest.xy,vec2(0.69,0.72))/(aa+0.001),0.0,1.0);
	float crack = 1.0-smoothstep(0.001,0.007*nearest.z+aa,distance_to_split);
	crack *= nearest.z*smoothstep(-aa,aa,edge);
	vec3 cool = vec3(0.017,0.034,0.059);
	vec3 glint = vec3(0.77,0.906,1.0);
	float shine = max(light*crack,flash*(0.73*rim+0.41*fresh+0.27*chip));
	float opacity = (0.79*crack+0.39*rim+0.27*chip+0.15*fresh)*aperture;
	if (shard_time<0.7) {
		for (int i=0; i<7; i++) {
			float k = float(i);
			float spin = k*2.4 + shard_time*(2.0+noise1(k+2.0)*9.0);
			vec2 dir = vec2(cos(k*2.4+seed),sin(k*2.4+seed));
			vec2 q = p-dir*(0.23+shard_time*(0.4+noise1(k)))-vec2(0.0,1.25*shard_time*shard_time);
			vec2 chip_uv = mat2(vec2(cos(spin),sin(spin)),vec2(-sin(spin),cos(spin))) * q;
			float shard = max(abs(chip_uv.x)*(1.25+noise1(k+7.0))+chip_uv.y*0.45-0.026,-chip_uv.y-0.032);
			float area = (1.0-smoothstep(0.0,aa,shard))*(1.0-smoothstep(0.32,0.70,shard_time));
			opacity = max(opacity,area*0.86);
			shine = max(shine,area*(0.57+0.43*cos(spin)));
		}
	}
	if (opacity<0.015) { discard; }
	vec3 color = mix(cool,glint,min(1.0,shine));
	ALBEDO = OUTPUT_IS_SRGB ? pow(color,vec3(1.0/2.2)) : color;
	ALPHA = min(opacity,0.94);
}
