# Surface models and creatures

[Back to the checklist](../ART_REVIEW.md#surface-models-and-creatures) · 146 / 146 completed

Settlements, industrial structures, terrain props, moving machinery, fauna, exposed organs and surface assemblies.

**Starting frames**

[Models 01](views/before-ground-models-01.jpg) · [Models 02](views/before-ground-models-02.jpg) · [Models 03](views/before-ground-models-03.jpg) · [Models 04](views/before-ground-models-04.jpg) · [Models 05](views/before-ground-models-05.jpg) · [Models 06](views/before-ground-models-06.jpg) · [Models 07](views/before-ground-models-07.jpg) · [Models 08](views/before-ground-models-08.jpg) · [Scene 01](views/before-ground-scene-01.jpg) · [Scene 02](views/before-ground-scene-02.jpg) · [Scene 03](views/before-ground-scene-03.jpg) · [Scene 04](views/before-ground-scene-04.jpg) · [Scene 05](views/before-ground-scene-05.jpg) · [Scene 06](views/before-ground-scene-06.jpg) · [Scene 07](views/before-ground-scene-07.jpg) · [V123 Ground 01](views/before-ground-v123-ground-01.jpg)

**Revised frames**

[G001 G007](views/after-ground-G001-G007.jpg) · [G008 G014](views/after-ground-G008-G014.jpg) · [G015 G021](views/after-ground-G015-G021.jpg) · [G022 G028](views/after-ground-G022-G028.jpg) · [G029 G035](views/after-ground-G029-G035.jpg) · [G036 G042](views/after-ground-G036-G042.jpg) · [G043 G049](views/after-ground-G043-G049.jpg) · [G050 G056](views/after-ground-G050-G056.jpg) · [G057 G063](views/after-ground-G057-G063.jpg) · [G064 G070](views/after-ground-G064-G070.jpg) · [G071 G077](views/after-ground-G071-G077.jpg) · [G078 G084](views/after-ground-G078-G084.jpg) · [G085 G091](views/after-ground-G085-G091.jpg) · [G092 G098](views/after-ground-G092-G098.jpg) · [G099 G105](views/after-ground-G099-G105.jpg) · [G106 G112](views/after-ground-G106-G112.jpg) · [G113 G142](views/after-ground-G113-G142.jpg) · [G143 G146](views/after-ground-G143-G146.jpg) · [Gear Detail](views/after-ground-gear-detail.jpg) · [Gear Fit](views/after-ground-gear-fit.jpg) · [Gear Renderers](views/after-ground-gear-renderers.jpg) · [Gear](views/after-ground-gear.jpg) · [Mauler Coat](views/after-ground-mauler-coat.jpg) · [Mauler Pass](views/after-ground-mauler-pass.jpg) · [Mauler Route](views/after-ground-mauler-route.jpg) · [Mauler](views/after-ground-mauler.jpg) · [Pursuit](views/after-ground-pursuit.jpg) · [Ridge Route](views/after-ground-ridge-route.jpg) · [Ridge](views/after-ground-ridge.jpg) · [Serpent](views/after-ground-serpent.jpg) · [Wing](views/after-ground-wing.jpg)

## Implementation and checks

- The five dish, mast and sensory assemblies were checked at 24 angles in 14 mounting configurations. All 90 measured road placements overlap the supporting ground by at least 0.22 m.
- Six tower bodies and their 18 wreck sections were checked for closed cut surfaces. All 1,463 cut points meet the matching neighboring section. Disconnected lights go dark. Across 558 placements on the main and alternate routes, every tower overlaps the supporting surface by at least 0.075 m.
- The Kharon walker uses the visible branch terrain. Four scenarios covered 10,416 stance samples. Recorded foot centers settled 0.024–0.025 m into the ground. Twelve sampled impacts reached the ground at 2.5 seconds.
- The Cryo and Kharon hulls use rigid links aligned with the terrain, with each corresponding hit surface moved alongside the visual part. The contact sweep covered 289,872 points per renderer. [Siege tests](../../current_dev/tests/test_siege_tactics.gd) include the rolling course and all three quality settings.
- The Tempest assembly maintained link contact to within 4 μm over 168,000 extreme leg poses. Goliath’s closed chest blocked all 28,350 samples through the seam. The open chest cleared all 450 central rays.
- The parasite skin has 52,768 triangles in one closed surface. [Xylo](../../current_dev/tests/test_xylo.gd) checks all eight suction lips against their wet impressions on the canopy.
- G117, G118 and G129 now have a continuous coat over bent elbows and knees, shorter hair around the muzzle, recessed eyes and five digits on each paw. The mauler’s mesh contact checks cover 112 poses. The revised model uses 8,732 fewer triangles across the same 26 mesh surfaces. All four paws rest within 1 cm of the floor in the grounded pose. [Serpent checks](../../current_dev/tests/test_burrow_serpent.gd) exercise the continuous skin, jaw attachments and tooth clearance. The burrow renders here are isolated from the ground to expose the buried portion.
- The [pursuit contact study](../../current_dev/tests/test_siege_tactics.gd) pairs each hull with its shadow on the actual slope or waves. Turning the course, increasing clearance and leaving the surface are covered separately.
- The landing supports compress and fold. Fourteen combinations of hull and berth put all 896 sampled sole vertices against the deck. The fitted saddles overlap the hull by 4 to 52 mm at the 28,672 points checked. Sixty-one folded poses cleared the upper hull surface.
- G041 is a continuous ice ridge with snow on its upper faces. The ridge replaces the visible base block. The route check sampled 717 placements including fork approaches.

## Five rounds

### G001

**Astra Station terminal** · [assets/ground/astra_terminal.glb](../../current_dev/assets/ground/astra_terminal.glb)

1. **Observation**  Thin ring spokes barely support a blank rectangular docking terminal.
2. **Structure**  Tie the concourse into the ring with structural trusses and roof bays.
3. **Surface and light**  Contrast dark service wells with weathered ribs and recessed work lights.
4. **In context**  Keep the approach corridor, crane travel and all berth clearances open.
5. **Change**  ~~Truss the ring connections and divide the terminal roof into service bays.~~

### G002

**Twin ground battery** · [assets/ground/battery.glb](../../current_dev/assets/ground/battery.glb)

1. **Observation**  The rounded housing and repeated gold bands make a toy silhouette.
2. **Structure**  Merge the cheeks into a low faceted casing and seat the sight.
3. **Surface and light**  Darken the sleeve recesses against brushed housings and dull the gold trim.
4. **In context**  Keep both sockets aligned as the head swivels above five bases.
5. **Change**  ~~Rebuild the twin housing as one armored casting with recessed working ends.~~

### G003

**Goliath body** · [assets/ground/bio_titan.glb](../../current_dev/assets/ground/bio_titan.glb)

1. **Observation**  Four straight limbs and disk pads overwhelm the rounded torso and tiny feet.
2. **Structure**  Arc the forelimbs into the shoulders and grow armored sockets around the pads.
3. **Surface and light**  Use occluded shell plates, muted lichen hues and warmer connective tissue.
4. **In context**  The torso must still expose both sacs and the heart opening.
5. **Change**  ~~Reshape the torso and forelimb roots into overlapping chitin with supported end plates.~~

### G004

**Goliath chest seal** · [assets/ground/bio_titan_sealed.glb](../../current_dev/assets/ground/bio_titan_sealed.glb)

1. **Observation**  A flat cut and exposed tube ends outline a separate chest patch.
2. **Structure**  Overlap its edge with the rib line and bury the cut ends.
3. **Surface and light**  Match adjacent shell pigmentation and deepen the shadow under overlapping ribs.
4. **In context**  Hide the heart from all tested angles until the actual interlock releases.
5. **Change**  ~~Blend the seal into the surrounding shell and check closed and exposed chest views.~~

### G005

**Brood egg** · [assets/ground/brood_egg.glb](../../current_dev/assets/ground/brood_egg.glb)

1. **Observation**  Perfect egg with cream ribbons resembles a holiday ornament.
2. **Structure**  Taper the tip and branch irregular ribs into a nesting foot.
3. **Surface and light**  Break the gloss into translucent dark red bands and fibrous raised seams.
4. **In context**  Preserve the infested red silhouette during slow rotation among intact clutches.
5. **Change**  ~~Model an asymmetric ribbed sac with a dark red membrane.~~

### G006

**Canopy parasite** · [assets/ground/canopy_parasite.glb](../../current_dev/assets/ground/canopy_parasite.glb)

1. **Observation**  Identical scoop pads and hard elbow bends interrupt an otherwise convincing animal.
2. **Structure**  Taper and fold the leg roots into the body, retaining contact anchors.
3. **Surface and light**  Vary the wet suction rims against a darker leathery mantle.
4. **In context**  Hold eight feet at the glass during the staggered latch and peel.
5. **Change**  ~~Blend the tapered legs into the ventral folds while retaining all eight contact points.~~

### G007

**Canyon substation** · [assets/ground/canyon_substation.glb](../../current_dev/assets/ground/canyon_substation.glb)

1. **Observation**  Two fans and round bottles sit on a smooth box.
2. **Structure**  Recess the fans in a framed roof and connect the tanks to the housing.
3. **Surface and light**  Shadow the fan wells and separate painted covers from bare service metal.
4. **In context**  Retain the roof under the existing collision probe on the canyon slope.
5. **Change**  ~~Frame the fan wells and seat the side tanks in a single reinforced enclosure.~~

### G008

**Astra cargo gantry** · [assets/ground/cargo_gantry.glb](../../current_dev/assets/ground/cargo_gantry.glb)

1. **Observation**  A pair of thin rails suspends a huge unrestrained crate.
2. **Structure**  Give the carriage a bridged frame, lifting yoke and captive cable ends.
3. **Surface and light**  Use dark cable steel and scuffed ochre panels against the carriage frame.
4. **In context**  Keep the lift and trolley bones independent throughout their full travel.
5. **Change**  ~~Brace the travelling lift and attach the suspended cargo to a working yoke.~~

### G009

**Cryo drilling station** · [assets/ground/cryo_borehead.glb](../../current_dev/assets/ground/cryo_borehead.glb)

1. **Observation**  Four bare uprights and evenly spaced bars read as a ladder.
2. **Structure**  Brace the derrick into the machinery deck and collar its central spine.
3. **Surface and light**  Cool the frost-exposed frame while keeping the sheltered guide dark.
4. **In context**  Leave a clear sky gap between the frame legs at flight distance.
5. **Change**  ~~Triangulate the derrick and seat the central guide in its base.~~

### G010

**Frost cushion** · [assets/ground/cryo_frost_cushion.glb](../../current_dev/assets/ground/cryo_frost_cushion.glb)

1. **Observation**  Teal spheres carry uniform light bulbs instead of growth.
2. **Structure**  Break the outline into uneven lobes, clustered buds and a rooted skirt.
3. **Surface and light**  Shade blue-green lobes from the roots up to pale, translucent buds.
4. **In context**  Keep a solid center and flexible tips at the edge of the slope.
5. **Change**  ~~Replace the glowing balls with shaded lobes and clusters of pale buds.~~

### G011

**Cryo greenhouse** · [assets/ground/cryo_greenhouse.glb](../../current_dev/assets/ground/cryo_greenhouse.glb)

1. **Observation**  Three blue domes intersect on featureless concrete cylinders.
2. **Structure**  Link the drums with a jointed service passage and framed entry.
3. **Surface and light**  Alternate shaded mullions with cool glazing and dark recessed doors.
4. **In context**  Keep the access connection visible from both directions above banked snow.
5. **Change**  ~~Connect the greenhouse drums with a recessed framed access passage.~~

### G012

**Cryo observatory** · [assets/ground/cryo_observatory.glb](../../current_dev/assets/ground/cryo_observatory.glb)

1. **Observation**  A single tube protrudes through an intact glass hemisphere.
2. **Structure**  Fit a raised observing slit and saddle around the telescope.
3. **Surface and light**  Darken the aperture liner against ivory cladding and subdued glass.
4. **In context**  Maintain a readable single telescope outline against the bright slope.
5. **Change**  ~~Build a dark observing slit and supporting frame around the telescope.~~

### G013

**Rime spruce** · [assets/ground/cryo_rime_spruce.glb](../../current_dev/assets/ground/cryo_rime_spruce.glb)

1. **Observation**  Oversized leaves form even tiers around a bare central spike.
2. **Structure**  Replace rigid tiers with drooping tapered boughs and dense short sprays.
3. **Surface and light**  Cool the upper tips and deepen the shade where needles overlap.
4. **In context**  Keep the trunk solid at 3.5 m and the side branches permeable.
5. **Change**  ~~Grow layered needle sprays on bent boughs around the solid trunk.~~

### G014

**Cryo willow** · [assets/ground/cryo_willow.glb](../../current_dev/assets/ground/cryo_willow.glb)

1. **Observation**  Stiff angular branches support a few dagger-shaped leaves.
2. **Structure**  Curve the branches under the load of hanging leaf sprays.
3. **Surface and light**  Contrast muted blue leaf tips against weathered woody forks.
4. **In context**  Embed roots on steep slopes and keep the hanging canopy flexible.
5. **Change**  ~~Sweep the willow forks into cascading tapered sprays with shaded bark.~~

### G015

**Xylo field rover** · [assets/ground/field_rover.glb](../../current_dev/assets/ground/field_rover.glb)

1. **Observation**  A square head on an egg-shaped buggy creates a mascot face.
2. **Structure**  Seat an optical housing on the mast and frame the wheel wells.
3. **Surface and light**  Keep worn rescue orange above dark boots and recessed sensor lenses.
4. **In context**  Preserve six animated wheels and the independent swiveling sensor head.
5. **Change**  ~~Refit the animated optical mast and wheel arches to a framed rover body.~~

### G016

**Boss radar dish** · [assets/ground/fleet_dish.glb](../../current_dev/assets/ground/fleet_dish.glb)

1. **Observation**  The receiver tripod and exposed stirrup barely meet the mast cap.
2. **Structure**  Tie the reflector backs to a pivot saddle and seat the feed.
3. **Surface and light**  Separate dark backing ribs from a muted satin reflector.
4. **In context**  Keep the spinning scanner exposed to reticle rays through a complete turn.
5. **Change**  ~~Reinforce the boss dish with a ribbed saddle and mounted feed.~~

### G017

**Laser gate projector** · [assets/ground/gate_projector.glb](../../current_dev/assets/ground/gate_projector.glb)

1. **Observation**  Rows of bright rings read as beads on an unsupported pole.
2. **Structure**  Connect the emitters with a rigid spine and framed end caps.
3. **Surface and light**  Restrict cyan emission to gaps between dark insulating ribs.
4. **In context**  Keep the beam origin and red warning path unobstructed.
5. **Change**  ~~Fit the cyan bands inside a braced, insulated projector mast.~~

### G018

**Glacier Bore hull** · [assets/ground/glacier_bore.glb](../../current_dev/assets/ground/glacier_bore.glb)

1. **Observation**  Four slender arms and broad disks dwarf the drill and tracks.
2. **Structure**  Widen the roots, seat the rotating drill and blend in the side modules.
3. **Surface and light**  Darken track valleys and warm bare bearing edges beneath ice-white plating.
4. **In context**  Close the visible gap under the moving tracks without lowering the targets.
5. **Change**  ~~Broaden the support roots and extend the tracked undercarriage to the snow.~~

### G019

**Glacier Bore auger** · [assets/ground/ice_auger.glb](../../current_dev/assets/ground/ice_auger.glb)

1. **Observation**  White studs and thin collars obscure the helical profile.
2. **Structure**  Thicken the helical lip, recess the teeth and seat the hub.
3. **Surface and light**  Distinguish cold steel flights from darker scored valleys and pale teeth.
4. **In context**  Check the rotating hub at maximum extension and full retraction.
5. **Change**  ~~Rebuild the drill flights as thick continuous spirals with seated teeth.~~

### G020

**Calving ice block** · [assets/ground/ice_calving.glb](../../current_dev/assets/ground/ice_calving.glb)

1. **Observation**  A symmetric pointed crystal looks machined.
2. **Structure**  Offset fracture planes and cut an uneven stepped ice face.
3. **Surface and light**  Shade fractured ice with cloudy blue interiors and frosted ridges.
4. **In context**  Preserve the collision silhouette as the ice drops toward the lane.
5. **Change**  ~~Break the smooth prism into slanted, frost-edged fracture planes.~~

### G021

**Cryo ice cornice** · [assets/ground/ice_cornice.glb](../../current_dev/assets/ground/ice_cornice.glb)

1. **Observation**  A smooth elbow perched on a prism suggests plumbing.
2. **Structure**  Broaden the snow shelf and split the underside into layered cracks and icicles.
3. **Surface and light**  Layer a snow-bright top over a blue occluded undercut.
4. **In context**  Keep the dangling shelf readable without narrowing the safe lane.
5. **Change**  ~~Create a layered overhanging ice shelf with a fractured underside.~~

### G022

**Ignis aloe** · [assets/ground/ignis_aloe.glb](../../current_dev/assets/ground/ignis_aloe.glb)

1. **Observation**  Arrowhead leaves and bright balls flatten into a fire icon.
2. **Structure**  Build a fleshy spiral of curved leaves and a tapered flower stalk.
3. **Surface and light**  Darken the fleshy leaf bases and confine warm highlights to bud tips.
4. **In context**  Let slim leaves bend without adding solid hit surfaces.
5. **Change**  ~~Sculpt a curved spiral rosette with clustered, restrained flower tips.~~

### G023

**Ash fan** · [assets/ground/ignis_ash_fan.glb](../../current_dev/assets/ground/ignis_ash_fan.glb)

1. **Observation**  Three blank stumps carry flat, repeated fans.
2. **Structure**  Branch the trunks and cut the fans into staggered radiating sprays.
3. **Surface and light**  Fade the ochre sprays toward dry ashy edges over charred bark.
4. **In context**  Keep the crown visible above ash and the lower stem grounded.
5. **Change**  ~~Replace flat fans with divided, staggered sprays on tapered stems.~~

### G024

**Ignis crucible** · [assets/ground/ignis_crucible.glb](../../current_dev/assets/ground/ignis_crucible.glb)

1. **Observation**  A giant orange urn dwarfs the adjoining workshops.
2. **Structure**  Frame the vessel in a service band and link its pipes to the bays.
3. **Surface and light**  Use smoked copper, a blackened lip and restrained interior warmth.
4. **In context**  Avoid a second hot column that could resemble a gameplay hazard.
5. **Change**  ~~Tie the darkened vessel and side workshops together through a service frame.~~

### G025

**Emberbell** · [assets/ground/ignis_emberbell.glb](../../current_dev/assets/ground/ignis_emberbell.glb)

1. **Observation**  Identical hanging cones resemble lamps on rigid rods.
2. **Structure**  Curve the stems and split the hanging bells into overlapping petals.
3. **Surface and light**  Transmit warm light through thin petal margins above muted stems.
4. **In context**  Let the bloom hang clear of the swaying stem and sloped bank.
5. **Change**  ~~Hang overlapping petal bells from curved, branching stems.~~

### G026

**Ignis heat exchange** · [assets/ground/ignis_exchange.glb](../../current_dev/assets/ground/ignis_exchange.glb)

1. **Observation**  Eight huge staples obscure the featureless support block.
2. **Structure**  Seat the ducts in a header and frame the exchanger fins.
3. **Surface and light**  Contrast oxidized copper bends with the cool dark gaps between fins.
4. **In context**  Avoid tightly spaced bright ribs that flicker during fast passes.
5. **Change**  ~~Connect the cooler fins and copper bends through a common header.~~

### G027

**Ignis kiln bank** · [assets/ground/ignis_kiln_battery.glb](../../current_dev/assets/ground/ignis_kiln_battery.glb)

1. **Observation**  Three truncated cones stand apart without a service connection.
2. **Structure**  Link their bases through a manifold and recess the furnace openings.
3. **Surface and light**  Blacken the rims and restrict amber heat to deep openings.
4. **In context**  Separate the three silhouettes without confusing them with active vents.
5. **Change**  ~~Connect the three kilns and confine a warm glow inside darkened rims.~~

### G028

**Overlord induction ring** · [assets/ground/induction_carousel.glb](../../current_dev/assets/ground/induction_carousel.glb)

1. **Observation**  Bright beads on parallel wires resemble costume jewelry.
2. **Structure**  Join the rails with structural vanes and inset emitting faces.
3. **Surface and light**  Frame small violet emitters in dark insulated shoes and dull copper rails.
4. **In context**  Maintain physical contact on all three rings through rotating and tilted poses.
5. **Change**  ~~Replace loose beads with inset emitters and brace every ring into its rotating seat.~~

### G029

**Kharon acacia** · [assets/ground/kharon_acacia.glb](../../current_dev/assets/ground/kharon_acacia.glb)

1. **Observation**  Smooth flat bubbles hide all small branches and leaves.
2. **Structure**  Grow smaller divided sprays on crooked boughs with gaps between crowns.
3. **Surface and light**  Vary dusty olive sprays over dark, deeply shaded forks.
4. **In context**  Keep the forked trunk solid and the canopy open above the dunes.
5. **Change**  ~~Replace ball-shaped crowns with divided leaf sprays on gnarled forks.~~

### G030

**Barrel bloom** · [assets/ground/kharon_barrel_bloom.glb](../../current_dev/assets/ground/kharon_barrel_bloom.glb)

1. **Observation**  Soft ribbed balloons with uniform flowers have no spines or old growth.
2. **Structure**  Break up the ribs with staggered areoles, spines and layered blooms.
3. **Surface and light**  Darken furrows beneath dusty sage ribs, pale spines and rust-colored petals.
4. **In context**  Leave tips flexible while retaining the solid fleshy body.
5. **Change**  ~~Detail the ribbed cacti with staggered spines and layered flowers.~~

### G031

**Kharon caravanserai** · [assets/ground/kharon_caravanserai.glb](../../current_dev/assets/ground/kharon_caravanserai.glb)

1. **Observation**  Matching curved bays and bright posts hide the main entry.
2. **Structure**  Frame a deep entrance and brace the vaults into the outer walls.
3. **Surface and light**  Accent deep shaded entry recesses under pale sand-worn vaults.
4. **In context**  Carry the footing below the dune-facing edge of the courtyard.
5. **Change**  ~~Frame the caravan entrance with shaded recesses and buttressed vaults.~~

### G032

**Kharon cistern** · [assets/ground/kharon_cistern.glb](../../current_dev/assets/ground/kharon_cistern.glb)

1. **Observation**  An empty pavilion lacks a vessel or runoff collection route.
2. **Structure**  Add a recessed central well and channel the roof into it.
3. **Surface and light**  Use dark water, mineral-stained stone and muted teal supports.
4. **In context**  Keep the shaded opening legible against fast-moving sand.
5. **Change**  ~~Build a recessed water basin and catchment beneath the pavilion.~~

### G033

**Pile driver chassis** · [assets/ground/kharon_driver_chassis.glb](../../current_dev/assets/ground/kharon_driver_chassis.glb)

1. **Observation**  Four black sockets and bare stacks sit apart from smooth shoulders.
2. **Structure**  Join the shoulder bearings to a braced central guide and collar the stacks.
3. **Surface and light**  Temper orange plating with dark attachment beds and soot-dark exhaust rims.
4. **In context**  Keep the ram centered and all four hip pivots connected during recoil.
5. **Change**  ~~Blend the four hip bearings and central ram guide into one braced chassis.~~

### G034

**Pile driver ram** · [assets/ground/kharon_driver_ram.glb](../../current_dev/assets/ground/kharon_driver_ram.glb)

1. **Observation**  An unbroken staff and small bell lack a clear travel mechanism.
2. **Structure**  Shape a stepped sleeve inside the guide and broaden the impact crown.
3. **Surface and light**  Contrast a sliding steel piston against a dark shroud and abraded foot.
4. **In context**  Retain the ground strike point at 2.5 seconds and clear the body during recovery.
5. **Change**  ~~Sleeve the sliding ram and broaden its impact crown.~~

### G035

**Pile driver shin** · [assets/ground/kharon_driver_shin.glb](../../current_dev/assets/ground/kharon_driver_shin.glb)

1. **Observation**  The shin repeats the upper link above an abrupt ankle.
2. **Structure**  Taper the beam into a reinforced ankle eye and separate the lower casing.
3. **Surface and light**  Darken recessed rails and expose polished metal on sliding sections.
4. **In context**  Keep the lower pivot seated through the full stride and collapse.
5. **Change**  ~~Differentiate the lower link with an armored taper into its ankle bearing.~~

### G036

**Pile driver foot** · [assets/ground/kharon_driver_shoe.glb](../../current_dev/assets/ground/kharon_driver_shoe.glb)

1. **Observation**  Three rounded toes emerge from a flat orange button.
2. **Structure**  Build a hinged heel shoe with ground cleats and a recessed pivot.
3. **Surface and light**  Use dark bearing liners above dust-colored tread blocks.
4. **In context**  Keep each foot on its own sampled dune height during stance.
5. **Change**  ~~Rebuild each shoe with a recessed ankle pivot and cleated sole.~~

### G037

**Pile driver thigh** · [assets/ground/kharon_driver_thigh.glb](../../current_dev/assets/ground/kharon_driver_thigh.glb)

1. **Observation**  Narrow rods carry an isolated strip of armor.
2. **Structure**  Join the rails with a broad braced shoulder casing around the pivot.
3. **Surface and light**  Shade the covered beams against a broader ochre shoulder guard.
4. **In context**  Keep the upper link inside the shoulder throughout the alternating gait.
5. **Change**  ~~Connect the upper rails with a guarded shoulder casing.~~

### G038

**Kharon windcatcher** · [assets/ground/kharon_windcatcher.glb](../../current_dev/assets/ground/kharon_windcatcher.glb)

1. **Observation**  Two plain capped boxes carry shallow marks for air slots.
2. **Structure**  Recess hooded louver stacks and tie the shafts into their plinth.
3. **Surface and light**  Give chalky walls recessed charcoal louvers and a faded copper cap.
4. **In context**  Keep the two shafts distinct against distant obelisks.
5. **Change**  ~~Recess angled louvers under capped shafts and root them into a stepped footing.~~

### G039

**Kharon yucca** · [assets/ground/kharon_yucca.glb](../../current_dev/assets/ground/kharon_yucca.glb)

1. **Observation**  Bare trunks sprout straight blades and a ball of orange fruit.
2. **Structure**  Layer curled sword leaves over old skirts below branched seed heads.
3. **Surface and light**  Mix straw-colored lower skirts with matte green hooked growth.
4. **In context**  Keep hard trunk contact separate from narrow flexible blades.
5. **Change**  ~~Build staggered sword leaves, dry skirts and branched seed stalks.~~

### G040

**Astra landing gear** · [assets/ground/landing_gear.glb](../../current_dev/assets/ground/landing_gear.glb)

1. **Observation**  Four thin rods and open diagonals stand on square tiles.
2. **Structure**  Make each pad carry a telescoping strut with a closed brace and foot hinge.
3. **Surface and light**  Use polished piston rods above dark pivots and scuffed yellow pads.
4. **In context**  Check all five parked hulls and the extending support during landing.
5. **Change**  ~~Fit articulated-looking struts, braces and hinges to the four landing pads.~~

### G041

**Cryo ice cluster** · [assets/ground/landmark_cryo.glb](../../current_dev/assets/ground/landmark_cryo.glb)

1. **Observation**  A polished three-prong trophy replaces natural columnar ice.
2. **Structure**  Lean and shear the prisms independently over a fractured common foot.
3. **Surface and light**  Use layered blue inclusions and rough white tips in place of alloy.
4. **In context**  Keep side clusters distinct from the smaller destructible blue tower.
5. **Change**  ~~Break the even ice spikes into sloped, layered crystal clusters.~~

### G042

**Ignis outcrop** · [assets/ground/landmark_ignis.glb](../../current_dev/assets/ground/landmark_ignis.glb)

1. **Observation**  Three smooth tiers with flat tops resemble a cake.
2. **Structure**  Cut offset ledges, fissures and stepped rubble into the profile.
3. **Surface and light**  Vary rough basalt bands and darken joint faces in shadow.
4. **In context**  Carry the rock base below the sloped terrain to avoid lifted edges.
5. **Change**  ~~Cut jointed ledges and loose basal fragments into matte basalt.~~

### G043

**Kharon obelisk** · [assets/ground/landmark_kharon.glb](../../current_dev/assets/ground/landmark_kharon.glb)

1. **Observation**  An isolated pyramid has perfectly regular courses and racing stripes.
2. **Structure**  Break the courses into offset stone blocks rising from a broader plinth.
3. **Surface and light**  Give the stone stratified ochre coloring and mute the narrow inlays.
4. **In context**  Avoid broad glowing lines that compete with airborne route markers.
5. **Change**  ~~Build weathered, offset stone courses over a broader base.~~

### G044

**Offshore platform** · [assets/ground/landmark_thalassa.glb](../../current_dev/assets/ground/landmark_thalassa.glb)

1. **Observation**  Slender legs and a hanging cable give little visual support.
2. **Structure**  Cross-brace the deck, terminate the crane line and frame the hut.
3. **Surface and light**  Shade the underside against salt-worn paint, steel and dark glazing.
4. **In context**  Preserve the offshore platform collision and leave space beneath the crane.
5. **Change**  ~~Brace the offshore deck and seat the crane line and service hut.~~

### G045

**Vespera city block** · [assets/ground/landmark_vespera.glb](../../current_dev/assets/ground/landmark_vespera.glb)

1. **Observation**  Matching chamfered slabs have no visible rooftop function.
2. **Structure**  Offset podium heights and recess service housings into the roof.
3. **Surface and light**  Vary smoked glazing and sparse occupied floors over dark spandrels.
4. **In context**  Keep repeated street-facing elevations quiet behind active gate and boss warnings.
5. **Change**  ~~Break up the stepped skyline with service roofs and varied occupied floors.~~

### G046

**Xylo canopy tree** · [assets/ground/landmark_xylo.glb](../../current_dev/assets/ground/landmark_xylo.glb)

1. **Observation**  A smooth trunk carries sparse clumps of rigid green blades.
2. **Structure**  Flare the roots and distribute divided leaf sprays over tapering boughs.
3. **Surface and light**  Replace metal sheen with rough bark and translucent shaded leaves.
4. **In context**  Keep branch gaps around the flight path and maintain the trunk silhouette.
5. **Change**  ~~Replace the lacquered tree with flared bark roots and a divided canopy.~~

### G047

**Cryo tracked mount** · [assets/ground/mount_cryo.glb](../../current_dev/assets/ground/mount_cryo.glb)

1. **Observation**  Wheel disks sit in rectangular rails beside a white bowl.
2. **Structure**  Connect the wheel hubs with a wrapped track and braced turntable.
3. **Surface and light**  Use oil-dark wheel recesses beneath worn white track guards.
4. **In context**  Let the head traverse above the track guards without touching.
5. **Change**  ~~Fit linked track guards and visible hubs beneath the turntable.~~

### G048

**Ignis ground mount** · [assets/ground/mount_ignis.glb](../../current_dev/assets/ground/mount_ignis.glb)

1. **Observation**  A smooth bowl meets four square pads through thin strips.
2. **Structure**  Seat an angular bearing housing over four broad buttresses.
3. **Surface and light**  Use soot-dark recesses and small bronze bearing edges against dull slate.
4. **In context**  Keep the feet grounded on the canyon edge and preserve head clearance.
5. **Change**  ~~Turn the smooth base into a braced bearing over four anchored feet.~~

### G049

**Kharon ground mount** · [assets/ground/mount_kharon.glb](../../current_dev/assets/ground/mount_kharon.glb)

1. **Observation**  An ochre dome repeats the other mounts on tiny feet.
2. **Structure**  Give the sand installation a stepped apron with wide ballast skids.
3. **Surface and light**  Shade sand-colored footing plates under dusty ochre armor.
4. **In context**  Set skids low enough for uneven sand at the roadway shoulder.
5. **Change**  ~~Fit a broad sand apron and stepped ballast skids.~~

### G050

**Thalassa floating mount** · [assets/ground/mount_thalassa.glb](../../current_dev/assets/ground/mount_thalassa.glb)

1. **Observation**  Two smooth pontoons and orange bars resemble a pool float.
2. **Structure**  Connect the segmented floats through a transverse deck and raised bearing.
3. **Surface and light**  Separate dark pontoon seams from faded blue-green deck paint.
4. **In context**  Place the float bottoms through the nominal waterline without hiding the head.
5. **Change**  ~~Seat segmented pontoons beneath a rigid deck and raised pivot.~~

### G051

**Vespera ground mount** · [assets/ground/mount_vespera.glb](../../current_dev/assets/ground/mount_vespera.glb)

1. **Observation**  Small pink lights barely distinguish another rounded bowl.
2. **Structure**  Set a recessed turntable into a fitted urban plinth with service channels.
3. **Surface and light**  Use black service recesses and sparing violet locator strips.
4. **In context**  Preserve the small hostile silhouette against the bright city windows.
5. **Change**  ~~Recess the pivot into a service plinth with restrained city lighting.~~

### G052

**Xylo spitter root** · [assets/ground/mount_xylo.glb](../../current_dev/assets/ground/mount_xylo.glb)

1. **Observation**  Smooth tusks stick out of a shiny olive ball.
2. **Structure**  Fan segmented roots out from a layered socket beneath the head.
3. **Surface and light**  Mute olive chitin, darken the root folds and expose fibrous brown joints.
4. **In context**  Keep the organic pivot fitted under both ground and boss spitters.
5. **Change**  ~~Build a layered, rooted carapace supporting the pivoting spitter.~~

### G053

**Overlord spire** · [assets/ground/overlord_spire.glb](../../current_dev/assets/ground/overlord_spire.glb)

1. **Observation**  Parallel pipes, narrow outriggers and a detached core disk compete for attention.
2. **Structure**  Wrap the core in a recessed collar and buttress the hull into its arms.
3. **Surface and light**  Shadow the channels between purple columns and confine light to inset bands.
4. **In context**  Ensure all moving rings stay seated and the exposed center remains aimable.
5. **Change**  ~~Seat the central module and brace the tower around its three rotating decks.~~

### G054

**Patrol gate** · [assets/ground/patrol_gate.glb](../../current_dev/assets/ground/patrol_gate.glb)

1. **Observation**  Four isolated arcs with bright balls leave the ring unsupported.
2. **Structure**  Bridge the gaps with narrow structural struts behind the signal segments.
3. **Surface and light**  Keep clear green guidance strips backed by darker edge hardware.
4. **In context**  Preserve the open flight radius and green approach cue at range.
5. **Change**  ~~Connect the four green signal arcs with a continuous structural backing.~~

### G055

**Radar mast** · [assets/ground/radar_pedestal.glb](../../current_dev/assets/ground/radar_pedestal.glb)

1. **Observation**  A bright collar and plain cone obscure the mounting bearing.
2. **Structure**  Brace the mast foot and cap it with a stepped bearing housing.
3. **Surface and light**  Separate the darker bearing from pale weathered foot plates.
4. **In context**  Keep the mast seated on terrain, mobile bosses and the hangar.
5. **Change**  ~~Anchor the mast on a flared foot and fit a capped swivel bearing.~~

### G056

**Kharon ruin arch** · [assets/ground/ruin_arch.glb](../../current_dev/assets/ground/ruin_arch.glb)

1. **Observation**  Matching rounded blocks form a pristine toy arch.
2. **Structure**  Offset the joints and chip block edges along the load-bearing curve.
3. **Surface and light**  Use layered sandstone with broad mineral variation and shaded joints.
4. **In context**  Preserve the visible opening and planted ends at both dune shoulders.
5. **Change**  ~~Break up the arch into chipped, staggered sandstone blocks.~~

### G057

**Ruined support** · [assets/ground/ruin_corbel.glb](../../current_dev/assets/ground/ruin_corbel.glb)

1. **Observation**  Uniform floating-looking cubes stack up toward the missing span.
2. **Structure**  Seat staggered corbels on a shared support with a fractured upper face.
3. **Surface and light**  Carry the arch’s mineral grain into darker broken shelves.
4. **In context**  Align mirrored supports with the suspended block before collapse.
5. **Change**  ~~Shape fractured upper courses on a stepped, load-bearing stone support.~~

### G058

**Falling keystone** · [assets/ground/ruin_keystone.glb](../../current_dev/assets/ground/ruin_keystone.glb)

1. **Observation**  Luminous zigzags hide a rounded brick silhouette.
2. **Structure**  Taper the falling mass into a weathered wedge with recessed seams.
3. **Surface and light**  Expose paler chips against dull sandstone and narrow the turquoise inlay.
4. **In context**  Retain the falling mass center and warning readability over sand.
5. **Change**  ~~Cut a worn wedge with recessed mineral seams instead of glowing stripes.~~

### G059

**Xylo sensory fan** · [assets/ground/sensory_fan.glb](../../current_dev/assets/ground/sensory_fan.glb)

1. **Observation**  A metal tripod and suspended pearl sit across thin petals.
2. **Structure**  Replace spindly brackets with vascular ribs converging on a sensory bud.
3. **Surface and light**  Let warm light show through thin mottled lobes and dark veins.
4. **In context**  Keep the lobes visible and attached as the scanner pivots.
5. **Change**  ~~Grow the receiver from a veined, translucent fan on a connected stem.~~

### G060

**Xylo sensory stalk** · [assets/ground/sensory_stalk.glb](../../current_dev/assets/ground/sensory_stalk.glb)

1. **Observation**  Straight open cone and disconnected strips show no roots.
2. **Structure**  Grow buttressed roots into a ridged neck and overlapping bud sheath.
3. **Surface and light**  Show longitudinal fibers beneath the saturated crown and damp root creases.
4. **In context**  Support the moving fan at both short and tall mast scales.
5. **Change**  ~~Build a rooted, fibrous stem with a cupped rotating joint.~~

### G061

**Sunforge solar collector** · [assets/ground/solar_collector.glb](../../current_dev/assets/ground/solar_collector.glb)

1. **Observation**  An intense blue gem between thin leaves resembles a flower.
2. **Structure**  Brace shaped reflector panels behind a caged central receiver.
3. **Surface and light**  Frame a smaller cyan source with tarnished reflective copper panels.
4. **In context**  Keep both reflective arrays clear during spin and maximum attack tilt.
5. **Change**  ~~Fit braced copper reflectors around a smaller, shielded receiver.~~

### G062

**Xylo spitter head** · [assets/ground/spitter.glb](../../current_dev/assets/ground/spitter.glb)

1. **Observation**  Two glossy tubes and green balls mimic a toy mechanical battery.
2. **Structure**  Blend paired tapered ducts and ribbed glands into a shielded carapace.
3. **Surface and light**  Replace plastic pink with shaded keratin plates and soft recesses around moist ducts.
4. **In context**  Keep both openings aligned with existing flight cues as the head turns.
5. **Change**  ~~Reshape the spitter into a cohesive ribbed gland with paired recessed openings.~~

### G063

**Sunforge Colossus** · [assets/ground/sunforge_colossus.glb](../../current_dev/assets/ground/sunforge_colossus.glb)

1. **Observation**  Horizontal arms and loose collectors sit above stacked steps.
2. **Structure**  Close the arm roots into the stepped hull and saddle each collector.
3. **Surface and light**  Give sandy panels dark inset gaps and restrained copper trim.
4. **In context**  Close the skids’ visible gap over sand without obscuring the two relays.
5. **Change**  ~~Seat both collectors and extend the load-bearing skids to the desert floor.~~

### G064

**Surface radar dish** · [assets/ground/survey_dish.glb](../../current_dev/assets/ground/survey_dish.glb)

1. **Observation**  A convincing reflector has bare ties and an exposed rectangular mount.
2. **Structure**  Add a rear tension frame and an axle housing under the reflector.
3. **Surface and light**  Cut the mirror glare with a satin face and shadowed support ribs.
4. **In context**  Retain a clear receiver outline as the face turns away.
5. **Change**  ~~Mount the reflector on a framed axle with a shadowed rear truss.~~

### G065

**Rescue capsule** · [assets/ground/survival_pod.glb](../../current_dev/assets/ground/survival_pod.glb)

1. **Observation**  Oversized green dots and antennae make the capsule resemble an insect.
2. **Structure**  Frame a pressure hatch, inset the marker lights and seat the antennae.
3. **Surface and light**  Retain rescue orange with smoked ports, dark seals and confined green indicators.
4. **In context**  Retain the pickup silhouette in flight and during long rescue approaches.
5. **Change**  ~~Inset the capsule ports, hatch and marker lamps in a pressure shell.~~

### G066

**Tempest Walker leg** · [assets/ground/tempest_leg.glb](../../current_dev/assets/ground/tempest_leg.glb)

1. **Observation**  A blank cylinder joins a pointed shaft to a flat slab.
2. **Structure**  Articulate the knee casing and seat the ankle in a braced tread.
3. **Surface and light**  Show dark pivot liners, exposed steel and salt-worn blue plates.
4. **In context**  Extend the stance foot toward the water while the opposite pair lifts.
5. **Change**  ~~Seat each ankle in a tread and extend the planted feet to the water.~~

### G067

**Tempest Walker body** · [assets/ground/tempest_walker.glb](../../current_dev/assets/ground/tempest_walker.glb)

1. **Observation**  A broad roof and thin arms cut across the hips.
2. **Structure**  Tie the roof into a pilothouse and carry the loads into armored hip roots.
3. **Surface and light**  Separate dark structural beams from muted blue marine paint and shaded bridge glazing.
4. **In context**  Maintain hip contact under the diagonal gait and flooded-side list.
5. **Change**  ~~Frame a recessed pilothouse and integrate the shoulders into the hip structure.~~

### G068

**Bladderwrack** · [assets/ground/thalassa_bladderwrack.glb](../../current_dev/assets/ground/thalassa_bladderwrack.glb)

1. **Observation**  Oversized orange balls turn the fronds into strings of beads.
2. **Structure**  Build branching ribbon fronds with paired bladders integrated into the blade.
3. **Surface and light**  Shift orange beads toward translucent olive bladders with darker seams.
4. **In context**  Follow each swell without adding underwater collision obstacles.
5. **Change**  ~~Grow paired olive bladders within branching seaweed fronds.~~

### G069

**Thalassa kelp** · [assets/ground/thalassa_kelp.glb](../../current_dev/assets/ground/thalassa_kelp.glb)

1. **Observation**  Paper strips rise together at nearly equal heights.
2. **Structure**  Curl varied blades away from a tied stipe and holdfast.
3. **Surface and light**  Vary olive blades with thin amber edges and softened wet glints.
4. **In context**  Keep the blade roots together through swell motion and lateral wind.
5. **Change**  ~~Curl varied, translucent blades away from a shared holdfast.~~

### G070

**Thalassa lighthouse** · [assets/ground/thalassa_lighthouse.glb](../../current_dev/assets/ground/thalassa_lighthouse.glb)

1. **Observation**  A glowing band rests on a spindly tower over pill floats.
2. **Structure**  Frame the lantern behind a gallery and brace the float deck.
3. **Surface and light**  Reserve strong light for the lantern core behind a dark frame.
4. **In context**  Keep the beam centered on the lantern above the moving sea.
5. **Change**  ~~Frame a smaller lantern above a braced gallery and floating deck.~~

### G071

**Thalassa lotus** · [assets/ground/thalassa_lotus.glb](../../current_dev/assets/ground/thalassa_lotus.glb)

1. **Observation**  Identical star badges obscure the floating leaf anatomy.
2. **Structure**  Separate notched pads and layer petals around individual seed heads.
3. **Surface and light**  Shade radial folds in waxy green and use pale petals with warm centers.
4. **In context**  Float each blossom near the wave surface without hardening the leaf pads.
5. **Change**  ~~Separate cupped, layered blooms from their broad notched floating pads.~~

### G072

**Thalassa nursery** · [assets/ground/thalassa_nursery.glb](../../current_dev/assets/ground/thalassa_nursery.glb)

1. **Observation**  Simple pipes hover above two open tanks beside a shed.
2. **Structure**  Fit inset tank rims and pipe supports tied into the deck.
3. **Surface and light**  Separate dark water from pale tank rims and weathered blue ducts.
4. **In context**  Seat the pontoons through the waterline in side views.
5. **Change**  ~~Build recessed water tanks and attach the circulation pipes to the deck.~~

### G073

**Thalassa wave station** · [assets/ground/thalassa_wave_station.glb](../../current_dev/assets/ground/thalassa_wave_station.glb)

1. **Observation**  Copper balls and straight arms have no visible pivot.
2. **Structure**  Seat shaped float arms in individual bearings along the deck edge.
3. **Surface and light**  Tone down the orange floats and shadow their recessed hinge faces.
4. **In context**  Keep float arms connected above the nominal waterline.
5. **Change**  ~~Anchor the float arms in bearings along a reinforced platform edge.~~

### G074

**Goliath hind leg** · [assets/ground/titan_leg.glb](../../current_dev/assets/ground/titan_leg.glb)

1. **Observation**  A giant thigh ends in a tiny ankle and foot.
2. **Structure**  Broaden the planted toes and overlap knee guards into a tapered shin.
3. **Surface and light**  Blend darker joint skin into lichen-colored plating with worn ivory claws.
4. **In context**  Limit penetration on the planted foot while the other clears the marsh.
5. **Change**  ~~Widen the planted toes and shape a jointed shin with controlled foot clearance.~~

### G075

**Cryo tower** · [assets/ground/tower_cryo.glb](../../current_dev/assets/ground/tower_cryo.glb)

1. **Observation**  A polished spike barely meets the glowing foundation.
2. **Structure**  Hold a fractured crystal in a broad clamped seat.
3. **Surface and light**  Contrast light-scattering ice with a dark metal seat and amber markers.
4. **In context**  Retain the distant edge cue and three independent collapse bands.
5. **Change**  ~~Clamp fractured blue ice into a mechanical collar above the target markers.~~

### G076

**Ignis tower** · [assets/ground/tower_ignis.glb](../../current_dev/assets/ground/tower_ignis.glb)

1. **Observation**  Spiral bars climb an open frame without intermediate supports.
2. **Structure**  Fit transverse girders and collars between the vertical frame and stacks.
3. **Surface and light**  Blacken the core beneath a cooler braced frame and muted copper line.
4. **In context**  Preserve visible distant strokes at 750 m on reduced settings.
5. **Change**  ~~Tie the cage together with intermediate girders around darker core tubing.~~

### G077

**Kharon tower** · [assets/ground/tower_kharon.glb](../../current_dev/assets/ground/tower_kharon.glb)

1. **Observation**  Repeated smooth steps hide structural joints under bright stripes.
2. **Structure**  Break the mass into interlocked courses with an inset conduit.
3. **Surface and light**  Set narrow inlays against worn ochre stone with deep contact shadow.
4. **In context**  Keep the entire marker distinct from intact desert spires at range.
5. **Change**  ~~Model a jointed sandstone tower with narrow inset conduits.~~

### G078

**Thalassa tower** · [assets/ground/tower_thalassa.glb](../../current_dev/assets/ground/tower_thalassa.glb)

1. **Observation**  A cylinder and two bright rings give a bottle profile.
2. **Structure**  Support a hooded beacon on a ribbed marine shaft.
3. **Surface and light**  Break up glossy teal with salt-worn metal and a small bright lens.
4. **In context**  Preserve the navigation cue and silhouette through spray.
5. **Change**  ~~House a shielded lens above a ribbed marine support.~~

### G079

**Vespera tower** · [assets/ground/tower_vespera.glb](../../current_dev/assets/ground/tower_vespera.glb)

1. **Observation**  Three purple pencils sit loosely in thin slabs.
2. **Structure**  Add shared spandrels and structural service decks between the shafts.
3. **Surface and light**  Shade purple cladding and recess pink light within dark service ribs.
4. **In context**  Maintain the separable three-shaft silhouette against the city skyline.
5. **Change**  ~~Unify the three shafts with framed decks and recessed violet strips.~~

### G080

**Xylo tower** · [assets/ground/tower_xylo.glb](../../current_dev/assets/ground/tower_xylo.glb)

1. **Observation**  Smooth twisted cables between two bulbs resemble candy wrapping.
2. **Structure**  Grow bark ribs from a flared root into a folded crown.
3. **Surface and light**  Use fibrous bark, dark folds and a pale translucent bud.
4. **In context**  Keep the growing crown visible above vegetation and distinct from the brood.
5. **Change**  ~~Grow fluted stalks from a flared base into a folded crown.~~

### G081

**Vespera arcade** · [assets/ground/vespera_arcade.glb](../../current_dev/assets/ground/vespera_arcade.glb)

1. **Observation**  A roof slab balances on three wires above identical blocks.
2. **Structure**  Carry a glazed canopy on tapered arches anchored into the side bays.
3. **Surface and light**  Darken the arcades behind occasional lit glazing and a restrained roof trim.
4. **In context**  Keep cross-street sight lines clear below the canopy.
5. **Change**  ~~Anchor a glazed canopy to recessed bays with tapered ribs.~~

### G082

**Vespera cycad** · [assets/ground/vespera_cycad.glb](../../current_dev/assets/ground/vespera_cycad.glb)

1. **Observation**  A stack of rings sprouts hard yellow rods and scattered leaves.
2. **Structure**  Scale the trunk in old leaf bases and taper the arching pinnae.
3. **Surface and light**  Distinguish dusty old leaf bases from soft dark-green new growth.
4. **In context**  Anchor the trunk and flex the outer leaves as the ship passes.
5. **Change**  ~~Layer old leaf bases beneath fine, arching divided fronds.~~

### G083

**Vespera ginkgo** · [assets/ground/vespera_ginkgo.glb](../../current_dev/assets/ground/vespera_ginkgo.glb)

1. **Observation**  Straight scaffold branches terminate in isolated oversized fans.
2. **Structure**  Fork the branches into short shoots carrying many smaller lobed leaves.
3. **Surface and light**  Mix green and ochre across naturally shaded fan clusters.
4. **In context**  Keep branch tips sparse enough to see the guideway behind them.
5. **Change**  ~~Grow smaller clusters of lobed leaves along forked branches.~~

### G084

**Vespera lantern hotel** · [assets/ground/vespera_lantern_hotel.glb](../../current_dev/assets/ground/vespera_lantern_hotel.glb)

1. **Observation**  Three glowing saucers balance on a narrow stump.
2. **Structure**  Join terraced bays through a vertical service shaft and an entrance podium.
3. **Surface and light**  Soften violet glazing into shaded bands with a few warm interior lights.
4. **In context**  Reduce competing highlights where the skyline overlaps the warning strips.
5. **Change**  ~~Tie the shaded glazed terraces into a continuous service core.~~

### G085

**Vespera sky exchange** · [assets/ground/vespera_sky_exchange.glb](../../current_dev/assets/ground/vespera_sky_exchange.glb)

1. **Observation**  Uniform bright squares and solid pink bridges suggest a construction toy.
2. **Structure**  Frame glazed bridges and sink window bands behind structural mullions.
3. **Surface and light**  Distribute warm occupied windows across darker tinted glass and muted steel.
4. **In context**  Keep light bars distinct from the cross-lane laser gates.
5. **Change**  ~~Refit glazed bridges and varied window bands into a common facade frame.~~

### G086

**Vespera wisteria** · [assets/ground/vespera_wisteria.glb](../../current_dev/assets/ground/vespera_wisteria.glb)

1. **Observation**  A rigid two-post arch supports giant lilac beads.
2. **Structure**  Twist stems around a branching canopy and taper cascading flower clusters.
3. **Surface and light**  Use dusty violet flowers with warm translucent tips above shaded wood.
4. **In context**  Leave the lower opening clear under independently swaying clusters.
5. **Change**  ~~Grow twisting woody stems with fine, tapering flower cascades.~~

### G087

**Cryo ice arch** · [assets/ground/vista_cryo.glb](../../current_dev/assets/ground/vista_cryo.glb)

1. **Observation**  Straight rods meet at an improbable pointed apex.
2. **Structure**  Unify the shoulders with an irregular fractured ice bridge.
3. **Surface and light**  Light the ice edges more strongly than the cold sheltered undersides.
4. **In context**  Preserve the arch opening and keep the two feet embedded on banks.
5. **Change**  ~~Join the ice arch with fractured shoulders and light-scattering edges.~~

### G088

**Ignis basalt columns** · [assets/ground/vista_ignis.glb](../../current_dev/assets/ground/vista_ignis.glb)

1. **Observation**  A group of cut red pipes lacks joint faces or debris.
2. **Structure**  Offset broken hexagonal joints over a talus apron.
3. **Surface and light**  Use matte dark basalt, brown weathering and recessed joints.
4. **In context**  Keep broken column silhouettes visible above the neighboring ridge.
5. **Change**  ~~Shape irregular basalt columns and rubble at the shared foot.~~

### G089

**Kharon desert spires** · [assets/ground/vista_kharon.glb](../../current_dev/assets/ground/vista_kharon.glb)

1. **Observation**  Two smooth cones have broad painted teal bands.
2. **Structure**  Erode asymmetric sandstone shelves into the spires and broaden their feet.
3. **Surface and light**  Use muted natural mineral strata with brighter wind-exposed shoulders.
4. **In context**  Embed both spires in the dune while preserving the narrow skyline.
5. **Change**  ~~Erode both spires into asymmetric shelves with muted mineral strata.~~

### G090

**Thalassa reservoir deck** · [assets/ground/vista_thalassa.glb](../../current_dev/assets/ground/vista_thalassa.glb)

1. **Observation**  Two cream globes and bent pipes hover on a sparse platform.
2. **Structure**  Build tank saddles and guide their pipes into a supported deck.
3. **Surface and light**  Occlude the tank saddles and soften the sea-worn painted drums.
4. **In context**  Keep the paired reservoir shape visible above the storm swell.
5. **Change**  ~~Mount the reservoir pair on saddles and return the piping to the deck.~~

### G091

**Vespera high-rise** · [assets/ground/vista_vespera.glb](../../current_dev/assets/ground/vista_vespera.glb)

1. **Observation**  Identical neon floors shrink to a toothpick antenna.
2. **Structure**  Introduce distinct setbacks and seat the antenna in a utility headhouse.
3. **Surface and light**  Separate cool glazed setbacks from intermittent warm office floors.
4. **In context**  Resolve the stepped outline behind traffic without flickering rows of lights.
5. **Change**  ~~Shape distinct setbacks with a utility crown and sparse lit windows.~~

### G092

**Xylo mushroom grove** · [assets/ground/vista_xylo.glb](../../current_dev/assets/ground/vista_xylo.glb)

1. **Observation**  Three smooth caps on poles show neither gills nor rooting tissue.
2. **Structure**  Flute the cap edges and grow gills into tapered stems and root flares.
3. **Surface and light**  Show a soft mottled cap over dark radial gills and a fibrous stalk.
4. **In context**  Separate the cap silhouettes against the swamp haze during a pass.
5. **Change**  ~~Build gilled, mottled mushroom caps and fluted stems with rooted feet.~~

### G093

**Cryo tower stump** · [assets/ground/wreck_cryo_0.glb](../../current_dev/assets/ground/wreck_cryo_0.glb)

1. **Observation**  A level open cup marks the crystal break.
2. **Structure**  Tear the mounting collar around a splintered mineral center.
3. **Surface and light**  Use exposed pale ice against the dark sheared collar.
4. **In context**  Leave the damaged collar seated when only the upper mass breaks.
5. **Change**  ~~Splinter the crystal seat inside a torn mounting collar.~~

### G094

**Cryo tower middle** · [assets/ground/wreck_cryo_1.glb](../../current_dev/assets/ground/wreck_cryo_1.glb)

1. **Observation**  Both exposed ends of the crystal are empty.
2. **Structure**  Close both cuts with offset cleavage faces and broken facets.
3. **Surface and light**  Shade broken ice faces lighter than the old blue exterior.
4. **In context**  Match both neighboring sections before the falling pivot separates.
5. **Change**  ~~Close both broken ends with uneven ice cleavage faces.~~

### G095

**Cryo tower cap** · [assets/ground/wreck_cryo_2.glb](../../current_dev/assets/ground/wreck_cryo_2.glb)

1. **Observation**  A tiny second tip floats beside the main point.
2. **Structure**  Remove the orphan sliver and expose a rough underside.
3. **Surface and light**  Turn the exposed tip base cloudy along the split.
4. **In context**  Keep the shattered point together during the initial tumble.
5. **Change**  ~~Remove the detached sliver and expose a rough crystalline underside.~~

### G096

**Ignis tower stump** · [assets/ground/wreck_ignis_0.glb](../../current_dev/assets/ground/wreck_ignis_0.glb)

1. **Observation**  Uprights terminate in matching immaculate caps.
2. **Structure**  Rupture the pipe collars unevenly around the remaining foundation.
3. **Surface and light**  Exposed pipe interiors go nearly black beside bare metal edges.
4. **In context**  Keep the damaged base upright after a mid-height strike.
5. **Change**  ~~Rupture the frame stubs around a darkened core.~~

### G097

**Ignis tower middle** · [assets/ground/wreck_ignis_1.glb](../../current_dev/assets/ground/wreck_ignis_1.glb)

1. **Observation**  Clipped diagonal braces end in empty air.
2. **Structure**  Break the frame at staggered heights and expose bent brace ends.
3. **Surface and light**  Separate soot-dark ducts and dull exposed steel at the shears.
4. **In context**  Retain the frame silhouette when the section tips clear.
5. **Change**  ~~Expose bent bracing and split pipe ends at both breaks.~~

### G098

**Ignis tower cap** · [assets/ground/wreck_ignis_2.glb](../../current_dev/assets/ground/wreck_ignis_2.glb)

1. **Observation**  A pristine twin stack remains above saw-cut rods.
2. **Structure**  Shear the lower supports beneath a damaged upper deck.
3. **Surface and light**  Darken dead stack lights and expose fresh edges below.
4. **In context**  Keep stack stubs attached until the final breakup.
5. **Change**  ~~Shear the upper supports and extinguish the disconnected stacks.~~

### G099

**Kharon tower stump** · [assets/ground/wreck_kharon_0.glb](../../current_dev/assets/ground/wreck_kharon_0.glb)

1. **Observation**  A neat slab and glowing cable nubs survive untouched.
2. **Structure**  Chip the top course around an exposed broken chase.
3. **Surface and light**  Use pale fresh fracture faces around an unlit channel.
4. **In context**  Preserve the plinth’s position when the shaft departs.
5. **Change**  ~~Chip the plinth around a broken, unlit conduit.~~

### G100

**Kharon tower middle** · [assets/ground/wreck_kharon_1.glb](../../current_dev/assets/ground/wreck_kharon_1.glb)

1. **Observation**  Isolated strips of light cross cleanly severed blocks.
2. **Structure**  Separate the stone layers along staggered chipped fracture lines.
3. **Surface and light**  Expose dust-colored stone beneath the weathered outer courses.
4. **In context**  Align the carved edges with the full tower at the handoff.
5. **Change**  ~~Split the middle stone courses along irregular pale fractures.~~

### G101

**Kharon tower cap** · [assets/ground/wreck_kharon_2.glb](../../current_dev/assets/ground/wreck_kharon_2.glb)

1. **Observation**  The crown and its plinth remain perfectly undisturbed.
2. **Structure**  Cut away part of the supporting course and expose the bed below.
3. **Surface and light**  Show a rough stone underside and a muted stone crown.
4. **In context**  Keep the lighter underside visible as the crown rotates.
5. **Change**  ~~Expose the broken stone bed under the detached crown.~~

### G102

**Thalassa tower stump** · [assets/ground/wreck_thalassa_0.glb](../../current_dev/assets/ground/wreck_thalassa_0.glb)

1. **Observation**  An open blue cup has a perfect rim.
2. **Structure**  Buckle the rim and expose an internal diaphragm.
3. **Surface and light**  Use dark exposed internals below a torn blue-green lip.
4. **In context**  Avoid an open view through the stationary foundation.
5. **Change**  ~~Tear the blue rim around a recessed internal plate.~~

### G103

**Thalassa tower middle** · [assets/ground/wreck_thalassa_1.glb](../../current_dev/assets/ground/wreck_thalassa_1.glb)

1. **Observation**  Copper rails stop evenly at a thin vessel wall.
2. **Structure**  Peel the steel shell around staggered fractured ribs.
3. **Surface and light**  Dull the green outer coating and expose a cold metal edge.
4. **In context**  Make the split visible during the shaft’s short falling arc.
5. **Change**  ~~Split the shell and stagger the exposed marine ribs.~~

### G104

**Thalassa tower cap** · [assets/ground/wreck_thalassa_2.glb](../../current_dev/assets/ground/wreck_thalassa_2.glb)

1. **Observation**  An immaculate glowing dome rests on level stubs.
2. **Structure**  Break its lower anchors unevenly and expose the beacon’s underside.
3. **Surface and light**  Mute the broken light bands above a dark sheared base.
4. **In context**  Keep the dead beacon readable through sea spray.
5. **Change**  ~~Break the beacon anchors and mute the disconnected light bands.~~

### G105

**Vespera tower stump** · [assets/ground/wreck_vespera_0.glb](../../current_dev/assets/ground/wreck_vespera_0.glb)

1. **Observation**  All three shafts end on a common flat plane.
2. **Structure**  Open the upper deck around ragged severed service shafts.
3. **Surface and light**  Expose dark shaft cores beneath damaged painted rims.
4. **In context**  Keep the exposed footprint matched to the intact service deck.
5. **Change**  ~~Expose dark shaft openings inside fractured support rims.~~

### G106

**Vespera tower middle** · [assets/ground/wreck_vespera_1.glb](../../current_dev/assets/ground/wreck_vespera_1.glb)

1. **Observation**  Disconnected glowing segments float across straight tube cuts.
2. **Structure**  Give the shafts torn liners and irregular deck breaks.
3. **Surface and light**  Replace floating lights with dead conduits and broken dark glazing.
4. **In context**  Avoid illuminated points hanging in the air while the tower falls.
5. **Change**  ~~Break the central decks and terminate severed lighting runs.~~

### G107

**Vespera tower cap** · [assets/ground/wreck_vespera_2.glb](../../current_dev/assets/ground/wreck_vespera_2.glb)

1. **Observation**  Three pristine pointed caps balance inside an intact deck.
2. **Structure**  Shear the underside and cut one corner of the support frame.
3. **Surface and light**  Shadow the broken underside and turn off disconnected tip lamps.
4. **In context**  Retain a recognizable triad of tips throughout the tumble.
5. **Change**  ~~Shear the crown frame and extinguish the disconnected tip lamps.~~

### G108

**Xylo tower stump** · [assets/ground/wreck_xylo_0.glb](../../current_dev/assets/ground/wreck_xylo_0.glb)

1. **Observation**  Uniform bamboo cuts ring a glossy intact bulb.
2. **Structure**  Split the stalks to reveal fibrous tissue and a recessed pith.
3. **Surface and light**  Contrast pale torn fibers with darker bark and sap.
4. **In context**  Leave the rooted base intact when the upper stalk detaches.
5. **Change**  ~~Tear the rooted stem open around a dark pith.~~

### G109

**Xylo tower middle** · [assets/ground/wreck_xylo_1.glb](../../current_dev/assets/ground/wreck_xylo_1.glb)

1. **Observation**  An empty shaft sits inside a bundle of smooth tubes.
2. **Structure**  Tear unequal fibers from the exposed stem at each end.
3. **Surface and light**  Build a moist dark pith beneath exposed cream fiber ends.
4. **In context**  Keep the torn stalk profile continuous up to separation.
5. **Change**  ~~Show uneven torn fibers and a moist inner stem at both ends.~~

### G110

**Xylo tower cap** · [assets/ground/wreck_xylo_2.glb](../../current_dev/assets/ground/wreck_xylo_2.glb)

1. **Observation**  A pristine yellow ball rests inside detached green fingers.
2. **Structure**  Split the crown base into torn leaf sheaths surrounding the bud.
3. **Surface and light**  Mute the former glow and darken wet torn tissue.
4. **In context**  Hold the dying bud in the torn crown until breakup.
5. **Change**  ~~Split the crown sheaths and dim the severed bud.~~

### G111

**Xylo canopy clinic** · [assets/ground/xylo_canopy_clinic.glb](../../current_dev/assets/ground/xylo_canopy_clinic.glb)

1. **Observation**  Three bowls on sticks lack a visible route between them.
2. **Structure**  Connect the pods with raised walkways and forked supports.
3. **Surface and light**  Use fibrous roofs and restrained warm glazing over shaded timber braces.
4. **In context**  Keep the shared access visible above the surrounding low growth.
5. **Change**  ~~Link the occupied pods with raised paths and forked supports.~~

### G112

**Xylo mangrove** · [assets/ground/xylo_mangrove.glb](../../current_dev/assets/ground/xylo_mangrove.glb)

1. **Observation**  Rigid prop roots meet a severed trunk beneath huge matching fruit.
2. **Structure**  Branch arching roots and spread smaller leaves and pods across a divided crown.
3. **Surface and light**  Darken damp lower bark and vary its leaves around muted fruit clusters.
4. **In context**  Retain solid prop roots with soft upper foliage.
5. **Change**  ~~Reshape the prop roots and branch out a smaller-leaved canopy.~~

### G113

**Xylo pitchers** · [assets/ground/xylo_pitchers.glb](../../current_dev/assets/ground/xylo_pitchers.glb)

1. **Observation**  Parallel green pipes have identical orange rings and flat lids.
2. **Structure**  Curve pitchers of different ages around swollen bases and rolled lips.
3. **Surface and light**  Give the vessels shadowed interiors, red veined lips and translucent green skin.
4. **In context**  Keep body contact near the ground and the lids permeable.
5. **Change**  ~~Model curved swollen pitchers with rolled lips and shaded interiors.~~

### G114

**Xylo reed lodge** · [assets/ground/xylo_reed_lodge.glb](../../current_dev/assets/ground/xylo_reed_lodge.glb)

1. **Observation**  Conical roofs perch on spindly disconnected stilts.
2. **Structure**  Tie the supports into a deck and layer the roof eaves.
3. **Surface and light**  Shade rough reed eaves over dark posts and small warm openings.
4. **In context**  Leave open gaps below the occupied deck over the marsh.
5. **Change**  ~~Tie stilts into raised decks and layer the reed roof edges.~~

### G115

**Xylo seed vault** · [assets/ground/xylo_seed_vault.glb](../../current_dev/assets/ground/xylo_seed_vault.glb)

1. **Observation**  Smooth bars coil over a giant egg and hide a tiny entrance.
2. **Structure**  Flare the ribs into the roots and give the entrance a recessed frame.
3. **Surface and light**  Contrast fibrous tan ribs against damp moss-green sheathing.
4. **In context**  Keep the entrance perceptible above the lowest sedge layer.
5. **Change**  ~~Root the fibrous shell around a recessed entrance.~~

### G116

**Xylo shield fern** · [assets/ground/xylo_shield_fern.glb](../../current_dev/assets/ground/xylo_shield_fern.glb)

1. **Observation**  Rigid matching heart-shaped leaves radiate from one point.
2. **Structure**  Stagger the fronds and fold asymmetric leaf margins around raised midribs.
3. **Surface and light**  Use subtle light transmission across blades and darken the basal rosette.
4. **In context**  Avoid solid contact on the folding leaf tips at lane edges.
5. **Change**  ~~Cup the staggered broad leaves over raised midribs and a shaded rosette.~~

### G117

**Glacier mauler pelts** · [assets/ground/glacier_mauler.res](../../current_dev/assets/ground/glacier_mauler.res)

1. **Observation**  Ten pelt sections read as spiky overlapping balls.
2. **Structure**  Groom directional locks over shaped musculature and trim around joints and face.
3. **Surface and light**  Darken underfur, vary guard hair tone and cool the snow-facing tips.
4. **In context**  Keep the coat clear of the eyes and claws during the lunge.
5. **Change**  ~~Regroom all ten coat regions to reveal the anatomy beneath finer locks.~~

### G118

**Glacier mauler face and paws** · [scripts/glacier_mauler.gd](../../current_dev/scripts/glacier_mauler.gd)

1. **Observation**  Circular glowing eyes, button nose and flat teeth resemble a costume.
2. **Structure**  Shape eye sockets, taper the muzzle and tie hooked claws into the paw.
3. **Surface and light**  Use softer fur transitions, damp dark leather, ivory teeth and smaller amber irises.
4. **In context**  Check crouch, roar, raised-arm pose and contact without changing strike timing.
5. **Change**  ~~Rebuild the muzzle, eye sockets and claw attachments around the animated jaw and paws.~~

### G119

**Sky claw and wing** · [scripts/canopy_claw_art.gd](../../current_dev/scripts/canopy_claw_art.gd)

1. **Observation**  Repeated spikes and a sharp elbow divide the stretched wing.
2. **Structure**  Bridge the joint with overlapping scales and vary finger girth and hook profiles.
3. **Surface and light**  Break up the horn bands and distinguish thin webbing from dense flesh.
4. **In context**  Keep all five hooks joined through search, closure and throwing poses.
5. **Change**  ~~Blend the wing joint and sculpt varied hooked digits around the grasp.~~

### G120

**Burrow serpent** · [scripts/burrow_serpent_art.gd](../../current_dev/scripts/burrow_serpent_art.gd)

1. **Observation**  Stacked collars, short snout and giant bright eyes overwhelm the head.
2. **Structure**  Lengthen the muzzle, deepen the throat and vary successive armor sections.
3. **Surface and light**  Warm the flexible gums and darken the jaw pockets behind the enamel.
4. **In context**  Preserve both eye anchors and continuous neck overlap during rise and fall.
5. **Change**  ~~Shape a longer jaw, deeper palate and graduated overlapping neck armor.~~

### G121

**Serpent burrow** · [scripts/burrow_serpent_art.gd](../../current_dev/scripts/burrow_serpent_art.gd)

1. **Observation**  A doughnut rim and evenly scattered button rocks obscure the torn peat.
2. **Structure**  Vary the broken shelf, undercut the opening and expose fibrous roots.
3. **Surface and light**  Use damp earth, fresh pale root ends and deep inner occlusion.
4. **In context**  Maintain the terrain aperture and keep roots clear of the rising spine.
5. **Change**  ~~Replace the regular rim with exposed roots and an uneven torn peat shelf.~~

### G122

**Serpent scales** · [assets/ground/burrow_serpent_scales.png](../../current_dev/assets/ground/burrow_serpent_scales.png)

1. **Observation**  Identical scales span jaw, neck and belly without a transition.
2. **Structure**  Fit the existing scale map more finely around the snout and throat.
3. **Surface and light**  Vary triplanar spacing by tissue region and strengthen relief in grazing light.
4. **In context**  Filter fine scales as the head recedes and prevent shimmer on bends.
5. **Change**  ~~Map finer scales across the head and retain broad, shaded body plates.~~

### G123

**Parasite skin** · [shaders/canopy_skin.gdshader](../../current_dev/shaders/canopy_skin.gdshader)

1. **Observation**  Bright cyan streaks flatten the red folds and leg roots.
2. **Structure**  Distinguish thin lobes from thick ridges and taper the reflection at joints.
3. **Surface and light**  Mute broad emission and let grazing highlights follow stretched, damp folds.
4. **In context**  Anchor vessel patterns to tissue as compression and release shift the limbs.
5. **Change**  ~~Temper the glowing veins and give the stretched mantle a localized wet sheen.~~

### G124

**Parasite toe prints** · [shaders/canopy_contact.gdshader](../../current_dev/shaders/canopy_contact.gdshader)

1. **Observation**  Eight nearly identical rings remain after release.
2. **Structure**  Break the perimeter and leave irregular pressure ridges and wet patches.
3. **Surface and light**  Vary the meniscus highlights and emphasize trapped air within each print.
4. **In context**  Keep prints fixed on the pane during the staggered release.
5. **Change**  ~~Vary eight wet suction impressions with uneven rims and trapped bubbles.~~

### G125

**Parasite tongue** · [shaders/canopy_tongue.gdshader](../../current_dev/shaders/canopy_tongue.gdshader)

1. **Observation**  Four identical hooks form a bright, perfectly regular star.
2. **Structure**  Vary hook curvature and taper each tip toward the opening.
3. **Surface and light**  Keep wet fascia dark beneath fine, pale keratin and broken highlights.
4. **In context**  Maintain the mouth-to-hole path through a full lunge and retraction.
5. **Change**  ~~Shape asymmetric tapered hooks with wet recesses around the opening.~~

### G126

**Canopy puncture** · [shaders/punctured_glass.gdshader](../../current_dev/shaders/punctured_glass.gdshader)

1. **Observation**  Equally bright spokes surround a perfectly circular hole.
2. **Structure**  Stagger fracture roots and introduce irregular chipped facets between cracks.
3. **Surface and light**  Alternate shaded crack edges with thin directional glints and translucent chips.
4. **In context**  Keep the puncture registered to the tongue through the shard burst.
5. **Change**  ~~Fracture the rim into irregular chips with thin light-catching cracks.~~

### G127

**Sky claw hide** · [shaders/canopy_hide.gdshader](../../current_dev/shaders/canopy_hide.gdshader)

1. **Observation**  Skin, membrane and bone merge into a flat dark silhouette.
2. **Structure**  Follow the ribs and creases with distinct zones of thickness.
3. **Surface and light**  Scatter backlight through thin wing tissue and roughen the scale plates.
4. **In context**  Keep the folded wing readable against the dark swamp sky.
5. **Change**  ~~Separate backlit membrane, matte hide and striated horn by surface response.~~

### G128

**Sky claw shadow** · [shaders/canopy_shadow.gdshader](../../current_dev/shaders/canopy_shadow.gdshader)

1. **Observation**  The mark below the hand stays broad and geometric during closure.
2. **Structure**  Tighten the palm and adjust the projected digit shapes near contact.
3. **Surface and light**  Spread soft light at altitude and deepen the closest contact areas.
4. **In context**  Preserve the warning shadow during approach with reduced effects enabled.
5. **Change**  ~~Vary the digit silhouette and penumbra as the claw closes.~~

### G129

**Mauler guard hairs** · [shaders/glacier_mauler_coat.gdshader](../../current_dev/shaders/glacier_mauler_coat.gdshader)

1. **Observation**  Opaque triangular tufts look like broad ribbons.
2. **Structure**  Split the visible tips into individual finer strands over a dense undercoat.
3. **Surface and light**  Use root occlusion, strand-aligned sheen and restrained frost at grazing angles.
4. **In context**  Keep fur roots pinned and prevent distant strand shimmer during the leap.
5. **Change**  ~~Shade dense roots under fine, frost-tipped strands that move with the coat.~~

### G130

**Serpent hide and eyes** · [shaders/burrow_serpent.gdshader](../../current_dev/shaders/burrow_serpent.gdshader)

1. **Observation**  Uniform skin lighting and bright iris stripes flatten the shell and eye.
2. **Structure**  Model recesses around scales, throat and the iris edge.
3. **Surface and light**  Replace broad emission with iris depth, wet catchlights and a localized charge.
4. **In context**  Keep the pupil contraction and charge warning distinct at combat range.
5. **Change**  ~~Set the iris and pupil beneath a wet highlight with a focused charge cue.~~

### G131

**Vespera railcar** · [scripts/frontier_hazard_art.gd](../../current_dev/scripts/frontier_hazard_art.gd)

1. **Observation**  A featureless rectangular car carries rows of dark equal windows.
2. **Structure**  Shape cab glazing and a roof fairing, then recess doors and frame the bogies.
3. **Surface and light**  Break up the uniform body with smoked glazing and dark running gear.
4. **In context**  Preserve the exact striking nose position while the car tumbles.
5. **Change**  ~~Frame the cab, recessed doors and running gear on the tumbling carriage.~~

### G132

**Cryo glacier plates** · [scripts/frontier_hazard_art.gd](../../current_dev/scripts/frontier_hazard_art.gd)

1. **Observation**  Thirteen identical chisel tips produce a radial star.
2. **Structure**  Split the tips into asymmetric ledges and uneven sloping facets.
3. **Surface and light**  Use pale exposed fracture planes over a cooler core.
4. **In context**  Keep the early surface flex and timed upward thrust clear.
5. **Change**  ~~Shape asymmetric blue ice slabs with uneven pale fracture ledges.~~

### G133

**Xylo sedge** · [scripts/xylo_art.gd](../../current_dev/scripts/xylo_art.gd)

1. **Observation**  Straight triangular blades kink sharply against the bank.
2. **Structure**  Curve and taper each blade around a folded midrib.
3. **Surface and light**  Add shaded root gradients, fine blade highlights and occasional dry tips.
4. **In context**  Allow the same wind bending, distance fade and flattening under the serpent.
5. **Change**  ~~Curve the bank grasses into folded blades with deeper root shading.~~

### G134

**Foliage finish** · [shaders/foliage.gdshader](../../current_dev/shaders/foliage.gdshader)

1. **Observation**  Plants share candy colors and flat crowns over dark stems.
2. **Structure**  Read the material channels independently for wood, flowers and foliage.
3. **Surface and light**  Balance filtered backlight, waxy glints and root shade by material class.
4. **In context**  Keep rigid trunks planted with lighter response on moving tips across quality levels.
5. **Change**  ~~Light wood, petals and leaf blades separately and anchor the lower stems.~~

### G135

**Scenery material selection** · [shaders/scenery_hull.gdshader](../../current_dev/shaders/scenery_hull.gdshader)

1. **Observation**  Rock, timber, tissue and industrial parts all appear lacquered and scarred.
2. **Structure**  Assign dedicated surface families while retaining shared scenery meshes.
3. **Surface and light**  Give stone, ice and tissue distinct roughness and relief, excluding mechanical decals.
4. **In context**  Keep one shared material with a cheap low-tier path and unchanged arrival fallback.
5. **Change**  ~~Route natural surfaces through rock, ice and tissue finishes without metal damage overlays.~~

### G136

**Ground boss assembly** · [scripts/boss_encounter.gd](../../current_dev/scripts/boss_encounter.gd)

1. **Observation**  Loose center modules and unsupported pods stand apart from several hulls.
2. **Structure**  Seat modules into fitted sockets and connect loose equipment to the parent mass.
3. **Surface and light**  Bake contact shadow at static joints and contrast moving rings against dark seats.
4. **In context**  Retain all target origins, open approach rays and fixed timing during pursuit.
5. **Change**  ~~Fit visible support interfaces and verify the assembled ground boss mounts in motion.~~

### G137

**Ground boss contact** · [scripts/boss_encounter.gd](../../current_dev/scripts/boss_encounter.gd)

1. **Observation**  No underbody shading shows how close the vehicle is to the surface.
2. **Structure**  Project a soft footprint under each moving ground boss.
3. **Surface and light**  Soften the shadow farther from the ground and shade the center most.
4. **In context**  Follow the course and sea surface, with no footprint in orbit.
5. **Change**  ~~Project a terrain-following underbody shadow for all six ground pursuits.~~

### G138

**Xylo sedge wind and sheen** · [shaders/xylo_sedge.gdshader](../../current_dev/shaders/xylo_sedge.gdshader)

1. **Observation**  Uniform highlights and repeated tip motion read as a plastic brush.
2. **Structure**  Phase flutter across the folded leaves and lock their roots.
3. **Surface and light**  Soften edge glare and scatter muted green light through the tip.
4. **In context**  Respect reduced motion and thin distant blades before individual tips flicker.
5. **Change**  ~~Vary tip flutter and translucency along rooted blades and retain the distance fade.~~

### G139

**Thalassa fog signal** · [shaders/lighthouse_beam.gdshader](../../current_dev/shaders/lighthouse_beam.gdshader)

1. **Observation**  No beam links the dormant fog shader to the lighthouse lantern.
2. **Structure**  Sweep a narrow tapered beam from the physical lens.
3. **Surface and light**  Fade the light through humid air with a subdued bright core.
4. **In context**  Fade in clear air, preserve lens visibility on Low and during arrivals.
5. **Change**  ~~Connect a muted sweeping fog signal to the Thalassa lantern.~~

### G140

**Astra launch catapult** · [assets/ground/astra_launch_catapult.glb](../../current_dev/assets/ground/astra_launch_catapult.glb)

1. **Observation**  Two rails float between bare walls and identical light poles.
2. **Structure**  Root both rails on cross ties and anchor paired side frames.
3. **Surface and light**  Shade rail pockets and inset smaller lights in worn steel housings.
4. **In context**  Keep the ascent lane open throughout the launch shot.
5. **Change**  ~~Join the launch rails and side walls over a recessed service pit.~~

### G141

**Astra promenade dome** · [assets/ground/astra_promenade_dome.glb](../../current_dev/assets/ground/astra_promenade_dome.glb)

1. **Observation**  A skeletal quarter cylinder rises directly from a white slab.
2. **Structure**  Seat curved pressure ribs in a reinforced sill with clamped pane edges.
3. **Surface and light**  Contrast matte sill panels with metal frames and frosted edge strips.
4. **In context**  Preserve open views across the memorial and its scripted glazing.
5. **Change**  ~~Frame the curved promenade and anchor its memorial lamp to the plinth.~~

### G142

**Hangar crane trolley** · [assets/ground/hangar_crane_trolley.glb](../../current_dev/assets/ground/hangar_crane_trolley.glb)

1. **Observation**  A bright orb floats over an orange box with half buried drums.
2. **Structure**  Join wheel cheeks to open drum cradles and enclose the beacon.
3. **Surface and light**  Brush rotating faces, shade bearing pockets and restrain the beacon.
4. **In context**  Align wheels and rope exits with the traveling bridge and load.
5. **Change**  ~~Seat the wheelsets, drums, cable guides and caged lamp in one carriage.~~

### G143

**Hangar service android** · [assets/ground/hangar_humanoid_bot.glb](../../current_dev/assets/ground/hangar_humanoid_bot.glb)

1. **Observation**  Round shoulder buttons frame a stumpy body with a flat paddle hand.
2. **Structure**  Fit shoulder cups, seated elbow, finger joints and broader articulated ankles.
3. **Surface and light**  Use dark flexible seals between matte primer shells and brushed pivots.
4. **In context**  Keep the moving arm socket aligned in repair and greeting poses.
5. **Change**  ~~Fit the articulated arm socket and rebuild the fixed hand and leg joints.~~

### G144

**Hangar scissor lift** · [assets/ground/hangar_scissor_lift.glb](../../current_dev/assets/ground/hangar_scissor_lift.glb)

1. **Observation**  Staggered orange links miss their pivots and leave the platform hanging.
2. **Structure**  Use crossed link pairs anchored to runners above and below.
3. **Surface and light**  Inset steel pivot caps in darker linkage plates with subdued yellow paint.
4. **In context**  Keep the platform seated on its links through the existing lift animation.
5. **Change**  ~~Align paired scissor pivots and fit deck runners, guards and a control box.~~

### G145

**Tracked maintenance robot** · [assets/ground/hangar_tracked_robot.glb](../../current_dev/assets/ground/hangar_tracked_robot.glb)

1. **Observation**  Loose gray buttons sit below a flat yellow lid.
2. **Structure**  Wrap linked tracks around seated wheels and center a recessed turntable.
3. **Surface and light**  Separate rubber pads and brushed rims from worn protective covers.
4. **In context**  Maintain deck contact and align the independently rotating manipulator.
5. **Change**  ~~Join wheel banks with tread belts and frame the manipulator bearing.~~

### G146

**Orbital jump gate** · [assets/ground/orbital_jump_gate.glb](../../current_dev/assets/ground/orbital_jump_gate.glb)

1. **Observation**  A thin neon hoop and bright dangling dots obscure the structure.
2. **Structure**  Build a double ring spine with segmented cladding and gusseted projectors.
3. **Surface and light**  Seat restrained optical strips in shadowed metal bezels.
4. **In context**  Preserve an open center and legible ring silhouette in the blockade view.
5. **Change**  ~~Tie segmented gate panels into a structural ring with recessed optical fixtures.~~
