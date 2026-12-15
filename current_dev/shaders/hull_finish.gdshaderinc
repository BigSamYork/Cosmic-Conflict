global uniform vec3 sector_ambient;
global uniform float graphics_tier;
render_mode ambient_light_disabled, diffuse_lambert, cull_disabled;

// A broad key and cool reflected light hold the armor's shape in space.
// Real work lights, headlamps and combat flashes add local highlights.
varying vec3 hull_normal;
varying vec3 model_normal;
varying vec3 local_position;
varying vec3 mesh_position;

uniform float pulse_strength : hint_range(0.0, 2.0) = 1.0;
uniform sampler2D hull_grime_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D hull_scars_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D hull_detail_tex : repeat_enable, filter_linear_mipmap;

float surface_grain(vec3 p) {
    vec3 cell = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float base = dot(cell, vec3(1.0, 57.0, 113.0));
    vec4 corners = base + vec4(0.0, 57.0, 113.0, 170.0);
    vec4 values = mix(fract(sin(corners) * 4375.54), fract(sin(corners + 1.0) * 4375.54), f.x);
    return mix(mix(values.x, values.y, f.y), mix(values.z, values.w, f.y), f.z);
}

// Project onto Astra's expanded banks of overhead work lights in station space.
// Strips run across the grand concourse and repair slips without a reflection pass.
vec3 deck_reflection(vec3 p, vec3 ray, float polish) {
    float travel = (42.0 - p.y) / max(ray.y, 0.01);
    vec2 ceiling = p.xz + travel * ray.xz;
    float across = min(min(abs(abs(ceiling.x) - 26.0), abs(abs(ceiling.x) - 52.0)), abs(abs(ceiling.x) - 74.0));
    float along = abs(mod(ceiling.y, 20.0) - 10.0);
    float blur = mix(0.095, 0.025, polish) * travel;
    float strip = (1.0 - smoothstep(0.3, 1.1 + blur, across)) *
        (1.0 - smoothstep(4.2, 5.2 + blur, along));
    float inside = 1.0 - smoothstep(140.0, 195.0, abs(ceiling.y - 25.0));
    vec3 lamp = ceiling.x < 0.0 ? vec3(0.42, 0.78, 1.0) : vec3(1.0, 0.63, 0.31);
    return lamp * strip * inside * smoothstep(0.02, 0.22, ray.y) * (0.62 / (1.0 + blur));
}

vec4 triplanar_sample(sampler2D tex, vec3 pos, vec3 weights, float scale, vec2 shift) {
    // Align texture Y with ship fore-aft axis (local Z) so oil and soot streak aft.
    vec4 sx = texture(tex, pos.yz * scale + shift);
    vec4 sy = texture(tex, pos.xz * scale + shift * 1.37);
    vec4 sz = texture(tex, pos.xy * scale - shift * 0.73);
    return sx * weights.x + sy * weights.y + sz * weights.z;
}

void vertex() {
    hull_normal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
    model_normal = NORMAL;
    local_position = VERTEX * abs(hull_detail_transform.w) + hull_detail_transform.xyz;
    mesh_position = VERTEX;
    if (living_shell) {
        float breath = sin(TIME * 1.65 + VERTEX.y * 2.0 + float(INSTANCE_ID));
        VERTEX.xz *= 1.0 + 0.018 * breath * pulse_strength;
    }
}

