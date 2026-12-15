# Fleet and attachments

[Back to the checklist](../ART_REVIEW.md#fleet-and-attachments) · 76 / 76 completed

All ship hulls, fighters, fitted assemblies, interchangeable parts, living craft, eggs and distant variants.

**Starting frames**

[Foes](views/before-fleet-foes.jpg) · [Ground 1](views/before-fleet-ground-1.jpg) · [Ground 2](views/before-fleet-ground-2.jpg) · [Models 01](views/before-fleet-models-01.jpg) · [Models 02](views/before-fleet-models-02.jpg) · [Models 03](views/before-fleet-models-03.jpg) · [Models 04](views/before-fleet-models-04.jpg) · [Models 05](views/before-fleet-models-05.jpg) · [Mounts](views/before-fleet-mounts.jpg) · [Pilot Side](views/before-fleet-pilot-side.jpg) · [Pilot](views/before-fleet-pilot.jpg) · [Space 1](views/before-fleet-space-1.jpg) · [Space 2](views/before-fleet-space-2.jpg) · [V123 Fleet 01](views/before-fleet-v123-fleet-01.jpg)

**Revised frames**

[Closures 1](views/after-fleet-closures-1.jpg) · [Closures 2](views/after-fleet-closures-2.jpg) · [F001 F007](views/after-fleet-F001-F007.jpg) · [F008 F014](views/after-fleet-F008-F014.jpg) · [F015 F021](views/after-fleet-F015-F021.jpg) · [F022 F028](views/after-fleet-F022-F028.jpg) · [F029 F035](views/after-fleet-F029-F035.jpg) · [F036 F042](views/after-fleet-F036-F042.jpg) · [F043 F049](views/after-fleet-F043-F049.jpg) · [F050 F056](views/after-fleet-F050-F056.jpg) · [F057 F063](views/after-fleet-F057-F063.jpg) · [F064 F070](views/after-fleet-F064-F070.jpg) · [F071 F076](views/after-fleet-F071-F076.jpg) · [Nurse](views/after-fleet-nurse.jpg) · [Studio](views/after-fleet-studio.jpg)

## Implementation and checks

- Each row in the comparison sheets shows the original and revised meshes from two camera positions. The sheets use the in-game lighting and material paths. All 74 meshes have an editable source in one of the [four Blender libraries](../../Art).
- Blender 4.5.3 reopened all 74 source objects. Rebuilding preserved the geometry and color arrays. The import check covered 772,086 triangles and found one surface per GLB, a consistent finish within each triangle and no metal or glazing tags on the 20 organic parts.
- The close-up review covered 715 frames of 38 assembled models. Revised contact surfaces connect the pilot canopies, engine pods, maneuvering fins and docking hardware to their hulls.
- The assembled cardiac seal was sampled across 240 poses and viewpoints. The [boss render test](../../current_dev/tests/test_boss_render.gd) checks closed and exposed states in the game. The closed shell hid the heart from all three test positions.
- The brood nurse now travels head first when it joins the escort flight. [The Xylo check](../../current_dev/tests/test_xylo.gd) verifies its heading and shield placement. The colony flyby uses the original local axis.

## Five rounds

### F001

**Rook Scout** · [assets/fleet/rook.glb](../../current_dev/assets/fleet/rook.glb)

1. **Observation**  The red pods seem attached to the white cabin by two exposed pipes.
2. **Structure**  Broaden the wing roots into boxed spars that carry both pods into the fuselage.
3. **Surface and light**  Keep a chalk-white pressure cabin and worn red drives over a dark, recessed joint.
4. **In context**  Keep both drives visible from the prologue chase camera and in the market preview.
5. **Change**  ~~Join the red drives to the white cabin with shadowed, load-bearing wing roots.~~

### F002

**Vector Hawk** · [assets/fleet/hawk.glb](../../current_dev/assets/fleet/hawk.glb)

1. **Observation**  Thin forward wings slice through the rounded aft body and engine rings.
2. **Structure**  Blend the forward sweep into a low shoulder around flush, paired intakes.
3. **Surface and light**  Separate the satin blue-grey wing from a charcoal sill and thin amber leading stripe.
4. **In context**  Preserve separation of both wingtips when the ejection sequence breaks the fighter apart.
5. **Change**  ~~Blend the forward wing into paired dark intakes and carry amber edging through the sweep.~~

### F003

**Aegis Titan** · [assets/fleet/titan.glb](../../current_dev/assets/fleet/titan.glb)

1. **Observation**  Thin diagonal wings touch four capped tubes and a canopy perched above the nose.
2. **Structure**  Carry tapered wing boxes into shaped nacelle saddles and inset the octagonal canopy.
3. **Surface and light**  Shade the sockets in dark steel against satin gunmetal casings and narrow ochre trim.
4. **In context**  Keep the four-drive silhouette distinct from aft and clear each spar of mounted upgrades.
5. **Change**  ~~Integrate the four drive saddles and octagonal bridge into tapered, ochre-edged wing boxes.~~

### F004

**Nova Bastion** · [assets/fleet/bastion.glb](../../current_dev/assets/fleet/bastion.glb)

1. **Observation**  Twin oval beams flank a blunt ledge and an off-centre fin.
2. **Structure**  Give the split bow a recessed crossbeam and carry the cabin into both shoulders.
3. **Surface and light**  Frame the smoky glass in dark alloy and carry muted purple paint onto both arms.
4. **In context**  Keep the forked prow readable from behind the mounted Pulse pair.
5. **Change**  ~~Join the forked bow beneath smoky glazing and keep the gap visible around mounted emitters.~~

### F005

**Rescue Skiff** · [assets/fleet/emergency.glb](../../current_dev/assets/fleet/emergency.glb)

1. **Observation**  The tank hoops overhang the capsule above a thin protruding floor.
2. **Structure**  Fit conformal straps, a close-fitting cradle and a tapered belly under the offset cabin.
3. **Surface and light**  Use rescue orange for the shell, warm ceramic for the tank and steel retention bands.
4. **In context**  Check the offset port fittings against the capsule and surviving rescue mark.
5. **Change**  ~~Replace the projecting shelf with a shaped cradle and straps fitted to the rescue tank.~~

### F006

**Twin Pulse exterior** · [assets/guns/twin_pulse.glb](../../current_dev/assets/guns/twin_pulse.glb)

1. **Observation**  Five glowing bands dominate a cylindrical shell with a pinhole at its rear.
2. **Structure**  Enclose the taper in a stepped cowling and seat the foot against the hull.
3. **Surface and light**  Replace cyan stripes with restrained light inside a dark, heat-stained muzzle.
4. **In context**  The pair must attach cleanly at all ten stock hull stations.
5. **Change**  ~~Seat stepped cowlings on all five hulls and recess the cyan light inside each aperture.~~

### F007

**Quad Plasma exterior** · [assets/guns/quad_plasma.glb](../../current_dev/assets/guns/quad_plasma.glb)

1. **Observation**  A bright ring and loose bars dominate six crowded metal tips.
2. **Structure**  Carry one cooled shroud around the cluster with a recessed circular front.
3. **Surface and light**  Separate the ceramic lip from a shadowed hub and a narrow, burnished copper joint.
4. **In context**  Retain a readable rotary silhouette when paired with the stock emitters.
5. **Change**  ~~Enclose the rotary tips under a ceramic lip with a shadowed, fitted hub.~~

### F008

**Tachyon exterior** · [assets/guns/tachyon_beam.glb](../../current_dev/assets/guns/tachyon_beam.glb)

1. **Observation**  Long light strips project past two thin rods and a blunt box.
2. **Structure**  Taper a common spine into two shielded channels with a narrow central slot.
3. **Surface and light**  Confine blue light to inner channels against brushed, bevelled metal.
4. **In context**  Clear the canopy and keep both tips legible during hangar rotation.
5. **Change**  ~~Integrate both illuminated channels into one bevelled spine and check canopy clearance in rotation.~~

### F009

**Range fighter** · [assets/fleet/range.glb](../../current_dev/assets/fleet/range.glb)

1. **Observation**  A bubble and two oversize fins obscure the shape of the trainer.
2. **Structure**  Use a short, broad cockpit sill, cropped tail surfaces and a compact wing.
3. **Surface and light**  Use pale training panels and a restrained yellow flash against dark structural roots.
4. **In context**  Keep the short profile inside the training range’s existing contact envelope.
5. **Change**  ~~Lower the glazed cabin and reprofile the trainer wing and tail around a shaded sill.~~

### F010

**Engine scout** · [assets/fleet/engine_scout.glb](../../current_dev/assets/fleet/engine_scout.glb)

1. **Observation**  Two oversized drives meet the cabin at a nearly invisible waist.
2. **Structure**  Continue a substantial transverse spar into the short drive casings.
3. **Surface and light**  Separate intake shadow, brushed rim and heat-stained nozzle from the blue cowling.
4. **In context**  Show the two intakes head-on, including at the start of an afterburner pass.
5. **Change**  ~~Connect the blue drives with a wide spar and separate intake lips from dark throats.~~

### F011

**Swept-wing strike fighter** · [assets/fleet/strike.glb](../../current_dev/assets/fleet/strike.glb)

1. **Observation**  The scaled-up trainer silhouette ends in a blunt black oval.
2. **Structure**  Stretch the chine forward and sweep the wing into a tapered stern.
3. **Surface and light**  Carry one muted vermilion stripe across pale panels, with dark wing-root creases.
4. **In context**  Keep the swept span unmistakable during a bank against bright volcanic skies.
5. **Change**  ~~Stretch the nose and sweep striped wings into a tapered stern that reads while banking.~~

### F012

**Delta fighter** · [assets/fleet/delta.glb](../../current_dev/assets/fleet/delta.glb)

1. **Observation**  A pronounced bubble and hanging needles interrupt the triangular outline.
2. **Structure**  Sink the glazing into the wedge and replace thin rods with flush fairings.
3. **Surface and light**  Contrast a graphite centre with thin ochre insets and a shaded glass sill.
4. **In context**  Preserve the broad triangular plan and ground-pass clearance using the existing wingspan.
5. **Change**  ~~Recess the canopy and replace hanging rods with fairings inside the triangular wing.~~

### F013

**Pirate skirmisher** · [assets/fleet/pirate.glb](../../current_dev/assets/fleet/pirate.glb)

1. **Observation**  Bulky cylinders overlap tiny fins and obscure the offset belly.
2. **Structure**  Use one offset chin fairing and cropped, reinforced wings around a smaller canopy.
3. **Surface and light**  Use mismatched oxide-red panel replacements over darker, worn framing.
4. **In context**  Keep the crooked outline visible against the belt at bounty distance.
5. **Change**  ~~Build a reinforced asymmetric chin and offset worn panels under a compact cockpit.~~

### F014

**Escort gunship** · [assets/fleet/escort.glb](../../current_dev/assets/fleet/escort.glb)

1. **Observation**  Stacks of pods and two overlapping fittings obscure the recovery deck.
2. **Structure**  Open the starboard landing strip and terrace the port island into one hull.
3. **Surface and light**  Set a charcoal landing surface against cool armour with small, recessed edge lights.
4. **In context**  Keep the shield fitted around the broad deck and the rear opening readable.
5. **Change**  ~~Clear the landing strip, terrace the island and recess edge markers into the aft deck.~~

### F015

**Cryo-Vex runner** · [assets/fleet/cryo.glb](../../current_dev/assets/fleet/cryo.glb)

1. **Observation**  Two oversized side fuselages dwarf the cabin and its narrow links.
2. **Structure**  Narrow the nacelles and fair a wider chilled shoulder into their sides.
3. **Surface and light**  Break the pale thermal coating with a blue belt and shaded intake recesses.
4. **In context**  Preserve dark separation between nacelles against the bright glacier horizon.
5. **Change**  ~~Narrow both nacelles around broader pale shoulders with deep shaded intake lips.~~

### F016

**Vespera-9 stealth fighter** · [assets/fleet/vespera.glb](../../current_dev/assets/fleet/vespera.glb)

1. **Observation**  Two exposed tubes and a bubble interrupt the swept purple wing.
2. **Structure**  Sink the engines into swept shoulders under a low, continuous canopy.
3. **Surface and light**  Use a graphite-violet glaze, smoky glazing and narrow, dim magenta slits.
4. **In context**  Keep the cloak’s outward wave aligned to the span of a single surface.
5. **Change**  ~~Embed paired drives and smoked glazing into one swept violet hull with recessed vents.~~

### F017

**Thalassa manta interceptor** · [assets/fleet/tide.glb](../../current_dev/assets/fleet/tide.glb)

1. **Observation**  The leading and trailing edges cross at the tips of a flat wing.
2. **Structure**  Loft a curved, tapered tip with a consistent chord and recessed tip lamps.
3. **Surface and light**  Trace the marine-blue sweep with restrained ivory edging and pinpoint navigation lights.
4. **In context**  Retain wingtip landmarks at both forked bolt origins during banking.
5. **Change**  ~~Rebuild both curved tips with positive chord and inset lamps aligned to the forked effects.~~

### F018

**Heavy manta interceptor** · [assets/fleet/tide_heavy.glb](../../current_dev/assets/fleet/tide_heavy.glb)

1. **Observation**  Extra fuselages and upright blades obscure the manta sweep.
2. **Structure**  Merge the outer nacelles with the wing and cant the shorter tails outward.
3. **Surface and light**  Use darker teal shoulders and salt-pale leading edges to separate the heavier wing.
4. **In context**  Keep the heavier silhouette distinct behind the curved shield.
5. **Change**  ~~Carry the heavy drives into swept teal shoulders and angle the abbreviated tails outward.~~

### F019

**Kharon scarab fighter** · [assets/fleet/scarab.glb](../../current_dev/assets/fleet/scarab.glb)

1. **Observation**  Six identical green strips and round cyan eyes resemble a toy beetle.
2. **Structure**  Stagger and curve the vanes around a single carapace with narrow sensor recesses.
3. **Surface and light**  Let muted green fins emerge from the shaded joints of sand-coloured armour.
4. **In context**  Retain six discernible tips during oblique approaches over dunes.
5. **Change**  ~~Fit six curved vanes around a sand-coloured carapace with recessed optical slits.~~

### F020

**Heavy scarab fighter** · [assets/fleet/scarab_heavy.glb](../../current_dev/assets/fleet/scarab_heavy.glb)

1. **Observation**  Four parallel pods bury most of the vanes and flatten the stern.
2. **Structure**  Surround the outboard drives with broad armour flanks above swept vanes.
3. **Surface and light**  Break ochre side plates with charcoal joints and a deeper, oxidised green underside.
4. **In context**  Keep the outer pairs visible, while maintaining clearance within the shield.
5. **Change**  ~~Build ochre side armour over the drives and leave the outer swept vanes visible.~~

### F021

**Civilian transport** · [assets/fleet/traffic.glb](../../current_dev/assets/fleet/traffic.glb)

1. **Observation**  An uninterrupted bubble and flared lower lip suggest a toy car.
2. **Structure**  Break the cabin into inset window bays over a cargo sill with side access panels.
3. **Surface and light**  Use dark passenger glazing, an ivory sill and thin amber guidance lamps.
4. **In context**  Keep the deck silhouette recognisable in both civilian convoys and city passes.
5. **Change**  ~~Separate dark passenger windows above a cargo sill with fitted hatches and inset lamps.~~

### F022

**Web-layer drone** · [assets/fleet/web_drone.glb](../../current_dev/assets/fleet/web_drone.glb)

1. **Observation**  A pilot dome and exposed needles make the drone resemble a crewed ship.
2. **Structure**  Replace the dome with a recessed sensor and integrate the flanks into a forked bow.
3. **Surface and light**  Reserve the rose glow for small sensor apertures in dark violet composite.
4. **In context**  Preserve bilateral cues and the wing width during a web deployment.
5. **Change**  ~~Form a forked bow around a recessed sensor and preserve the web deployment span.~~

### F023

**Heavy fighter armour** · [assets/fleet/heavy_armor.glb](../../current_dev/assets/fleet/heavy_armor.glb)

1. **Observation**  Two generic miniature engines overlap or vanish inside the host craft.
2. **Structure**  Use low shoulder plates placed against each host instead of duplicating drives.
3. **Surface and light**  Shade the lower lip against the host and use subdued graphite over bronze edges.
4. **In context**  Test shoulder contact on every heavy host and avoid moving the shield centre.
5. **Change**  ~~Fit low, dark-edged shoulder panels to each host and verify contact under the shield.~~

### F024

**Interceptor and guided projectile** · [assets/fleet/interceptor_round.glb](../../current_dev/assets/fleet/interceptor_round.glb)

1. **Observation**  Bright strips float beside the fins and a small point protrudes through the glazing.
2. **Structure**  Use closed, swept vanes, a recessed light and a continuous glass cap.
3. **Surface and light**  Preserve variant tint on recessed strips and contrast the cap against a ceramic shell.
4. **In context**  Keep all projectile variants aligned with their wake origin at speed.
5. **Change**  ~~Seat closed swept fins and tinted guidance strips against one continuous ceramic and glass body.~~

### F025

**Vulcan Siege Runner** · [assets/fleet/siege.glb](../../current_dev/assets/fleet/siege.glb)

1. **Observation**  Both side engines float below the arms of a tiered orange body.
2. **Structure**  Seat the drives in load-bearing side beams beneath a low armoured deck.
3. **Surface and light**  Darken the machinery below faded burnt-orange plating and blackened drive recesses.
4. **In context**  Retain all four turret lines of sight as the runner banks during pursuit.
5. **Change**  ~~Bridge both floating drives to the low orange deck and verify all four turret seats.~~

### F026

**Solar Flare Cruiser** · [assets/fleet/cruiser.glb](../../current_dev/assets/fleet/cruiser.glb)

1. **Observation**  Thin arms terminate in blobs and a thermal lens hovers above the stern.
2. **Structure**  Tie tapered outriggers into a twin-bow hull with a continuous dorsal lens support.
3. **Surface and light**  Unify cool steel cheeks and restrained orange markings with deep shadows under the bridge.
4. **In context**  Keep the lens shootable and leave the support on the rolling wreck.
5. **Change**  ~~Connect the thermal lens to a raised spine and terrace the twin bows into it.~~

### F027

**Cryo-Carrier Hydra** · [assets/fleet/hydra.glb](../../current_dev/assets/fleet/hydra.glb)

1. **Observation**  Six pods sit on thin beams above a detached hangar and coolant tanks.
2. **Structure**  Build stepped side decks and a stern bay that ties the coolant mounts together.
3. **Surface and light**  Keep the polar ceramic top, cold-blue markings and unpainted dark cantilevers distinct.
4. **In context**  Preserve the drone exit path and keep the bay independently destructible.
5. **Change**  ~~Extend stepped decks beneath the coolant pods and hangar while leaving both drone exits clear.~~

### F028

**Stealth Dreadnought Nyx** · [assets/fleet/nyx.glb](../../current_dev/assets/fleet/nyx.glb)

1. **Observation**  Raised bars and a long exposed prism interrupt the broad wing.
2. **Structure**  Form low swept platforms along the wing and cradle the prism against the spine.
3. **Surface and light**  Use dusky violet panels with low-contrast magenta flashes and dark recessed optics.
4. **In context**  Ensure the transition into cloak leaves the separate target faces readable.
5. **Change**  ~~Integrate shadowed weapon platforms and a prism seat into the stealth wing.~~

### F029

**Storm Ark** · [assets/fleet/ark.glb](../../current_dev/assets/fleet/ark.glb)

1. **Observation**  White comb teeth appear disconnected from the centre and cut across dark arms.
2. **Structure**  Taper the vanes into continuous side hulls with substantial root sections.
3. **Surface and light**  Grade the fins from dark turquoise roots to weathered ivory protective edges.
4. **In context**  Keep six batteries distinct against the pale wings and ten breach sites attached after destruction.
5. **Change**  ~~Merge the ivory vanes into teal side hulls with substantial supports beneath the outer batteries.~~

### F030

**Obelisk Sovereign** · [assets/fleet/sovereign.glb](../../current_dev/assets/fleet/sovereign.glb)

1. **Observation**  Six green cones and a solid glowing egg overwhelm the low central hull.
2. **Structure**  Set faceted obelisks into wide, braced bases around a recessed central lens.
3. **Surface and light**  Mount dark mineral facets in dusty brass sockets with narrow reflected turquoise highlights.
4. **In context**  Keep each turret silhouetted outside its own obelisk at approach range.
5. **Change**  ~~Sink the obelisks into wide brass sockets and recess the lens between them.~~

### F031

**Hive Mother Leviathan** · [assets/fleet/leviathan.glb](../../current_dev/assets/fleet/leviathan.glb)

1. **Observation**  A spherical head and straight arms meet a tail of overlapping balls.
2. **Structure**  Grow a continuous bending abdomen into a broad thorax with muscular, tapering limbs.
3. **Surface and light**  Use mottled olive plates over purplish vascular muscle and pale, worn horn.
4. **In context**  Preserve all six spitter positions and the protected, off-centre cardiac opening.
5. **Change**  ~~Sculpt one armoured thorax, curved abdomen and six muscular arms around the cardiac opening.~~

### F032

**Leviathan heart cover** · [assets/fleet/leviathan_sealed.glb](../../current_dev/assets/fleet/leviathan_sealed.glb)

1. **Observation**  A smooth violet patch lacks nearby anatomical landmarks when sealed.
2. **Structure**  Carve the removable surface from the same sculpted shell and match its rim.
3. **Surface and light**  Continue the host pigment, surface coordinates and soft anatomical shadows across the lid.
4. **In context**  Block every sealed view but reveal part of the beating heart when removed.
5. **Change**  ~~Cut a fitted cover from the chest, align its pigment and verify the sealed sight lines.~~

### F033

**Ballast tank** · [assets/fleet/boss_ballast.glb](../../current_dev/assets/fleet/boss_ballast.glb)

1. **Observation**  Two white hoops and a copper wheel float over a smooth teal oval.
2. **Structure**  Fit the bands to a pressure vessel and cradle it against the rear collar.
3. **Surface and light**  Shade the pressure shell beneath matte straps and weather the copper tap.
4. **In context**  Keep the paired pods recognisable on both the walking and orbital variants.
5. **Change**  ~~Fit the retaining bands and cradle to the teal vessel and seat its copper fitting.~~

### F034

**Tempest bridge** · [assets/fleet/boss_bridge.glb](../../current_dev/assets/fleet/boss_bridge.glb)

1. **Observation**  Three cyan bars and a lower lip resemble a smiling face.
2. **Structure**  Wrap sloped windows around a raised bridge with an enclosed lower support.
3. **Surface and light**  Trade flat cyan squares for smoked panes with thin, illuminated interior sills.
4. **In context**  Preserve the window line above the moving legs at pursuit range.
5. **Change**  ~~Wrap smoked windows and recessed light sills around a sloped, enclosed bridge.~~

### F035

**Sunforge bus relay** · [assets/fleet/boss_bus_relay.glb](../../current_dev/assets/fleet/boss_bus_relay.glb)

1. **Observation**  Two screws and yellow bars turn a beige box into a wall socket.
2. **Structure**  Recess the contacts in ribbed, protected bays backed by a mounting plate.
3. **Surface and light**  Separate glazed amber contacts, oxidised metal and a recessed charcoal dielectric base.
4. **In context**  Ensure the first relay is visually distinct from its still-locked partner.
5. **Change**  ~~Seat the amber contacts in dark, divided bays on a reinforced backplate.~~

### F036

**Capacitor bank** · [assets/fleet/boss_capacitor.glb](../../current_dev/assets/fleet/boss_capacitor.glb)

1. **Observation**  Pink ball tips and stacked discs rest on an isolated slab.
2. **Structure**  Anchor the insulators with a supporting backplane and capped terminals.
3. **Surface and light**  Use off-white ceramic skirts, copper cores and narrow luminous collars below the caps.
4. **In context**  Keep the posts distinct against both magenta clouds and the desert sky.
5. **Change**  ~~Mount ceramic insulators in a common backplane with copper stems and capped light collars.~~

### F037

**Cold vent** · [assets/fleet/boss_cold_vent.glb](../../current_dev/assets/fleet/boss_cold_vent.glb)

1. **Observation**  A white box frames five flat glowing bars without visible hinges.
2. **Structure**  Recess the moving louvers in a deep housing with a fixed hinge rail.
3. **Surface and light**  Let teal light show between dark, frosted vanes with bright worn edges.
4. **In context**  Preserve the opening motion and avoid the louver edges hitting their frame.
5. **Change**  ~~Hinge frosted louvers inside fixed side rails and check their full opening stroke.~~

### F038

**Coolant tanks** · [assets/fleet/boss_coolant.glb](../../current_dev/assets/fleet/boss_coolant.glb)

1. **Observation**  Two blue bottles share a handle but stop short of the hull.
2. **Structure**  Seat both vessels in a contoured manifold with top and bottom clamps.
3. **Surface and light**  Use cold blue vessels, gunmetal fittings and small, luminous level indicators.
4. **In context**  Keep both cylinders visible at a distance on the crawler and carrier.
5. **Change**  ~~Clamp the paired blue tanks into a fitted manifold with narrow illuminated level gauges.~~

### F039

**Siege reactor core** · [assets/fleet/boss_core.glb](../../current_dev/assets/fleet/boss_core.glb)

1. **Observation**  A solid cyan circle and three bent rods flatten the centre.
2. **Structure**  Set a smaller luminous well behind a bevelled, three-part containment ring.
3. **Surface and light**  Grade a pale centre into a darker teal well surrounded by shaded metal.
4. **In context**  Keep the well centred through rotation and conceal it behind the closed iris.
5. **Change**  ~~Recess a luminous well inside a segmented containment ring and check closure under the iris.~~

### F040

**Hydra drone bay** · [assets/fleet/boss_drone_hangar.glb](../../current_dev/assets/fleet/boss_drone_hangar.glb)

1. **Observation**  Two disconnected white capsules carry flat grille markings on their ends.
2. **Structure**  Join the two bays under one roof and inset both apertures behind a sill.
3. **Surface and light**  Keep the openings dark, with pale plate edges and short cyan guide lights.
4. **In context**  Do not obscure the cue for incoming drones during a pursuit.
5. **Change**  ~~Join the twin bays under one armoured roof with dark apertures and recessed guide lights.~~

### F041

**Cruiser furnace** · [assets/fleet/boss_furnace.glb](../../current_dev/assets/fleet/boss_furnace.glb)

1. **Observation**  A flat orange hexagon has an open pinhole and very few facets.
2. **Structure**  Close the central well and build a deep, tiled refractory throat.
3. **Surface and light**  Concentrate amber-white heat behind soot-darkened, stepped refractory tile faces.
4. **In context**  Keep the orange core identifiable after the shield opens at pursuit range.
5. **Change**  ~~Close the pinhole and step dark refractory tiles down to a luminous amber throat.~~

### F042

**Siege generator** · [assets/fleet/boss_generator.glb](../../current_dev/assets/fleet/boss_generator.glb)

1. **Observation**  Bright yellow spokes and a round button resemble a flat icon.
2. **Structure**  Give the blades depth and overlap around a recessed rotating hub.
3. **Surface and light**  Keep amber light behind the turbine and use graded copper faces on the blades.
4. **In context**  Preserve counter-rotation and the yellow cue through the approach and destruction.
5. **Change**  ~~Shape overlapping copper blades over a recessed amber rotor and verify balanced counter-rotation.~~

### F043

**Xylo exposed heart** · [assets/fleet/boss_heart.glb](../../current_dev/assets/fleet/boss_heart.glb)

1. **Observation**  Major vessels end in flat cuts and branches sit above the ventricles.
2. **Structure**  Curve the vessel trunks back into the chest and taper surface branches into tissue.
3. **Surface and light**  Differentiate scarlet arterial branches from blue-violet vessels and dark muscular folds.
4. **In context**  Retain the contraction morph and the exposed area from three pilot angles.
5. **Change**  ~~Route tapering vessels into the chamber and preserve their attachment during contraction.~~

### F044

**Heat exchanger** · [assets/fleet/boss_heat_exchanger.glb](../../current_dev/assets/fleet/boss_heat_exchanger.glb)

1. **Observation**  Amber stripes sit flush with oversized copper bars and loose handles.
2. **Structure**  Set thin vanes deep between fitted side headers and an enclosed rear case.
3. **Surface and light**  Let warm light seep between heat-stained copper vanes, with cooler steel at the ends.
4. **In context**  Keep alternating dark gaps readable from the pilot’s approach.
5. **Change**  ~~Set recessed copper vanes between contoured headers with narrow bands of light.~~

### F045

**Armoured iris** · [assets/fleet/boss_iris.glb](../../current_dev/assets/fleet/boss_iris.glb)

1. **Observation**  A shallow pinwheel seems to hover in front of several target faces.
2. **Structure**  Overlap the leaves and extend an annular skirt back to the target housing.
3. **Surface and light**  Alternate graphite facets and worn edge strips with dark occlusion between leaves.
4. **In context**  Keep the disc seated across round and rectangular faces until their interlock releases.
5. **Change**  ~~Overlap armoured leaves inside a rearward skirt that meets each protected face.~~

### F046

**Launcher warning lenses** · [assets/fleet/boss_launch_warning.glb](../../current_dev/assets/fleet/boss_launch_warning.glb)

1. **Observation**  Six opaque red dots have no visible contact with their seats.
2. **Structure**  Recess convex lenses into individual, fixed openings on the launcher face.
3. **Surface and light**  Reserve tintable emission for inset red glass and darken its surrounding bezel.
4. **In context**  Hold six contact points throughout the brightening cue and recoil.
5. **Change**  ~~Seat six tintable lenses in fixed bezels and verify alignment throughout the warning.~~

### F047

**Boss launcher** · [assets/fleet/boss_launcher.glb](../../current_dev/assets/fleet/boss_launcher.glb)

1. **Observation**  Long bare cylinders protrude from an elliptical case above a thin swivel.
2. **Structure**  Wrap the six recessed apertures in a single faceted case with a pivot collar.
3. **Surface and light**  Separate a matte blue-black shell, rubbed metal lips and deeply shaded openings.
4. **In context**  Keep the case free to rotate and preserve the six visible launch cues.
5. **Change**  ~~Replace protruding cylinders with a chamfered case around six recessed sockets on a shared pivot.~~

### F048

**Alternate organic membrane** · [assets/fleet/boss_membrane.glb](../../current_dev/assets/fleet/boss_membrane.glb)

1. **Observation**  A green disc has two straight peach cords across it.
2. **Structure**  Shape a folded valve with a thick rim and tissue tucked beneath the lips.
3. **Surface and light**  Use muted moss tissue, dark clefts and paler ridges along the folded edge.
4. **In context**  Keep the spare folded form within the existing circular cover footprint.
5. **Change**  ~~Fold the valve lips into a broad organic rim with deep, shaded clefts.~~

### F049

**Spore gland support** · [assets/fleet/boss_organ_body.glb](../../current_dev/assets/fleet/boss_organ_body.glb)

1. **Observation**  Identical cords end abruptly on a smooth bulb beneath the spore cluster.
2. **Structure**  Taper branching folds from the host into a cupped seat for the sacs.
3. **Surface and light**  Grade from deep burgundy recesses to olive outer folds and branching vascular tissue.
4. **In context**  Allow the pulsing sac to expand and remain joined throughout its beat.
5. **Change**  ~~Sculpt a cupped gland with vascular folds that follow the host into the pulsing sac.~~

### F050

**Phase prism** · [assets/fleet/boss_phase_prism.glb](../../current_dev/assets/fleet/boss_phase_prism.glb)

1. **Observation**  A floating purple polygon and blunt forks resemble a collectable gem.
2. **Structure**  Capture the rotating crystal between aligned bearings inside a deep optical cradle.
3. **Surface and light**  Use alternating dark violet facets with narrow luminous seams and shadowed metal bearings.
4. **In context**  Check the refracting crystal at both ends of its movement and at mid-turn.
5. **Change**  ~~Seat the faceted violet crystal in aligned bearings and verify rotation within its cradle.~~

### F051

**Reactor housing** · [assets/fleet/boss_reactor_body.glb](../../current_dev/assets/fleet/boss_reactor_body.glb)

1. **Observation**  The cylinder often ends before reaching the projecting face module.
2. **Structure**  Extend its shoulder into a flanged adaptor that reaches the module back.
3. **Surface and light**  Place dark, occluded seals between broad brushed shoulders and narrow copper service bands.
4. **In context**  Protect the front sight line and keep the adaptor with the destroyed assembly.
5. **Change**  ~~Extend a flanged shoulder to each projecting face and measure contact on assembled bosses.~~

### F052

**Alternate scanner dish** · [assets/fleet/boss_scanner.glb](../../current_dev/assets/fleet/boss_scanner.glb)

1. **Observation**  The spare segmented dish has no hub or rear support.
2. **Structure**  Give the reflector a ribbed back, central hub and reinforced outer lip.
3. **Surface and light**  Contrast a subdued silver reflector with a dark central feed and supporting ribs.
4. **In context**  Preserve the spare dish pivot and thin edge profile in side views.
5. **Change**  ~~Rib the reflector back and join the rim to a shadowed central feed.~~

### F053

**Solar receiver** · [assets/fleet/boss_solar_receiver.glb](../../current_dev/assets/fleet/boss_solar_receiver.glb)

1. **Observation**  Four flat mirrors frame a bright square with open gaps behind it.
2. **Structure**  Dish the petals into a continuous backing bowl around a smaller collector.
3. **Surface and light**  Separate angled bronze facets with cooler dark seams and a warm central highlight.
4. **In context**  Keep the collector discernible as the shutters clear against the bright desert.
5. **Change**  ~~Dish the bronze mirrors around a smaller collector and close gaps behind the petals.~~

### F054

**Amber spore sac** · [assets/fleet/boss_spore.glb](../../current_dev/assets/fleet/boss_spore.glb)

1. **Observation**  Bright orange balls and pale beads sit on a purple cushion.
2. **Structure**  Wrap uneven sacs in a folded sheath that grows into the gland.
3. **Surface and light**  Expose amber light through deep maroon folds and vary brightness across the sacs.
4. **In context**  Keep the amber targets obvious while pulsing, bleeding and detaching from the host.
5. **Change**  ~~Vary the amber sacs and embed them within an overlapping, pulsing maroon sheath.~~

### F055

**Thermal lens** · [assets/fleet/boss_thermal_lens.glb](../../current_dev/assets/fleet/boss_thermal_lens.glb)

1. **Observation**  Ten solid orange strokes surround an equally bright, flat centre.
2. **Structure**  Set a convex optical face deep inside an overlapping aperture and heat shield.
3. **Surface and light**  Layer amber glass, a smaller hot centre and a dark, heat-stained outer lip.
4. **In context**  Preserve the thermal sweep origin and clear shot from the pilot’s camera.
5. **Change**  ~~Set a convex amber centre inside overlapping aperture leaves and a dark heat shield.~~

### F056

**Tidal turbine** · [assets/fleet/boss_tide_turbine.glb](../../current_dev/assets/fleet/boss_tide_turbine.glb)

1. **Observation**  Thin flat blades disappear behind the oversized cyan dot.
2. **Structure**  Twist the blades between the hub and deep outer shroud.
3. **Surface and light**  Use worn steel on blade edges against a dark teal well with a small hub light.
4. **In context**  Balance the turning face around the existing axis without wobble.
5. **Change**  ~~Twist worn steel vanes into a recessed shroud around a smaller, centred teal hub.~~

### F057

**Launcher turntable** · [assets/fleet/boss_turret_base.glb](../../current_dev/assets/fleet/boss_turret_base.glb)

1. **Observation**  The saucer has no distinct moving seam or strong joint to the head.
2. **Structure**  Step a recessed bearing into a wider, lower footing and raised central pivot.
3. **Surface and light**  Shade the rotating joint under a steel shoulder and subdue the repeated copper dots.
4. **In context**  Maintain contact with the hull and swivelling head during tracking and recoil.
5. **Change**  ~~Replace the thin saucer with a stepped pivot and verify hull contact during tracking.~~

### F058

**Green clutch** · [assets/fleet/clutch_0.glb](../../current_dev/assets/fleet/clutch_0.glb)

1. **Observation**  Even green strips appear pasted over a separate dark egg.
2. **Structure**  Fit staggered, overlapping scales to a bulging central membrane.
3. **Surface and light**  Alternate moss tones over a dark substrate and shade beneath each overlapping lip.
4. **In context**  Keep darker scale seams perceptible as the egg tumbles past the canopy.
5. **Change**  ~~Wrap the green membrane in staggered scales and darken the overlapping lips.~~

### F059

**Violet clutch** · [assets/fleet/clutch_1.glb](../../current_dev/assets/fleet/clutch_1.glb)

1. **Observation**  Violet petals have identical points and conspicuous dark gaps.
2. **Structure**  Broaden the curved valve lips and stagger their tips around the middle.
3. **Surface and light**  Use plum and muted mauve on the shell with cool, shadowed overlaps.
4. **In context**  Ensure the changing angle reveals no gaps between valves on a near pass.
5. **Change**  ~~Broaden the violet valves and stagger their curved tips over a continuous shell.~~

### F060

**Gold cargo clutch** · [assets/fleet/clutch_2.glb](../../current_dev/assets/fleet/clutch_2.glb)

1. **Observation**  Glowing pinstripes obscure the same silhouette as the ordinary clutches.
2. **Structure**  Open a few short seams between thickened golden plates.
3. **Surface and light**  Concentrate warm emission inside exposed seams against dull amber scale plates.
4. **In context**  Keep the gold cargo recognisable against other clutches before the pilot reaches it.
5. **Change**  ~~Embed short luminous fissures within thick, muted gold cargo plates.~~

### F061

**Green egg ship** · [assets/fleet/egg_0.glb](../../current_dev/assets/fleet/egg_0.glb)

1. **Observation**  Bronze cords form a uniform cage with a visible gap at the pole.
2. **Structure**  Grow tapered ribs directly from a slightly asymmetric green shell.
3. **Surface and light**  Let olive ribs fade into a darker green body with soft contact shading.
4. **In context**  Stay inside the egg collision radius during a close tumbling pass.
5. **Change**  ~~Root tapered olive ribs in an asymmetric shell and close both poles.~~

### F062

**Distant green egg** · [assets/fleet/egg_0_far.glb](../../current_dev/assets/fleet/egg_0_far.glb)

1. **Observation**  Angular ribs show exposed ends and lose the nearer spiral rhythm.
2. **Structure**  Match the main silhouette and merge the coarse ribs into both poles.
3. **Surface and light**  Keep broad green value bands and dark folds legible with little fine detail.
4. **In context**  Retain the near silhouette using fewer polygons for the dense background field.
5. **Change**  ~~Simplify the green shell and embed reduced ribs along the near model’s spiral.~~

### F063

**Violet egg ship** · [assets/fleet/egg_1.glb](../../current_dev/assets/fleet/egg_1.glb)

1. **Observation**  Heavy orange bars obscure the lacquered violet surface.
2. **Structure**  Narrow the ridges and curl them onto a fuller, darker body.
3. **Surface and light**  Use muted purple folds, lighter crests and a darker vascular substrate.
4. **In context**  Keep the violet body visible against black space at various spin angles.
5. **Change**  ~~Narrow the curling ridges to reveal more of the dark plum body.~~

### F064

**Distant violet egg** · [assets/fleet/egg_1_far.glb](../../current_dev/assets/fleet/egg_1_far.glb)

1. **Observation**  Six kinked ribs form a second outline around the shell.
2. **Structure**  Retain the broad violet centre and embed the lower-detail ridges.
3. **Surface and light**  Hold the violet value range and match the near model’s ridge contrast.
4. **In context**  Match the near hue when the distant and foreground fields overlap.
5. **Change**  ~~Embed broad violet ridges in a coarse shell matching the foreground colour and profile.~~

### F065

**Gold cargo egg** · [assets/fleet/egg_2.glb](../../current_dev/assets/fleet/egg_2.glb)

1. **Observation**  Fluorescent strips cover nearly the entire gold shell.
2. **Structure**  Put short luminous seams within shallow crests on a distinctly tapered shell.
3. **Surface and light**  Restrict warm gold light to the centres of muted amber crests.
4. **In context**  Maintain a strong cargo cue at approach distance without flooding the shell.
5. **Change**  ~~Taper the gold body and confine light to short seams beneath the crests.~~

### F066

**Alternate distant cargo egg** · [assets/fleet/egg_2_far.glb](../../current_dev/assets/fleet/egg_2_far.glb)

1. **Observation**  Only six bright lines remain legible on the polygonal gold centre.
2. **Structure**  Carry the tapered outer profile into the coarse mesh with narrow inset seams.
3. **Surface and light**  Trade wide yellow stripes for a readable amber silhouette with selective emission.
4. **In context**  Keep this spare distant version recognisable alongside both other egg colours.
5. **Change**  ~~Match the distant cargo silhouette and retain short glowing seams on a lighter mesh.~~

### F067

**Flight leg** · [assets/fleet/hive_flight_leg.glb](../../current_dev/assets/fleet/hive_flight_leg.glb)

1. **Observation**  Abrupt coloured segments end in two straight pale prongs.
2. **Structure**  Taper the articulated plates into a rounded joint and short curved hooks.
3. **Surface and light**  Use dark joint membranes, moss-green chitin and ivory only at the claw tips.
4. **In context**  Keep each joint seated as all six legs swing independently.
5. **Change**  ~~Articulate overlapping chitin plates into curved hooks and verify six swinging root contacts.~~

### F068

**Brood nurse** · [assets/fleet/hive_mother.glb](../../current_dev/assets/fleet/hive_mother.glb)

1. **Observation**  A blue belly and green beads sit between stiff angular wings.
2. **Structure**  Build a swollen, segmented brood abdomen and curved wings rooted in the thorax.
3. **Surface and light**  Replace the glass belly with dusky tissue, olive plates and fine amber veins.
4. **In context**  Preserve the heavy nurse silhouette and scale behind its shield.
5. **Change**  ~~Join curved wings to a segmented brood abdomen with organic belly shading.~~

### F069

**Distant Hive Mother** · [assets/fleet/hive_mother_far.glb](../../current_dev/assets/fleet/hive_mother_far.glb)

1. **Observation**  The distant body abruptly changes colour while sharp wing pins remain.
2. **Structure**  Preserve the near model’s curved wing and abdomen contours with fewer sections.
3. **Surface and light**  Match the near model’s organic pigment and keep highlights broad at distance.
4. **In context**  Keep the profile consistent without raising the cost of every distant swarm member.
5. **Change**  ~~Retain the near nurse’s curved wings, segmented silhouette and organic shading at reduced density.~~

### F070

**Xylo winged fighter** · [assets/fleet/insect.glb](../../current_dev/assets/fleet/insect.glb)

1. **Observation**  A round gold head, yellow beads and angular wings resemble a toy bee.
2. **Structure**  Unify the abdomen, inset compound eyes and join curved wing veins to the thorax.
3. **Surface and light**  Use dark translucent-looking wing panels with branching brown veins and small honey-coloured eyes.
4. **In context**  Allow the six moving legs to clear the wing edges through their full swing.
5. **Change**  ~~Recess the eyes and root veined wings in a continuous thorax above the swinging legs.~~

### F071

**Living spore projectile** · [assets/fleet/living_spore_round.glb](../../current_dev/assets/fleet/living_spore_round.glb)

1. **Observation**  Seven bright bulbs and straight rods surround a polished green capsule.
2. **Structure**  Grow small embedded nodules along tapering, curved folds in the membrane.
3. **Surface and light**  Let olive tissue surround small amber glands and a brighter trailing pore.
4. **In context**  Preserve the wake plane and a distinct biological profile in motion.
5. **Change**  ~~Embed uneven amber glands in curved living folds and seat the wake against a trailing pore.~~

### F072

**Fleet surface selection** · [shaders/fleet_hull.gdshader](../../current_dev/shaders/fleet_hull.gdshader)

1. **Observation**  Some living bodies have blue glass bellies or metallic ribs.
2. **Structure**  Separate organic surfaces from glass and alloy through consistent material selection.
3. **Surface and light**  Bake short-range cavity shading into linear colour, preserving emission, glass and existing alpha.
4. **In context**  Retain one surface per mesh and the existing finish tags for breakup and cloaking.
5. **Change**  ~~Correct organic material assignments and bake cavity shading into linear vertex colours across the fleet.~~

### F073

**Beating heart surface** · [shaders/cardiac_tissue.gdshader](../../current_dev/shaders/cardiac_tissue.gdshader)

1. **Observation**  Hard white glints make the exposed muscle look lacquered.
2. **Structure**  Follow the oblique muscle bundles with broad relief under the moving membrane.
3. **Surface and light**  Break broad glints with local wetness, capillary colour and warm light at grazing angles.
4. **In context**  Prevent fine vascular detail from flickering as the heart contracts behind the ribs.
5. **Change**  ~~Align muscle ridges with the ventricles and filter wet highlights through the heartbeat.~~

### F074

**Blockade dreadnought** · [assets/fleet/blockade_dreadnought.glb](../../current_dev/assets/fleet/blockade_dreadnought.glb)

1. **Observation**  An exposed ladder prow projects from a dark slab with eight flat red exhaust discs.
2. **Structure**  Fair the open bow into a recessed channel and sink the exhaust cluster into armoured wells.
3. **Surface and light**  Use charcoal plate, dark red identification inserts and shielded, recessed crimson exhausts.
4. **In context**  Maintain an intact prow silhouette across the gate approach with the channel facing the intercept.
5. **Change**  ~~Enclose the open bow in a tapered channel and seat eight drives under a shared collar.~~

### F075

**Command cruiser** · [assets/fleet/intro_cruiser.glb](../../current_dev/assets/fleet/intro_cruiser.glb)

1. **Observation**  Thin upright radiator sheets and a fragile crossbar float between two blunt boxes.
2. **Structure**  Connect both hulls with a structural keel and recess radiator banks behind deep shoulders.
3. **Surface and light**  Shade the radiator roots, soften the naval grey finish and recess scattered service lights.
4. **In context**  Keep all four exhausts centred on their plumes during ascent and departure.
5. **Change**  ~~Rebuild the cruiser around a beamed spine with supported radiator banks and sunken drive wells.~~

### F076

**USV Aegis colony ship** · [assets/fleet/usv_aegis_colony_ship.glb](../../current_dev/assets/fleet/usv_aegis_colony_ship.glb)

1. **Observation**  The plain white hoop and parallel cylinders have thin spokes and floating solar strips.
2. **Structure**  Brace segmented habitats against a centre truss and hinge the solar arrays to inboard spars.
3. **Surface and light**  Grade warm ivory pressure vessels into cool shade below framed blue solar cells.
4. **In context**  Read the segmented ring against bright clouds throughout the opening camera move.
5. **Change**  ~~Brace the habitat ring to the command hub and seat hinged panels against the transport spine.~~
