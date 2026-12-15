# Release 1.0.24 additions

[Back to the checklist](../ART_REVIEW.md#release-1024-additions) · 28 / 28 completed

BigSamYork’s latest crane parts, machinery, berth sizes and High graphics finishes. These rows track the changes since the initial review.

**Starting frames**

[Berths](views/before-release-berths.jpg) · [Hulls](views/before-release-hulls.jpg) · [Machinery](views/before-release-machinery.jpg) · [Motions](views/before-release-motions.jpg) · [Opening](views/before-release-opening.jpg) · [Reunion](views/before-release-reunion.jpg)

**Revised frames**

[Berths](views/after-release-berths.jpg) · [Hulls](views/after-release-hulls.jpg) · [Machinery](views/after-release-machinery.jpg) · [Motions](views/after-release-motions.jpg) · [Opening](views/after-release-opening.jpg) · [Reunion](views/after-release-reunion.jpg) · [Titan Details](views/after-release-titan-details.jpg) · [Titan](views/after-release-titan.jpg)

## Implementation and checks

- [The crane study](../../current_dev/tests/test_radar_rocks_hangar.gd) follows the bridge, trolley, cables, turbine and changing camera view. Against the upstream girder, the ropes crossed a brace in 723 of 1,500 sampled poses. The rebuilt span leaves a clear slot in all 1,500. Both wheel sets meet their rails within 3 mm.
- [Astra Equipment](../../Art/Astra%20Equipment.blend) contains eight editable meshes in four scenes. The scissor lift moves through its driven pose. The review compared the gantry’s four moving groups and the rover’s eight with their original vertex colors and texture coordinates.
- The enlarged Rook, Hawk and rescue skiff share the same runway height as the heavy hulls. The closest sampled hook clearance was 6.49 m, the minimum gap to traffic was 13.02 m and the smallest service platform margin was 3.64 m. All five fit the berth camera including their feet.
- [The panel map](../../tools/fleet/build_hull_plating.py) reproduced byte for byte. A comparison with a neutral map found visible relief on clean, weathered and parked ships on High. The same test showed no panel contribution to the distant Titan, Low or Medium, the heart, membranes, hive wings or eggs.
- The Titan’s identification marks use a different surface tag from the ceramic inserts. The close-ups show the side channels, collar ends and leading-edge fairings with and without equipment. The final geometry check counted 26,798 triangles on Titan and 28,048 on Vanguard, with the original exhaust positions preserved. Three consecutive market renders produced identical PNGs after the bake held the running lights still.
- [Cinematic tests](../../current_dev/tests/test_v1022_upgrades.gd) passed all 94 checks on both Vulkan Mobile and OpenGL Compatibility. They cover the orbiting habitat, escort formation, floor placement, promenade glazing and the return of all five ships. The floor now follows the actual deck bounds. The sunrise panorama blends across its longitudinal seam.
- The 125 ground models and 74 fleet and attachment models were rebuilt with Blender 4.5.3 in separate output directories. Every GLB matched the checked-in export after the scene names were synchronized. The 16 regenerated texture maps, including six terrain swatches, matched byte for byte.

## Five rounds

### R001

**Traveling bridge girder** · [assets/ground/hangar_bridge_girder.glb](../../current_dev/assets/ground/hangar_bridge_girder.glb)

1. **Observation**  The broad orange span hides its structure and the cross ties cut through the lifting cables.
2. **Structure**  Give the twin girders stiffened sides, recessed webs and a clear slot through the trolley’s full travel.
3. **Surface and light**  Use satin ochre on the frame and a narrow burnished strip along each rail head.
4. **In context**  Sight down the rails from each end and check the full cable path under all three bridges.
5. **Change**  ~~Build a braced twin girder with wheel trucks, guarded access and a clear hoist slot.~~

### R002

**Suspended turbine and spreader** · [assets/ground/hangar_crane_payload.glb](../../current_dev/assets/ground/hangar_crane_payload.glb)

1. **Observation**  A featureless drum hangs under a solid plate with luminous bars along the sides.
2. **Structure**  Seat the turbine inside retaining hoops and carry its weight to the spreader through paired stays.
3. **Surface and light**  Separate the dark end caps, exposed metal ribs and padded bearing surfaces with small amber accents.
4. **In context**  Check both ends from below and follow the cradle through the highest and lowest hook positions.
5. **Change**  ~~Secure a fluted turbine in a fitted cradle with retaining bands and visible lifting points.~~

### R003

**Winch carriage on the new bridge** · [assets/ground/hangar_crane_trolley.glb](../../current_dev/assets/ground/hangar_crane_trolley.glb)

1. **Observation**  The winch drums disappear into the deck and the wheels sink into the running rails.
2. **Structure**  Seat the wheel banks directly over the rails and align the four rope guides with the drums.
3. **Surface and light**  Expose steel on the winding faces and enclose the floating blue beacon in an amber lamp cage.
4. **In context**  Check all four wheel contacts and cable exits near both ends of travel.
5. **Change**  ~~Fit the rebuilt winch carriage to the new girder using the measured wheel depth and rail height.~~

### R004

**Service android at the workbench** · [assets/ground/hangar_humanoid_bot.glb](../../current_dev/assets/ground/hangar_humanoid_bot.glb)

1. **Observation**  Round shoulder caps and a luminous paddle make the operator look like a toy.
2. **Structure**  Socket the working arm into the shoulder and place both feet on the rising platform.
3. **Surface and light**  Separate matte armor, dark joint seals and small optical lenses under the task light.
4. **In context**  Follow hand contact with the bench through the lift stroke and verify the greeting pose.
5. **Change**  ~~Keep articulated arms, planted feet and recessed optics on the service and reception androids.~~

### R005

**Moving maintenance lift** · [assets/ground/hangar_scissor_lift.glb](../../current_dev/assets/ground/hangar_scissor_lift.glb)

1. **Observation**  Thin orange struts miss their pivot pins and the wheels flatten as the lift descends.
2. **Structure**  Join both pairs of crossed arms to the base rails and deck runners at their actual travel limits.
3. **Surface and light**  Keep polished ram shafts distinct from the dark bushings and painted braces.
4. **In context**  Compare wheel shape, pin contact and platform height with the deck raised and lowered.
5. **Change**  ~~Move the linkage and operator together while preserving wheel shape and seated pivots.~~

### R006

**Repair crawler and jointed arm** · [assets/ground/hangar_tracked_robot.glb](../../current_dev/assets/ground/hangar_tracked_robot.glb)

1. **Observation**  The wheel circles sit on a flat block and a bright tool segment hangs clear of the elbow.
2. **Structure**  Wrap the road wheels in continuous treads and join the arm to a bolted turntable through two rigid links.
3. **Surface and light**  Separate the dark tracks and rotating collar from the painted body and shielded work lamps.
4. **In context**  Watch the shoulder and working tip as the base travels along the damaged hull.
5. **Change**  ~~Keep the tracked base grounded and both arm segments joined from the rotating bearing to the seam.~~

### R007

**Launch rail supports** · [assets/ground/astra_launch_catapult.glb](../../current_dev/assets/ground/astra_launch_catapult.glb)

1. **Observation**  Two narrow launch rails float between tall bare walls in the release view.
2. **Structure**  Join the rails to cross ties below the cruiser and brace the paired service towers.
3. **Surface and light**  Keep the running faces bright against a recessed pit and shade the light housings.
4. **In context**  Follow the departure camera past the supports on both sides of the launch lane.
5. **Change**  ~~Retain cross ties, wall braces and anchored service frames around the open departure lane.~~

### R008

**Promenade roof supports** · [assets/ground/astra_promenade_dome.glb](../../current_dev/assets/ground/astra_promenade_dome.glb)

1. **Observation**  Bare curved ribs end in open air above a white slab.
2. **Structure**  Close both ends with load-bearing frames and anchor the curved ribs in a continuous sill.
3. **Surface and light**  Separate dark frame joints from pale deck tiles and reflective glazing.
4. **In context**  Track the window view past the memorial and keep the horizon visible between ribs.
5. **Change**  ~~Carry the curved roof into reinforced end frames and seat the window mullions on the promenade sill.~~

### R009

**Crane runway supports** · [scripts/station_hangar.gd](../../current_dev/scripts/station_hangar.gd)

1. **Observation**  The bridge end wheels roll past open air at the far end of the bay.
2. **Structure**  Carry continuous rails on columns and diagonal brackets beyond the last enclosed roof bay.
3. **Surface and light**  Keep dark support steel below the brighter wheel paths and distinguish the rail edges.
4. **In context**  Check wheel contact on both walls at the forward and rear limits of all three bridges.
5. **Change**  ~~Align the bridge trucks with continuous supported runways through the whole bay.~~

### R010

**Traveling hoist cables** · [scripts/station_hangar.gd](../../current_dev/scripts/station_hangar.gd)

1. **Observation**  Four hairline ropes disappear against the bay and pass through the girder braces.
2. **Structure**  Align four round ropes between the winch guides and matching pickup points on the spreader.
3. **Surface and light**  Give the wire a narrow steel highlight and darken the attachment collars.
4. **In context**  Inspect the first frame and the full raising cycle with the carriage crossing the centerline.
5. **Change**  ~~Keep four visible steel ropes taut and clear of the bridge from winch to spreader.~~

### R011

**Moving load camera** · [scripts/main.gd](../../current_dev/scripts/main.gd)

1. **Observation**  The crane view looks straight down the hangar with the turbine entirely behind the camera.
2. **Structure**  Offset the mount diagonally from the hook and retain a view of the work floor behind the turbine.
3. **Surface and light**  Read the dark end cap against the lit recesses of the repair bays.
4. **In context**  Follow the bridge through both lift limits and check the framing when returning to the preset.
5. **Change**  ~~Frame the suspended turbine and its attachment points against the moving hangar.~~

### R012

**Cargo gantry moving finish** · [scripts/surface_rig.gd](../../current_dev/scripts/surface_rig.gd)

1. **Observation**  Broad stains on the carriage and suspended case compete with their small mounting details.
2. **Structure**  Separate the gantry into four rigid groups at the original animation pivots.
3. **Surface and light**  Project wear in each part’s local coordinates so the case ribs and fittings retain their own finish.
4. **In context**  Compare the empty side of the track, carriage, cables and case across the transfer cycle.
5. **Change**  ~~Keep the gantry finish fixed to its four moving groups throughout cargo transfer.~~

### R013

**Field rover moving finish** · [scripts/surface_rig.gd](../../current_dev/scripts/surface_rig.gd)

1. **Observation**  The mast and six wheel faces have little separation from the glossy orange body.
2. **Structure**  Attach the chassis, six wheels and optical head to their individual animation pivots.
3. **Surface and light**  Keep the ivory roof matte and place dark seals around the optics and tire edges.
4. **In context**  Inspect the rotating head and wheel treads through several patrol poses for sliding surface detail.
5. **Change**  ~~Anchor the rover finish independently to its chassis, six rotating wheels and scanning head.~~

### R014

**Rook at twice its former berth scale** · [scripts/station_hangar.gd](../../current_dev/scripts/station_hangar.gd)

1. **Observation**  The enlarged Rook balances on thin posts that stop below its belly.
2. **Structure**  Join the support bridge to the belly and seat all four pads at the measured runway height.
3. **Surface and light**  Carry narrow foot shadows and a broader pool of shade under the red and white hull.
4. **In context**  Check the enlarged ship from runway height and as traffic passes its berth.
5. **Change**  ~~Seat the doubled Rook on fitted gear at the forward berth and scale its shadow to the hull.~~

### R015

**Hawk at twice its former berth scale** · [scripts/station_hangar.gd](../../current_dev/scripts/station_hangar.gd)

1. **Observation**  The enlarged Hawk’s long nose overhangs detached feet and a bare reflective deck.
2. **Structure**  Seat the gear under the central fuselage and keep the extended nose and wings clear of traffic.
3. **Surface and light**  Shape the contact shadow along the longer body while retaining a readable lower edge.
4. **In context**  Check the nose, outer fins and pads from the berth camera and beside the runway.
5. **Change**  ~~Ground the doubled Hawk on its central support frame and fit its shadow to the longer hull.~~

### R016

**Emergency skiff at twice its former berth scale** · [scripts/station_hangar.gd](../../current_dev/scripts/station_hangar.gd)

1. **Observation**  Oversized yellow pads dominate the small rescue hull and leave a bright gap beneath the cabin.
2. **Structure**  Mount a joined support frame beneath the cabin and place the pads directly on the runway.
3. **Surface and light**  Concentrate shade beneath the compact hull and keep the rescue markings clear.
4. **In context**  Check floor contact and the outline of the rescue tank from both low and elevated views.
5. **Change**  ~~Fit the doubled emergency skiff to its gear and keep its contact shadow compact.~~

### R017

**Player berth camera** · [scripts/main.gd](../../current_dev/scripts/main.gd)

1. **Observation**  The berth view leaves the small ships low in frame while the largest nacelles approach the image edges.
2. **Structure**  Aim from an elevated front quarter toward the actual parked hull position on the revised deck.
3. **Surface and light**  Keep the bright runway edges clear of the canopy and the feet visible against the darker deck.
4. **In context**  Compare Rook, Hawk, emergency skiff, Titan and Bastion with the default field of view.
5. **Change**  ~~Center the berth preset on the enlarged small craft while preserving room for both heavy hulls.~~

### R018

**Hull panel texture** · [assets/textures/hull_high_detail.png](../../current_dev/assets/textures/hull_high_detail.png)

1. **Observation**  The same centered vents and square doors repeat in straight rows.
2. **Structure**  Stagger the joints and leave uninterrupted spans between service panels.
3. **Surface and light**  Limit changes in paint value and encode shallow bevels along the recesses.
4. **In context**  Inspect all four channels and tile boundaries at full size and through the mip levels.
5. **Change**  ~~Vary the spacing and scale of service covers, seams and fasteners on the 1024-pixel texture.~~

### R019

**Fleet panel relief** · [shaders/hull_finish.gdshaderinc](../../current_dev/shaders/hull_finish.gdshaderinc)

1. **Observation**  A bright outline around every joint competes with the shape of the ship.
2. **Structure**  Project the panels onto the hull before individual fittings move or the ship changes scale.
3. **Surface and light**  Let the light catch the raised edge and leave a thin shadow in the recess.
4. **In context**  Fade fine relief as the ship recedes and check clean and worn hulls side by side.
5. **Change**  ~~Give High graphics a fixed panel pattern with shallow bevels and light that follows the hull.~~

### R020

**Ceramic heat shields** · [shaders/hull_finish.gdshaderinc](../../current_dev/shaders/hull_finish.gdshaderinc)

1. **Observation**  White lines bend around dark tiles on the rescue pod like a painted net.
2. **Structure**  Follow the tank wall and let the grid fade over the curved cap.
3. **Surface and light**  Use narrow, dark joints in pale matte ceramic and preserve the rescue markings.
4. **In context**  Inspect curved ends and edge views as the grid shrinks below a pixel.
5. **Change**  ~~Recess and filter ceramic joints while keeping rounded caps and markings clear.~~

### R021

**Surfaces that receive plating** · [scripts/fleet_art.gd](../../current_dev/scripts/fleet_art.gd)

1. **Observation**  Vent slots appear across the boss heart and the soft green membrane.
2. **Structure**  Keep the plate pattern on hard exterior panels and preserve the contours of living tissue.
3. **Surface and light**  Retain the independent finishes of glass, rubber, lamps and wings.
4. **In context**  Check moving shells, eggs and mechanical hulls in flight and at rest.
5. **Change**  ~~Restrict the plate treatment to suitable mechanical surfaces across the shared materials.~~

### R022

**Workshop metalwork** · [shaders/scenery_hull.gdshader](../../current_dev/shaders/scenery_hull.gdshader)

1. **Observation**  Workshop covers look uniformly bright across exposed panels and sheltered edges.
2. **Structure**  Follow the casing and inset access covers on moving service equipment.
3. **Surface and light**  Collect subtle dirt in the recesses and preserve clean paint on the outer faces.
4. **In context**  Check moving parts for drifting seams, repeated impact stains and unwanted marks on nearby foliage.
5. **Change**  ~~Give workshop panels restrained relief and wear without battle scars.~~

### R023

**Titan nacelle fittings** · [assets/fleet/titan.glb](../../current_dev/assets/fleet/titan.glb)

1. **Observation**  Straight rails, bright blocks and exposed pipes protrude from the four round casings.
2. **Structure**  Recess each service channel in the tapered casing and tuck the ends beneath the collars.
3. **Surface and light**  Separate oxidized copper, dark mounting strips and matte ceramic under one light.
4. **In context**  Check all four nacelles from front and rear with the intake rims and identification numbers visible.
5. **Change**  ~~Fit the new rails, conduits and ceramic panels to each Titan engine housing and keep the intake lip clear.~~

### R024

**Vanguard cruiser plating** · [assets/fleet/intro_cruiser.glb](../../current_dev/assets/fleet/intro_cruiser.glb)

1. **Observation**  The upper hull loses its panel edges as the ship climbs into sunlight.
2. **Structure**  Carry broad plates along the spine and leave the spaces between radiator fins open.
3. **Surface and light**  Separate the dark radiator roots from the naval gray skin through restrained reflected light.
4. **In context**  Check both flanks at release and during the turn into orbit.
5. **Change**  ~~Retain the cruiser’s panel relief across both shoulders during launch and ascent.~~

### R025

**Aegis habitat plating** · [assets/fleet/usv_aegis_colony_ship.glb](../../current_dev/assets/fleet/usv_aegis_colony_ship.glb)

1. **Observation**  The ring and pale pressure vessels merge into one bright strip on approach.
2. **Structure**  Anchor each panel to its own rotating segment or fixed pressure vessel.
3. **Surface and light**  Break the bright arc into satin ivory panels with cool, shallow joints.
4. **In context**  Follow the moving seams past the stationary hub and check both sides of the ring.
5. **Change**  ~~Keep the Aegis habitat panels attached to the spinning ring and readable in direct sun.~~

### R026

**Blockade ship plating** · [assets/fleet/blockade_dreadnought.glb](../../current_dev/assets/fleet/blockade_dreadnought.glb)

1. **Observation**  Small white marks crowd the broad dark flanks and disappear into red glare at the bow.
2. **Structure**  Keep generous uninterrupted areas around the inset red markings.
3. **Surface and light**  Use shallow bevels in charcoal paint with a subdued glint along the curved shoulders.
4. **In context**  Check the taper and both banks of recessed drives during the pass.
5. **Change**  ~~Preserve the broad armor bands and bring out their joints under grazing light.~~

### R027

**Cinematic ship finishes** · [shaders/completion_pbr.gdshader](../../current_dev/shaders/completion_pbr.gdshader)

1. **Observation**  Bright reflections flatten the hull finish during the orbital pass and reunion.
2. **Structure**  Scale each pattern to the ship and keep ship surfaces separate from clothing and deck tiles.
3. **Surface and light**  Use the panel slopes to shape highlights and let roughness carry the subtler changes.
4. **In context**  Compare each returning ship at flyby and landing distances in both renderers.
5. **Change**  ~~Carry High graphics panel relief from flight into the opening and ending scenes.~~

### R028

**Apron and promenade finish** · [shaders/completion_pbr.gdshader](../../current_dev/shaders/completion_pbr.gdshader)

1. **Observation**  The landing deck has a mirrorlike hotspot and the promenade floor washes out beside the window.
2. **Structure**  Keep the joints at the scale of the slabs beneath the landing feet and pedestrians.
3. **Surface and light**  Spread reflected light over worn surfaces and darken the shallow gaps between slabs.
4. **In context**  Check the moving contact shadows and distant seams at both ends of the camera move.
5. **Change**  ~~Keep deck highlights broad and retain visible wear, contact shadows and joints beneath returning ships and people.~~
