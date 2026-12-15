shader_type spatial;
render_mode unshaded, cull_disabled;

instance uniform float grip_age = 0.0;
instance uniform float pressure = 0.0;
instance uniform float compression = 0.0;
instance uniform float wide_grip = 0.0;
instance uniform vec3 left_lobe = vec3(0.0);
instance uniform vec3 right_lobe = vec3(0.0);
uniform vec4 legs[8]; // fold, seal, push, peel
uniform vec3 jaw; // gape, windup, snap
uniform float activity = 1.0;
varying vec3 skin_position;
varying float tooth;
varying float sucker;

mat2 turn(float a) {
	return mat2(vec2(cos(a),sin(a)),vec2(-sin(a),cos(a)));
}

#include "canopy_tissue.gdshaderinc"

void vertex() {
	skin_position = VERTEX;
	float tag = UV.y;
	float flank = sign(VERTEX.x);
	float tension = jaw.y - jaw.z;
	float pad = 0.0;
	float brace = smoothstep(0.27,1.58,abs(VERTEX.x));
	float radius = length((VERTEX.xy-vec2(0,0.05))/vec2(1.0,1.65));
	tooth = 0.0;
	sucker = 0.0;
	if (tag < 0.41) {
		// One continuous coordinate from the mantle to the pad, with a
		// short overlap between the two bends instead of rigid joints.
		float row = floor(tag*10.0);
		float u = clamp((tag-0.10*row-0.01)/0.08,0.0,1.0);
		vec4 pose = legs[clamp(int(row)+(flank>0.0?4:0),0,7)];
		float shoulder = smoothstep(0.0,0.28,u);
		float wrist = smoothstep(0.27,0.58,u);
		pad = mix(smoothstep(0.075,0.755,u),smoothstep(0.35,0.744,u),0.32);
		sucker = smoothstep(0.71,0.97,u);
		vec2 elbow = vec2(flank*(1.08+0.027*row),0.06);
		vec2 root = vec2(flank*0.75,0.0);
		mat2 bend = turn(flank * wrist * (pose.x*1.54 - pose.w*1.23));
		mat2 fold = turn(-flank * shoulder * (pose.x*1.36 + pose.w*0.73));
		// The model is sculpted in its sealed position, with every bent
		// cross-section normal to its own tendon. Lift it to fold the limb.
		VERTEX.z -= pad*0.37*(1.0-pose.y*(1.0-pose.w));
		VERTEX.xz = elbow + bend*(VERTEX.xz-elbow);
		VERTEX.xz = root + fold*(VERTEX.xz-root);
		NORMAL.xz = fold*bend*NORMAL.xz;
		float load = sin(PI*clamp(u/0.77,0.0,1.0));
		VERTEX += load*load*pose.z*vec3(-flank*0.071,0.128,-0.123);
		VERTEX.y += shoulder*(1.5-row)*(pose.x*0.22+pose.w*0.31);
		brace = mix(brace,1.0,pad);
	} else if (tag > 0.56 && tag < 0.76) {
		float section = smoothstep(0.60,0.74,tag);
		float wave = sin(grip_age*4.8 - 4.1*section);
		float flick = activity*(0.18*wave + 0.39*compression + 0.14*tension);
		mat2 curl = turn(smoothstep(0.60,0.66,tag)*wide_grip*0.69+section*flick);
		vec2 pivot = vec2(0.0,-1.08);
		VERTEX.xy = pivot + curl*(VERTEX.xy-pivot);
		VERTEX.z += section*(0.22+0.094*wave*activity);
		NORMAL.xy = curl*NORMAL.xy;
	} else if (tag > 0.77) {
		tooth = clamp((tag-0.8)/0.17,0.0,1.0);
	}
	// The contraction propagates through the lip, flanks and arm roots.
	// Every displacement depends on rest position across the shared edges.
	float wave = sin(grip_age*4.8-radius*8.0+skin_position.y*1.9);
	float free_skin = 1.0-pad;
	float oral = (1.0-smoothstep(0.23,0.49,radius))*smoothstep(0.05,0.21,VERTEX.z);
	float gape = oral*(0.34*jaw.x+0.22*tension+0.079*wave*activity-0.13);
	mat2 twist = turn(gape*0.63);
	VERTEX.xy = vec2(0,0.05) + twist*(VERTEX.xy-vec2(0,0.05))*vec2(1.0+gape,1.0+0.54*gape);
	NORMAL.xy = twist*NORMAL.xy;
	VERTEX.z -= 0.13*gape;
	float skirt = smoothstep(0.45,1.08,-skin_position.y)*(1.0-smoothstep(0.34,0.84,abs(skin_position.x)));
	vec3 motion = mix(left_lobe,right_lobe,smoothstep(-0.22,0.22,skin_position.x));
	VERTEX += skirt*vec3(motion.x, motion.y*(skin_position.y+0.46), motion.z);
	float flex = free_skin*(0.033*wave*activity+0.058*tension);
	VERTEX.xy *= 1.0+flex;
	VERTEX.z += flex*0.65;
	float impact = free_skin*compression;
	VERTEX.z += (0.49-VERTEX.z)*0.39*impact;
	VERTEX.xy *= 1.0+0.17*impact;
	NORMAL.z *= (1.0+0.17*impact)/(1.0-0.39*impact);
	NORMAL = normalize(NORMAL);
	VERTEX.z = mix(VERTEX.z,min(VERTEX.z,0.49),pressure);
	VERTEX.xy += wide_grip*brace*vec2(0.345,0.36);
}

