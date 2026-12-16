# Cockpits and displays

[Back to the checklist](../ART_REVIEW.md#cockpits-and-displays) · 94 / 94 completed

Pilot views, equipment overlays, glass, displays, menus, controls and identity artwork.

**Starting frames**

[Frames 01](views/before-bridge-frames-01.jpg) · [Frames 02](views/before-bridge-frames-02.jpg) · [Menus](views/before-bridge-menus.jpg) · [V123 Sheet 01](views/before-bridge-v123-sheet-01.jpg) · [V123 Sheet 02](views/before-bridge-v123-sheet-02.jpg)

**Revised frames**

[Briefing](views/after-bridge-briefing.jpg) · [C001 C003](views/after-bridge-C001-C003.jpg) · [C004 C006](views/after-bridge-C004-C006.jpg) · [C007 C011](views/after-bridge-C007-C011.jpg) · [C012 C014](views/after-bridge-C012-C014.jpg) · [C021](views/after-bridge-C021.jpg) · [C022 C023](views/after-bridge-C022-C023.jpg) · [C024](views/after-bridge-C024.jpg) · [C025 C026](views/after-bridge-C025-C026.jpg) · [C027 C028](views/after-bridge-C027-C028.jpg) · [C029 C031](views/after-bridge-C029-C031.jpg) · [C032](views/after-bridge-C032.jpg) · [C043 C047](views/after-bridge-C043-C047.jpg) · [C048 C049](views/after-bridge-C048-C049.jpg) · [C050](views/after-bridge-C050.jpg) · [C071](views/after-bridge-C071.jpg) · [C073 C078](views/after-bridge-C073-C078.jpg) · [C079 C086](views/after-bridge-C079-C086.jpg) · [C087 C094](views/after-bridge-C087-C094.jpg) · [Controls](views/after-bridge-controls.jpg) · [Damage](views/after-bridge-damage.jpg) · [Debrief](views/after-bridge-debrief.jpg) · [Emblem](views/after-bridge-emblem.jpg) · [Flight](views/after-bridge-flight.jpg) · [Guidance](views/after-bridge-guidance.jpg) · [Honors](views/after-bridge-honors.jpg) · [Inventory](views/after-bridge-inventory.jpg) · [Ledger](views/after-bridge-ledger.jpg) · [Market](views/after-bridge-market.jpg) · [Navigation](views/after-bridge-navigation.jpg) · [Notice](views/after-bridge-notice.jpg) · [Observation](views/after-bridge-observation.jpg) · [Pause](views/after-bridge-pause.jpg) · [Preview Gl](views/after-bridge-preview-gl.jpg) · [Preview Mobile](views/after-bridge-preview-mobile.jpg) · [Save](views/after-bridge-save.jpg)

## Implementation and checks

- The six cockpit frames and their controls are fitted to the game’s projection corners. The [pilot station library](../../Art/Pilot%20stations.blend) contains nine editable collections. The revised foredecks use the pilot meshes, fitted bow assemblies and contact shading.
- [Equipment checks](../../current_dev/tests/test_gun_art.gd) cover 90 aperture and rotor positions, all 50 mounted emitters across 15 loadouts, both shoulder plates on ten enemy hulls and the exhausts on five player hulls. Both renderers also passed the canopy parasite alignment test with the new upper arch.
- The [catalogue](../../current_dev/assets/catalogue) uses two mipmapped sheets with transparent margins. The 22 portraits were checked at 36, 58 and 82 pixels across eight menu states on both renderers. [Store tests](../../current_dev/tests/test_graphics_shields_store.gd) check order, separation and margin clearance. Repeated Vulkan generation produced byte-identical PNGs.
- [Canopy tests](../../current_dev/tests/test_cockpit_composite.gd) check pressure bows, fracture coverage, smoke and vent roots on five hulls. The comparison isolates the effects by using the same revised cockpit on both sides. Both renderers also passed the pause, sway, reduced effects and panel clearance checks.
- The application emblem and flight insignia use the same Hawk silhouette. Seven sizes from 16 through 256 pixels were inspected against both light and dark backgrounds. Touch faces leave the instrument text visible while preserving the original hit areas.
- [Avionics checks](../../current_dev/tests/test_pilot_avionics_render.gd) cover projected readouts, long objectives, ten gauge channels, 28 contacts, power loss and recovery. All five trim masks passed the source transparency check. The revised stripes leave the instrument headers clear.
- [Flight display checks](../../current_dev/tests/test_flight_hud_render.gd) exercised 420 extra layouts including simulated touch and inset screens on desktop. The capture sets show guidance against bright ground, low light and live impact flashes on both renderers.
- The front screens were checked with and without an automatic save, a 40-character name, passive and two-choice notices, and the beginning, middle and end of the credits. The comparison keeps the revised scenery in both columns and fits the old menu backing to its contents where it collapsed on repeated visits. The revised interface handles those visits directly.
- [Eight editable medals](../../Art/Campaign%20honors.blend) supply the full and compact rank views. In each renderer, each resolution retained all 72 raised marks and the 56 gaps between them across the two display sizes. [The dossier test](../../current_dev/tests/test_campaign_completion.gd) also checks atlas gutters and countable pins at small sizes.
- [Console layout checks](../../current_dev/tests/test_console_layout.gd) reproduced six clipped distress messages before the log was changed. They now check the full text, repeated menu bounds, camera controls, the 40-character name and all 15 hull and upgrade combinations. Each rendered preview is measured against a transparent margin before it is placed on the studio background.
- The market keeps 16 items in the same fixed grid. The inventory includes the full launcher and parked ship names. Both the market and pause show shared capacity beside the active choice. The log and historical records use a common order for 23 measurements.
- The results table fits eight whole rows at each end of the scroll area, with its column headers and actions fixed in place. Tests exercised the final debrief, a historical record, an older save with partial damage history, and empty, one-record and 22-record categories. Both renderers passed the [campaign transition checks](../../current_dev/tests/test_campaign_completion.gd).
- C069–C070 exposed a rounding problem at the end of a tour. Some fractional damage totals could prevent the debrief from reopening or a duplicate Hall of Fame entry from being recognized. Completed tours now record damage to six decimal places. The regression checks cover two successive tours, existing records with extra digits, retries and a changed total. Live hull and shield damage are unchanged.

## Five rounds

### C001

**Recovery cockpit** · [assets/cockpit_overlay.png](../../current_dev/assets/cockpit_overlay.png)

1. **Observation**  A grey slab with empty slots and hanging glass reads as an unfinished dashboard.
2. **Structure**  Join the combiner rails to an overhead casing and recess all six panels.
3. **Surface and light**  Use a dark anti-glare hood with directional edge reflections and soft socket shadows.
4. **In context**  Preserve the clear central sight line and leave the recovery hull badge blank.
5. **Change**  ~~Recess the six dark display seats and anchor the hanging combiner without closing the windshield.~~

### C002

**Rook cockpit** · [assets/cockpits/rook.png](../../current_dev/assets/cockpits/rook.png)

1. **Observation**  A thin circular arch touches the flat console with no mounting foot.
2. **Structure**  Set both curved ribs into flared brackets behind the dashboard lip.
3. **Surface and light**  Use rubbed alloy, dark rubber seals and muted red identification bands.
4. **In context**  Keep the curved rail highlights and damage mask registered at multiple aspect ratios.
5. **Change**  ~~Join both red-banded arches to shadowed support brackets and seal the inner glass edge.~~

### C003

**Hawk cockpit** · [assets/cockpits/hawk.png](../../current_dev/assets/cockpits/hawk.png)

1. **Observation**  A featureless frameless opening gives little sense of canopy thickness or pilot enclosure.
2. **Structure**  Seat the bubble in a slim lower seal with lighter, swept sill shoulders.
3. **Surface and light**  Carry the cold wing reflection into dark glass edging and small amber catches.
4. **In context**  Keep the bubble unobstructed when the outer projectors and side displays appear.
5. **Change**  ~~Set the frameless bubble in a low swept sill with shaded seals and amber latches.~~

### C004

**Titan cockpit** · [assets/cockpits/titan.png](../../current_dev/assets/cockpits/titan.png)

1. **Observation**  The bright octagon has simple butt joints and narrow rounded feet that sink into trim.
2. **Structure**  Flare each jamb into a bolted sill plate and brace adjoining panes beneath the brow.
3. **Surface and light**  Carry white-grey enamel into graphite joints with narrow ochre locks and subdued glazing reflections.
4. **In context**  Retain the clear central aperture, two tested opaque struts and legible overhead guidance.
5. **Change**  ~~Seat octagonal struts in flared, shaded brackets that match the exterior bridge.~~

### C005

**Bastion cockpit** · [assets/cockpits/bastion.png](../../current_dev/assets/cockpits/bastion.png)

1. **Observation**  The wide hoop and purple corners barely distinguish the heavy bridge.
2. **Structure**  Extend stepped bridge shoulders toward the two visible bow arms.
3. **Surface and light**  Use aubergine enamel on the shoulders with cool, edge-lit structural joints.
4. **In context**  Keep both bow arms readable at all three equipment levels.
5. **Change**  ~~Bridge the broad pillars to stepped purple shoulders aligned with the split bow.~~

### C006

**Rescue Skiff cockpit** · [assets/cockpits/emergency.png](../../current_dev/assets/cockpits/emergency.png)

1. **Observation**  A rust-coloured copy of the frameless fighter lacks evidence of the offset pod.
2. **Structure**  Shape an asymmetric protective side ledge and a compact pod-side latch.
3. **Surface and light**  Carry the warm tank reflection into orange-brown paint and shadowed black seals.
4. **In context**  Leave the offset starboard capsule visible without masking the right display.
5. **Change**  ~~Shape warm asymmetric coaming around a recessed pod latch and retain the frameless view.~~

### C007

**Rook foredeck** · [assets/cockpits/foredecks/rook.png](../../current_dev/assets/cockpits/foredecks/rook.png)

1. **Observation**  The bright bow is a blank white mound cut by a thick black stripe.
2. **Structure**  Contour the white nose around narrow panel joins and both red outer edges.
3. **Surface and light**  Shade the cowling under the sill and restrict bright glints to the rolled shoulder.
4. **In context**  Retain a visible strip of nose behind the stock emitters and upgrades.
5. **Change**  ~~Give the white nose rolled red shoulders, tighter seams and shadow below the console.~~

### C008

**Hawk foredeck** · [assets/cockpits/foredecks/hawk.png](../../current_dev/assets/cockpits/foredecks/hawk.png)

1. **Observation**  The blunt blue wedge has broad yellow rails and a ruler-straight centre seam.
2. **Structure**  Taper the central service panel and bring the swept shoulders into perspective.
3. **Surface and light**  Use satin blue-grey plating, fine amber trim and a shadow below the screen.
4. **In context**  Keep the distant tip beneath moving flight symbols and aligned with the exterior.
5. **Change**  ~~Build a perspective-tapered blue service panel with fine amber edging below the flight symbols.~~

### C009

**Titan foredeck** · [assets/cockpits/foredecks/titan.png](../../current_dev/assets/cockpits/foredecks/titan.png)

1. **Observation**  A flat blue ledge hides the nose shape between the outer equipment housings.
2. **Structure**  Show the short bevelled nose with paired shoulders aligned to the four outboard drives.
3. **Surface and light**  Shade the blue-grey ledge under the sill and pick out the nose bevel in ochre.
4. **In context**  Check all three equipment tiers against the two forward shoulder edges and central sight line.
5. **Change**  ~~Align the stepped, ochre-edged foredeck with the short exterior nose and recessed bridge.~~

### C010

**Bastion foredeck** · [assets/cockpits/foredecks/bastion.png](../../current_dev/assets/cockpits/foredecks/bastion.png)

1. **Observation**  Parallel metallic slats and hot streaks cut across the forked bow.
2. **Structure**  Recess the fin banks into the twin arms and lower the central bridge.
3. **Surface and light**  Use worn purple plates with darker inset slats and thin pale metal lips.
4. **In context**  Check both forks against all equipment outlines and the wide canopy rim.
5. **Change**  ~~Set the fin banks within two low purple arms and preserve their visible separation.~~

### C011

**Rescue Skiff foredeck** · [assets/cockpits/foredecks/emergency.png](../../current_dev/assets/cockpits/foredecks/emergency.png)

1. **Observation**  The pale starboard tank rises from empty space beside a featureless orange cone.
2. **Structure**  Expose the tank collar and connect its cradle to the low orange nose.
3. **Surface and light**  Add contact shadow beneath steel straps and turn the pale tank away from direct light.
4. **In context**  Preserve the asymmetric offset and clear central view with every equipment tier.
5. **Change**  ~~Join the pale rescue tank to an orange nose with a shadowed retaining collar.~~

### C012

**Plasma rotor atlas** · [assets/guns/plasma_rotor.png](../../current_dev/assets/guns/plasma_rotor.png)

1. **Observation**  Thirty-two bright cyan pinwheels look like stickers on an invisible shaft.
2. **Structure**  Shape foreshortened metallic vanes around a shaded bearing within the inspection window.
3. **Surface and light**  Light only the trailing cavity and place an asymmetric glint on the moving rim.
4. **In context**  Keep all 32 frames centred in both mirrored windows during spin-up and coast.
5. **Change**  ~~Shade the rotor vanes and hub across 32 frames and verify registration during coast.~~

### C013

**Plasma cockpit shroud** · [assets/guns/upgrade_1_plasma_shroud.png](../../current_dev/assets/guns/upgrade_1_plasma_shroud.png)

1. **Observation**  An empty square and repeated cyan dots flatten both blocky covers.
2. **Structure**  Shape the inspection aperture around the rotor and taper the cheek plates toward the nose.
3. **Surface and light**  Use a charcoal interior, rubbed metal rim and subdued ceramic shoulders.
4. **In context**  Check both rotor windows and forward apertures at the calibrated positions on every hull.
5. **Change**  ~~Fit both rotor windows into tapering shrouds with dark wells and ceramic edges.~~

### C014

**Tachyon cockpit shroud** · [assets/guns/upgrade_2_outboard_autocannons.png](../../current_dev/assets/guns/upgrade_2_outboard_autocannons.png)

1. **Observation**  A rainbow ladder on the same block hides the distinct twin-channel exterior.
2. **Structure**  Align elongated twin channels and a central recess with the exterior spine.
3. **Surface and light**  Confine cyan light to recessed strips and shadow the fins beneath a dark lip.
4. **In context**  Retain both forward effect origins and leave every projected display unobstructed.
5. **Change**  ~~Replace the rainbow ladder with shaded twin channels aligned to both beam origins.~~

### C015

**Cabin combustion detail map** · [assets/textures/cabin_smoke_fire.png](../../current_dev/assets/textures/cabin_smoke_fire.png)

1. **Observation**  The plume channels have similar blurred cloud cells and widely separated spark clumps.
2. **Structure**  Give smoke broad curling lobes, flame channels tapered streaks and sparks sparse fine grains.
3. **Surface and light**  Separate broad density from sharp edge breakup and intermittent hot flecks.
4. **In context**  Check that mip filtering preserves slow billows without repeating the same sparks.
5. **Change**  ~~Separate curling density, tapered flame detail and sparse sparks in the packed texture.~~

### C016

**Canopy fracture detail map** · [assets/textures/canopy_damage_detail.png](../../current_dev/assets/textures/canopy_damage_detail.png)

1. **Observation**  Four fields of mottled cloud noise suggest stone grain across polished glass.
2. **Structure**  Break the fields into sparse chips, directional abrasion and fine laminated fracture textures.
3. **Surface and light**  Limit bright grains to chip edges and keep intact glass close to transparent.
4. **In context**  Preserve clean sight lines as damage grows and fine marks move below pixel scale.
5. **Change**  ~~Replace stone-like noise with sparse chips, scratches and fine directional fracture detail.~~

### C017

**Fractured glazing and dented rims** · [shaders/canopy_damage.gdshader](../../current_dev/shaders/canopy_damage.gdshader)

1. **Observation**  Identical white spiders spread across the pane and seem to cross the metal arch.
2. **Structure**  Vary impact radius and branch length, clipping each fracture against the fitted glazing.
3. **Surface and light**  Use a dim inner shadow and intermittent bright refraction along exposed facets.
4. **In context**  Keep progression, avoid flicker and confine rim dents to each ship’s actual frame.
5. **Change**  ~~Break up radial webs and confine refracting cracks and dents to their respective surfaces.~~

### C018

**Cabin smoke** · [shaders/cabin_smoke_fire.gdshader](../../current_dev/shaders/cabin_smoke_fire.gdshader)

1. **Observation**  Four similar vertical pillars of dark flecks rise from solid metal.
2. **Structure**  Seat unequal drifting plumes at real sill vents with broadening upper edges.
3. **Surface and light**  Mix dense, softly lit cores into thin ash-grey wisps with local fire bounce.
4. **In context**  Follow flight sway, freeze on pause and reduce motion without hiding moderate damage.
5. **Change**  ~~Move uneven rolling smoke to sill vents and verify sway, pause and reduced motion.~~

### C019

**Cabin fire** · [shaders/cabin_smoke_fire.gdshader](../../current_dev/shaders/cabin_smoke_fire.gdshader)

1. **Observation**  Matching narrow orange torches emerge through the dashboard skin.
2. **Structure**  Split each flame into unequal tongues rooted in a damaged vent opening.
3. **Surface and light**  Reserve a small hot base and warm spill for nearby metal and smoke.
4. **In context**  Keep severe damage readable through roll and leave subtitles and instruments unobscured.
5. **Change**  ~~Break up the flames at damaged openings and reflect their glow on nearby metal.~~

### C020

**Cabin electrical sparks and embers** · [shaders/cabin_smoke_fire.gdshader](../../current_dev/shaders/cabin_smoke_fire.gdshader)

1. **Observation**  Tiny isolated flecks merge with the bright smoke grain and flame tips.
2. **Structure**  Start short sparks at the vent lip and release individual embers into the updraft.
3. **Surface and light**  Carry a short white flash into cooling amber flecks without bleaching the smoke.
4. **In context**  Disable spark bursts on reduced effects and freeze their phase when paused.
5. **Change**  ~~Separate short electrical bursts from fading airborne embers and suppress both under reduced effects.~~

### C021

**Instrument glass** · [shaders/cockpit_display.gdshader](../../current_dev/shaders/cockpit_display.gdshader)

1. **Observation**  The same diagonal shine repeats across differently tilted displays.
2. **Structure**  Align the broad reflected source with each pane and inset its perimeter behind the bezel.
3. **Surface and light**  Dim reflection over lit glyphs and darken the corners beneath the frame.
4. **In context**  Maintain the six perspective projections and prevent neighbouring atlas cells bleeding into the glass.
5. **Change**  ~~Recess the display edges and vary directional reflections while preserving all six projections.~~

### C022

**Cabin enamel and markings** · [shaders/cockpit_livery.gdshader](../../current_dev/shaders/cockpit_livery.gdshader)

1. **Observation**  Repeated diagonal stripes and cloudy blotches cross the dashboard like printed fabric.
2. **Structure**  Fit short marking bands to the curved frame and stop them at hardware joints.
3. **Surface and light**  Keep paint satin, isolate edge wear and protect the dark rubber seal.
4. **In context**  Maintain recognition colours at low settings and through damage flashes on all five cabins.
5. **Change**  ~~Fit enamel bands to each arch, protecting dark seals, glass and display edges.~~

### C023

**Cabin identity plate** · [scripts/main.gd](../../current_dev/scripts/main.gd)

1. **Observation**  The coloured name hovers over a pale diagonal rectangle on the port side.
2. **Structure**  Inset the plate into a fitted recess following the port display angle.
3. **Surface and light**  Use dark engraved stock and a restrained illuminated inscription with adequate contrast.
4. **In context**  Fit every hull name and clear the plate after ejection or recovery.
5. **Change**  ~~Recess the illuminated hull inscription in the angled port plate and check every ship name.~~

### C024

**Overhead mission combiner** · [scripts/cockpit_instruments.gd](../../current_dev/scripts/cockpit_instruments.gd)

1. **Observation**  Objective lines crowd the clock and dim warnings disappear against the sky.
2. **Structure**  Reserve separate rows for phase, objective, time, warning and travel progress.
3. **Surface and light**  Give the numerals and alert line a strong value contrast over smoked glass.
4. **In context**  Fit two-line objectives and preserve urgent alerts, countdowns and boss progress during transitions.
5. **Change**  ~~Space the combiner readouts into fixed rows and test long objectives with urgent warnings.~~

### C025

**Port defence display** · [scripts/cockpit_instruments.gd](../../current_dev/scripts/cockpit_instruments.gd)

1. **Observation**  Shield and hull readings compete with tiny cool-down text at an oblique angle.
2. **Structure**  Group reserve timing beneath a prominent numeric pair within the display margins.
3. **Surface and light**  Use high luminance for current capacity and subdued blue-grey for secondary labels.
4. **In context**  Verify charging, surge, flare counts and training states within the projected quadrilateral.
5. **Change**  ~~Group shield and hull values over fitted reserve lines without clipping long status labels.~~

### C026

**Starboard systems display** · [scripts/cockpit_instruments.gd](../../current_dev/scripts/cockpit_instruments.gd)

1. **Observation**  Seven lines of equal weight crowd the narrow lower right glass.
2. **Structure**  Group primary status, heat and ammunition above quieter power and travel details.
3. **Surface and light**  Use pale digits, amber thermal warnings and restrained separators below active equipment.
4. **In context**  Check longest equipment names, vent timers, changing ammo and frame rate at screen edges.
5. **Change**  ~~Separate active system values from telemetry and fit changing numbers inside the angled glass.~~

### C027

**Tactical scope and returns** · [scripts/cockpit_instruments.gd](../../current_dev/scripts/cockpit_instruments.gd)

1. **Observation**  Dim rings and a single straight sweep compete with tiny overlapping symbols.
2. **Structure**  Strengthen range ticks and selected returns while separating the heading and count from the plot.
3. **Surface and light**  Keep the sweep faint behind bright contact shapes on a dark face.
4. **In context**  Retain range, altitude stems and selected return contrast with many contacts in the scope.
5. **Change**  ~~Add calibrated range marks and a soft sweep beneath distinct contact and altitude symbols.~~

### C028

**Radar interference** · [scripts/cockpit_instruments.gd](../../current_dev/scripts/cockpit_instruments.gd)

1. **Observation**  Even rows of short green flecks look scattered over a fully functioning display.
2. **Structure**  Group dropout into uneven narrow bands within the scope face.
3. **Surface and light**  Use subdued green noise underneath a high-contrast interference timer.
4. **In context**  Preserve the contact blackout and restore the selected return immediately after interference.
5. **Change**  ~~Confine broken interference bands to the scope and leave the countdown fully legible.~~

### C029

**Deflector gauge bank** · [scripts/cockpit_instruments.gd](../../current_dev/scripts/cockpit_instruments.gd)

1. **Observation**  Five bright cyan stripes float in a featureless black rectangle.
2. **Structure**  Set each indicator into a narrow calibrated channel with a dark unlit track.
3. **Surface and light**  Use a pale luminous leading edge over subdued cyan fill.
4. **In context**  Check partial and empty shields at the existing five slot centres.
5. **Change**  ~~Add recessed scales and distinct fill tips to all five deflector indicators.~~

### C030

**Thermal gauge bank** · [scripts/cockpit_instruments.gd](../../current_dev/scripts/cockpit_instruments.gd)

1. **Observation**  Orange slivers share the shield shape and give little warning of the hot limit.
2. **Structure**  Give the temperature slots a marked upper zone and calibrated side ticks.
3. **Surface and light**  Graduate the fill into amber with a clear hot red threshold.
4. **In context**  Verify cold, near-limit, overheat and cooldown states without confusing heat with ammunition.
5. **Change**  ~~Calibrate the five thermal channels and distinguish the overheat zone during venting.~~

### C031

**Deflector and thermal annunciators** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  The miniature black plates look pasted below the silvery wells.
2. **Structure**  Fit each plate to the sill and recess its eight lamp windows.
3. **Surface and light**  Shade each well, retaining bright centres only on active warning lenses.
4. **In context**  Check partial levels and caution overrides during hazards and power routing changes.
5. **Change**  ~~Seat both annunciators beneath the gauges and split lit and unlit lamp wells.~~

### C032

**Canopy and console light spill** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Straight coloured lines seem to hover over the curved dashboard and glass.
2. **Structure**  Align reflected strokes to each bevel and stop them at seals and gaps.
3. **Surface and light**  Taper spill away from the nearest lit vent, impact or power indicator.
4. **In context**  Avoid invented pillars on frameless cabins and suppress harsh flashes on low settings.
5. **Change**  ~~Fit short reflected highlights to curved rails and attenuate them near seams and corners.~~

### C033

**Horizon, movement and lead markers** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Thin cyan ticks and pale circles disappear against ice and pale planets.
2. **Structure**  Separate the velocity symbol, steering centre, intercept ring and escape chevron by shape.
3. **Surface and light**  Give fine projected marks a narrow dark keyline against bright terrain.
4. **In context**  Keep the horizon coupled to roll and the velocity pip independent of cursor motion.
5. **Change**  ~~Strengthen moving horizon, lead and escape symbols against both bright ice and dark space.~~

### C034

**Reticle, heat arc and hit feedback** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  The fine centre dot and pale rings disappear over a bright target.
2. **Structure**  Keep a clear central aperture and separate hit marks from the outer heat arc.
3. **Surface and light**  Use a dark under-stroke and stable reticle luminance under combat flashes.
4. **In context**  Preserve cursor alignment and independent heat, impact and hit states through rapid motion.
5. **Change**  ~~Give the sight a contrasting edge and keep hit ticks distinct from the thermal arc.~~

### C035

**Range brackets and incoming warnings** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Weak red distance labels disappear against targets and share space with incoming diamonds.
2. **Structure**  Reserve the centre of each target and place ranges outside tracking brackets.
3. **Surface and light**  Back thin glyphs with a restrained dark stroke and distinguish locked modules by value.
4. **In context**  Check dense boss contacts, clamped peripheral warnings and the disabled range option.
5. **Change**  ~~Improve range and incoming symbol contrast while keeping target centres and critical prompts clear.~~

### C036

**Contact and salvage labels** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Short leaders and small dark labels merge when several contacts approach together.
2. **Structure**  Keep urgent labels closest and route ordinary labels around other marked regions.
3. **Surface and light**  Use a subdued field with a narrow coloured leader and clear lettering.
4. **In context**  Keep text clear of the cursor, subtitles, transfer guides and active module prompt.
5. **Change**  ~~Reserve measured warning and subtitle bounds before placing contact labels and salvage leaders.~~

### C037

**Rescue alignment and hold guide** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  The thick glowing green circle resembles a solid object in front of the ship.
2. **Structure**  Align thin calibrated ticks around the projected boundary and offset the progress caption.
3. **Surface and light**  Keep bright progress over a muted track with dual contrast on the edge marks.
4. **In context**  Hold the centre on the actual transfer point and avoid cursor and subtitle collisions.
5. **Change**  ~~Separate alignment ticks and hold progress and keep the label clear of nearby warnings.~~

### C038

**Radio and story subtitles** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  The hostile speaker line can collide with the release prompt during simultaneous warnings.
2. **Structure**  Measure each caption and reserve a padded band around the complete subtitle block.
3. **Surface and light**  Maintain a high-contrast backing and distinct warm or cool channel names.
4. **In context**  Check long calls, rapid speaker changes, upper intercepts and lower rescue captions with active guidance.
5. **Change**  ~~Reserve measured caption bounds and verify concurrent release prompts and both radio channels.~~

### C039

**Focused module and release prompt** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  The release prompt overlaps radio captions and the small health label crowds the sight.
2. **Structure**  Anchor the prompt beside the cursor with a second location when occupied.
3. **Surface and light**  Keep a single bright instruction over an opaque dark field and recessed health track.
4. **In context**  Check all screen corners during simultaneous captions, hit flashes and incoming warnings.
5. **Change**  ~~Choose a clear side of the cursor for release and module status under mixed alerts.~~

### C040

**Flight impact flash and cause** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  A sharp red rectangle around the whole screen resembles a debugging border.
2. **Structure**  Concentrate impact response at the peripheral frame and leave the sight open.
3. **Surface and light**  Use a short soft falloff around the outer glass with a legible cause label.
4. **In context**  Keep flashes restrained on reduced effects and clear of active transfer instructions.
5. **Change**  ~~Replace the rectangular flash with a tapered edge response and a readable impact label.~~

### C041

**Score, route and hoop status** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Flat black boxes and tiny hoop ticks compete with the canopy arch.
2. **Structure**  Fit course notices and the expandable score strip inside separate corner margins.
3. **Surface and light**  Give each strip a dark glass backing with readable numerals and clear result marks.
4. **In context**  Check training, assisted scores, active forks, full hoop histories and changing streak values.
5. **Change**  ~~Keep course and score strips inside clear corners and distinguish each hoop outcome.~~

### C042

**Flight messages and keyboard legend** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Amber messages land on pale console metal and keyboard help vanishes into the left bezel.
2. **Structure**  Fit status to a measured band above the console with a separate help baseline.
3. **Surface and light**  Use low-reflectance backing behind text and reserve amber for live events.
4. **In context**  Keep messages clear of subtitle and gauge regions and omit keyboard help on Android.
5. **Change**  ~~Place measured flight messages and desktop hints on readable backing away from instrument glass.~~

### C043

**Android steering pad** · [scripts/android_flight_controls.gd](../../current_dev/scripts/android_flight_controls.gd)

1. **Observation**  The opaque circular pad covers the identity plate and hides surrounding metal.
2. **Structure**  Reduce the filled area, mark the travel limit and shape a distinct movable thumb cap.
3. **Surface and light**  Use a low-opacity recessed track and an edge-lit thumb indicator.
4. **In context**  Keep full steering travel and the original safe-area touch radius during simultaneous aiming.
5. **Change**  ~~Render a translucent travel ring and directional thumb cap without shrinking the stick target.~~

### C044

**Android primary control** · [scripts/android_flight_controls.gd](../../current_dev/scripts/android_flight_controls.gd)

1. **Observation**  The large amber disc floods the entire right sill while held.
2. **Structure**  Confine the pressed indication to a rim around a clear central label.
3. **Surface and light**  Retain an amber contact edge and dim the steady background.
4. **In context**  Check sustained firing with simultaneous steering and canceled touches in the safe area.
5. **Change**  ~~Replace full-disc flashes with a lit pressure rim and steady FIRE label.~~

### C045

**Android ordnance and flare controls** · [scripts/android_flight_controls.gd](../../current_dev/scripts/android_flight_controls.gd)

1. **Observation**  ORD and FLARE crowd the starboard display, especially when pressed.
2. **Structure**  Keep their hit areas generous and shift or trim visible key faces away from instrument text.
3. **Surface and light**  Use narrow legends on darkened centres and a distinct pressed border.
4. **In context**  Retain independent single presses and cancellation while another finger holds FIRE.
5. **Change**  ~~Keep both secondary legends and pressure rings clear of the starboard display.~~

### C046

**Android roll and dash controls** · [scripts/android_flight_controls.gd](../../current_dev/scripts/android_flight_controls.gd)

1. **Observation**  The DASH press covers the port display and ROLL obscures reserve readings.
2. **Structure**  Offset visible legends outside the glass and reduce the filled portion of each key.
3. **Surface and light**  Outline the active rim while keeping the instrument beneath readable.
4. **In context**  Verify both touch targets remain independent of the stick at full deflection.
5. **Change**  ~~Protect port instrument text from ROLL and DASH while retaining full touch areas.~~

### C047

**Android pause key** · [scripts/android_flight_controls.gd](../../current_dev/scripts/android_flight_controls.gd)

1. **Observation**  A large outlined pause circle intrudes on the sector header.
2. **Structure**  Seat a compact legend beside the heading within the safe upper margin.
3. **Surface and light**  Give the pause label a subdued backing and clear press response.
4. **In context**  Retain the safe-area hit radius across aspect ratios and release touches when leaving flight.
5. **Change**  ~~Fit a compact PAUSE face beside the sector readout without shrinking the target.~~

### C048

**Application emblem** · [icon.svg](../../current_dev/icon.svg)

1. **Observation**  The outlined triangular arrow resembles a cursor on a flat navy tile.
2. **Structure**  Tie the split wings and central point together as a compact spacecraft insignia.
3. **Surface and light**  Use broad amber and cool alloy facets with a restrained rim over dark enamel.
4. **In context**  Keep the main silhouette legible at small launcher sizes without relying on thin interior strokes.
5. **Change**  ~~Give the application insignia dimensional facets and a clear miniature spacecraft silhouette.~~

### C049

**Windows emblem** · [cosmic-conflict.ico](../../current_dev/cosmic-conflict.ico)

1. **Observation**  The narrow outline and central fin differ from the wider application emblem.
2. **Structure**  Reuse the same outer silhouette, central inset and spacing as the vector source.
3. **Surface and light**  Keep the strongest amber boundary and dark centre at small pixel sizes.
4. **In context**  Check each embedded resolution against dark and light desktop backgrounds.
5. **Change**  ~~Regenerate the Windows icon from the revised insignia and inspect its smallest sizes.~~

### C050

**Flight and station masthead** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Three disconnected triangle strokes share little with the application icon.
2. **Structure**  Use the same compact insignia beside title, sector and version information.
3. **Surface and light**  Set bright title text over a subdued backing independent of the sky.
4. **In context**  Keep the title visible against pale cockpit corners and moving hangar lights.
5. **Change**  ~~Align the HUD insignia with the application icon and improve header contrast over scenery.~~

### C051

**Flight and menu typography** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Small grey fallback lettering disappears against shaded metal and uneven live scenes.
2. **Structure**  Set a consistent hierarchy for numerals, secondary text, headings and action labels.
3. **Surface and light**  Use brighter values and a thin dark edge where lettering crosses moving backgrounds.
4. **In context**  Check projected avionics, long labels and compact controls at reduced render sizes.
5. **Change**  ~~Standardise readable type weights, sizes and contrast across projected and flat interface text.~~

### C052

**Menu and button surfaces** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Uniform navy rectangles make primary, disabled and selected items hard to distinguish.
2. **Structure**  Group connected controls under inset borders with consistent spacing and aligned labels.
3. **Surface and light**  Differentiate matte panels from raised buttons using restrained upper highlights and dark lower edges.
4. **In context**  Keep focus, hover, pressed and disabled states distinct for mouse, touch and keyboard.
5. **Change**  ~~Give shared panels depth and differentiate button states without reducing usable control space.~~

### C053

**Title and briefing** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  The main briefing competes with a long control block and floating hangar captions.
2. **Structure**  Keep the mission heading and principal flight actions together above quiet settings rows.
3. **Surface and light**  Use a restrained opaque panel and a separate readable backing for the hangar caption.
4. **In context**  Preserve full access with and without a saved operation and its extra button.
5. **Change**  ~~Clarify the briefing hierarchy and separate the hangar caption from the angled cockpit display.~~

### C054

**Paused flight** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  A long list of unaligned values blends into the settings beneath it.
2. **Structure**  Separate shield, heat, equipment and checkpoint details from resume and settings actions.
3. **Surface and light**  Use a darkened status area with higher contrast values and restrained contextual accents.
4. **In context**  Check training and campaign variants with flares and the longest secondary selection present.
5. **Change**  ~~Group paused telemetry above distinct resume and settings controls in both flight modes.~~

### C055

**Flight, graphics and sound controls** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Tiny ticks and thin pale sliders look disconnected from surrounding controls.
2. **Structure**  Align labels, option selectors and slider tracks around consistent baselines.
3. **Surface and light**  Give selected options and slider thumbs a clear edge over a muted track.
4. **In context**  Keep volume, settings and response choices readable at every graphics level and window size.
5. **Change**  ~~Align selectors and give audio sliders and active toggles distinct, readable states.~~

### C056

**Training debrief** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Hand-spaced statistics form uneven columns above unrelated launch settings.
2. **Structure**  Align metric names and figures independently and separate the replay action.
3. **Surface and light**  Give key results bright numerals with quieter units and secondary notes.
4. **In context**  Check zero, large and full percentage values alongside control hints and the replay button.
5. **Change**  ~~Align training results into measured columns and make the replay action visually distinct.~~

### C057

**Credits and licences** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Dim grey legal text and a faint scroll thumb merge with the panel.
2. **Structure**  Place the text inside a readable inset page with a clear scroll track.
3. **Surface and light**  Set neutral high-contrast text over a uniform matte background.
4. **In context**  Retain every credit and check top, middle and final lines while scrolling.
5. **Change**  ~~Increase credits contrast and clarify the scrollable reading area and return control.~~

### C058

**Checkpoint and decision notices** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Blank black message panes obscure the combiner while actionless and critical notices look alike.
2. **Structure**  Fit the backing to the message and separate decisions from passive status lines.
3. **Surface and light**  Give alerts measured amber emphasis and a neutral backing for dialogue and information.
4. **In context**  Verify checkpoint transitions, long rank rules, homecoming knocks and save failures with their actions.
5. **Change**  ~~Differentiate informational notices and decisions and keep long text and actions within view.~~

### C059

**Named save and load panel** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  The text field and slot picker blend together between similar buttons.
2. **Structure**  Group the name entry with save and the slot selector with load.
3. **Surface and light**  Use a recessed entry surface, high-contrast placeholder and clear focus edge.
4. **In context**  Check empty, load-only, long names and warning states without truncating actions.
5. **Change**  ~~Separate save and load groups and distinguish input, selection and status visually.~~

### C060

**Development controls** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Uniform action buttons make the active ship and completion preview hard to find among the modifiers.
2. **Structure**  Separate ship selection, phase jumps and assistance in compact aligned rows.
3. **Surface and light**  Use an illuminated selection edge for the active hull and a distinct preview control.
4. **In context**  Keep all controls reachable at narrow widths and preserve the dedicated test profile.
5. **Change**  ~~Highlight the equipped craft and distinguish the ending preview from the other debug actions.~~

### C061

**Sector navigation** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Six nearly identical dark boxes bury distress messages and completion status.
2. **Structure**  Reserve consistent planet space beside sector, environment, distress and action rows.
3. **Surface and light**  Keep sector tint on landmarks and headings, with neutral bright rescue text.
4. **In context**  Check all six choices, completed sectors, long distress names and replay status together.
5. **Change**  ~~Align sector entries and keep distress text, completion and action states visibly separate.~~

### C062

**Station navigation** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Credits, tabs and the current sector form a tiny crowded strip.
2. **Structure**  Give the balance and active destination separate aligned areas beside persistent navigation.
3. **Surface and light**  Use a clear active rim and a restrained amber balance display.
4. **In context**  Check the same tab order across market, statistics and the floating hangar header.
5. **Change**  ~~Clarify station tab selection and separate the balance readout from destination controls.~~

### C063

**Market catalogue** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Bright outlines compete across all sixteen cards while specifications remain tiny.
2. **Structure**  Align title, specification and price baselines on the fixed four-column catalogue.
3. **Surface and light**  Use subdued surface borders and emphasize availability, current equipment and price by value.
4. **In context**  Retain the single-screen grid with full, parked, unaffordable and upgraded states represented.
5. **Change**  ~~Align catalogue text and distinguish owned, parked, unavailable and purchasable items across all sixteen cards.~~

### C064

**Market ship preview** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  A bright ship floats against uniform black with little scale or depth.
2. **Structure**  Frame each hull around its centre and leave room for the outer equipment.
3. **Surface and light**  Use a soft studio gradient and restrained rim light to reveal underside and silhouette.
4. **In context**  Check all five hulls and three equipment levels within the small market viewport.
5. **Change**  ~~Fit the preview against a graded backdrop without clipping wide wings or mounted upgrades.~~

### C065

**Ship vitals and hangar inventory** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Small labels and clipped lists leave equipment and capacity hard to compare.
2. **Structure**  Align capacities and loadout values in separate columns with room for multiple names.
3. **Surface and light**  Use bright digits and muted descriptors against a uniform instrument surface.
4. **In context**  Preserve empty hangar, full inventory, multiple parked hulls and long launcher names.
5. **Change**  ~~Group ship vitals and inventory and preserve readable summaries for fully equipped fleets.~~

### C066

**Secondary selection** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  The current secondary and its availability resemble a line of ordinary text.
2. **Structure**  Associate the selected equipment and remaining capacity with the same control face.
3. **Surface and light**  Use a distinct selection edge and subdued empty or unavailable state.
4. **In context**  Check both compact market and full pause layouts with all secondary types.
5. **Change**  ~~Distinguish the active secondary selection from empty and unavailable loadout states.~~

### C067

**Pilot statistics and sector log** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Dense ledger columns compete with brightly bordered progress bars and long narrative lines.
2. **Structure**  Align metric values, sector results and coaching text within clearly separated regions.
3. **Surface and light**  Use neutral number columns and limited colour along progress tracks and sector marks.
4. **In context**  Retain all tour and career figures, maximum progress and wrapped sector outcomes.
5. **Change**  ~~Improve ledger alignment and distinguish tour progress, lifetime figures and evacuation outcomes.~~

### C068

**Hangar observation interface** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Tiny camera buttons and a cyan footer vanish over moving lamps and ships.
2. **Structure**  Keep a compact camera selector at the edge and fit the footer to its text.
3. **Surface and light**  Use restrained dark backing with a brighter active camera and legible pan instructions.
4. **In context**  Verify overview, repairs, traffic and player views during manual panning and tab changes.
5. **Change**  ~~Back the observation captions and distinguish all four camera choices against moving scenery.~~

### C069

**Campaign debrief and record detail** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  The medal, final message and score table compete above empty dark space.
2. **Structure**  Align rank and rating alongside the medal, then separate the scrolling metric columns.
3. **Surface and light**  Use a controlled warm rank highlight and quiet, readable table dividers.
4. **In context**  Check active and historical records, assisted indicators and scrolling without moving action buttons.
5. **Change**  ~~Group medal, rank and rating above a clearly delineated scrollable record.~~

### C070

**Hall of Fame** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  A single narrow record button sits in a large unmarked black field.
2. **Structure**  Align record rank, tour and ship details beneath a clear category heading.
3. **Surface and light**  Use subdued row shading with a crisp focus border and visible assisted status.
4. **In context**  Check empty, single and long record lists and both assisted categories.
5. **Change**  ~~Give the record list a clear header, readable rows and a meaningful empty state.~~

### C071

**Campaign medal and rank marks** · [scripts/campaign_medal.gd](../../current_dev/scripts/campaign_medal.gd)

1. **Observation**  A flat star, two ribbons and loose dots look like a printed token.
2. **Structure**  Hang a raised medallion from folded ribbon legs and seat rank marks beneath it.
3. **Surface and light**  Model relief with dark enamel recesses, brushed gold bevels and directional highlights.
4. **In context**  Preserve star and rank differentiation at full and compact dossier sizes.
5. **Change**  ~~Shade a struck metal medal and folded ribbon with visibly distinct rank marks.~~

### C072

**Escape pod camera status** · [scripts/player_destruction.gd](../../current_dev/scripts/player_destruction.gd)

1. **Observation**  Tiny amber words lose contrast near the explosion and passing stars.
2. **Structure**  Keep the camera name and cause together inside a clear upper margin.
3. **Surface and light**  Use a restrained dark backing and outlined light lettering beneath the amber header.
4. **In context**  Keep both causes readable during the initial cut, bright flash and tumbling wreckage.
5. **Change**  ~~Give the aft camera and loss cause a steady two-line readout clear of flying debris.~~

### C073

**Ignis destination image** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  An orange latitude grid fails to show the volcanic world.
2. **Structure**  Carry a jagged dark crust and branching hot fissures across a shaded globe.
3. **Surface and light**  Keep ember light local and shade the far limb into deep brown.
4. **In context**  Retain a recognisable hot fault at the smallest evacuation log size.
5. **Change**  ~~Replace the wire globe with a shaded volcanic disc and narrow glowing faults.~~

### C074

**Cryo destination image** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  A single flat cap sits on the otherwise identical grid.
2. **Structure**  Follow a curved polar boundary with separated blue-white ice shelves.
3. **Surface and light**  Contrast the pale cap with a cold terminator and restrained atmospheric rim.
4. **In context**  Keep the cap distinct from the brighter ocean icon on both screens.
5. **Change**  ~~Shape a shaded ice world with irregular polar shelves and deep blue shadow.~~

### C075

**Vespera destination image** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Pink grid lines provide no evidence of the night city.
2. **Structure**  Wrap short linked city lights around broad areas of dark land.
3. **Surface and light**  Use muted plum haze and a few warm settlements on the night side.
4. **In context**  Preserve clustered city lights when the symbol shrinks in the pilot log.
5. **Change**  ~~Render a dusk globe with clustered urban lights and a subdued violet limb.~~

### C076

**Xylo destination image** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  The green globe shares every line with the desert and ocean symbols.
2. **Structure**  Trace organic swamp channels through mottled island masses.
3. **Surface and light**  Set pale moss against deep, shaded violet-green water.
4. **In context**  Avoid fine noise that flickers or disappears in the station log.
5. **Change**  ~~Give the Xylo disc irregular marsh channels and shaded green land masses.~~

### C077

**Thalassa destination image** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  The blue wire globe is almost indistinguishable from Cryo.
2. **Structure**  Curve a broken storm belt around a deep ocean face.
3. **Surface and light**  Highlight storm crests and leave wide areas of dark blue water.
4. **In context**  Retain the ocean and cloud contrast when shown beside Cryo at small scale.
5. **Change**  ~~Paint a shaded ocean world with a broad spiralling cloud belt.~~

### C078

**Kharon destination image** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  The yellow globe resembles a paler version of Ignis.
2. **Structure**  Sweep broad dune bands over a shaded, sand-coloured disc.
3. **Surface and light**  Use ochre dust and a cool shadowed edge without glowing fissures.
4. **In context**  Keep the desert silhouette distinct at both catalogue and compact log scales.
5. **Change**  ~~Shape Kharon with broad shaded dunes and an atmospheric dust rim.~~

### C079

**Market Rook icon** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  The generic arrow omits the scout’s paired drives.
2. **Structure**  Show a short ivory fuselage between broad red drive pods.
3. **Surface and light**  Separate the dark intake recesses from bright ceramic shoulders.
4. **In context**  Retain the two pods inside the small catalogue slot above the ownership badge.
5. **Change**  ~~Replace the arrow with a shaded twin-pod scout silhouette.~~

### C080

**Market Hawk icon** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  The flattened arrow differs from the scout only in height.
2. **Structure**  Use the forward wing sweep and narrow blue centre of the exterior.
3. **Surface and light**  Catch one amber edge against a darker blue underside.
4. **In context**  Keep the forward sweep visible without losing either wing at small scale.
5. **Change**  ~~Render a slim blue forward-swept profile with a narrow amber leading edge.~~

### C081

**Market Titan icon** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Three rectangles and parallel bars look like a connector.
2. **Structure**  Show a broad armoured wedge with paired shoulders and a long spine.
3. **Surface and light**  Distinguish dark blue armour from warm shoulder panels and a raised centre.
4. **In context**  Keep the broad centre distinct beside the forked Bastion in the same row.
5. **Change**  ~~Replace the box symbol with a shaded heavy wedge and raised armoured spine.~~

### C082

**Market Bastion icon** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  A circle round the Titan symbol disguises the split bow.
2. **Structure**  Show a broad stern branching into two separate forward arms.
3. **Surface and light**  Outline the fork gap with restrained pale lips on darker purple armour.
4. **In context**  Keep the central opening readable when purchased and disabled.
5. **Change**  ~~Show the purple twin-arm silhouette with a clear negative space between the bows.~~

### C083

**Market primary upgrade icon** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Three parallel orange lines resemble a menu button.
2. **Structure**  Seat the luminous channels inside a tapered metallic emitter silhouette.
3. **Surface and light**  Keep the casing shaded and restrict light to two narrow slots.
4. **In context**  Fit plate detail above the status badge at every primary level.
5. **Change**  ~~Give the primary icon a shaded housing and recessed luminous channels.~~

### C084

**Market secondary icon** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  A flat arrowhead is reused for the reload item.
2. **Structure**  Distinguish the launcher housing from separate stored supplies with a framed aperture.
3. **Surface and light**  Use a dark front recess set into a pale chamfered case.
4. **In context**  Retain the separate launcher profile beside the swarm and EMP icons.
5. **Change**  ~~Distinguish the launcher with a shaded case and a single inset aperture.~~

### C085

**Market swarm icon** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Three thin arrows resemble a direction sign.
2. **Structure**  Group three recessed ports into a compact equipment face.
3. **Surface and light**  Separate cool dark apertures and bright rim highlights from the shared body.
4. **In context**  Keep the three ports visible when the catalogue marks equipment installed.
5. **Change**  ~~Replace the arrows with a shaded module carrying three distinct ports.~~

### C086

**Market EMP icon** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Concentric wire rings resemble a generic target.
2. **Structure**  Frame a dark induction unit around a compact field source.
3. **Surface and light**  Use a small cyan core and a subdued gradient along the field edge.
4. **In context**  Keep the field distinguishable from the solid thermal and shield symbols.
5. **Change**  ~~Set the field rings around a shaded core and dark induction housing.~~

### C087

**Market shield icon** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  The outline resembles a flat heraldic badge.
2. **Structure**  Curve a shield surface over a small physical emitter.
3. **Surface and light**  Use a graded blue surface with a brighter grazing edge.
4. **In context**  Retain the dome profile without relying on transparency over the card background.
5. **Change**  ~~Model a luminous curved shield above a compact shaded emitter.~~

### C088

**Market hull plating icon** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Three outlined rectangles look like stacked documents.
2. **Structure**  Stagger bevelled armour tiles and expose their thickness along one side.
3. **Surface and light**  Shade the undersides and give exposed edges a restrained metallic highlight.
4. **In context**  Keep the layers separate at the icon’s minimum drawing size.
5. **Change**  ~~Give armour plates visible thickness, bevel lighting and overlap shadows.~~

### C089

**Market cooling icon** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Five identical solid bars and a cross stroke resemble a fence.
2. **Structure**  Enclose recessed fins in a common cooling block.
3. **Surface and light**  Use dark slots and short cool edge glints over a steel case.
4. **In context**  Resolve the slots at small scale without growing into the upgrade label.
5. **Change**  ~~Recess shaded cooling fins inside a compact radiator frame.~~

### C090

**Market countermeasure icon** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Three plus signs are identical to the refill symbol.
2. **Structure**  Place a small fan of flares above a fitted pod silhouette.
3. **Surface and light**  Use a darker case with warm points and fading trails.
4. **In context**  Keep the fitted pod distinct from reload packs when the bay is full.
5. **Change**  ~~Separate the flare pod from its reload with a shaded housing and short flare trails.~~

### C091

**Market tractor icon** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  Three empty arcs and a dot do little to identify recovered salvage.
2. **Structure**  Draw a compact projector focused toward a distinct mineral fragment.
3. **Surface and light**  Use a subdued blue beam and warm glint on the recovered ore.
4. **In context**  Keep the source and fragment legible over both neutral and purchased cards.
5. **Change**  ~~Replace open rings with a shaded tractor emitter drawing in a mineral fragment.~~

### C092

**Market headlight icon** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  A solid dot and triangle resemble a play symbol.
2. **Structure**  Show a recessed lens seated in an angled lamp body.
3. **Surface and light**  Fade the broad beam away from a warm bright lens.
4. **In context**  Preserve a dark edge next to the beam against each catalogue background.
5. **Change**  ~~Fit a convex lens in a compact housing with a softly fading beam.~~

### C093

**Market ordnance refill icon** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  The refill and launcher share the same single arrow.
2. **Structure**  Place several stored cartridges inside a short transport case.
3. **Surface and light**  Use restrained amber marks above dark channels and metal lips.
4. **In context**  Distinguish refills even when the full-bay button is greyed out.
5. **Change**  ~~Show a shaded supply case with grouped contents distinct from the single launcher.~~

### C094

**Market flare refill icon** · [scripts/hud.gd](../../current_dev/scripts/hud.gd)

1. **Observation**  The same three starbursts appear on the permanent pod and refill.
2. **Structure**  Fit short replacement cells into a compact refill carrier.
3. **Surface and light**  Use a dark tray and three amber ends with a common highlight.
4. **In context**  Keep the cells legible above full, locked and purchasable states.
5. **Change**  ~~Replace duplicate starbursts with three warm-ended cells seated in a dark refill tray.~~