void fragment() {
    vec3 n = normalize(hull_normal) * (FRONT_FACING ? 1.0 : -1.0);
    vec3 eye = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
    vec3 key = vec3(-0.46, 0.81, 0.36);
    float facing = clamp(dot(n, eye), 0.0, 1.0);
    float rim = pow(1.0 - facing, 3.0);
    float finish = UV.x;
    // The open wound and its inner ribs are part of the same collision mesh as
    // the carapace. The intact hull panels cover them until the interlock fails.
    if (finish > 0.535 && finish < 0.625) {
        if (cardiac_sealed) { discard; }
        finish = 0.14;
    }
    float glass = 1.0 - smoothstep(0.01, 0.03, abs(finish - 0.44));
    float metal = smoothstep(0.19, 0.29, finish);
    float pixel = length(fwidth(local_position));
    float detail = 1.0 - smoothstep(0.025, 0.22, pixel);
    float polish = mix(0.47, 0.79, metal);
    float highlight = clamp(dot(n, normalize(eye + key)), 0.0, 1.0);
    vec3 reflect_dir = reflect(-eye, n);
    float sky_band = smoothstep(-0.12, 0.08, reflect_dir.y) * (1.0 - smoothstep(0.28, 0.57, reflect_dir.y));
    vec3 paint = COLOR.rgb;
    bool tissue = living_shell || chitin;
    if (tissue) {
        // The larger creatures need larger vascular structures. Filter the
        // dark capillaries when their spacing drops below a screen pixel.
        vec3 p = local_position * (chitin ? 0.22 : 1.0);
        float fleck = surface_grain(p * 6.5);
        float membrane = surface_grain(p * vec3(5.0, 1.6, 4.0) + 0.7 * fleck);
        float vein = 1.0 - smoothstep(0.012, 0.072, abs(membrane - 0.48));
        float resolved = 1.0 - smoothstep(0.15, 0.9, pixel * (chitin ? 1.0 : 4.5));
        paint *= mix(vec3(0.92), (0.68 + 0.54 * fleck) * mix(vec3(1.0), vec3(0.64, 0.24, 0.32), vein), resolved);
        polish = mix(0.80, 0.52 + 0.46 * membrane, resolved);
    } else if (finish > 0.11 && finish < 0.4 && detail > 0.0) {
        // Abrasion follows the alloy's rolling direction. Painted panels
        // keep a softer highlight than exposed steel and copper.
        float brushed = surface_grain(local_position * vec3(2.4, 16.0, 5.3)) - 0.5;
        polish += brushed * detail * 0.42;
        paint *= 1.0 + brushed * detail * 0.13;
    }
    if (finish > 0.8 && nav_tint.a > 0.0) {
        paint = nav_tint.rgb * 1.85;
    }
    bool pristine_hull = hull_detail_transform.w < 0.0;
    if (weathered && !pristine_hull && !tissue && finish < 0.40) {
        float deposit = surface_grain(local_position * vec3(2.6, 0.68, 2.6));
        float coarse = surface_grain(local_position * 0.75);
        polish *= 1.0 - 0.50 * deposit;
        paint *= 0.77 + 0.42 * coarse;
        paint *= mix(1.0, 0.75 + 0.40 * deposit, detail);
    }
    // High Graphics Tier: GIMP 3.2.8 1024x1024 sleek spacecraft aztec armor plating, recessed panel seams,
    // inspection hatches & pre-baked analytical triplanar bevel normals (zero dFdx/dFdy artifacts!).
    float scar_crater_glow = 0.0;
    float scar_rim_boost = 0.0;
    float hull_seam_ao = 0.0;
    float hi_bevel_glint = 0.0;
    vec3 hi_bevel_model = vec3(0.0);
    if (graphics_tier > 1.5 && !tissue && finish < 0.69 && glass < 0.5) {
        vec3 tw_hi = pow(abs(normalize(model_normal)), vec3(4.0));
        tw_hi /= max(tw_hi.x + tw_hi.y + tw_hi.z, 0.0001);
        float mesh_px = length(fwidth(mesh_position));
        float hi_fade = 1.0 - smoothstep(0.06, 0.72, mesh_px);
        float p_scale = terminal ? 0.028 : (battle_scarred ? 0.19 : 0.16);

        vec4 sx_d = texture(hull_detail_tex, mesh_position.yz * p_scale + vec2(0.07, 0.19));
        vec4 sy_d = texture(hull_detail_tex, mesh_position.xz * p_scale + vec2(0.096, 0.26));
        vec4 sz_d = texture(hull_detail_tex, mesh_position.xy * p_scale - vec2(0.051, 0.139));
        vec4 hd = sx_d * tw_hi.x + sy_d * tw_hi.y + sz_d * tw_hi.z;

        hull_seam_ao = clamp((1.0 - hd.r) * hi_fade, 0.0, 1.0);
        float aztec = (hd.g - 0.50) * hi_fade;

        // Shuttle-style ceramic thermal-protection tile grid on ceramic hull noses & heat shields
        if (!terminal && abs(finish - 0.12) < 0.025) {
            vec2 tps_uv = abs(fract(mesh_position.xz * 3.4 + mesh_position.y * 1.7) - 0.5);
            float tps_seam = (1.0 - smoothstep(0.40, 0.48, max(tps_uv.x, tps_uv.y))) * hi_fade;
            hull_seam_ao = max(hull_seam_ao, tps_seam * 0.85);
        }

        float seam_str = terminal ? 0.16 : (battle_scarred ? 0.50 : 0.34);
        float aztec_str = terminal ? 0.10 : (battle_scarred ? 0.36 : 0.22);
        paint *= 1.0 - seam_str * hull_seam_ao;
        paint *= 1.0 + aztec * aztec_str;
        polish = clamp(polish * (1.0 - 0.48 * hull_seam_ao) + aztec * (battle_scarred ? 0.36 : 0.24), 0.06, 0.96);

        // Reconstruct smooth 3D model-space bevel normal from pre-baked (B=nu, A=nv) triplanar slopes
        vec2 bx = (sx_d.ba - 0.5) * 2.0;
        vec2 by = (sy_d.ba - 0.5) * 2.0;
        vec2 bz = (sz_d.ba - 0.5) * 2.0;
        vec3 raw_bevel = (
            vec3(0.0, bx.x, bx.y) * tw_hi.x +
            vec3(by.x, 0.0, by.y) * tw_hi.y +
            vec3(bz.x, bz.y, 0.0) * tw_hi.z
        );
        hi_bevel_glint = clamp(length(raw_bevel) * 1.35, 0.0, 1.0) * hi_fade * (terminal ? 0.0 : (battle_scarred ? 1.0 : 0.45));
        hi_bevel_model = raw_bevel * hi_fade * (terminal ? 0.14 : (battle_scarred ? 0.50 : 0.32));
    }
    // GIMP 3.2.8 hull dirt, hydraulic grease streaks, chipped paint & scorched blaster scars
    // on battle-worn mechanical ships (skipped when pristine_hull is enabled).
    if (graphics_tier > 0.5 && !pristine_hull && !tissue && finish < 0.69 && glass < 0.5) {
        vec3 tw = pow(abs(normalize(model_normal)), vec3(4.0));
        tw /= max(tw.x + tw.y + tw.z, 0.0001);
        float g_scale = terminal ? 0.026 : 0.165;
        vec4 grime = triplanar_sample(hull_grime_tex, local_position, tw, g_scale, vec2(0.13, 0.29));
        vec4 grime_macro = triplanar_sample(hull_grime_tex, local_position, tw, g_scale * 0.29, vec2(0.61, 0.47));
        float detail_fade = 1.0 - smoothstep(0.08, 0.85, pixel);

        // Carbon soot & panel dirt (heavier in frame seams and High-tier armor plate grooves)
        float seam_bias = (finish < 0.19 ? 1.32 : 1.0) + hull_seam_ao * 0.40;
        float soot = clamp((grime.r * 0.62 + grime_macro.r * 0.52 - 0.22) * seam_bias, 0.0, 1.0);
        float oil_streak = smoothstep(0.42, 0.78, grime.g) * detail_fade;
        float warm_rust = smoothstep(0.50, 0.84, grime.a);

        paint *= 1.0 - 0.38 * soot - 0.30 * oil_streak;
        paint = mix(paint, paint * vec3(0.72, 0.58, 0.46) + vec3(0.028, 0.018, 0.010), warm_rust * soot * 0.50);
        polish *= 1.0 - 0.45 * soot + 0.18 * oil_streak;

        // Chipped paint & micrometeorite bare-alloy scuffs along hull edges
        float edge_wear = smoothstep(0.58, 0.86, grime.b) * detail_fade * (0.35 + 0.65 * rim);
        paint = mix(paint, vec3(0.54, 0.60, 0.66), edge_wear * 0.40);
        polish = clamp(polish + edge_wear * 0.26, 0.05, 0.96);

        // Scorched blaster impacts & plasma burn grazes on ship exteriors (excluded on indoor cranes/scenery)
        if (!terminal && battle_scarred && finish < 0.40) {
            // Break symmetry between port and starboard hull halves
            vec2 side_shift = local_position.x < 0.0 ? vec2(0.37, 0.19) : vec2(0.81, 0.63);
            vec4 scars_a = triplanar_sample(hull_scars_tex, local_position, tw, 0.115, side_shift);
            vec4 scars_b = triplanar_sample(hull_scars_tex, local_position * 0.53 + vec3(3.7, -2.1, 5.3), tw, 0.085, side_shift.yx);
            vec4 scars = max(scars_a, scars_b * 0.92) * mix(0.45, 1.0, detail_fade);

            float pit = scars.r;
            float spall_rim = scars.g;
            float blast_soot = scars.b;
            float heat_halo = smoothstep(0.08, 0.65, scars.a);

            // Trailing carbon blast plume & scorched oxidation ring
            paint *= 1.0 - 0.72 * blast_soot;
            vec3 temper_tint = mix(vec3(0.44, 0.26, 0.12), vec3(0.22, 0.28, 0.48), grime.a);
            paint = mix(paint, paint * temper_tint * 2.2, heat_halo * 0.52);
            // Bright spalled bare-metal crater rim + radial splash rays
            paint = mix(paint, vec3(0.68, 0.74, 0.81), spall_rim * 0.76);
            // Deep blackened vaporized blaster pit
            paint = mix(paint, vec3(0.014, 0.012, 0.015), smoothstep(0.15, 0.65, pit));
            polish = mix(polish, 0.85, spall_rim * 0.65);
            polish *= 1.0 - 0.75 * max(blast_soot, pit);
            scar_rim_boost = spall_rim * detail_fade;
            scar_crater_glow = smoothstep(0.48, 0.92, pit) * detail_fade;
        }
    }
    if (graphics_tier > 1.5 && finish < 0.69 && glass < 0.5) {
        n = normalize(n + MODEL_NORMAL_MATRIX * hi_bevel_model);
        NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
        facing = clamp(dot(n, eye), 0.0, 1.0);
        rim = pow(1.0 - facing, 3.0);
        highlight = clamp(dot(n, normalize(eye + key)), 0.0, 1.0);
        reflect_dir = reflect(-eye, n);
        sky_band = smoothstep(-0.12, 0.08, reflect_dir.y) * (1.0 - smoothstep(0.28, 0.57, reflect_dir.y));
    }
    // glTF COLOR_0 is linear. Compatibility writes its unshaded result to sRGB.
    float shine = pow(highlight, mix(14.0, 112.0, polish * polish));
    vec3 color = paint * (0.30 + 0.80 * max(0.0, dot(n, key)) + 0.14 * max(n.y, 0.0));
    vec3 reflected = mix(vec3(0.66, 0.82, 0.97), vec3(0.43) + paint, metal * (1.0 - glass));
    color += reflected * (shine * (0.08 + 0.51 * polish) + rim * (0.018 + 0.065 * polish));
    // A narrow cold source behind the ship catches only the clearcoat.
    float edge = clamp(dot(reflect_dir, vec3(0.62, 0.31, -0.72)), 0.0, 1.0);
    color += vec3(0.28, 0.69, 1.0) * pow(edge, 54.0) * polish * (0.19 + rim);
    color += sky_band * paint * metal * 0.19;
    color += vec3(0.55, 0.68, 0.82) * scar_rim_boost * (0.22 + 0.48 * highlight);
    color += vec3(0.62, 0.76, 0.90) * hi_bevel_glint * (0.04 + 0.16 * pow(highlight, 8.0));
    color += vec3(0.72, 0.20, 0.03) * scar_crater_glow * 0.28;
    if (glass > 0.0 && !tissue) {
        float horizon = 1.0 - smoothstep(0.0, 0.045, abs(reflect_dir.y - 0.065));
        float fresnel = 0.26 + 0.74 * rim;
        color *= 0.74;
        color += fresnel * (sky_band * vec3(0.14, 0.52, 0.76) +
            horizon * vec3(0.53, 0.86, 1.0) + vec3(0.06, 0.13, 0.22));
        if (graphics_tier > 1.5) {
            // High tier: dichroic gold-cyan aerospace canopy coating & crisp starlight specular!
            float sun_glint = pow(clamp(dot(reflect_dir, normalize(vec3(-0.44, 0.35, -1.0))), 0.0, 1.0), 96.0);
            vec3 dichroic = mix(vec3(0.20, 0.78, 1.0), vec3(1.0, 0.76, 0.38), pow(1.0 - facing, 2.0));
            color += dichroic * fresnel * 0.28 + vec3(1.0, 0.95, 0.86) * sun_glint * 1.35;
        }
    } else if (tissue) {
        float wet = pow(highlight, 171.0) + 0.14 * sky_band * rim;
        color += vec3(0.86, 0.95, 0.82) * wet * polish + vec3(0.092, 0.013, 0.008) * rim;
    } else if (graphics_tier > 1.5 && finish < 0.69) {
        // High tier: aerospace dual-lobe clearcoat & procedural sky/nebula environment reflection!
        float clearcoat_fresnel = 0.04 + 0.96 * pow(1.0 - facing, 4.5);
        float nebula_ref = 0.5 + 0.5 * sin(reflect_dir.x * 5.2 + reflect_dir.z * 3.7) * cos(reflect_dir.y * 6.4);
        vec3 env_sky = mix(vec3(0.05, 0.10, 0.18), vec3(0.32, 0.58, 0.82), clamp(reflect_dir.y * 0.5 + 0.5, 0.0, 1.0));
        env_sky += vec3(0.26, 0.14, 0.34) * nebula_ref * smoothstep(-0.2, 0.5, reflect_dir.y);
        float coat_spec = pow(highlight, 190.0) * (0.35 + 0.65 * polish);
        color += env_sky * clearcoat_fresnel * polish * (0.28 + 0.35 * metal) + vec3(0.88, 0.95, 1.0) * coat_spec * 0.55;
        color += vec3(1.0, 0.34, 0.06) * scar_crater_glow * 0.42;
    }
    // Lubricant gathers in frame recesses and on bare steel. Local coordinates
    // keep leaks attached to moving turrets, parked ships and station equipment.
    bool frame = abs(finish - 0.18) < 0.008;
    if (graphics_tier > 0.5 && !tissue && (frame || abs(finish - 0.29) < 0.008)) {
        float residue = surface_grain(local_position * vec3(1.3, 0.27, 1.3));
        float grains = surface_grain(local_position * 0.38);
        float film = smoothstep(0.59, 0.74, residue * 0.66 + grains * 0.34);
        vec3 interference = 0.5 + 0.5 * cos(6.283 * (residue * 1.9 + facing * 0.46 + vec3(0.07, 0.40, 0.73)));
        color = mix(color, color * 0.52 + (interference * 0.074 + vec3(0.011)) * (0.25 + rim + 0.6 * sky_band) + shine * 0.31, film);
    }
    if (terminal && finish < 0.69 && abs(local_position.x) < 92.0 &&
            local_position.y < 44.0 && local_position.y > -28.5) {
        float inside = 1.0 - smoothstep(135.0, 195.0, abs(local_position.z - 25.0));
        // Darker baseline shadow in the cavernous interior so OmniLight3D point lights carve rich pools of light
        color *= mix(vec3(1.0), vec3(0.28, 0.35, 0.43), inside);
        if (graphics_tier > 0.5) {
            vec3 ray = transpose(mat3(MODEL_MATRIX)) * reflect_dir;
            if (local_position.y < 8.0 && ray.y > 0.02) {
                float ref_boost = graphics_tier > 1.5 ? 0.78 : 0.45;
                color += deck_reflection(local_position, ray, polish) * (ref_boost + rim);
                if (graphics_tier > 1.5) {
                    // High tier: polished hangar floor also reflects emerald/cyan runway guide strips!
                    float r_strip = 1.0 - smoothstep(0.6, 3.8, abs(abs(local_position.x) - 12.5));
                    color += vec3(0.22, 0.85, 0.68) * r_strip * inside * (0.18 + 0.35 * rim);
                }
            }
        }
    }
    if (finish > 0.69 && finish < 0.78) {
        if (parked) {
            discard;
        }
        float tail = clamp(UV.y, 0.0, 1.0);
        float flow = TIME * pulse_strength;
        float cells = 0.5 + 0.5 * cos(tail * (21.0 + tail * 6.0) - flow * 6.0);
        float shock = cells * cells * cells * (1.0 - tail);
        vec3 plasma = mix(vec3(0.09, 0.32, 0.80), paint, (1.0 - tail) * 0.9);
        color = plasma * (0.38 + cells * 0.5 + 0.43 * rim);
        color += vec3(0.77, 0.88, 1.0) * (1.65 * pow(1.0 - tail, 3.0) + 0.92 * shock);
        if (graphics_tier > 1.5) {
            float mach = pow(0.5 + 0.5 * sin(tail * 42.0 - flow * 14.0), 5.0) * (1.0 - tail);
            color += vec3(0.62, 0.52, 1.0) * mach * 1.15 + vec3(0.85, 0.96, 1.0) * pow(1.0 - tail, 5.0) * 0.85;
        }
    } else if (finish > 0.8) {
        float phase = local_position.x * 1.7 + local_position.z * 0.8;
        float pulse = sin(TIME * 3.4 + phase) * 0.09;
        if (finish > 0.9) {
            pulse = -0.38 + 0.6 * smoothstep(0.76, 0.97, sin(TIME * 2.7 + phase * 0.1));
        }
        color = paint * (1.45 + pulse * pulse_strength);
    }
    if (finish < 0.69) { color *= sector_ambient; }
    // The collapsed cloak vents from the spine towards both wing tips.
    // Keep this on the solid hull so the silhouette and hit marks agree.
    if (unveil.x > 0.0) {
        vec3 p = local_position / unveil.y;
        float wave = abs(p.x) + 0.035 * sin(14.0 * p.z + 7.0 * p.y) - 1.2 * (1.0 - unveil.x);
        color += vec3(1.0, 0.082, 0.023) * unveil.x * (0.44 * rim + exp(-8.0 * abs(wave)));
        color += vec3(0.64, 0.81, 0.98) * unveil.x * (1.0 - smoothstep(0.0, 0.041, abs(wave)));
    }
    EMISSION = OUTPUT_IS_SRGB ? pow(max(color, vec3(0.0)), vec3(1.0 / 2.2)) : color;
    ALBEDO = paint;
    ROUGHNESS = mix(0.84 - 0.56 * polish, 0.21, glass);
    SPECULAR = finish < 0.69 ? 0.11 + 0.26 * polish : 0.0;
}