void fragment() {
	vec3 p = skin_position;
	vec2 axis = (p.xy-vec2(0,0.05))/vec2(1.0,1.65);
	float angle = atan(axis.y,axis.x+0.00001);
	float r = length(axis);
	float mottle = tissue(p*5.2);
	float flow = tissue(p*vec3(5.0,11.5,7.0)+mottle);
	float capillary = tissue(p*vec3(12,18,15)+flow*2.0);
	float grain = tissue(p*97.0+flow);
	float detail = 1.0-smoothstep(0.006,0.025,length(fwidth(p)));
	float vein = 1.0-smoothstep(0.007,0.053,abs(capillary-0.51));
	float pleat = 0.5+0.5*sin(32.0*angle+9.0*r+flow*4.4);
	float ridge = pow(pleat,5.0)*smoothstep(0.09,0.29,r);
	float underside = smoothstep(-0.075,0.31,p.z);
	float mouth = (1.0-smoothstep(0.24,0.49,r))*underside;
	float tooth_tip = smoothstep(0.12,0.89,tooth);
	float throat = smoothstep(0.084,0.34,r);
	float rim = sin(sucker*PI);

	// Baked occlusion at the arm roots and palate. A pressure wave drains
	// colour from the stretched membranes, leaving darker branching vessels.
	float occlusion = clamp(2.73*COLOR.r,0.42,1.0);
	float pulse = pow(0.5+0.5*cos(grip_age*4.8-r*8.0+p.y*1.9),3.0);
	float blood = smoothstep(0.16,0.55,r)*(0.29+0.71*flow);
	vec3 skin = mix(vec3(0.025,0.017,0.033),vec3(0.248,0.076,0.066),mottle);
	skin = mix(skin,vec3(0.29,0.098,0.064),0.49*underside);
	skin *= 0.73+0.51*flow+0.29*(grain-0.5)*detail+0.139*ridge;
	skin *= mix(vec3(1.0),vec3(0.47,0.27,0.46),blood*vein*(0.26+pulse*0.47));
	skin.r += blood*(0.038*pulse+0.035*jaw.y);
	skin = mix(skin,vec3(0.376,0.143,0.086),0.71*rim);
	skin *= 1.0-0.67*smoothstep(0.69,0.98,sucker);
	vec3 lining = mix(vec3(0.008,0.0009,0.002),vec3(0.338,0.048,0.049),throat);
	skin = mix(skin,lining*(0.55+0.52*flow+0.18*pleat),mouth);
	skin = mix(skin,vec3(0.73,0.487,0.268)*(0.54+flow*0.61+0.25*tooth_tip),tooth_tip);

	// Deformation changes the facet normal at the glass. Blend it into the
	// smoother mantle, then add microscopic pores and raised wet folds.
	vec3 n = normalize(NORMAL);
	if (dot(n,VIEW)<0.0) { n = -n; }
	vec3 facet = cross(dFdx(VERTEX),dFdy(VERTEX));
	facet *= inversesqrt(max(dot(facet,facet),1e-18));
	n = normalize(mix(n,dot(facet,VIEW)<0.0 ? -facet : facet,0.29+0.41*rim));
	float relief = 0.0028*flow+0.00086*ridge+(0.0012*grain+0.00045*vein)*detail;
	n = skin_normal(VERTEX, n, relief*0.35);
	vec3 key = normalize(vec3(-0.48,0.69,0.61));
	vec3 reflection = reflect(-VIEW,n);
	float strip = exp(-28.0*abs(reflection.y-0.51+reflection.x*0.22))*smoothstep(-0.4,0.28,reflection.z);
	float edge = pow(1.0-clamp(dot(n,VIEW),0.0,1.0),3.7);
	float film = min(1.0,0.26*flow+0.18*underside+0.34*mouth+0.49*rim+0.43*tooth_tip);
	float wet = pow(max(0.0,dot(n,normalize(key+VIEW))),mix(29.0,87.0,film));
	vec3 color = skin*(0.28+0.94*max(0.0,dot(n,key)));
	float scatter = pow(max(0.0,dot(n,normalize(vec3(0.82,-0.42,0.33)))),3.0);
	color += skin*vec3(0.95,0.37,0.24)*scatter*(1.0-0.69*mouth);
	vec3 highlight = vec3(0.91,0.84,0.76)*wet*0.45+vec3(0.56,0.74,0.79)*(strip*0.22+edge*0.19);
	color += highlight*(0.22+film)*smoothstep(0.073,0.31,r);
	color *= occlusion;
	ALBEDO = OUTPUT_IS_SRGB ? pow(color,vec3(1.0/2.2)) : color;
}
