# Flight and mission scenery

[Back to the checklist](../ART_REVIEW.md#flight-and-mission-scenery) · 72 / 72 completed

Rock fields, pickups, routes, gate effects, rescue traffic, patrols and optical interference.

**Starting frames**

[Frames 01](views/before-flight-frames-01.jpg) · [Frames 02](views/before-flight-frames-02.jpg) · [Frames 03](views/before-flight-frames-03.jpg) · [V123 Supp Rock](views/before-flight-v123-supp-rock.jpg)

**Revised frames**

[Boulders](views/after-flight-boulders.jpg) · [Detail](views/after-flight-detail.jpg) · [Fittings Gl](views/after-flight-fittings-gl.jpg) · [Fittings](views/after-flight-fittings.jpg) · [Formation](views/after-flight-formation.jpg) · [Gates](views/after-flight-gates.jpg) · [Giants](views/after-flight-giants.jpg) · [Materials](views/after-flight-materials.jpg) · [Transport](views/after-flight-transport.jpg)

## Implementation and checks

- The two rotating-rock studies show a common angle on the eight silhouettes with ordinary and glacial finishes. The checks also sampled seven more angles and compared the near and distant models.
- [Mining](../../current_dev/tests/test_asteroid_mining.gd) checks the mesh edge pairs. The completed belt placed 38 peripheral rocks at 2,250 m in [the visual check](../../current_dev/tests/test_belt_visual.gd).
- The protected brood warning was checked at seven distances between 17 and 200.1 m. Its anchor follows the upper edge of the rotating shell.
- The Vespera web checks both ends of every moving line. The eleven lanes on each side of the gate share one draw. The [gate tests](../../current_dev/tests/test_vespera_render.gd) verify the open passage and shutter response. Two renderers covered 128 views with at most 1.9% beam coverage.
- Eleven service and transfer assemblies were inspected from five angles each. The cable study follows the winch drum, braided line and trailer hitch. [Patrol](../../current_dev/tests/test_surface_patrol.gd) and [Xylo](../../current_dev/tests/test_xylo.gd) check transfer alignment, the tow endpoints and the timing of the lamps.
- The ten patrol jobs have separate service attachments and projected labels. Seventeen approaches were checked at four distances. The [range test](../../current_dev/tests/test_combat.gd) checks the trainer’s bank against its original path.
- The pressure and shutter cues were sampled against the recorded sound envelopes. The [playback checks](../../current_dev/tests/test_polish_render_audio.gd) cover the catch, hold, pause and release.
- For deployed units, [Vespera](../../current_dev/tests/test_vespera.gd) checks eight corners of each pod at six times. All 80 seeded launches held at least 0.68 m of structural clearance.
- The foundry tug, ward transport and maintenance tow now turn into formation during the approach. [Orbital tests](../../current_dev/tests/test_orbital_arrival.gd) follow the same ships at 30, 45 and 120 Hz. At activation, with the instruments hidden and animated light phases held constant, zero pixels exceeded the 0.02 combined color threshold in the 1,560 × 490 comparison area on either renderer across all six sectors.
- N039, N052 and N056 use three [modeled service assemblies](../../tools/fleet/build_service_fittings.py). The tow, trailer and relay each use one surface. The fit check traced 90, 245 and 201 pieces respectively to their supports. A second check followed both ends of the cable through 131 poses. The largest position error was under 0.4 mm.

## Five rounds

### N001

**Rounded boulder** · [scripts/asteroid_art.gd](../../current_dev/scripts/asteroid_art.gd)

1. **Observation**  The silhouette is evenly knobbled and every face carries equally prominent craters.
2. **Structure**  Carve a dominant basin into one shoulder and break its rim with smaller impacts.
3. **Surface and light**  Darken the basin and pick out narrow sunlit crests in pale silicate.
4. **In context**  Keep the uneven silhouette within the existing swept sphere at every rotation.
5. **Change**  ~~Carve an asymmetric main basin and check the rounded profile through a full spin.~~

### N002

**Tall boulder** · [scripts/asteroid_art.gd](../../current_dev/scripts/asteroid_art.gd)

1. **Observation**  Stretched facets and straight bands run up the whole upright rock.
2. **Structure**  Break the columns with a sheared crown and an offset lower mass.
3. **Surface and light**  Expose a darker band below the broken cap and scatter bright grit sparingly.
4. **In context**  Retain clearance at both tips through the entire tumbling cycle.
5. **Change**  ~~Introduce a broken crown and distinct lower shoulder, checking both extremes for clearance.~~

### N003

**Broad boulder** · [scripts/asteroid_art.gd](../../current_dev/scripts/asteroid_art.gd)

1. **Observation**  The wide rock has a squashed, soft profile with smooth shoulders.
2. **Structure**  Cut asymmetric terraces into one flank and leave a broad broken plane.
3. **Surface and light**  Use layered shale-like values and deep contact shadows below terraces.
4. **In context**  Keep leading edges readable during a fast lateral pass and in distant batches.
5. **Change**  ~~Cut stepped flank planes and inspect the silhouette at near and distant detail levels.~~

### N004

**Oblate giant** · [scripts/asteroid_art.gd](../../current_dev/scripts/asteroid_art.gd)

1. **Observation**  The giant looks like a small stone scaled up, with the same pits.
2. **Structure**  Build a deep equatorial ledge around a heavily battered core.
3. **Surface and light**  Keep ledges matte and dusty, with a distinct day and night side.
4. **In context**  Check the profile from below during ascent without changing the protected exit path.
5. **Change**  ~~Cut a broad equatorial shelf and verify its scale against smaller nearby rocks.~~

### N005

**Double giant** · [scripts/asteroid_art.gd](../../current_dev/scripts/asteroid_art.gd)

1. **Observation**  The second giant reads as one elongated lump with a faint waist.
2. **Structure**  Differentiate the two lobes with a narrower, rubble-filled contact saddle.
3. **Surface and light**  Shade the saddle with accumulated dark dust and occasional fresh chips.
4. **In context**  Retain both lobes at long range, including the reduced-detail mesh.
5. **Change**  ~~Separate two uneven lobes around a shaded saddle and check the far silhouette.~~

### N006

**Glacial rocks** · [scripts/asteroid_art.gd](../../current_dev/scripts/asteroid_art.gd)

1. **Observation**  Ice resembles blue paint on the same porous gray stones.
2. **Structure**  Trace packed frost into pits and expose clear fractures on the crests.
3. **Surface and light**  Balance blue absorption in thick ice with milky fractures and subdued grazing reflections.
4. **In context**  Keep the blue glacial silhouette readable against glare and at low quality.
5. **Change**  ~~Add recessed frost and fractured blue highlights across the glacial variants.~~

### N007

**Mineral-bearing rock** · [scripts/asteroid.gd](../../current_dev/scripts/asteroid.gd)

1. **Observation**  Amber covers the entire body and thin loops look hand drawn.
2. **Structure**  Break mineral seams into short, clustered inclusions concentrated around exposed faces.
3. **Surface and light**  Show amber metal glints where short exposed seams meet dark oxide.
4. **In context**  Retain unmistakable amber patches at cockpit distance and on the dark hemisphere.
5. **Change**  ~~Restrict amber veins to irregular deposits while preserving mineral identification from the cockpit.~~

### N008

**Volatile rock** · [scripts/asteroid.gd](../../current_dev/scripts/asteroid.gd)

1. **Observation**  A solid purple wash and glowing loops overpower the stone.
2. **Structure**  Expose a few vivid magenta fissures in dark, fractured crust.
3. **Surface and light**  Keep magenta heat behind a thin black crust with uneven luminous openings.
4. **In context**  Retain the magenta warning in peripheral vision without masking the fuse.
5. **Change**  ~~Replace the purple wash with broken luminous fissures and check fuse contrast.~~

### N009

**Indestructible rock** · [scripts/asteroid.gd](../../current_dev/scripts/asteroid.gd)

1. **Observation**  The dull orange body reads too much like collectible ore.
2. **Structure**  Give dense oxidized plates broad rusty faces and dark veinless breaks.
3. **Surface and light**  Use burnt ochre patches and low-specularity dark stone between rusty slabs.
4. **In context**  Distinguish rust from reward amber even when only a few pixels are visible.
5. **Change**  ~~Build a matte rust-and-basalt surface that remains distinct from valuable ore.~~

### N010

**Crater rims and cracks** · [scripts/asteroid_art.gd](../../current_dev/scripts/asteroid_art.gd)

1. **Observation**  White hairlines run around every crater like drafting marks.
2. **Structure**  Interrupt concentric rings at landslides and seat broken edges in shallow recesses.
3. **Surface and light**  Catch light on interrupted ridges while deeper cracks absorb it.
4. **In context**  Let fine ridges fade through the mip levels without bright grazing artifacts.
5. **Change**  ~~Replace drawn crater loops with interrupted, shaded edges attached to the stone.~~

### N011

**Regolith texture** · [assets/ground/regolith.png](../../current_dev/assets/ground/regolith.png)

1. **Observation**  The seam channel contains continuous loops of evenly spaced meandering lines.
2. **Structure**  Separate scattered ejecta, granular grit and branching mineral inclusions across the packed channels.
3. **Surface and light**  Pack multiscale grain, discontinuous mineral masks and crater relief with distinct tonal ranges.
4. **In context**  Check the tile on both large rocks and small debris at every mip level.
5. **Change**  ~~Repack the texture with irregular mineral seams, granular relief and tile-safe crater detail.~~

### N012

**Rock relief and mineral lighting** · [shaders/regolith_surface.gdshaderinc](../../current_dev/shaders/regolith_surface.gdshaderinc)

1. **Observation**  Pits look stamped into both lit and shaded faces with equal contrast.
2. **Structure**  Use height gradients to separate raised crater walls from sunken floors.
3. **Surface and light**  Turn height into shaded slopes and attenuate indirect return in deep cavities.
4. **In context**  Use stable filtered slopes as the pilot passes from distant orbit to grazing incidence.
5. **Change**  ~~Couple filtered relief normals to stronger cavity occlusion and inspect the terminator during rotation.~~

### N013

**Intact rock shading** · [shaders/regolith.gdshader](../../current_dev/shaders/regolith.gdshader)

1. **Observation**  The stone terminator stays bright across deep shadowed planes.
2. **Structure**  Anchor the illuminated hemisphere to one directional source with weaker ambient return.
3. **Surface and light**  Reduce ambient emission and keep near-black occlusion under overhangs.
4. **In context**  Keep opaque depth on intact rocks without extra texture passes on low-end devices.
5. **Change**  ~~Rebalance directional illumination and ambient return while retaining the opaque depth pass.~~

### N014

**Rock fragment shading** · [shaders/regolith_fragment.gdshader](../../current_dev/shaders/regolith_fragment.gdshader)

1. **Observation**  Newly broken chips retain the same dark crust and crater pattern everywhere.
2. **Structure**  Expose rough fracture interiors beneath a thin rim of weathered parent material.
3. **Surface and light**  Light fresh fracture faces more strongly than the weathered exterior.
4. **In context**  Preserve the fragment opacity curve with no opaque residue at final fade.
5. **Change**  ~~Shade newly exposed facets differently and verify complete fade on the debris timeline.~~

### N015

**Rock shattering** · [scripts/rock_breakup.gd](../../current_dev/scripts/rock_breakup.gd)

1. **Observation**  A cluster of identical whole asteroids appears where a large rock broke.
2. **Structure**  Stretch and shear the fragments into splinters and slab-shaped chunks of different sizes.
3. **Surface and light**  Vary dust and fracture values within the parent material’s color family.
4. **In context**  Separate large slabs slowly and let small chips spin faster within current counts.
5. **Change**  ~~Replace miniature whole rocks with irregular spinning slabs and retain the breakup budget.~~

### N016

**Orbital belt** · [scripts/belt_backdrop.gd](../../current_dev/scripts/belt_backdrop.gd)

1. **Observation**  Even angular spacing makes the distant field look like confetti.
2. **Structure**  Vary clustering, apparent size and spin across neighboring sections.
3. **Surface and light**  Reduce far-field contrast gradually and retain distinct sun-facing facets.
4. **In context**  Keep current batching and deterministic rotation while varying apparent grouping by section.
5. **Change**  ~~Vary deterministic clusters and scale distribution without adding batches.~~

### N017

**Peripheral belt** · [scripts/belt_backdrop.gd](../../current_dev/scripts/belt_backdrop.gd)

1. **Observation**  The belt thins conspicuously at 2250 metres with only eighteen peripheral rocks visible.
2. **Structure**  Spread the outer belt around the pilot’s lateral viewing cone without closing the flight path.
3. **Surface and light**  Shade distant peripheral faces softly enough to avoid flickering specks at the screen edge.
4. **In context**  Maintain at least twenty peripheral rocks at 2250 metres under the existing visual check.
5. **Change**  ~~Redistribute outer rocks and rerun the density check at 2250 metres.~~

### N018

**Cryo belt** · [scripts/belt_backdrop.gd](../../current_dev/scripts/belt_backdrop.gd)

1. **Observation**  Large blue rocks appear equally prominent across several depth layers.
2. **Structure**  Reserve the largest silhouettes for irregular groups well outside the protected route.
3. **Surface and light**  Add scattered cold highlights over a dark, blue-gray field with restrained ambient exposure.
4. **In context**  Preserve the ascent, exit and giant clearance checks at every quality tier.
5. **Change**  ~~Cluster glacial giants off the flight path and check both transition clearances.~~

### N019

**Xylo hive** · [scripts/hive_backdrop.gd](../../current_dev/scripts/hive_backdrop.gd)

1. **Observation**  Evenly spaced, bright eggs repeat in a tunnel around isolated mothers.
2. **Structure**  Cluster eggs loosely around drifting maternal bodies while preserving transit clearance.
3. **Surface and light**  Darken distant shells and reserve wet highlights for near silhouettes.
4. **In context**  Keep the clear approach tunnel, exit and stable low-end instance budget.
5. **Change**  ~~Group eggs loosely around mothers and verify the path through the hive.~~

### N020

**Protected brood warning** · [scripts/egg_ship.gd](../../current_dev/scripts/egg_ship.gd)

1. **Observation**  The spinning egg blocks the middle words of its own hold-fire warning.
2. **Structure**  Place the warning above the maximum rotating shell envelope.
3. **Surface and light**  Keep the safety text pale coral against dark glaze and a narrow shadow.
4. **In context**  Scale at close approach and retain a clear hold-fire cue up to 200 metres.
5. **Change**  ~~Clear the rotating shell with a height-aware warning and test near and far readability.~~

### N021

**Credit hoop** · [scripts/credit_hoops.gd](../../current_dev/scripts/credit_hoops.gd)

1. **Observation**  A luminous green torus, flat arrows and oversized payout float together.
2. **Structure**  Build a segmented recovery hoop with recessed inward lights and a clear centre.
3. **Surface and light**  Seat green glass indicators into a brushed alloy rim with dark recessed joints.
4. **In context**  Leave the 4.8 metre opening clear and hide payout before it fills the cockpit.
5. **Change**  ~~Build a segmented alloy hoop with recessed green guides and a range-limited payout.~~

### N022

**Shield supply** · [scripts/supply_pickup.gd](../../current_dev/scripts/supply_pickup.gd)

1. **Observation**  The cyan outlined box, plus and hexagon look like a floating icon.
2. **Structure**  Fit a cross-shaped charge indicator into a reinforced six-sided case.
3. **Surface and light**  Set cyan glass behind machined edge guards and recess the charge cross.
4. **In context**  Keep the cyan cross readable throughout rotation and preserve the 3.2 metre pickup radius.
5. **Change**  ~~Create a six-sided shield case with recessed cyan crosses visible from opposing sides.~~

### N023

**Ordnance supply** · [scripts/supply_pickup.gd](../../current_dev/scripts/supply_pickup.gd)

1. **Observation**  Two empty bars float on a wire cube in a thin amber diamond.
2. **Structure**  Seat a pair of covered canisters in an angular transport cradle.
3. **Surface and light**  Use warm clamp hardware and paired amber status windows on a scuffed dark case.
4. **In context**  Read both amber indicators from alternate viewing angles during a fast pass.
5. **Change**  ~~Fit the two covered canisters into a scuffed cradle with paired amber indicators.~~

### N024

**Flare supply** · [scripts/supply_pickup.gd](../../current_dev/scripts/supply_pickup.gd)

1. **Observation**  One pink wire bar barely stands out inside a floating octagon.
2. **Structure**  House a single sealed cartridge inside an octagonal protective case.
3. **Surface and light**  Set one rose-colored lamp beneath a protective cover with a contrasting steel rim.
4. **In context**  Keep the single rose indicator recognizable in silhouette at cockpit scale.
5. **Change**  ~~Build a protected single-cartridge case with a recessed pink lamp and distinct octagonal edges.~~

### N025

**Recoverable mineral** · [scripts/mineral_pickup.gd](../../current_dev/scripts/mineral_pickup.gd)

1. **Observation**  A green octahedron floats inside a detached orange polygon.
2. **Structure**  Expose offset crystal faces and chipped inclusions in a weathered mineral matrix.
3. **Surface and light**  Keep deep green transmission with brighter fractured edges and short amber inclusions.
4. **In context**  Maintain the 2.6 metre collection test and avoid sparkling when the mineral shrinks.
5. **Change**  ~~Replace the wire octahedron with a chipped green crystal cluster carrying short amber seams.~~

### N026

**Nutrient pod** · [scripts/mineral_pickup.gd](../../current_dev/scripts/mineral_pickup.gd)

1. **Observation**  Bright yellow bands overwhelm the featureless low-detail yellow egg.
2. **Structure**  Use the close egg shell with uneven translucent grooves enclosing an amber core.
3. **Surface and light**  Let amber light through thin membrane sections and darken the recessed organic folds.
4. **In context**  Hold a distinct silhouette while tumbling and retain the twelve second expiry.
5. **Change**  ~~Render a detailed nutrient shell and verify membrane contrast at pickup range.~~

### N027

**Tractor tether** · [scripts/mineral_pickup.gd](../../current_dev/scripts/mineral_pickup.gd)

1. **Observation**  At an oblique angle the hairline ends well short of the pilot.
2. **Structure**  Connect both endpoints with a tapered field aligned in local space.
3. **Surface and light**  Fade soft teal scatter between the illuminated anchor and the receiving end.
4. **In context**  Span the full off-axis 32 metre range and vanish on obstruction or collection.
5. **Change**  ~~Align a tapered beam in local space and verify both endpoints at an oblique angle.~~

### N028

**Route entrance and exit lamps** · [scripts/ground_branch.gd](../../current_dev/scripts/ground_branch.gd)

1. **Observation**  Tiny stacked orange boxes disappear against the terrain well before the fork.
2. **Structure**  Anchor shielded lanterns on broad footings at each edge of the route.
3. **Surface and light**  Protect a bright amber lens behind a dark hood and weathered mounting plate.
4. **In context**  Keep all four fixtures anchored to terrain or sea level and visible during approach.
5. **Change**  ~~Replace stacked boxes with anchored amber lanterns and verify both fork and rejoin visibility.~~

### N029

**Vespera boarding flares** · [scripts/vespera_boarding.gd](../../current_dev/scripts/vespera_boarding.gd)

1. **Observation**  Three oversized flare labels overlap above identical glowing orange pegs.
2. **Structure**  Set numbered, individually extinguishable signal lamps on grounded terminal housings.
3. **Surface and light**  Enclose each warm flare in a shaded base with soft amber spill.
4. **In context**  Bound label width against nine metre spacing and extinguish each group independently.
5. **Change**  ~~Build three hooded flares and constrain each numbered label to its own projected gap.~~

### N030

**Laser web nodes** · [scripts/web_node.gd](../../current_dev/scripts/web_node.gd)

1. **Observation**  Squares and concentric circles resemble two floating bullseyes.
2. **Structure**  Model inset optical ports in a solid gimbal housing facing the opposite node.
3. **Surface and light**  Set a red aperture inside dark alloy, with a subdued cyan status lens.
4. **In context**  Keep the optical housing inside the existing 1.5 metre contact radius.
5. **Change**  ~~Create solid recessed optical nodes and check opposing alignment in both web states.~~

### N031

**Laser web warning** · [scripts/laser_web.gd](../../current_dev/scripts/laser_web.gd)

1. **Observation**  Thin amber dashes flicker in empty space without an obvious source.
2. **Structure**  Project intermittent pilot pulses from charging lenses along the future beam path.
3. **Surface and light**  Scatter short amber pulses in an uneven haze, with stronger light at the ports.
4. **In context**  Preserve 1.2 seconds of unmistakable advance warning before any damage.
5. **Change**  ~~Project animated amber pilot pulses with a sustained source before activation.~~

### N032

**Active laser web** · [scripts/laser_web.gd](../../current_dev/scripts/laser_web.gd)

1. **Observation**  A thin red line barely changes the silhouette of the warning.
2. **Structure**  Connect opposing lenses with a bright continuous core inside a narrow scattering envelope.
3. **Surface and light**  Grade a pale red core into a thin envelope of crimson scattering.
4. **In context**  Match the 0.45 metre hazard and extinguish both ends immediately when disabled.
5. **Change**  ~~Join both ports with a continuous red scattering beam and confirm shutdown on disarm.~~

### N033

**City gate warning** · [scripts/city_laser_gate.gd](../../current_dev/scripts/city_laser_gate.gd)

1. **Observation**  Repetitive dashed rows appear disconnected from the much larger tower lamps.
2. **Structure**  Launch dim pilot pulses through aperture slots at each moving row.
3. **Surface and light**  Run warm amber scatter from each port while keeping the center passage dark.
4. **In context**  Keep the warning visible during its two second cycle without lighting the safe center.
5. **Change**  ~~Add port-based amber previews for every moving lane and verify the untouched passage.~~

### N034

**City gate discharge** · [scripts/city_laser_gate.gd](../../current_dev/scripts/city_laser_gate.gd)

1. **Observation**  Eleven hairline rays stop abruptly at the central safe lane.
2. **Structure**  Project a thin radiant core and taper the scattering at the lane boundary.
3. **Surface and light**  Give opposing banks cyan and magenta scattering with narrower, hotter cores.
4. **In context**  Track the moving 0.22 metre beam radius and preserve 5.5 metres of half-clearance.
5. **Change**  ~~Render tapered cyan and magenta columns whose ends match the existing safe corridor.~~

### N035

**City gate emitter response** · [scripts/gate_emitter.gd](../../current_dev/scripts/gate_emitter.gd)

1. **Observation**  Bright tower bands stay lit even while the adjacent rows are inactive.
2. **Structure**  Tie lens brightness to charging, firing and temporary shutdown at each tower.
3. **Surface and light**  Recess the hot lens within the existing projector and dim it between pulses.
4. **In context**  Reflect charging, firing and jammed phases separately without moving the collision post.
5. **Change**  ~~Couple aperture brightness to each gate state and verify independent jamming and shutdown.~~

### N036

**Rescue cargo and relay** · [scripts/rescue_run.gd](../../current_dev/scripts/rescue_run.gd)

1. **Observation**  The same small shuttle appears below large names across four rescue missions.
2. **Structure**  Link compact identifiers and the relay cue to visible service markers on the cargo.
3. **Surface and light**  Keep translucent green identifiers above shaded cargo and distinguish hostile battery warnings.
4. **In context**  Clamp text height through approach and separate the battery and cargo identifiers.
5. **Change**  ~~Constrain projected label size and offset rescue identifiers clear of equipment and targets.~~

### N037

**Rescue transfer light** · [scripts/rescue_run.gd](../../current_dev/scripts/rescue_run.gd)

1. **Observation**  The cargo craft has no visible beacon near the designated transfer point.
2. **Structure**  Add a focused lamp on the transfer side aimed at the rendezvous marker.
3. **Surface and light**  Use a small, focused green lamp behind protective side glazing.
4. **In context**  Keep the 1.7 metre hold zone, existing progress display and two second timing.
5. **Change**  ~~Fit recessed approach lights facing the original transfer points and verify the hold cue.~~

### N038

**Civilian rescue convoy** · [scripts/rescue_convoy.gd](../../current_dev/scripts/rescue_convoy.gd)

1. **Observation**  The ward transport, tug and clinic boat differ only by floating text.
2. **Structure**  Associate distinct service lights and compact identifiers with each civilian role.
3. **Surface and light**  Keep service colors muted beside warm passenger windows and subdued identification lamps.
4. **In context**  Scale even the longest convoy names to fit the camera during a detour.
5. **Change**  ~~Give each convoy role an attached identifying module and constrain text during side passes.~~

### N039

**Maintenance tow** · [scripts/rescue_convoy.gd](../../current_dev/scripts/rescue_convoy.gd)

1. **Observation**  A hairline ends in empty space between two identical shuttles.
2. **Structure**  Terminate a tensioned cable in visible couplers on both hulls.
3. **Surface and light**  Give the cable a restrained braided highlight and darker sleeves where it enters the couplers.
4. **In context**  Keep both anchors attached during motion, including the 1.5 scale trailer.
5. **Change**  ~~Fit a solid cable and couplers between actual hull surfaces and inspect both ends.~~

### N040

**Clinic escort marker** · [scripts/rescue_convoy.gd](../../current_dev/scripts/rescue_convoy.gd)

1. **Observation**  A hidden formation marker leaves the escort position dependent on the overlay.
2. **Structure**  Connect the clinic craft’s wing light visually to the designated escort side.
3. **Surface and light**  Place a green guide light in a dark recessed wing socket.
4. **In context**  Light only during the available escort window and retain the 1.1 metre tolerance.
5. **Change**  ~~Pulse a clinic wing light during the active escort window and confirm prompt alignment.~~

### N041

**Patrol and contract cues** · [scripts/surface_patrol.gd](../../current_dev/scripts/surface_patrol.gd)

1. **Observation**  Gates for unrelated jobs present the same open green circle and floating word.
2. **Structure**  Use physically seated status lights and compact labels tied to each contract stage.
3. **Surface and light**  Illuminate hardware selectively around each threshold and keep compact green text above the silhouette.
4. **In context**  Keep all stage labels legible above the 3.35 metre crossing zone.
5. **Change**  ~~Scale labels above the patrol hardware and check readability during every contract stage.~~

### N042

**Patrol survival pod** · [scripts/surface_patrol.gd](../../current_dev/scripts/surface_patrol.gd)

1. **Observation**  The orange pod appears suspended inside identical rings for rescue, freight and survey.
2. **Structure**  Give the central pod distinct distress, cargo and survey lamp patterns.
3. **Surface and light**  Nest the job lamps against the orange pressure shell in dark steel collars.
4. **In context**  Retain the existing reduced ring size and clear the service pod on collection.
5. **Change**  ~~Fit individual lamp housings to patrol capsules and render rescue, freight and survey side by side.~~

### N043

**Training flyby** · [scripts/range_target.gd](../../current_dev/scripts/range_target.gd)

1. **Observation**  The trainer always faces the camera and rolls independently of its sideways drift.
2. **Structure**  Coordinate the visual bank with lateral acceleration while retaining sight of the canopy.
3. **Surface and light**  Preserve the trainer’s pale panels, dark canopy and visible training markings as it banks.
4. **In context**  Keep the existing training path and hitbox while banking the visible body.
5. **Change**  ~~Synchronize the trainer’s visual bank with its drift and verify unchanged target placement.~~

### N044

**Signal interception lens** · [shaders/relay_lens.gdshader](../../current_dev/shaders/relay_lens.gdshader)

1. **Observation**  A flat luminous pupil ring and identical dial ticks flatten the glass.
2. **Structure**  Recess the aperture blades behind a curved reflective cover with a stepped bezel.
3. **Surface and light**  Shade aperture leaves separately and distort reflections over smoked optical glass.
4. **In context**  Time the aperture catch and pupil adjustment to the sound and avoid corner clipping.
5. **Change**  ~~Layer aperture blades, smoked glass and curved reflections through the existing shutter animation.~~

### N045

**Cabin handprint** · [shaders/cabin_print.gdshader](../../current_dev/shaders/cabin_print.gdshader)

1. **Observation**  Straight rounded fingers and black palm lines resemble a stamped rubber glove.
2. **Structure**  Separate fingertip and knuckle contact patches and articulate the palm pressure zones.
3. **Surface and light**  Use moist pressure patches, broken ridges and a thin condensation film between fingertips.
4. **In context**  Preserve contact timing and let residue trail behind the dragging palm.
5. **Change**  ~~Reshape unequal finger pads, vary contact pressure and leave a fading condensation smear.~~

### N046

**Transmission interruption** · [scripts/signal_interference.gd](../../current_dev/scripts/signal_interference.gd)

1. **Observation**  The lens jumps abruptly in scale and the mist fades as a uniform disk.
2. **Structure**  Stage the lens approach and mist deposition around their existing sound cues.
3. **Surface and light**  Balance the interruption against the sky and instrument exposure without washing out gauges.
4. **In context**  Retain pause, cancellation, voice timing and the HUD’s foreground order.
5. **Change**  ~~Smooth the signal approach and release, then check contact against audio, pause and cancellation.~~

### N047

**Ignis mold carrier** · [scripts/rescue_run.gd](../../current_dev/scripts/rescue_run.gd)

1. **Observation**  A smooth passenger shuttle carries no visible industrial load beside the battery.
2. **Structure**  Seat a heat-stained casting tray in a sturdy cargo saddle.
3. **Surface and light**  Use oxidized iron beneath worn orange retention brackets and cooler cast molds.
4. **In context**  Keep the tray fixed while separating the civilian marker from the nearby battery.
5. **Change**  ~~Fit a supported mold tray and keep its label separate from the battery cue.~~

### N048

**Cryo power tender** · [scripts/rescue_run.gd](../../current_dev/scripts/rescue_run.gd)

1. **Observation**  The bare hull offers no visual sign of its power-transfer role.
2. **Structure**  Mount two insulated battery packs against a recessed transfer socket.
3. **Surface and light**  Use ivory insulation and recessed cyan charge windows with darker bus housings.
4. **In context**  Keep the pack clear of the wing indicator during the two second transfer.
5. **Change**  ~~Mount an insulated power bank above the tender’s visible transfer socket.~~

### N049

**Xylo air reeds** · [scripts/rescue_run.gd](../../current_dev/scripts/rescue_run.gd)

1. **Observation**  The orange rescue capsule conceals the reeds the pilot must collect.
2. **Structure**  Secure a bundle of vented reed containers against the pod.
3. **Surface and light**  Show natural reed greens through translucent sleeves and subdued amber straps.
4. **In context**  Match pallet placement to the 4.2 metre collection check and clear it immediately on pickup.
5. **Change**  ~~Attach a green reed pallet to the capsule and verify sweep collection.~~

### N050

**Thalassa tow cradle** · [scripts/rescue_run.gd](../../current_dev/scripts/rescue_run.gd)

1. **Observation**  The supposed cradle has no visible frame or coupling.
2. **Structure**  Clamp a short braced recovery frame around the lower hull.
3. **Surface and light**  Use salt-darkened steel with polished wear at the contact pads.
4. **In context**  Keep the receiving side clear through approach and the full transfer hold.
5. **Change**  ~~Fit a braced recovery cradle with visible coupling pads clear of the receiving side.~~

### N051

**Kharon pad courier** · [scripts/rescue_run.gd](../../current_dev/scripts/rescue_run.gd)

1. **Observation**  Nothing distinguishes the courier from the larger power tender.
2. **Structure**  Attach a flat, strapped cargo pallet low against the transport.
3. **Surface and light**  Set ochre securing bands into the fine seam of the low cargo case.
4. **In context**  Retain the ordinary Kharon handoff path and keep cargo visible below the marker.
5. **Change**  ~~Strap a low delivery pallet to the courier and check the standard handoff.~~

### N052

**Kharon hardwire relay** · [scripts/rescue_run.gd](../../current_dev/scripts/rescue_run.gd)

1. **Observation**  The relay shuttle hovers inside the walker legs and the blocked label becomes unreadable.
2. **Structure**  Seat a fixed communications mast and covered terminal on the service platform.
3. **Surface and light**  Give the terminal a recessed signal lamp and dark antenna joints.
4. **In context**  Keep the relay clear of the walker’s swept legs and preserve its encounter timing.
5. **Change**  ~~Replace the hovering shuttle with a seated relay clear of the walker and its label.~~

### N053

**Ignis foundry tug** · [scripts/rescue_convoy.gd](../../current_dev/scripts/rescue_convoy.gd)

1. **Observation**  The narrow passenger hull has no visible towing structure.
2. **Structure**  Add a heavy stern yoke and reinforced shoulder plates.
3. **Surface and light**  Break heavy oxidized steel into bright, worn contact surfaces and soot-dark cavities.
4. **In context**  Seat both shoulders against the hull throughout the pilot-relative convoy motion.
5. **Change**  ~~Add a fitted towing yoke and dark shoulder plates to distinguish the foundry tug.~~

### N054

**Cryo ward transport** · [scripts/rescue_convoy.gd](../../current_dev/scripts/rescue_convoy.gd)

1. **Observation**  The ward has the same clear bubble roof as every civilian transport.
2. **Structure**  Enclose the medical module with opaque side bays and a raised service roof.
3. **Surface and light**  Use insulated ivory panels with narrow cold-blue internal lighting.
4. **In context**  Keep the ward silhouette and label readable at the normal 69 metre offset.
5. **Change**  ~~Add enclosed insulated ward bays and subdued cold service lamps.~~

### N055

**Xylo clinic boat** · [scripts/rescue_convoy.gd](../../current_dev/scripts/rescue_convoy.gd)

1. **Observation**  The clinic boat lacks a visible treatment compartment or identification light.
2. **Structure**  Nest treatment pods against the cabin sides and seat a clinic lamp above them.
3. **Surface and light**  Suggest a sealed treatment interior with diffused green lamps behind dark glazing.
4. **In context**  Maintain visibility through the detour while the boat shifts farther from the flight lane.
5. **Change**  ~~Integrate treatment modules and a clinic lamp visible in both normal and detour views.~~

### N056

**Thalassa maintenance tow** · [scripts/rescue_convoy.gd](../../current_dev/scripts/rescue_convoy.gd)

1. **Observation**  The forward and trailing craft are the same model at different scales.
2. **Structure**  Give the lead craft a winch and the trailer a broad machinery deck.
3. **Surface and light**  Mix scuffed tool steel with small warm hazard markers near the deck edge.
4. **In context**  Maintain the existing hull separation and clear the cable throughout the tow.
5. **Change**  ~~Fit a forward winch and broad machinery trailer and check cable clearance.~~

### N057

**Slalom** · [scripts/surface_patrol.gd](../../current_dev/scripts/surface_patrol.gd)

1. **Observation**  Entry and subsequent slalom rings have identical edges regardless of turn direction.
2. **Structure**  Light the inner fixtures progressively on the approach side.
3. **Surface and light**  Use directional green glass lamps with dark occluding brows.
4. **In context**  Preserve three alternating gates at 74 metre intervals and update the lit side.
5. **Change**  ~~Mount directional green indicators and verify that all three slalom approaches remain clear.~~

### N058

**Patrol rescue** · [scripts/surface_patrol.gd](../../current_dev/scripts/surface_patrol.gd)

1. **Observation**  Only the SOS label distinguishes a stranded survivor from ordinary freight.
2. **Structure**  Seat an intermittent distress lamp on the rescue capsule.
3. **Surface and light**  Concentrate a warm rescue flash behind a protective amber dome.
4. **In context**  Keep the distress cue readable until the existing contact triggers collection.
5. **Change**  ~~Add a recessed amber distress beacon to the pod and clear it on rescue.~~

### N059

**Survey buoy** · [scripts/surface_patrol.gd](../../current_dev/scripts/surface_patrol.gd)

1. **Observation**  The survey object has no visible sensor beneath the reticle.
2. **Structure**  Fit a compact sensor aperture to the forward end of the pod.
3. **Surface and light**  Give the sensor dark optical glass and a recessed cyan confirmation light.
4. **In context**  Retain the 175 metre scan range, progress text and 1.35 second scan.
5. **Change**  ~~Fit a glass sensor aperture and verify the scan text never covers it.~~

### N060

**Fragile freight** · [scripts/surface_patrol.gd](../../current_dev/scripts/surface_patrol.gd)

1. **Observation**  The freight capsule looks occupied and lacks protective packaging.
2. **Structure**  Brace the pod with a transport frame that disappears upon collection.
3. **Surface and light**  Show dark padded rails against amber shipping straps.
4. **In context**  Hide the freight after collection and preserve the offset delivery gate.
5. **Change**  ~~Add a padded cargo brace that disappears with the pod at pickup.~~

### N061

**Formation escort** · [scripts/surface_patrol.gd](../../current_dev/scripts/surface_patrol.gd)

1. **Observation**  The escort craft drifts beside a detached patrol ring with no connection.
2. **Structure**  Aim a green wing lamp toward the existing formation opening.
3. **Surface and light**  Set a bright green light in a dark wingtip bezel.
4. **In context**  Keep the wing light readable through the two second formation hold.
5. **Change**  ~~Mount a green wing light toward the open formation ring and verify both approach sides.~~

### N062

**Repair tender** · [scripts/surface_patrol.gd](../../current_dev/scripts/surface_patrol.gd)

1. **Observation**  The maintenance tender has the same bare body as the escort.
2. **Structure**  Add a recessed service bay and working lights facing the rendezvous.
3. **Surface and light**  Use cold work lights in a recessed service bay and warmer hull markings.
4. **In context**  Leave the service position clear while the tender matches speed.
5. **Change**  ~~Add a recessed work bay and light the service side throughout the hold.~~

### N063

**Coolant siphon** · [scripts/surface_patrol.gd](../../current_dev/scripts/surface_patrol.gd)

1. **Observation**  An empty ring marks a vent without a visible cooling source.
2. **Structure**  Place short vent housings with narrow vapor wisps outside the crossing path.
3. **Surface and light**  Backlight a low-density condensation veil with green vent lamps.
4. **In context**  Keep vapor thin at the crossing and preserve the low-effects path.
5. **Change**  ~~Fit vent housings with restrained vapor and check visibility during the crossing.~~

### N064

**Civilian corridor** · [scripts/surface_patrol.gd](../../current_dev/scripts/surface_patrol.gd)

1. **Observation**  The ordinary slalom gate gives no visual cue for the protected crossing.
2. **Structure**  Give both passage thresholds paired civilian clearance lights.
3. **Surface and light**  Let two pale green lamps mark the corridor limits without bright free-floating shapes.
4. **In context**  Keep the exit visually distinct for the entire protected 185 metre stretch.
5. **Change**  ~~Add paired civilian passage lamps and verify entry and exit remain distinguishable.~~

### N065

**Stranded skiff** · [scripts/surface_patrol.gd](../../current_dev/scripts/surface_patrol.gd)

1. **Observation**  The stalled ship retains the same active appearance as a healthy escort.
2. **Structure**  Place a dim service indicator at the transfer hatch.
3. **Surface and light**  Use a weak amber fault lamp and a darkened deck.
4. **In context**  Preserve the transfer threshold and extinguish the fault light on resolution.
5. **Change**  ~~Integrate a dim fault lamp into the disabled skiff and verify its shutdown.~~

### N066

**Intercept bounty** · [scripts/surface_patrol.gd](../../current_dev/scripts/surface_patrol.gd)

1. **Observation**  Entry and exit resemble every other corridor gate from a distance.
2. **Structure**  Differentiate the bounty entry with inset amber markers on the green rim.
3. **Surface and light**  Pair a small amber lens with the established green gate illumination.
4. **In context**  Change the status cue at the existing entrance and exit stages.
5. **Change**  ~~Add amber inset markers and switch their appearance for the exit stage.~~

### N067

**Pirate skirmisher exhaust** · [scripts/pirate_skirmisher.gd](../../current_dev/scripts/pirate_skirmisher.gd)

1. **Observation**  The two long amber wires stay rigid and lengthen even during stun.
2. **Structure**  Seat compact tapering plumes directly inside the mechanical nacelles.
3. **Surface and light**  Keep a white-amber glint at the nozzle with subdued copper-colored exhaust.
4. **In context**  Keep both roots fixed through banking and dim during stun without changing engagement.
5. **Change**  ~~Replace amber wires with two nozzle-mounted, tapered wakes and inspect the stunned pose.~~

### N068

**Hive skirmisher wake** · [scripts/pirate_skirmisher.gd](../../current_dev/scripts/pirate_skirmisher.gd)

1. **Observation**  Two unsupported lime strands start in open space behind the small organism.
2. **Structure**  Bind finer, shorter streams to the actual pores on the abdominal tip.
3. **Surface and light**  Let a moist yellow-green pore catch light before the secretion fades.
4. **In context**  Shorten and dim the wake on stun and respect reduced effects.
5. **Change**  ~~Replace floating green trails with short pore-bound secretion wakes and check stun attenuation.~~

### N069

**Vespera civilian traffic** · [scripts/city_traffic.gd](../../current_dev/scripts/city_traffic.gd)

1. **Observation**  Identical passenger pods repeat at exact 260 metre intervals in each lane.
2. **Structure**  Stagger spacing, bank and silhouette within the existing four streams.
3. **Surface and light**  Vary the reflected light through slightly different bank angles and cabin orientations.
4. **In context**  Use deterministic per-pod variation while retaining bridge clearance, safe lanes and paused motion.
5. **Change**  ~~Vary spacing, bank and vertical drift deterministically and verify all 80 pods retain safe clearance.~~

### N070

**Contact binary** · [scripts/asteroid_art.gd](../../current_dev/scripts/asteroid_art.gd)

1. **Observation**  The small paired asteroid reads as one warped pale spindle.
2. **Structure**  Deepen a narrow, off-centre saddle between unequal angular lobes.
3. **Surface and light**  Accumulate pale regolith fines in a shadowed neck between darker independent masses.
4. **In context**  Keep both lobes visible in the distant mesh and within collision clearance.
5. **Change**  ~~Break the spindle into uneven lobes joined by a shaded rubble saddle.~~

### N071

**Sheared monolith** · [scripts/asteroid_art.gd](../../current_dev/scripts/asteroid_art.gd)

1. **Observation**  The upright shard resembles the rounded tall variant despite its angular name.
2. **Structure**  Expose a long fracture face flanked by broken, sharp shoulders.
3. **Surface and light**  Darken the fracture ledges and scatter fresh glints unevenly along split edges.
4. **In context**  Retain a broad cut plane as the shard tumbles at reduced detail.
5. **Change**  ~~Carve an angular face and check the broken shoulders from both sides.~~

### N072

**Equatorial disc** · [scripts/asteroid_art.gd](../../current_dev/scripts/asteroid_art.gd)

1. **Observation**  The flattened stone resembles a smooth white saucer from above.
2. **Structure**  Undercut a broken, uneven equatorial shelf and offset one side.
3. **Surface and light**  Grade surface roughness through the exposed thickness beneath the sunlit ledge.
4. **In context**  Keep the profile asymmetric at low detail and avoid a bright rim on glacial variants.
5. **Change**  ~~Undercut a fractured equatorial ledge and expose layers below the upper slab.~~
