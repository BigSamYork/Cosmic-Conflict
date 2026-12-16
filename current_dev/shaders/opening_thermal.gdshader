shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled;

// Relative radiance for the Cryo feed. Warm fabric retains detail within the
// range between cold equipment and the brighter surfaces of the attendants.
uniform float occupancy = 0.0;

void fragment() {
	vec3 n = normalize(NORMAL);
	float facing = abs(dot(n, VIEW));
	float warmth = max(0.0, COLOR.r - COLOR.b);
	float radiant = dot(COLOR.rgb, vec3(0.30, 0.56, 0.14));
	float heat = 0.109 + radiant * 0.152 + 0.057 * facing;
	heat += warmth * 0.82 * min(1.0, occupancy);
	heat += max(occupancy - 1.0, 0.0) * (0.346 + 0.23 * radiant);
	heat += 0.046 * n.y + 0.065 * n.x;
	heat *= 0.86 + 0.14 * smoothstep(0.02, 0.73, facing);
	heat -= min(0.081, length(VERTEX) * 0.0021);
	vec3 infrared = mix(vec3(0.003, 0.008, 0.018), vec3(0.031, 0.058, 0.095), smoothstep(0.034, 0.24, heat));
	infrared = mix(infrared, vec3(0.194, 0.121, 0.15), smoothstep(0.17, 0.43, heat));
	infrared = mix(infrared, vec3(0.802, 0.32, 0.093), smoothstep(0.35, 0.72, heat));
	infrared = mix(infrared, vec3(1.0, 0.861, 0.569), smoothstep(0.63, 0.94, heat));
	float grain = fract(52.982 * fract(dot(FRAGCOORD.xy, vec2(0.06711, 0.00583))));
	infrared *= 0.958 + 0.084 * grain;
	ALBEDO = OUTPUT_IS_SRGB ? pow(infrared, vec3(0.4545)) : infrared;
}
