# Planets and atmosphere

[Back to the checklist](../ART_REVIEW.md#planets-and-atmosphere) · 94 / 94 completed

Orbital views, approach, six surface environments, water, weather, terrain and natural hazards.

**Starting frames**

[Arrival](views/before-world-arrival.jpg) · [Flight](views/before-world-flight.jpg) · [Frames 01](views/before-world-frames-01.jpg) · [Frames 02](views/before-world-frames-02.jpg)

**Revised frames**

[Banked](views/after-world-banked.jpg) · [Clouds](views/after-world-clouds.jpg) · [Descent](views/after-world-descent.jpg) · [Glacier](views/after-world-glacier.jpg) · [Glare](views/after-world-glare.jpg) · [Handoff Inner](views/after-world-handoff-inner.jpg) · [Handoff Outer](views/after-world-handoff-outer.jpg) · [Haze](views/after-world-haze.jpg) · [Horizon](views/after-world-horizon.jpg) · [Lightning](views/after-world-lightning.jpg) · [Mist](views/after-world-mist.jpg) · [Ocean](views/after-world-ocean.jpg) · [Orbit](views/after-world-orbit.jpg) · [Precipitation](views/after-world-precipitation.jpg) · [Reflections](views/after-world-reflections.jpg) · [Sand](views/after-world-sand.jpg) · [Satellites](views/after-world-satellites.jpg) · [Seating](views/after-world-seating.jpg) · [Shadows](views/after-world-shadows.jpg) · [Skyline](views/after-world-skyline.jpg) · [Viaduct](views/after-world-viaduct.jpg) · [Visibility](views/after-world-visibility.jpg)

## Implementation and checks

- The orbit study pairs each incoming world with the same camera, lighting phase and atmospheric reveal in v1.0.23. The horizon study compares Godot Mobile and Compatibility at a second camera position.
- The weather field uses three packed channels. Terrain, high cloud and a moving lower deck use separate projections. The same daylight direction drives specular glints, twilight and the thinner outer shell.
- The combined Xylo-to-Thalassa arrival exposed a Compatibility shader buffer limit. Sharing static hull finishes and moving the animated emitter settings off the instance buffer reduced Xylo’s count from 152 to 8 in the transition fixture. The test uses both sectors consecutively without restarting the process.
- [Ocean checks](../../current_dev/tests/test_expansion.gd) compare the moving waterline at the rigid supports to the wave surface. Across 2,048 samples the height varied from −1.92 to 1.99 m, with at most 0.74 m lateral movement. At 96 points on each renderer the sampled GPU displacement agreed with the CPU to within 3 mm.
- [Thermal hazard checks](../../current_dev/tests/test_thermal_hazards.gd) follow the terrain at the eight Ignis vents. Warning edges sit 3.7–5.2 cm above the sampled surface, with a raised crater lip and the outer apron buried into the ground.
- Frost, corrosive spray and spore eruptions were checked through their warning and discharge phases. The railcar now tips onto measured wheel and sill vertices. [Frontier tests](../../current_dev/tests/test_frontier_hazard.gd) cover contact on slopes and reduced particle counts.
- The falling-ice and keystone warnings follow the actual overhead shape. [Release checks](../../current_dev/tests/test_release_polish.gd) cover destruction and landing across 16 sloped sites. Shoe dust follows the measured distance to the terrain.
- For each of the six skies we turned through a full circle in orbit and again below the clouds on both renderers. After 48 steps, the largest mean channel difference from the first view, sampled at 64 × 36, was 0.000006 or less on a scale of zero to one. [Sky tests](../../current_dev/tests/test_planet_arrival_render.gd) check solar diameter, occlusion and the shadow across Cryo’s ring.
- Transit streaks follow a seeded 3D star field. The camera looks along the travel axis, with less exposure around the reticle. Two layers of plasma drift over the edges of the glass and fade as the air cools.
- The sea compares the same low and high views before and after replacing the foam, mineral field and reflection filter. At the final descent handoff 1 of 41,616 pixels on Mobile and none on Compatibility exceeded a combined RGB difference of 0.025 in the isolated Low water test.
- [Storm tests](../../current_dev/tests/test_storm_render.gd) track the channel and water contact together. The warning follows the same moving surface as the strike. The brightest return lights both the cloud and the rippled reflection.
- The cloud layer hides the change from globe to local geometry at 280 m. The same animated finishes now run across the handoff. The first integrated run of [the fixed-camera comparison](../../current_dev/tests/test_planet_arrival_render.gd) changed at most 166 of 166,500 samples per sector above a 0.04 channel difference on Mobile and Compatibility. The lighting phases can differ between separate launches.
- Across 465 land tiles on three graphics settings, every tested footing met the ground. [Route checks](../../current_dev/tests/test_ground_routes.gd) also verify shared normals and unchanged collision along the new terrain extensions. Shadow geometry is drawn separately so the isolated plates can show its exact placement.
- Vespera’s suspended beams and bridge piers clear the flight corridors. The geometry studies show 153 staggered towers and the 217 tree crowns of Xylo’s outer forest under a uniform sky to expose the silhouette.
- [Weather tests](../../current_dev/tests/test_surface_weather_render.gd) bank the camera by 90° with time held still and compare the rotated square image to the level view. All six fields retained their position and orientation relative to the horizon on both renderers, moved with elapsed time and stopped on Reduced. The particle sheet magnifies isolated samples against a neutral field so tiny shapes can be inspected without the scenery.
- The volcanic, glacial, city, marsh and desert surfaces use new detail maps. Regenerating individual maps produced the same bytes as a full build. The comparison pairs use matching camera positions on High and show the new sky, props and surface together.
- On a second lighting pass, pure white clipping in the lower part of the tested Xylo image fell from 0.61% to zero. On Vespera it fell from 0.27% to 0.0004%. The last panel compares Low on Compatibility with High on Mobile.
- W038 uses eight silhouettes of each of 42 imported models on Medium and High. A new render of all 336 silhouettes matched the original sheet byte for byte. The shadow follows the slope and softens with distance from the footing. Low keeps the smaller contact patch. The [render test](../../current_dev/tests/test_surface_weather_render.gd) reverses the light, then turns the terrain by 90° and repeats the check. The side-by-side images hold the other effects and camera position fixed.

## Five rounds

### W001

**Orbital sky and horizon** · [shaders/sky.gdshader](../../current_dev/shaders/sky.gdshader)

1. **Observation**  A broad colored band cuts through almost empty space.
2. **Structure**  Separate a near black orbital field from atmospheric scattering.
3. **Surface and light**  Deepen the zenith and blend the horizon color with atmospheric depth.
4. **In context**  Hide terrestrial glow in orbit and avoid seams during rolls.
5. **Change**  ~~Separate orbital darkness from sector haze and check all six turns.~~

### W002

**Stellar field** · [shaders/sky.gdshader](../../current_dev/shaders/sky.gdshader)

1. **Observation**  Sparse stars disappear into clumps or blink as the pilot turns.
2. **Structure**  Distribute dim stars into faint clouds around fewer clearly resolved anchors.
3. **Surface and light**  Use restrained cool and warm star colors with a brightness distribution.
4. **In context**  Stabilize tiny cores across resolution changes and exact orbital handoffs.
5. **Change**  ~~Filter star cores and scatter subtle dim clusters around brighter stars.~~

### W003

**Galactic dust** · [shaders/sky.gdshader](../../current_dev/shaders/sky.gdshader)

1. **Observation**  An evenly curved purple ribbon crosses every sky.
2. **Structure**  Break the band into overlapping dust lanes of unequal widths.
3. **Surface and light**  Let dense dust absorb the faint backlight in broken patches.
4. **In context**  Maintain directional continuity around the sky seam in long turns.
5. **Change**  ~~Replace the regular ribbon with broad, shadowed irregular dust lanes.~~

### W004

**Cloud and plasma atlas** · [assets/ground/sector_sky.png](../../current_dev/assets/ground/sector_sky.png)

1. **Observation**  Regular elongated rainbow bands stretch clouds into stripes.
2. **Structure**  Separate large weather systems, billowing edges and small turbulence by channel.
3. **Surface and light**  Reserve broad values for cloud density and fine values for veil breakup.
4. **In context**  Keep tiling seamless and preserve usable lower mip levels.
5. **Change**  ~~Rebuild the packed sky map with distinct density and turbulence scales.~~

### W005

**Shared solar disc** · [shaders/sky.gdshader](../../current_dev/shaders/sky.gdshader)

1. **Observation**  A giant orange ball has a checkered surface in every sector.
2. **Structure**  Scale the disc by destination and taper its limb into the sky.
3. **Surface and light**  Use a pale hot center with gentle limb darkening and local haze.
4. **In context**  Keep the disc recognizable through the existing daylight cycle.
5. **Change**  ~~Vary solar size and edge brightness, checking cloud occlusion from orbit and ground.~~

### W006

**Rocky satellites** · [shaders/sky.gdshader](../../current_dev/shaders/sky.gdshader)

1. **Observation**  Repeated twin craters and wavy stripes identify identical tinted balls.
2. **Structure**  Vary crater clusters and broad surface basins across exposed hemispheres.
3. **Surface and light**  Shade irregular crater rims and darken floors away from the sun.
4. **In context**  Keep apparent phase and crater placement stable during orbital turns.
5. **Change**  ~~Replace the repeated crater pair with varied basins and directional relief.~~

### W007

**Ignis ash sky** · [shaders/sky.gdshader](../../current_dev/shaders/sky.gdshader)

1. **Observation**  A dark horizontal strip bisects an orange sun above maroon haze.
2. **Structure**  Carry broken windblown ash layers across part of the disc.
3. **Surface and light**  Tint the sun through red mineral dust with hot silver cloud edges.
4. **In context**  Keep ash motion gradual and cool the horizon after sunset.
5. **Change**  ~~Layer scorched ash banks with irregular solar attenuation.~~

### W008

**Cryo aurora** · [shaders/sky.gdshader](../../current_dev/shaders/sky.gdshader)

1. **Observation**  The polar curtain follows the same arc as galactic dust.
2. **Structure**  Separate folded narrow rays from a soft broad emission band.
3. **Surface and light**  Vary green and violet intensity along lightly scattered vertical folds.
4. **In context**  Preserve the moon silhouette through slow curtain drift.
5. **Change**  ~~Build broken auroral folds on an independent arc above Cryo.~~

### W009

**Cryo ringed moon** · [shaders/sky.gdshader](../../current_dev/shaders/sky.gdshader)

1. **Observation**  Bright cyan hoops cross a plainly cratered ice sphere.
2. **Structure**  Split the annulus into thin translucent bands and wider gaps.
3. **Surface and light**  Reduce rim saturation and cast a soft sphere shadow across the far band.
4. **In context**  Maintain correct front and rear ordering at every viewing angle.
5. **Change**  ~~Shade shadowed, partly transparent ice rings against varied lunar ice.~~

### W010

**Vespera city glow** · [shaders/sky.gdshader](../../current_dev/shaders/sky.gdshader)

1. **Observation**  The city skyline meets a repetitive violet glow.
2. **Structure**  Vary low cloud illumination with clustered districts and rain.
3. **Surface and light**  Scatter warmer district light below cool, dark rain clouds.
4. **In context**  Hold a low light floor so skyline gaps stay legible at night.
5. **Change**  ~~Modulate rain haze with uneven pools of reflected city light.~~

### W011

**Vespera ringed giant** · [shaders/sky.gdshader](../../current_dev/shaders/sky.gdshader)

1. **Observation**  Equally spaced tan bands and polished hoops read as an illustration.
2. **Structure**  Distort cloud belts around storms and subdivide the ring's dense bands.
3. **Surface and light**  Deepen ring shadows and interrupt broad belts with smaller turbulent eddies.
4. **In context**  Preserve orbital silhouette during the turn and fade the giant before landing.
5. **Change**  ~~Model storm broken cloud belts and finer shadowed planetary rings.~~

### W012

**Xylo canopy sky** · [shaders/sky.gdshader](../../current_dev/shaders/sky.gdshader)

1. **Observation**  An even green wash blends sky into trees.
2. **Structure**  Layer a humid pale opening above a lower canopy mist.
3. **Surface and light**  Scatter pale blue light above muted green canopy humidity.
4. **In context**  Retain mist depth at night without hiding incoming biological targets.
5. **Change**  ~~Layer pale sky breaks over low, desaturated forest mist.~~

### W013

**Thalassa squall deck** · [shaders/sky.gdshader](../../current_dev/shaders/sky.gdshader)

1. **Observation**  The storm ceiling has regular waves and few convincing openings.
2. **Structure**  Overlap uneven low scud and a broader turbulent anvil.
3. **Surface and light**  Model darker cloud bases and diffuse silver openings around the sun.
4. **In context**  Coordinate cloud motion with reflections and transient lightning.
5. **Change**  ~~Build a layered squall with uneven gaps and directional storm light.~~

### W014

**Kharon dust sky** · [shaders/sky.gdshader](../../current_dev/shaders/sky.gdshader)

1. **Observation**  A solid orange gradient overwhelms the horizon.
2. **Structure**  Concentrate drifting dust below a clearer high sky.
3. **Surface and light**  Use golden scattering near the ground with cooler light above.
4. **In context**  Preserve sun and dune separation through dusk and Low haze.
5. **Change**  ~~Concentrate windblown amber dust near the desert horizon.~~

### W015

**Kharon ringed sun** · [shaders/sky.gdshader](../../current_dev/shaders/sky.gdshader)

1. **Observation**  Thick opaque golden wires wrap the glowing disc.
2. **Structure**  Make a fine dusty annulus with a few denser, uneven lanes.
3. **Surface and light**  Attenuate light through dense ring lanes and scatter it around thin edges.
4. **In context**  Keep ring visibility at oblique angles without fine line shimmer.
5. **Change**  ~~Break the golden hoops into a translucent graded dust ring.~~

### W016

**Hyperspace transit** · [scripts/launch_approach.gd](../../current_dev/scripts/launch_approach.gd)

1. **Observation**  Single pixel cyan spokes radiate from an empty center.
2. **Structure**  Taper streaks toward distant stars and vary their projected lengths.
3. **Surface and light**  Shift cyan wires toward whiter cores and softly tinted trailing light.
4. **In context**  Hold the three second transit and preserve clear central vision.
5. **Change**  ~~Taper varied luminous star streaks and verify the exit alignment.~~

### W017

**Planet scale and illumination** · [shaders/planet_surface.gdshader](../../current_dev/shaders/planet_surface.gdshader)

1. **Observation**  A uniform bright rim outlines every destination like a badge.
2. **Structure**  Give oceans, land and weather visibly different feature scales.
3. **Surface and light**  Match the day side, terminator and atmospheric limb to one light direction.
4. **In context**  Keep macro features coherent through approach and the final dive.
5. **Change**  ~~Shade distinct continental and weather scales beneath a directional terminator.~~

### W018

**Ignis globe** · [shaders/planet_surface.gdshader](../../current_dev/shaders/planet_surface.gdshader)

1. **Observation**  A near black crust carries equally bright orange veins.
2. **Structure**  Concentrate fissures in broad rifts connected by colder plateaus.
3. **Surface and light**  Use dim warm cracks punctuated by bright volcanic centers under smoke.
4. **In context**  Resolve broad rifts from orbit and soften fine fissures with altitude.
5. **Change**  ~~Cluster incandescent faults into dark basalt provinces beneath drifting ash.~~

### W019

**Cryo globe** · [shaders/planet_surface.gdshader](../../current_dev/shaders/planet_surface.gdshader)

1. **Observation**  Coarse sparkling grains cover the ice cap even from orbit.
2. **Structure**  Group frozen shelves into connected fields and deep irregular channels.
3. **Surface and light**  Scatter cool light through glacial fractures under diffuse snow.
4. **In context**  Attenuate high frequency snow grain before it sparkles from orbit.
5. **Change**  ~~Link large ice shelves with dim blue channels and filtered snow.~~

### W020

**Vespera globe** · [shaders/planet_surface.gdshader](../../current_dev/shaders/planet_surface.gdshader)

1. **Observation**  Isolated cyan flecks scatter across a mottled purple ball.
2. **Structure**  Cluster urban lights along coastlines with unlit terrain between cities.
3. **Surface and light**  Reduce ambient purple and concentrate amber and cyan light on the night side.
4. **In context**  Keep city chains coherent as the globe rotates toward descent.
5. **Change**  ~~Cluster night lights over dim terrain with partial cloud occlusion.~~

### W021

**Xylo globe** · [shaders/planet_surface.gdshader](../../current_dev/shaders/planet_surface.gdshader)

1. **Observation**  Acid green patches meet navy water along abrupt edges.
2. **Structure**  Join forests into drainage basins and widen pale coastal shelves.
3. **Surface and light**  Mix humid desaturated forest with sunlit shallow water and pale haze.
4. **In context**  Keep forest boundaries readable while descending into mist.
5. **Change**  ~~Break saturated patches into connected forest, wetlands and shallow coastlines.~~

### W022

**Thalassa globe** · [shaders/planet_surface.gdshader](../../current_dev/shaders/planet_surface.gdshader)

1. **Observation**  A bright specular spot and zigzag streaks dominate the sea.
2. **Structure**  Wrap pale, branching frontal systems around a continuous dark ocean.
3. **Surface and light**  Broaden the subdued sun path over moving dark water.
4. **In context**  Fade tiny glints before orbital aliasing and preserve storm scale.
5. **Change**  ~~Draw coherent ocean fronts with irregular clouds and filtered glints.~~

### W023

**Kharon globe** · [shaders/planet_surface.gdshader](../../current_dev/shaders/planet_surface.gdshader)

1. **Observation**  Sand bands either repeat in parallel or vanish in the cockpit.
2. **Structure**  Alternate large rock basins with windward dunes and uneven dust fronts.
3. **Surface and light**  Contrast warm sand seas against darker mineral shelves and suspended dust.
4. **In context**  Retain visible major basins even through strong atmospheric scattering.
5. **Change**  ~~Vary mineral provinces and windblown desert bands at continental scale.~~

### W024

**Atmospheric shell** · [shaders/arrival_atmosphere.gdshader](../../current_dev/shaders/arrival_atmosphere.gdshader)

1. **Observation**  A luminous outline maintains nearly constant weight across the globe.
2. **Structure**  Thin the outer limb and vary scattering toward the light.
3. **Surface and light**  Separate pale forward scattering from the deeper blue grazing rim.
4. **In context**  Fade smoothly as the camera enters the shell across all sectors.
5. **Change**  ~~Vary the limb with sunlight, density and viewing angle during entry.~~

### W025

**Curved descent** · [shaders/arrival_curve.gdshaderinc](../../current_dev/shaders/arrival_curve.gdshaderinc)

1. **Observation**  Distant ground reads as a flat patch as the pilot approaches.
2. **Structure**  Blend distant terrain into the curved horizon with continuous depth cues.
3. **Surface and light**  Ease far terrain toward the local atmospheric tint.
4. **In context**  Keep the existing curvature geometry and avoid seams at ground handoff.
5. **Change**  ~~Blend distant curved terrain into haze without shifting matched ground vertices.~~

### W026

**Terrain handoff** · [shaders/arrival_ground.gdshader](../../current_dev/shaders/arrival_ground.gdshader)

1. **Observation**  The approach mutes surface contrast before detailed ground comes into focus.
2. **Structure**  Carry matching material regions across the coarse and nearby terrain.
3. **Surface and light**  Match ground roughness, ambient shading and relief to the active terrain.
4. **In context**  Preserve depth coverage at the transition across both renderers.
5. **Change**  ~~Match terrain shading across descent and verify the final frame handoff.~~

### W027

**Reentry plasma** · [shaders/reentry_plasma.gdshader](../../current_dev/shaders/reentry_plasma.gdshader)

1. **Observation**  Mirrored red stripes frame the canopy like painted trim.
2. **Structure**  Stagger narrow streamers around a turbulent, tapered compression front.
3. **Surface and light**  Grade a narrow hot core through cooler irregular transparent fringes.
4. **In context**  Keep the view center clear and respect reduced effects.
5. **Change**  ~~Break symmetrical streaks into layered streamers around the canopy edges.~~

### W028

**Sector mist and visibility** · [scripts/main.gd](../../current_dev/scripts/main.gd)

1. **Observation**  A uniform fog wash weakens distance separation in several sectors.
2. **Structure**  Weight low haze by sector while keeping the near lane open.
3. **Surface and light**  Balance ambient fill and fog tint against day and night exposure.
4. **In context**  Preserve sector sight distances and Low depth cues during rapid descent.
5. **Change**  ~~Tune sector extinction colors and night fill using low altitude comparisons.~~

### W029

**Cockpit weather particles** · [shaders/surface_weather.gdshader](../../current_dev/shaders/surface_weather.gdshader)

1. **Observation**  Identical oval flakes share a fixed slant through turns.
2. **Structure**  Vary aspect, drift and edge falloff by particle family.
3. **Surface and light**  Use soft translucent edges with darker or brighter cores by particle type.
4. **In context**  Preserve reduced effects behavior and avoid abrupt near camera clipping.
5. **Change**  ~~Differentiate grain, flake and droplet silhouettes with filtered soft edges.~~

### W030

**Ignis embers** · [scripts/surface_weather.gd](../../current_dev/scripts/surface_weather.gd)

1. **Observation**  Sparse uniform orange dots read like miniature cockpit indicators.
2. **Structure**  Mix small rising cinders with dimmer broad ash motes.
3. **Surface and light**  Let a few hot grains fade into cooler matte ash.
4. **In context**  Maintain sparse upward motion outside the targeting line.
5. **Change**  ~~Mix irregular rising ash with short lived ember glints.~~

### W031

**Cryo snowfall** · [scripts/surface_weather.gd](../../current_dev/scripts/surface_weather.gd)

1. **Observation**  Flat pale flakes barely separate from bright walls.
2. **Structure**  Give flakes uneven descent, tumbling profiles and a range of sizes.
3. **Surface and light**  Use cool diffuse scattering and vary opacity as flakes turn.
4. **In context**  Check contrast across dark sky and white cliffs in a bank.
5. **Change**  ~~Vary snowflake size, brightness and lateral drift under a shared wind.~~

### W032

**Vespera rain** · [scripts/surface_weather.gd](../../current_dev/scripts/surface_weather.gd)

1. **Observation**  Nearly identical vertical dashes cut across the wet street.
2. **Structure**  Stagger drop lengths and slopes around one consistent shower direction.
3. **Surface and light**  Catch intermittent colored city reflections in otherwise gray drops.
4. **In context**  Prevent rain streaks from masking approaching gate warnings.
5. **Change**  ~~Vary rain lengths and highlights beneath a consistent city wind.~~

### W033

**Xylo pollen** · [scripts/surface_weather.gd](../../current_dev/scripts/surface_weather.gd)

1. **Observation**  Green dots disappear into uniformly green foliage.
2. **Structure**  Vary drifting seed sizes with slower eddies near the canopy.
3. **Surface and light**  Give translucent pollen a warm edge above darker foliage.
4. **In context**  Keep pollen distinct from damaging spore blooms at speed.
5. **Change**  ~~Animate faint amber pollen with gentle eddies through the marsh.~~

### W034

**Thalassa spray** · [scripts/surface_weather.gd](../../current_dev/scripts/surface_weather.gd)

1. **Observation**  Long blue drops share the same shape as city rain.
2. **Structure**  Mix slanting downpour with shorter airborne spray driven across waves.
3. **Surface and light**  Limit white flashes to small spray droplets near the wave surface.
4. **In context**  Keep spray readable with storm flashes and the pilot banking.
5. **Change**  ~~Layer short windblown spray drops into the longer rain streaks.~~

### W035

**Kharon sand** · [scripts/surface_weather.gd](../../current_dev/scripts/surface_weather.gd)

1. **Observation**  Individual orange dashes barely evoke a moving dust front.
2. **Structure**  Cluster finer particles into short uneven crosswind streams.
3. **Surface and light**  Darken denser dust grains and soften distant scattered sand.
4. **In context**  Avoid repeated streak grids when crossing a dune or rolling.
5. **Change**  ~~Group muted crosswind grains into irregular sand streamers.~~

### W036

**Ground illumination** · [shaders/ground_surface.gdshader](../../current_dev/shaders/ground_surface.gdshader)

1. **Observation**  Evenly lit slopes lack recess shadow and grazing texture relief.
2. **Structure**  Separate large slope lighting from small material relief.
3. **Surface and light**  Use directional occlusion and material roughness to moderate clipped snow and glossy rock.
4. **In context**  Retain night terrain on Low and compatibility without overexposing High.
5. **Change**  ~~Balance terrain relief and grazing light across all graphics tiers.~~

### W037

**Terrain projection** · [shaders/ground_swatch.gdshaderinc](../../current_dev/shaders/ground_swatch.gdshaderinc)

1. **Observation**  Swirling stretched patterns recur across unrelated sectors.
2. **Structure**  Blend world scale deposits and slope aware projections without corkscrew distortion.
3. **Surface and light**  Modulate roughness and albedo separately at broad and fine scales.
4. **In context**  Filter distant detail with the pixel footprint and preserve streamed seams.
5. **Change**  ~~Limit projection stretch and break repeated tiling with filtered mineral deposits.~~

### W038

**Ground prop contact** · [scripts/ground_art.gd](../../current_dev/scripts/ground_art.gd)

1. **Observation**  Structures and plants appear pasted onto undisturbed surfaces.
2. **Structure**  Anchor broad masses with terrain conforming contact shadows.
3. **Surface and light**  Darken the foundation contact and soften outward according to object size.
4. **In context**  Respect branch surfaces, cached chunks, arrivals and submerged supports.
5. **Change**  ~~Project soft contact shading beneath planted structures and vegetation.~~

### W039

**Basalt detail map** · [assets/ground/ignis_basalt.png](../../current_dev/assets/ground/ignis_basalt.png)

1. **Observation**  The packed texture repeats strong directional crack patterns.
2. **Structure**  Introduce broad scoria islands and subsidiary broken fracture lines.
3. **Surface and light**  Distinguish matte crust, rough mineral pits and sparse thermal fractures.
4. **In context**  Keep narrow cracks legible in mipmaps without distant sparkle.
5. **Change**  ~~Rebuild basalt channels with broken fissures and clustered granular crust.~~

### W040

**Ignis scoria swatch** · [assets/ground/ignis_surface.png](../../current_dev/assets/ground/ignis_surface.png)

1. **Observation**  The unused swatch resembles repeating brown paving.
2. **Structure**  Repurpose the swatch for granular scoria on exposed ground.
3. **Surface and light**  Use charcoal scoria with restrained iron tones on cooler ridges.
4. **In context**  Fade granular detail on distant walls and preserve lava visibility.
5. **Change**  ~~Rework and blend the scoria swatch into exposed canyon shelves.~~

### W041

**Ignis canyon and lava** · [shaders/ignis_ground.gdshaderinc](../../current_dev/shaders/ignis_ground.gdshaderinc)

1. **Observation**  Bright unbroken lava lines draw uphill across smooth dark rock.
2. **Structure**  Vary fissure widths and interrupt flow with dark crust shelves.
3. **Surface and light**  Use dark porous banks beside a graded molten center and fewer bright hotspots.
4. **In context**  Keep flow anchored to terrain and moving only inside active fissures.
5. **Change**  ~~Interrupt molten seams with cooling crust and darken rough canyon recesses.~~

### W042

**Ignis distant canyon** · [scripts/vector_art.gd](../../current_dev/scripts/vector_art.gd)

1. **Observation**  Dark, flat terrain extends beyond sharply cut canyon walls.
2. **Structure**  Carry a few irregular dark ridges into the distant ash.
3. **Surface and light**  Scatter warm ash across farther silhouettes while deepening nearby ridge shadow.
4. **In context**  Avoid visible edge transitions above the canyon during a roll.
5. **Change**  ~~Add overlapping ash softened ridges to the distant canyon.~~

### W043

**Snow drift map** · [assets/ground/cryo_snow.png](../../current_dev/assets/ground/cryo_snow.png)

1. **Observation**  Strong curled streaks dominate the packed snow texture.
2. **Structure**  Reshape deposits into elongated wind drifts with softer interrupted margins.
3. **Surface and light**  Use soft, sheltered deposits with restrained fine grain under diffuse light.
4. **In context**  Check for repeating spirals and bright aliasing at high speed.
5. **Change**  ~~Rebuild packed snow with broken wind streaks and subtle grain.~~

### W044

**Compacted ice swatch** · [assets/ground/cryo_surface.png](../../current_dev/assets/ground/cryo_surface.png)

1. **Observation**  The dormant blue swatch resembles tiled stone paving.
2. **Structure**  Develop irregular compressed ice plates for wind scoured surfaces.
3. **Surface and light**  Darken translucent ice inclusions beneath compressed pale layers.
4. **In context**  Keep tile edges invisible in broad stretches of frozen river.
5. **Change**  ~~Rework the ice swatch into compacted, partially translucent glacier beds.~~

### W045

**Cryo glacier and snow** · [shaders/cryo_ground.gdshaderinc](../../current_dev/shaders/cryo_ground.gdshaderinc)

1. **Observation**  Vertical streaks run uninterrupted from wall to flat white river.
2. **Structure**  Separate broken wall strata, shelf snow and compacted channel ice.
3. **Surface and light**  Balance shadowed blue ice, pale strata and diffuse snow without white clipping.
4. **In context**  Maintain the river sheen under low flight and rolled High views.
5. **Change**  ~~Break stretched ice bands, mute glare and shade snow pockets separately.~~

### W046

**Cryo distant glacier** · [scripts/vector_art.gd](../../current_dev/scripts/vector_art.gd)

1. **Observation**  Beyond the bright valley the ice drops into flat blue darkness.
2. **Structure**  Continue pale ice shoulders through depth faded glacial ridges.
3. **Surface and light**  Lift distant ice with cool atmospheric scattering and recessed valley shadow.
4. **In context**  Keep silhouettes smooth when viewed from above or on a bank.
5. **Change**  ~~Extend Cryo ridge silhouettes into a pale glacier horizon.~~

### W047

**Vespera pavement swatch** · [assets/ground/vespera_surface.png](../../current_dev/assets/ground/vespera_surface.png)

1. **Observation**  Dense purple chips read uniformly over the entire boulevard.
2. **Structure**  Vary aggregate scale and group worn patches into subtle repairs.
3. **Surface and light**  Keep wet mineral chips darker than raised aggregate and worn repairs.
4. **In context**  Preserve coarse patch boundaries without fine sparkle at speed.
5. **Change**  ~~Rebuild asphalt grain around uneven repaired and exposed patches.~~

### W048

**Vespera wet boulevard** · [shaders/vespera_ground.gdshaderinc](../../current_dev/shaders/vespera_ground.gdshaderinc)

1. **Observation**  Mirror bright streaks continue across all wet asphalt.
2. **Structure**  Break reflections at raised aggregate, seams and shallow puddle edges.
3. **Surface and light**  Vary puddle gloss and tint reflected lights with nearby architecture.
4. **In context**  Use grazing falloff to avoid streaks across the lane during rolls.
5. **Change**  ~~Break continuous street reflections into wet pockets with rough aggregate edges.~~

### W049

**Vespera elevated guideways** · [scripts/vespera_art.gd](../../current_dev/scripts/vespera_art.gd)

1. **Observation**  Paper thin luminous rails float above the avenue.
2. **Structure**  Thicken decks, add underslung girders and support them outside the lane.
3. **Surface and light**  Shade girder undersides and restrict light to inset running markers.
4. **In context**  Keep carriage paths, branch clearance and existing flight corridors intact.
5. **Change**  ~~Build solid guideway sections and grounded supports outside traffic lanes.~~

### W050

**Vespera cross streets** · [scripts/vespera_art.gd](../../current_dev/scripts/vespera_art.gd)

1. **Observation**  Bright block bridges carry wire trusses without visible bearings.
2. **Structure**  Seat bridge decks on structural end supports with deeper side girders.
3. **Surface and light**  Shade bearing joints and replace long neon outlines with inset lights.
4. **In context**  Retain overhead flight clearance at the widest route split.
5. **Change**  ~~Anchor elevated bridge decks with end supports and shaded girders.~~

### W051

**Vespera distant districts** · [scripts/vespera_art.gd](../../current_dev/scripts/vespera_art.gd)

1. **Observation**  Alternating towers repeat in symmetrical rows above the city.
2. **Structure**  Use unevenly spaced clusters and vary gaps across the skyline.
3. **Surface and light**  Fade farther districts through cooler rain while preserving selective window clusters.
4. **In context**  Watch for repeated building pairs or skyline gaps during approach.
5. **Change**  ~~Vary distant district spacing, heights and depth through wet haze.~~

### W052

**Xylo marsh swatch** · [assets/ground/xylo_surface.png](../../current_dev/assets/ground/xylo_surface.png)

1. **Observation**  Uniform moss grain makes the bank look like turf.
2. **Structure**  Break moss with silt, decaying fibers and irregular exposed clay.
3. **Surface and light**  Alternate muted moss, dark wet clay and organic deposits.
4. **In context**  Let narrow fibers fade before they alias in a bank.
5. **Change**  ~~Repaint the marsh swatch with broken moss and sediment patches.~~

### W053

**Xylo marsh and pools** · [shaders/xylo_ground.gdshaderinc](../../current_dev/shaders/xylo_ground.gdshaderinc)

1. **Observation**  Corkscrew mud and pale water merge into a flat green lawn.
2. **Structure**  Separate muddy banks from still pools and directional ripples.
3. **Surface and light**  Use rough bank highlights and dark water reflections over irregular silt.
4. **In context**  Keep pools stable under fast motion and preserve the burrow opening.
5. **Change**  ~~Reduce mud swirl and separate glossy shallow pools from matte bank deposits.~~

### W054

**Xylo distant forest** · [scripts/xylo_art.gd](../../current_dev/scripts/xylo_art.gd)

1. **Observation**  Evenly alternating crowns rise individually from a flat horizon.
2. **Structure**  Cluster smaller trees against larger, mist softened canopy masses.
3. **Surface and light**  Desaturate distant crowns within layered green mist.
4. **In context**  Keep the skyline continuous when the pilot gains altitude.
5. **Change**  ~~Gather distant trees into uneven stands at varying depths.~~

### W055

**Kharon sand swatch** · [assets/ground/kharon_surface.png](../../current_dev/assets/ground/kharon_surface.png)

1. **Observation**  Monotone ochre grain lacks a sense of sediment scale.
2. **Structure**  Scatter iron rich deposits among quieter beds of quartz.
3. **Surface and light**  Use low contrast ochre and iron bands with rare pale grains.
4. **In context**  Filter grain against the changing footprint on fast passes.
5. **Change**  ~~Rebuild dune color with broad sediment beds and sparse grains.~~

### W056

**Kharon dunes** · [shaders/kharon_ground.gdshaderinc](../../current_dev/shaders/kharon_ground.gdshaderinc)

1. **Observation**  Long regular ripples continue evenly over deep dune slopes.
2. **Structure**  Break crests across differently exposed windward and sheltered faces.
3. **Surface and light**  Shade lee slopes and temper quartz glints with local roughness.
4. **In context**  Avoid moiré across the rolled view and retain reduced motion.
5. **Change**  ~~Interrupt regular dune ripples and filter glints over shadowed slip faces.~~

### W057

**Kharon distant desert** · [scripts/frontier_art.gd](../../current_dev/scripts/frontier_art.gd)

1. **Observation**  A low brown plane terminates the rolling dune landscape.
2. **Structure**  Blend staggered dune shoulders into the dusty skyline.
3. **Surface and light**  Separate warm nearby ridges from paler sand suspended farther away.
4. **In context**  Keep distant dunes below the flight approach and avoid abrupt silhouettes.
5. **Change**  ~~Layer receding dune ridges against the dusty desert horizon.~~

### W058

**Wave and deposit map** · [assets/ground/sea_detail.png](../../current_dev/assets/ground/sea_detail.png)

1. **Observation**  A high contrast web repeats beneath foam and reflected highlights.
2. **Structure**  Separate clustered bubbles from longer surface ripples and broad density.
3. **Surface and light**  Separate micro ripple gradients from muted foam and broad deposit data.
4. **In context**  Preserve channel ranges used by ice, mud, streets and sand.
5. **Change**  ~~Rebuild wave detail with irregular froth clusters and mip safe gradients.~~

### W059

**Thalassa shoal swatch** · [assets/ground/thalassa_surface.png](../../current_dev/assets/ground/thalassa_surface.png)

1. **Observation**  A dormant diamond tread pattern has no natural marine scale.
2. **Structure**  Use shallow submerged mineral patches around existing offshore footprints.
3. **Surface and light**  Attenuate blue green mineral tones under the dark overlying sea.
4. **In context**  Keep shoals faint beneath moving waves and clear of distant water.
5. **Change**  ~~Replace diamond tread with submerged mineral patches around rig shallows.~~

### W060

**Thalassa wave displacement** · [shaders/sea_swell.gdshaderinc](../../current_dev/shaders/sea_swell.gdshaderinc)

1. **Observation**  Uniformly repeating crest intervals resemble a moving corrugation.
2. **Structure**  Vary crest groups with crossing swell while maintaining the sea level.
3. **Surface and light**  Let wave slopes change reflected brightness and crest backlighting.
4. **In context**  Preserve wave height, shared vegetation motion and continuous chunk edges.
5. **Change**  ~~Broaden crest grouping under a secondary, phase coherent cross swell.~~

### W061

**Open ocean and horizon** · [shaders/storm_water.gdshader](../../current_dev/shaders/storm_water.gdshader)

1. **Observation**  Near cyan chop ends against a flatter dark horizon.
2. **Structure**  Blend distant roughness into the hazy storm horizon.
3. **Surface and light**  Retain some low frequency wave relief even without fine normal detail.
4. **In context**  Avoid a smooth blue smear on Low or a seam at distance.
5. **Change**  ~~Give Low water broad ripples and blend far waves into storm haze.~~

### W062

**Sea color and reflections** · [shaders/storm_water_surface.gdshaderinc](../../current_dev/shaders/storm_water_surface.gdshaderinc)

1. **Observation**  Regular sky ripples sit over uniformly bright teal water.
2. **Structure**  Tie reflected cloud structure to storm direction and wave slope.
3. **Surface and light**  Darken troughs, transmit muted crest light and vary reflected cloud density.
4. **In context**  Keep highlights coherent as the pilot rolls and changes altitude.
5. **Change**  ~~Align reflected storm shading with the sky and balance wave transmission.~~

### W063

**Breaking waves and wakes** · [shaders/storm_water_surface.gdshaderinc](../../current_dev/shaders/storm_water_surface.gdshaderinc)

1. **Observation**  Bright interlocking lace covers similarly sized patches of sea.
2. **Structure**  Concentrate broken whitecaps on steep crests and structure wash.
3. **Surface and light**  Mix diffuse blue gray bubbles with sparse white crests and dark holes.
4. **In context**  Fade tiny bubbles with distance while retaining broad wake motion.
5. **Change**  ~~Confine broken foam to crest compression and offshore wash.~~

### W064

**Oil slicks** · [shaders/storm_water_surface.gdshaderinc](../../current_dev/shaders/storm_water_surface.gdshaderinc)

1. **Observation**  Thick rainbow pools compete with the surrounding storm.
2. **Structure**  Draw thin irregular films with broken edges around platform footprints.
3. **Surface and light**  Use muted interference colors over a dark, smoother surface.
4. **In context**  Restrict visible sheen to close grazing views near structures.
5. **Change**  ~~Thin and fragment rainbow slicks around offshore platforms.~~

### W065

**Platform reflections** · [shaders/storm_water_reflection.gdshader](../../current_dev/shaders/storm_water_reflection.gdshader)

1. **Observation**  Metal silhouettes break sharply at screen edges and foam patches.
2. **Structure**  Let roughness and edge confidence soften distant reflected structures.
3. **Surface and light**  Reduce brightness on rough crests while preserving sheltered reflections.
4. **In context**  Keep the existing screen trace budget and safe compatibility depth path.
5. **Change**  ~~Soften reflection edges by angle, roughness and screen coverage.~~

### W066

**Thalassa ocean descent** · [shaders/storm_water_arrival.gdshader](../../current_dev/shaders/storm_water_arrival.gdshader)

1. **Observation**  White wave clusters appear abruptly over the orbital ocean.
2. **Structure**  Carry broad storm shading through the curved sea handoff.
3. **Surface and light**  Match wave tint and fog to the active ocean surface.
4. **In context**  Preserve depth fade and curvature through the last descent frames.
5. **Change**  ~~Blend distant storm water colors continuously into active wave relief.~~

### W067

**Lightning channel** · [shaders/storm_channel.gdshader](../../current_dev/shaders/storm_channel.gdshader)

1. **Observation**  A narrow blue wire hangs across the storm with uniformly fine branches.
2. **Structure**  Taper branching leaders around a brighter, narrower return stroke.
3. **Surface and light**  Center a brief white filament inside a softer blue corona.
4. **In context**  Keep the leader path, collision time and fixed strike endpoint.
5. **Change**  ~~Shade a narrow return stroke with weaker tapering branches.~~

### W068

**Lightning cloud and sea flash** · [scripts/storm_lightning.gd](../../current_dev/scripts/storm_lightning.gd)

1. **Observation**  The sky and water brighten weakly around the discharge.
2. **Structure**  Connect localized cloud bloom to wave broken reflections along the strike.
3. **Surface and light**  Scatter cool light outward from the cloud origin into a narrow reflected patch.
4. **In context**  Synchronize the two pulses with existing events and respect reduced effects.
5. **Change**  ~~Blend local cloud illumination with a matching broken reflection below.~~

### W069

**Vent warning** · [scripts/heat_vent.gd](../../current_dev/scripts/heat_vent.gd)

1. **Observation**  A perfect warning ring and radial spokes float around the cone.
2. **Structure**  Trace the danger radius with broken glowing ground fissures.
3. **Surface and light**  Warm the surrounding rock with a restrained amber glow at the perimeter.
4. **In context**  Preserve the original warning and eruption windows and exact danger radius.
5. **Change**  ~~Seat broken incandescent warning seams against the real ground under the vent.~~

### W070

**Volcano apron** · [scripts/heat_vent.gd](../../current_dev/scripts/heat_vent.gd)

1. **Observation**  A broad angular base separates sharply from the surrounding canyon.
2. **Structure**  Blend cracked lava shelves into the sampled underlying ground.
3. **Surface and light**  Darken cooled rock under hot overlapping flow edges.
4. **In context**  Keep the contact surface aligned with its collider on slopes.
5. **Change**  ~~Blend rocky apron shoulders and molten patches into sampled canyon slopes.~~

### W071

**Volcanic cone** · [scripts/volcano_eruption.gd](../../current_dev/scripts/volcano_eruption.gd)

1. **Observation**  The regular cone has a clean symmetrical lip and sides.
2. **Structure**  Notch the crater and widen the lower shoulders unevenly.
3. **Surface and light**  Shade the recessed throat and cool the rough outer crust.
4. **In context**  Keep the collision envelope and vent origin at existing dimensions.
5. **Change**  ~~Carve an irregular crater lip and roughen the surrounding cone.~~

### W072

**Heat vent jet** · [scripts/encounter_art.gd](../../current_dev/scripts/encounter_art.gd)

1. **Observation**  A bundle of rigid golden rods marks the eruption.
2. **Structure**  Use tapered fountain sheets and a broken incandescent center.
3. **Surface and light**  Grade a hot center through darker red spray to translucent heat.
4. **In context**  Keep the plume height tied to the existing active hazard interval.
5. **Change**  ~~Replace visible rod outlines with broken tapering sheets and hot spray.~~

### W073

**Molten runnels** · [shaders/volcanic_lava.gdshader](../../current_dev/shaders/volcanic_lava.gdshader)

1. **Observation**  Equal bright radial streaks run down the cone.
2. **Structure**  Widen pooled lava and narrow flowing channels around cooling patches.
3. **Surface and light**  Layer dark plates across brighter liquid with cooler channel margins.
4. **In context**  Animate only the exposed liquid downstream, retaining the cooling cycle.
5. **Change**  ~~Shape cooling rafts and graded stream edges across volcanic runnels.~~

### W074

**Ash plume** · [shaders/volcanic_smoke.gdshader](../../current_dev/shaders/volcanic_smoke.gdshader)

1. **Observation**  A dense round mushroom balances on a thin smoke column.
2. **Structure**  Overlap uneven rising billows and shear the cooling upper plume.
3. **Surface and light**  Self shade dense ash and let warm light scatter at the base.
4. **In context**  Preserve the sightline through dispersing smoke as the eruption ends.
5. **Change**  ~~Stagger wind sheared ash billows with darker interiors and fading edges.~~

### W075

**Erupted cinders** · [scripts/volcano_eruption.gd](../../current_dev/scripts/volcano_eruption.gd)

1. **Observation**  Similar angular flecks outline the plume at its crest.
2. **Structure**  Vary chipped profiles, scatter and trailing ash by stone size.
3. **Surface and light**  Heat one fracture face and darken the cooler outer crust.
4. **In context**  Retain ballistic timing and existing instance limits.
5. **Change**  ~~Vary chipped cinder profiles, local incandescence and visible size.~~

### W076

**Cryo frost warning** · [scripts/frost_field.gd](../../current_dev/scripts/frost_field.gd)

1. **Observation**  Regular blue stakes punctuate a glowing circular outline.
2. **Structure**  Group fractured ice plates along the real danger perimeter.
3. **Surface and light**  Mix powdery rims and colder fractures around a readable warning accent.
4. **In context**  Maintain the exact field radius, warning lead and active duration.
5. **Change**  ~~Embed irregular frost plates along a readable icy warning boundary.~~

### W077

**Freezing eruption** · [scripts/cryo_art.gd](../../current_dev/scripts/cryo_art.gd)

1. **Observation**  Stacked tapered shards ride on visible straight guide wires.
2. **Structure**  Grow irregular ice splinters from a dense powder plume.
3. **Surface and light**  Mix sharp translucent blue ice with a soft pale mist.
4. **In context**  Preserve the field height and leave the pilot a clear lateral route.
5. **Change**  ~~Replace guide wires with splintered ice and expanding frost vapor.~~

### W078

**Acid warning** · [scripts/xylo_field.gd](../../current_dev/scripts/xylo_field.gd)

1. **Observation**  Six identical green bowls occupy a wire circle.
2. **Structure**  Group blistered, swollen vents inside a corroded boundary.
3. **Surface and light**  Use wet, stained tissue and a narrow yellow green warning seam.
4. **In context**  Keep the perimeter distinct from ordinary foliage and the spore warning.
5. **Change**  ~~Ground acid vents in a discolored, visibly hazardous patch.~~

### W079

**Acid fountain** · [scripts/xylo_art.gd](../../current_dev/scripts/xylo_art.gd)

1. **Observation**  Straight yellow wires rise from the floor to bulb tips.
2. **Structure**  Split tapered jets into larger drops and fine trailing spray.
3. **Surface and light**  Light curved liquid edges against a darker transparent green center.
4. **In context**  Keep the damage volume and onset visible through the spray.
5. **Change**  ~~Form tapered liquid jets and separating drops above the acid vents.~~

### W080

**Spore warning** · [scripts/xylo_field.gd](../../current_dev/scripts/xylo_field.gd)

1. **Observation**  The identical green warning gives little distinction from acid.
2. **Structure**  Nest cracked spore pods in a darker irregular fungal bed.
3. **Surface and light**  Shade the pod cores with muted ochre pollen and dark fissures.
4. **In context**  Keep the warning visible at flight distance on all tiers.
5. **Change**  ~~Use split spore pods and a fungal bed distinct from acid vents.~~

### W081

**Spore bloom** · [scripts/xylo_art.gd](../../current_dev/scripts/xylo_art.gd)

1. **Observation**  Sparse isolated dots and tiny wire crosses float in empty air.
2. **Structure**  Cluster varied seeds inside a drifting translucent pollen cloud.
3. **Surface and light**  Diffuse light through the cloud and backlight a few individual seeds.
4. **In context**  Preserve the active height and avoid obscuring nearby targets.
5. **Change**  ~~Replace isolated dots with drifting, uneven seed clusters in a translucent bloom.~~

### W082

**Fractured ice finish** · [shaders/frontier_hazard_material.gdshader](../../current_dev/shaders/frontier_hazard_material.gdshader)

1. **Observation**  Even blue surfaces hide the thickness of rising slabs.
2. **Structure**  Differentiate polished fracture planes from old frosted outer faces.
3. **Surface and light**  Scatter cool light inside fresh ice and roughen frost deposits.
4. **In context**  Keep debris visible against white snow without clipped glare.
5. **Change**  ~~Shade rough old ice and taper light through fractured blue edges.~~

### W083

**Railcar finish** · [shaders/frontier_hazard_material.gdshader](../../current_dev/shaders/frontier_hazard_material.gdshader)

1. **Observation**  Solid black windows and even luminous strips flatten the carriage.
2. **Structure**  Separate glazing, painted metal, wheel housings and warning lamps.
3. **Surface and light**  Add restrained glass reflections, matte recessed gear and local panel wear.
4. **In context**  Keep carriage orientation readable as it twists and falls.
5. **Change**  ~~Differentiate glazing, worn metal and inset running lamps in motion.~~

### W084

**Glacier rupture** · [scripts/frontier_hazard.gd](../../current_dev/scripts/frontier_hazard.gd)

1. **Observation**  Repeated straight cracks form a star under identical rising wedges.
2. **Structure**  Branch cracks between slabs with varied length and fork angles.
3. **Surface and light**  Darken open cracks with a fine bright fracture rim.
4. **In context**  Keep precursor cracks visible until slab movement takes over.
5. **Change**  ~~Branch and taper the rift network between rising ice plates.~~

### W085

**Ice and rail debris** · [scripts/frontier_hazard.gd](../../current_dev/scripts/frontier_hazard.gd)

1. **Observation**  Boxy train debris and identical ice wedges scatter too evenly.
2. **Structure**  Use irregular fragments scaled to their parent panels or fracture planes.
3. **Surface and light**  Expose darker metal cores and pale fresh ice faces.
4. **In context**  Retain original impact times and reduced fragment budgets.
5. **Change**  ~~Replace regular cubes with chipped, sector appropriate impact fragments.~~

### W086

**Frontier impact clouds** · [shaders/frontier_hazard_dust.gdshader](../../current_dev/shaders/frontier_hazard_dust.gdshader)

1. **Observation**  Opaque powder hides the emerging mauler and falling carriage.
2. **Structure**  Break clouds into turbulent lobes with an open center.
3. **Surface and light**  Vary density from dark centers to faint windblown edges.
4. **In context**  Keep the approaching creature and carriage visible through impact particles.
5. **Change**  ~~Thin central dust and stagger fading impact plumes by material.~~

### W087

**Ignis falling basalt** · [shaders/igneous_stone.gdshader](../../current_dev/shaders/igneous_stone.gdshader)

1. **Observation**  An incandescent crack network covers a rounded boulder.
2. **Structure**  Break its outline with angular fracture planes and cooled faces.
3. **Surface and light**  Darken cooled basalt and keep molten light inside selected fractures.
4. **In context**  Retain recognizable size and approach direction at flight speed.
5. **Change**  ~~Break the rounded basalt profile and interrupt its glowing seams.~~

### W088

**Kharon falling meteor** · [shaders/igneous_stone.gdshader](../../current_dev/shaders/igneous_stone.gdshader)

1. **Observation**  The pale desert projectile resembles another fiery lava ball.
2. **Structure**  Favor a pitted dense core with a narrow heated leading face.
3. **Surface and light**  Use muted iron and mineral pits with brief heat along the leading edge.
4. **In context**  Distinguish the incoming meteor from both the walker and bright sand.
5. **Change**  ~~Shape a pitted Kharon meteor with a locally heated leading edge.~~

### W089

**Meteor wake** · [shaders/igneous_wake.gdshader](../../current_dev/shaders/igneous_wake.gdshader)

1. **Observation**  A bright solid skirt rises directly from the stone.
2. **Structure**  Layer a narrow hot sheath with broken, expanding turbulent trails.
3. **Surface and light**  Separate hot transparent gas from a cooler, lower density outer trail.
4. **In context**  Follow the actual tangent and retain reduced intensity when requested.
5. **Change**  ~~Break up the solid fire skirt into a hot sheath and cooling trail.~~

### W090

**Impact crater** · [scripts/igneous_hazard.gd](../../current_dev/scripts/igneous_hazard.gd)

1. **Observation**  A flat beige star spreads disconnected spokes across the terrain.
2. **Structure**  Build a broken dark bowl with a raised directional ejecta lip.
3. **Surface and light**  Use dark contact shadow beneath lighter displaced sand or cooled basalt.
4. **In context**  Anchor the scar to the sampled terrain and fade at the same time.
5. **Change**  ~~Replace radial stars with an irregular dark crater and raised ejecta rim.~~

### W091

**Rock chips and dust** · [scripts/igneous_hazard.gd](../../current_dev/scripts/igneous_hazard.gd)

1. **Observation**  Round light companions and dense tan puffs accompany each impact.
2. **Structure**  Vary angular shards and separate heavy ejecta from fine windborne dust.
3. **Surface and light**  Darken larger chips and scatter light through sparse dust at the edges.
4. **In context**  Keep ballistic falloff and reduced particle counts intact.
5. **Change**  ~~Separate angular hot fragments from expanding, cooler impact dust.~~

### W092

**Pile driver dust** · [scripts/igneous_hazard.gd](../../current_dev/scripts/igneous_hazard.gd)

1. **Observation**  Round puffs trail the shoes without a clear pressure point.
2. **Structure**  Spread small sand fans from loaded shoe edges.
3. **Surface and light**  Shade the dense contact edge and let finer dust scatter amber light.
4. **In context**  Synchronize disturbed sand with each planted foot and preserve the ram strike.
5. **Change**  ~~Emit short windblown sand fans from loaded pile driver shoes.~~

### W093

**Cryo calving alert** · [scripts/falling_ice.gd](../../current_dev/scripts/falling_ice.gd)

1. **Observation**  A thin floating amber ring and chevron disappear against snow.
2. **Structure**  Set a cast shadow and dashed amber perimeter beneath the drop.
3. **Surface and light**  Scatter ice flakes over a blue gray footprint with amber accents.
4. **In context**  Retain two seconds of warning and the visible radius until impact.
5. **Change**  ~~Ground the dashed ice warning in frost debris and verify its full interval.~~

### W094

**Kharon keystone alert** · [scripts/ruin_fall.gd](../../current_dev/scripts/ruin_fall.gd)

1. **Observation**  The same ring floats over ochre sand without visible disturbance.
2. **Structure**  Cast a warmer broken debris patch under the shared danger radius.
3. **Surface and light**  Scatter warm dust and chipped masonry over the shadowed sand.
4. **In context**  Retain the shared warning interval and visibility until impact or destruction.
5. **Change**  ~~Verify the dashed debris warning beneath a falling Kharon keystone.~~
