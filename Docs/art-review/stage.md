# Materials, lighting, cinematics and hangar

[Back to the checklist](../ART_REVIEW.md#materials-lighting-cinematics-and-hangar) · 59 / 59 completed

Shared finishes, work lights, opening and closing shots, standby feeds, service bays and traffic.

**Starting frames**

[Clinic And Raiders](views/before-stage-clinic-and-raiders.jpg) · [Departure](views/before-stage-departure.jpg) · [Hangar](views/before-stage-hangar.jpg) · [Prologue](views/before-stage-prologue.jpg) · [V123 Ending](views/before-stage-v123-ending.jpg) · [V123 Intro](views/before-stage-v123-intro.jpg) · [V123 Overlay](views/before-stage-v123-overlay.jpg) · [V123 Station](views/before-stage-v123-station.jpg) · [V123 Textures](views/before-stage-v123-textures.jpg)

**Revised frames**

[Berth Light](views/after-stage-berth-light.jpg) · [Berth](views/after-stage-berth.jpg) · [Feeds](views/after-stage-feeds.jpg) · [Glazing](views/after-stage-glazing.jpg) · [Lighting](views/after-stage-lighting.jpg) · [Orbit](views/after-stage-orbit.jpg) · [Repairs](views/after-stage-repairs.jpg) · [Reunion](views/after-stage-reunion.jpg) · [Service](views/after-stage-service.jpg) · [Terminal](views/after-stage-terminal.jpg) · [Touchdown](views/after-stage-touchdown.jpg) · [Window](views/after-stage-window.jpg)

## Implementation and checks

- The two repair views use the same position in the port strike bay. The comparison follows the drone and technician when they move. The traveling shot uses each build’s actual crane mount.
- The mesh cut now interpolates each triangle that crosses the seam. The jack stand samples the underside and the two arm links meet at an elbow calculated from the measured work point. A separate fan tracks the surface below the inspection drone.
- The motion study checks both heavy ships for 60 simulated seconds each. It measures a minimum clearance of 1.03 m around the tracked bases and a minimum 3.64 m margin to the platform edges. A further 120 samples check the lift rider, both crane endpoints, the welding joints, the inspection lenses and each arrival.
- The valve, falling drop and reflected ripple use a common impact time. Ray tests against the imported deck check both ends of each leak. The lighting study shows cloak discharge over 0.48 s and the same dark scene with the headlamp off and on.
- [Run the station checks](../../current_dev/tests/test_radar_rocks_hangar.gd) with Godot 4.7 from `current_dev` using `godot --headless --script res://tests/test_radar_rocks_hangar.gd`.
- The matching opening views follow the current camera in each build. The console frames are captured in the opening itself. The four larger views below them show each miniature set at full resolution.
- The ring, spokes and cabin windows rotate about the same local pivot. The camera follows Vanguard’s forward axis and both wingmen retain their relative positions. The lower rail saddles are seated using six intersections with Vanguard’s imported mesh.
- [Opening playback](../../current_dev/tests/test_opening.gd) checks the source change, every word of the dialogue and all four active viewpoints on the console. [Stage tests](../../current_dev/tests/test_v1022_upgrades.gd) check the habitat tags, empty console, moving formation and deck fixtures.
- All six transports, the flagship and the selected ship stay in frame for both arrival cues. The honor flight now passes outside the terminal. The [reunion checks](../../current_dev/tests/test_v1022_upgrades.gd) follow all five playable hulls through 67 landing samples apiece and verify that the soles come to rest within one millimetre of the deck.
- All 96 window panes follow the dome ribs. The three ships fly along their forward axes beyond the wall. The interior shot uses the same sunlight direction for the sky and the cast shadows.
- The opening and closing overlay fit 54 caption pages in one or two lines at each of six viewport sizes from 960 × 540 through 2560 × 1080. Skipping and normal completion both returned to the game on Vulkan Mobile and OpenGL Compatibility.
- S002 and S023–S024 use the hangar’s actual light positions, shaded feet and a reflection that moves across the canopy as the camera turns. The five hulls have separate cockpit fits, with a seat and instrument hood visible through the glazing. Returning from the store removes the old ship before launch.

## Five rounds

### S001

**Armor and exposed frames** · [shaders/hull_finish.gdshaderinc](../../current_dev/shaders/hull_finish.gdshaderinc)

1. **Observation**  Chrome rims flatten the difference between frames and body panels.
2. **Structure**  Read the large volume under one key before looking at small details.
3. **Surface and light**  Reserve sharp glints for burnished edges and keep paint broad and satin.
4. **In context**  Hold value separation during a bank and under low light.
5. **Change**  ~~Distinguish painted panels from exposed frames through directional lighting and roughness.~~

### S002

**Cockpit and bridge glazing** · [shaders/hull_finish.gdshaderinc](../../current_dev/shaders/hull_finish.gdshaderinc)

1. **Observation**  Blue bubble highlights look painted onto the exterior.
2. **Structure**  Anchor the glass to its recessed sill and suggest depth below it.
3. **Surface and light**  Add a dark interior, a reflected horizon and grazing glare.
4. **In context**  Reflections must follow the eye when the ship banks or rotates on display.
5. **Change**  ~~Give canopies depth, directional reflections and a subdued center.~~

### S003

**Hull grime and hydraulic residue** · [assets/textures/hull_grime.png](../../current_dev/assets/textures/hull_grime.png)

1. **Observation**  Rainbow stains are clearly visible across flat station panels.
2. **Structure**  Confine residue to sheltered surfaces and the lower parts of the frame.
3. **Surface and light**  Let streaks change roughness more than paint hue.
4. **In context**  Filter the small deposits away from the eye.
5. **Change**  ~~Move dirt into recesses and suppress iridescent blotches on clean panels.~~

### S004

**Permanent hull scars** · [assets/textures/hull_blaster_scars.png](../../current_dev/assets/textures/hull_blaster_scars.png)

1. **Observation**  White flowers repeat across brand-new ships, ground props and repair slips.
2. **Structure**  Break up repeated marks and leave large panels intact.
3. **Surface and light**  Use dark soot, a recessed pit and a narrow heat-affected edge.
4. **In context**  Scars should disappear into the finish at a distance and leave actual hits legible.
5. **Change**  ~~Replace white starbursts with sparse dark pitting and localized scorch.~~

### S005

**Ship engine plumes** · [shaders/hull_finish.gdshaderinc](../../current_dev/shaders/hull_finish.gdshaderinc)

1. **Observation**  Stacked white and blue cones look like solid plastic.
2. **Structure**  Start at a narrow hot throat and progressively lose cohesion downstream.
3. **Surface and light**  Fade hot white gas through uneven, cooler transparent-looking edges.
4. **In context**  Keep jets dark in parking and readable during acceleration.
5. **Change**  ~~Soften the jet boundary and taper the shock pattern into a fading wake.~~

### S006

**Position and warning lamps** · [shaders/hull_finish.gdshaderinc](../../current_dev/shaders/hull_finish.gdshaderinc)

1. **Observation**  Saturated colored dots compete with every hull detail.
2. **Structure**  Separate recessed lamp faces from nearby reflective trim.
3. **Surface and light**  Keep pale hot centers within the colored navigation lens.
4. **In context**  Ensure the warning rhythm remains distinct from running lights.
5. **Change**  ~~Control the intensity and color falloff of navigation lights and alarm pulses.~~

### S007

**Chitin and living shells** · [shaders/hull_finish.gdshaderinc](../../current_dev/shaders/hull_finish.gdshaderinc)

1. **Observation**  Polished solid colors make flesh look injection molded.
2. **Structure**  Follow orbital ribs and limb curvature with vascular relief.
3. **Surface and light**  Use diffuse transmission through thin edges and damp recessed seams.
4. **In context**  Keep folds fixed to the skin as limbs flex and eggs tumble.
5. **Change**  ~~Break up glossy skin with ridged plates, vessel variation and softer tissue response.~~

### S008

**Cloak collapse** · [shaders/hull_finish.gdshaderinc](../../current_dev/shaders/hull_finish.gdshaderinc)

1. **Observation**  A white bar briefly overexposes the skin as the cloak releases.
2. **Structure**  Follow the spine outward in a broken front.
3. **Surface and light**  Use a short reflected flash and cooler edge scatter.
4. **In context**  Keep the reveal in sync with restored visibility.
5. **Change**  ~~Contour the wave across hull panels and let it dissipate without washing out paint.~~

### S009

**Shared color conversion** · [shaders/palette.gdshaderinc](../../current_dev/shaders/palette.gdshaderinc)

1. **Observation**  Bright glows visibly flatten into flat color on illuminated surfaces.
2. **Structure**  Keep material and emission values separate until output.
3. **Surface and light**  Use the same linear response and a soft knee in both renderers.
4. **In context**  Compare the same exposure in Vulkan and compatibility mode.
5. **Change**  ~~Add a shared highlight rolloff for intense emissive surfaces.~~

### S010

**Fine light trails and guide lines** · [shaders/vector_line.gdshader](../../current_dev/shaders/vector_line.gdshader)

1. **Observation**  Long exact-width strokes look like wire guides against the night sky.
2. **Structure**  Reserve line work for light paths and guidance.
3. **Surface and light**  Soften the outer lobe and retain a stable center at a distance.
4. **In context**  Avoid clipped line ends near the camera or across arrival curvature.
5. **Change**  ~~Filter the beam profile and protect strokes crossing the near plane.~~

### S011

**World lighting and reflected daylight** · [scripts/main.gd](../../current_dev/scripts/main.gd)

1. **Observation**  Bright skies leave hulls in the same cool, even light as deep space.
2. **Structure**  Align the key on curved hulls and built structures with the sector light.
3. **Surface and light**  Balance direct light against warmer ground and cooler sky reflections.
4. **In context**  Blend the light change through entry and exit without a jump in cockpit exposure.
5. **Change**  ~~Align directional lighting and reflected fill with the sector sky.~~

### S012

**Headlight and light spill** · [scripts/main.gd](../../current_dev/scripts/main.gd)

1. **Observation**  The pilot beam illuminates a uniformly bright patch without much edge falloff.
2. **Structure**  Place a central pool inside a wider peripheral cone.
3. **Surface and light**  Retain detail on ice and pale hulls near the lamp.
4. **In context**  Keep the headlight optional and preserve the sightline near moving targets.
5. **Change**  ~~Shape the headlight falloff and control glare on nearby surfaces.~~

### S013

**USV Aegis-4 orbital pass** · [scripts/opening_stage.gd](../../current_dev/scripts/opening_stage.gd)

1. **Observation**  The ring and bow merge into solid white while panel banks turn edge on.
2. **Structure**  Frame the ring obliquely with the radiator banks above the planetary limb.
3. **Surface and light**  Preserve metal detail inside the brightest parts of the nose.
4. **In context**  Check the full approach through the final camera position.
5. **Change**  ~~Separate the rotating ring profile, panel banks and hull with a three-quarter view and controlled exposure.~~

### S014

**Astra Relay blockade** · [scripts/opening_stage.gd](../../current_dev/scripts/opening_stage.gd)

1. **Observation**  The ship is cropped while three glaring gates overlap the escorts.
2. **Structure**  Offset the corridor and patrol in depth, leaving space around the capital ship.
3. **Surface and light**  Reduce gate bloom and keep red light localized to its source.
4. **In context**  Keep all three escorts clear of the main silhouette as the camera travels.
5. **Change**  ~~Reframe the blockade and light the gates as a receding, navigable corridor.~~

### S015

**Cruiser departure berth** · [scripts/opening_stage.gd](../../current_dev/scripts/opening_stage.gd)

1. **Observation**  Bleached pink boxes and unsupported red rails surround the hovering cruiser.
2. **Structure**  Brace the service towers and align the cradle to the underside.
3. **Surface and light**  Separate deck seams, shielded work lights and a soft pool of shadow.
4. **In context**  Keep a clear aisle from the initial view to release.
5. **Change**  ~~Ground the cruiser in a service cradle and bring back structure and shadow on the launch apron.~~

### S016

**Prelaunch vapor** · [scripts/opening_stage.gd](../../current_dev/scripts/opening_stage.gd)

1. **Observation**  Faint round fog patches have no visible service connections.
2. **Structure**  Seat a pair of couplings under the ship and attach vapor to each.
3. **Surface and light**  Backlight ragged edges against the shaded hull.
4. **In context**  Drift upward and spread without hiding the fittings or flooding the shot.
5. **Change**  ~~Connect both vapor streams to the umbilicals and soften their expanding edges.~~

### S017

**Launch console and feed panels** · [scripts/opening_stage.gd](../../current_dev/scripts/opening_stage.gd)

1. **Observation**  The spare feed table has thin unsupported panels and no visible backing.
2. **Structure**  Set each screen into a dark fitted enclosure.
3. **Surface and light**  Let the active screen cast a small amount of light on the rim.
4. **In context**  Keep empty screens outside the active launch shot and frame populated feeds.
5. **Change**  ~~Frame active monitors, support the console and skip its shot when there are no feeds.~~

### S018

**Opening title, location and radio captions** · [scripts/opening.gd](../../current_dev/scripts/opening.gd)

1. **Observation**  Small captions lose contrast against white hulls and bright planets.
2. **Structure**  Frame location, dialogue and speaker as one optical readout.
3. **Surface and light**  Use restrained backing and separate warm and cool channel indicators.
4. **In context**  Keep the skip control accessible and preserve spoken timing and identity changes.
5. **Change**  ~~Improve subtitle backing and establish a consistent opening title and radio hierarchy.~~

### S019

**Ignis drydock feed** · [scripts/opening_stage.gd](../../current_dev/scripts/opening_stage.gd)

1. **Observation**  Cargo gantries, a kiln and a shuttle float independently.
2. **Structure**  Attach the gantries and kiln to one service spine.
3. **Surface and light**  Light a real seam with a small weld and hot debris.
4. **In context**  Keep the weld registered with the stationary hull during the camera move.
5. **Change**  ~~Connect the unused drydock set and seat its welding effect.~~

### S020

**Cryo ward thermal feed** · [shaders/opening_thermal.gdshader](../../current_dev/shaders/opening_thermal.gdshader)

1. **Observation**  Four identical figures stand beside featureless slabs on a purple floor.
2. **Structure**  Shape cots and articulated silhouettes along an insulated aisle.
3. **Surface and light**  Show a range of thermal values across blankets, crew and cold equipment.
4. **In context**  Keep warm bodies readable in the small standby feed.
5. **Change**  ~~Add framed beds, posed attendants and temperature variation to the standby ward.~~

### S021

**Vespera concourse feed** · [scripts/opening_stage.gd](../../current_dev/scripts/opening_stage.gd)

1. **Observation**  Thousands of matching pegs and neon sticks fill a perfect rectangle.
2. **Structure**  Separate the queue into connected lanes around walking aisles.
3. **Surface and light**  Vary coat values and place small light rods in raised hands.
4. **In context**  Keep instancing and preserve a legible crowd silhouette in the standby feed.
5. **Change**  ~~Give the crowd shoulders and arms, spaced queues and hand-held guide lights.~~

### S022

**Kharon hardline feed** · [scripts/opening_stage.gd](../../current_dev/scripts/opening_stage.gd)

1. **Observation**  Floating skiffs meet a cube through rigid cyan lines.
2. **Structure**  Set the skiffs on supports and let cables sag between endpoints.
3. **Surface and light**  Insulate the leads and confine the traveling light to a small signal.
4. **In context**  Pulses need to follow the exact cable bends.
5. **Change**  ~~Support the parked skiffs and route pulsing cables from a staffed terminal.~~

### S023

**Astra apron and approach lighting** · [scripts/station_hangar.gd](../../current_dev/scripts/station_hangar.gd)

1. **Observation**  Repeated colored dashes and large unmounted bulbs hang over the apron.
2. **Structure**  Place housings along the actual deck and enclose work lights in brackets.
3. **Surface and light**  Alternate restrained amber work bays and cool runway reflections.
4. **In context**  Keep runway pulses tied to their fixtures when the pilot enters the bay.
5. **Change**  ~~Hang and shroud work lamps and seat runway beacons in the landing strip.~~

### S024

**Parking bays and player berth** · [scripts/station_hangar.gd](../../current_dev/scripts/station_hangar.gd)

1. **Observation**  Parked hulls appear balanced on thin posts with little cast shadow.
2. **Structure**  Support parking shelves with braced legs and add foot contact under each ship.
3. **Surface and light**  Pool soft shadow beneath landing gear and shade the underside.
4. **In context**  Keep player and inventory ships visible from the market cameras.
5. **Change**  ~~Brace the parking decks and add visible bearing surfaces for parked craft.~~

### S025

**Stripped hulls and repair jacks** · [scripts/station_hangar.gd](../../current_dev/scripts/station_hangar.gd)

1. **Observation**  Bright straight wires float through the exposed cut and severed section.
2. **Structure**  Anchor spars to the actual cross-section and cradle the detached piece.
3. **Surface and light**  Char the open seam and dull the exposed conductor tips.
4. **In context**  Check left and right hull sections at every repair slip and on all three hull types.
5. **Change**  ~~Join exposed ribs to damaged hulls and place broken panels on framed dollies.~~

### S026

**Maintenance scaffolds and lifts** · [scripts/station_hangar.gd](../../current_dev/scripts/station_hangar.gd)

1. **Observation**  Platforms sit high on thin shafts and a scissor deck moves independently of its linkage.
2. **Structure**  Brace decks and keep the crosses seated throughout vertical motion.
3. **Surface and light**  Contrast worn steel, dark slides and ochre edge paint.
4. **In context**  Inspect both travel limits with workers and the adjacent ship.
5. **Change**  ~~Brace service platforms and keep the lift, linkages and crew connected through travel.~~

### S027

**Tracked repair manipulator** · [scripts/station_hangar.gd](../../current_dev/scripts/station_hangar.gd)

1. **Observation**  The block arm reaches past the tracked chassis and disconnects from its task.
2. **Structure**  Articulate one shoulder, elbow and torch over the turntable.
3. **Surface and light**  Separate the joint collars, hoses and optical windows from faded yellow panels.
4. **In context**  Keep the torch close to the repair surface during its working stroke.
5. **Change**  ~~Set the manipulator on the tracked base and move its linked joints to the repair seam.~~

### S028

**Welding flash and hot filings** · [scripts/station_hangar.gd](../../current_dev/scripts/station_hangar.gd)

1. **Observation**  Straight rotating rays appear in midair away from the damage.
2. **Structure**  Emit filings from the seam along a short ballistic arc.
3. **Surface and light**  Flash white at the pool and cool through orange while falling.
4. **In context**  Synchronize particles and light, retaining reduced-effects behavior.
5. **Change**  ~~Make sparks fall and dim from the actual work point.~~

### S029

**Inspection drone** · [scripts/station_hangar.gd](../../current_dev/scripts/station_hangar.gd)

1. **Observation**  Four flat disconnected squares flank a bright box.
2. **Structure**  Connect ducted rotors to a central shell with a lower lens.
3. **Surface and light**  Darken the rotor wells and glaze the optical port.
4. **In context**  Bank into changes in hover direction without detaching the scanner.
5. **Change**  ~~Fit a connected hover frame with recessed fans and an optical head.~~

### S030

**Diagnostic sweep** · [scripts/station_hangar.gd](../../current_dev/scripts/station_hangar.gd)

1. **Observation**  A hollow green triangle moves without tracking the hull.
2. **Structure**  Project a thin scan fan at a point on the repair ship.
3. **Surface and light**  Keep the volume faint with a lit stripe on the target.
4. **In context**  Track the hull as the drone moves and respect reduced effects.
5. **Change**  ~~Anchor a translucent moving inspection sweep between the lens and the hull.~~

### S031

**Moving bridge cranes** · [scripts/station_hangar.gd](../../current_dev/scripts/station_hangar.gd)

1. **Observation**  The bridge has a web but lacks continuous rolling support at the ends.
2. **Structure**  Connect the end trucks to rails throughout the full crane stroke.
3. **Surface and light**  Grade structural paint against rolling surfaces and dark recesses.
4. **In context**  Check clearance with adjacent cranes at low and high hook positions.
5. **Change**  ~~Fit wheeled end trucks to continuous rails and give the span a load-bearing profile.~~

### S032

**Cargo spreaders and suspended engines** · [scripts/station_hangar.gd](../../current_dev/scripts/station_hangar.gd)

1. **Observation**  A mostly plain orange block hangs under thin ropes.
2. **Structure**  Carry the hoist through a rigid spreader and contoured cargo attachments.
3. **Surface and light**  Separate wire rope, safety paint and the dark fluted load.
4. **In context**  Check all four rope endpoints throughout hook motion.
5. **Change**  ~~Secure a detailed engine load and keep its hoist lines taut through full travel.~~

### S033

**Outer ring sensors and mounts** · [scripts/station_hangar.gd](../../current_dev/scripts/station_hangar.gd)

1. **Observation**  The ring edge conceals some dishes while other heads appear unsupported.
2. **Structure**  Carry the base through the ring and connect each bearing to a pedestal.
3. **Surface and light**  Recess the mounting plates under the brighter moving hardware.
4. **In context**  Check clearance through full rotations from the outside approach.
5. **Change**  ~~Seat the radial mounts, brace the side dishes and expose their moving faces.~~

### S034

**Hangar traffic and thrust** · [scripts/station_hangar.gd](../../current_dev/scripts/station_hangar.gd)

1. **Observation**  Identical straight trails or oversize bright cones appear even where engines are offset.
2. **Structure**  Attach each wake to its individual outlet.
3. **Surface and light**  Use short translucent exhaust and a restrained pool of reflected light.
4. **In context**  Spool up during launch and extinguish the jets on touchdown.
5. **Change**  ~~Register plume position and intensity with each engine and flight phase on every tier.~~

### S035

**Launch and touchdown motion** · [scripts/station_hangar.gd](../../current_dev/scripts/station_hangar.gd)

1. **Observation**  Several types of landing gear appear to meet the same height despite different belly depths.
2. **Structure**  Align tires and pads with the actual deck and retract them toward the belly.
3. **Surface and light**  Accentuate close approaches with a diminishing contact shadow.
4. **In context**  Ease into touchdown and keep flight paths clear of the cranes.
5. **Change**  ~~Seat gear from measured support points and smooth its extension and deck contact.~~

### S036

**Xylo clinic reeds** · [scripts/main.gd](../../current_dev/scripts/main.gd)

1. **Observation**  Eleven green sticks and a dark rectangular planter hang over the runway.
2. **Structure**  Anchor a deep tray on a supported service shelf outside the moving lanes.
3. **Surface and light**  Place curved sage blades in a moist root bed and dry a few tips.
4. **In context**  Check the planter from the berth and clear it through hangar camera pans.
5. **Change**  ~~Support the clinic tray and grow clustered, tapered reeds from a recessed bed.~~

### S037

**Intro orbital panorama** · [assets/textures/intro_orbit_panorama.png](../../current_dev/assets/textures/intro_orbit_panorama.png)

1. **Observation**  The luminous horizon is too low to explain the ship’s cold reflections.
2. **Structure**  Align the reflected planet with the visible globe.
3. **Surface and light**  Control the white disc and draw out low-contrast starlight.
4. **In context**  Inspect both orbital cameras for seams as the ship turns.
5. **Change**  ~~Balance reflected sky and planet light across the two opening shots.~~

### S038

**Ascent panorama** · [assets/textures/intro_ascent_panorama.png](../../current_dev/assets/textures/intro_ascent_panorama.png)

1. **Observation**  A flat blue and violet strip separates the cruiser from the planet.
2. **Structure**  Layer thin atmosphere and scattered high cloud toward the horizon.
3. **Surface and light**  Restrict warm light to the low sun.
4. **In context**  Keep the cloud field stable through the climbing shot.
5. **Change**  ~~Replace the flat color bands with an atmospheric gradient and thin cloud detail.~~

### S039

**Launch apron surface** · [assets/textures/intro_apron_pbr.png](../../current_dev/assets/textures/intro_apron_pbr.png)

1. **Observation**  The pavement washes out to featureless cream near the pads.
2. **Structure**  Align joints and footings with service lanes.
3. **Surface and light**  Use fine aggregate, darker seams and rougher traffic paths.
4. **In context**  Control shimmer where the rails recede.
5. **Change**  ~~Restore visible joints, roughness and wear under daylight.~~

### S040

**Dawn panorama** · [assets/textures/completion_dawn_panorama.png](../../current_dev/assets/textures/completion_dawn_panorama.png)

1. **Observation**  The observation window shows an almost solid brown wall.
2. **Structure**  Orient the dawn horizon through the curved observation port.
3. **Surface and light**  Retain a cool upper sky above a narrow amber cloud rim.
4. **In context**  Keep the sun visible without bleaching the promenade when the camera pans.
5. **Change**  ~~Show a layered sunlit horizon through the observation glass.~~

### S041

**Concourse tiles** · [assets/textures/completion_deck_pbr.png](../../current_dev/assets/textures/completion_deck_pbr.png)

1. **Observation**  Highlights swallow nearby seams and make the surface look like flat white plastic.
2. **Structure**  Scale tiles to people and break up mirrored seams.
3. **Surface and light**  Give aggregate, seam edges and worn walking lanes distinct reflectance.
4. **In context**  Keep silhouettes grounded throughout the camera move.
5. **Change**  ~~Recover tile scale and subtle wear under direct light.~~

### S042

**Cinematic material response** · [shaders/completion_pbr.gdshader](../../current_dev/shaders/completion_pbr.gdshader)

1. **Observation**  Pale trim and metallic frames turn the same chalk white under direct light.
2. **Structure**  Derive different responses for deck, glazing, metal and lit inserts.
3. **Surface and light**  Compress highlights and balance metallic reflection with diffuse fill.
4. **In context**  Verify the same surfaces at entry, ascent and reunion in both renderers.
5. **Change**  ~~Separate surface finishes and preserve highlight detail in the cinematic sets.~~

### S043

**Blockade targeting rays** · [scripts/opening_stage.gd](../../current_dev/scripts/opening_stage.gd)

1. **Observation**  Two rigid red wires hang beside the ship and cross the jump gates.
2. **Structure**  Anchor each ray to the actual projecting assembly and terminate it in the corridor.
3. **Surface and light**  Keep a restrained amber core with a faint red fringe.
4. **In context**  Follow ship drift and hold the escorts clear.
5. **Change**  ~~Seat the alarm rays on the ship and fade them through the distant gate.~~

### S044

**Vanguard ascent** · [scripts/opening_stage.gd](../../current_dev/scripts/opening_stage.gd)

1. **Observation**  The escorts pass through the apparent engine wash and the cruiser flies broadside.
2. **Structure**  Place the wingmen behind and outboard in one climbing formation.
3. **Surface and light**  Shade the leading edge with high blue light and warm the lower panels.
4. **In context**  Align travel with the cruiser’s nose and keep all three ships in frame.
5. **Change**  ~~Reblock the ascent along the flight direction with sustained escort separation.~~

### S045

**High detail engine gas** · [shaders/engine_plume.gdshader](../../current_dev/shaders/engine_plume.gdshader)

1. **Observation**  Alternating white beads end in a broad, chopped cone.
2. **Structure**  Seat a thin core at each throat and lengthen the cooling gas progressively.
3. **Surface and light**  Grade the core into fading turbulent fringes.
4. **In context**  Drive flow from the scene clock and respect reduced effects.
5. **Change**  ~~Blend the shock cells into a tapering jet with a soft, variable boundary.~~

### S046

**Hydraulic fluid mask** · [assets/textures/hangar_oil_pool.png](../../current_dev/assets/textures/hangar_oil_pool.png)

1. **Observation**  The same rounded lobes repeat below unrelated service bays.
2. **Structure**  Break up the silhouette along seams and add a few scattered beads.
3. **Surface and light**  Keep the film dark in the middle with a narrow reflective rim.
4. **In context**  Vary each footprint while keeping its sources fixed.
5. **Change**  ~~Vary fluid edges and place smaller deposits around the leak.~~

### S047

**Fluid reflections and ripples** · [shaders/oil_slick.gdshader](../../current_dev/shaders/oil_slick.gdshader)

1. **Observation**  Strong rainbow bands are visible across the entire oil patch.
2. **Structure**  Limit interference to the thinning edge and let the lamp reflection dominate.
3. **Surface and light**  Keep the inner pool a darker, less colorful mirror of the overhead fixtures.
4. **In context**  Trigger a spreading ring where a drop hits and let it dissipate.
5. **Change**  ~~Restrain spectral color and match the reflections and ripples to the actual scene.~~

### S048

**Dripping service lines** · [scripts/station_hangar.gd](../../current_dev/scripts/station_hangar.gd)

1. **Observation**  Large identical drops fall through open space from fixed heights.
2. **Structure**  Route a line from the bay underside to each outlet.
3. **Surface and light**  Light a swelling bead at the lip before it falls.
4. **In context**  End the accelerated drop at the fluid and synchronize its ripple.
5. **Change**  ~~Give each leak a source, an accelerating fall and a synchronized impact.~~

### S049

**Repair crew on lifts** · [scripts/station_hangar.gd](../../current_dev/scripts/station_hangar.gd)

1. **Observation**  Boxy tool arms pivot above the lift and fail to follow the work surface.
2. **Structure**  Link shoulder, elbow and hand to the worker and seat both feet.
3. **Surface and light**  Add joint seals and dark hose loops to the bright casing.
4. **In context**  Inspect the hand and working tip throughout the lift cycle.
5. **Change**  ~~Integrate the moving arm with its body, tool and support deck.~~

### S050

**Crane observation camera** · [scripts/station_hangar.gd](../../current_dev/scripts/station_hangar.gd)

1. **Observation**  The load view sometimes shows only the player ship and floor.
2. **Structure**  Set an offset rig under the spreader with hoist hardware in the foreground.
3. **Surface and light**  Retain readable edges against the deck lights.
4. **In context**  Inspect the look limits and avoid clipping through the load.
5. **Change**  ~~Keep the traveling load framed at all hook heights without losing the runway.~~

### S051

**Convoy arrival** · [scripts/completion_stage.gd](../../current_dev/scripts/completion_stage.gd)

1. **Observation**  The player ship overlaps the flagship and the nearest transports crop against the frame.
2. **Structure**  Stagger six transports across the planetary limb and leave the hero a clear lane.
3. **Surface and light**  Reduce the white glow on engine faces and keep dark hull separation.
4. **In context**  Preserve the formation throughout both radio cues for any selected hull.
5. **Change**  ~~Separate hull silhouettes and reveal the convoy at orbital scale.~~

### S052

**Honor flyby** · [scripts/completion_stage.gd](../../current_dev/scripts/completion_stage.gd)

1. **Observation**  Ships overlap one another against a hangar interior in a shot labeled high orbit.
2. **Structure**  Stage a crossing formation outside the station with the terminal behind.
3. **Surface and light**  Light the near hulls against the dark orbital sky.
4. **In context**  Keep the overhead pass clear of the camera and outside station geometry.
5. **Change**  ~~Move the honor flight outside Astra and frame the passing formation.~~

### S053

**Reunion touchdown** · [scripts/completion_stage.gd](../../current_dev/scripts/completion_stage.gd)

1. **Observation**  One engine fills most of the frame and nearly meets the waiting crowd.
2. **Structure**  Land the ship on measured pads behind a protected pedestrian line.
3. **Surface and light**  Fade the underside into a growing shadow near contact.
4. **In context**  Test every playable hull and the skiff for crowd and floor clearance.
5. **Change**  ~~Show a complete supported landing with clear separation from the waiting party.~~

### S054

**Reunion greeter** · [scripts/completion_stage.gd](../../current_dev/scripts/completion_stage.gd)

1. **Observation**  The rigid arm and tool silhouette resemble a toy waving stick.
2. **Structure**  Articulate the wrist and hand from the existing shoulder socket.
3. **Surface and light**  Use dark flexible joints and muted service enamel.
4. **In context**  Time a brief greeting with the knocks and return to rest.
5. **Change**  ~~Animate a connected palm, forearm and shoulder from the actual socket.~~

### S055

**Concourse and promenade civilians** · [scripts/completion_stage.gd](../../current_dev/scripts/completion_stage.gd)

1. **Observation**  The passengers are upright cylinders with round heads.
2. **Structure**  Shape posed figures with articulated limbs, clothed torsos and varied stance.
3. **Surface and light**  Separate fabric folds, skin values and shoe contact shadows.
4. **In context**  Arrange families in small groups away from the landing zone and window mullions.
5. **Change**  ~~Replace the pegs with human silhouettes in varied clothes and poses.~~

### S056

**Promenade plantings** · [scripts/completion_stage.gd](../../current_dev/scripts/completion_stage.gd)

1. **Observation**  Yellow boxes and vertical green rods repeat on either side of the view.
2. **Structure**  Fit curved, clustered leaves to planted recesses at the window.
3. **Surface and light**  Use dark loam, shaded roots and backlit leaf tips.
4. **In context**  Keep the foliage clear of moving ships and people.
5. **Change**  ~~Grow tapered foliage from fitted planters with visible soil and leaf variation.~~

### S057

**Observation port** · [scripts/completion_stage.gd](../../current_dev/scripts/completion_stage.gd)

1. **Observation**  Open wire ribs leave the platform looking exposed to space.
2. **Structure**  Seal the curved frame with panes that follow every rib.
3. **Surface and light**  Show faint grazing reflections and small highlights at the seals.
4. **In context**  Keep the passing ships legible behind the glass.
5. **Change**  ~~Fit pressure glazing to the curved dome and retain a clear view of dawn.~~

### S058

**Promenade flypast** · [scripts/completion_stage.gd](../../current_dev/scripts/completion_stage.gd)

1. **Observation**  The parade glides sideways behind the central fixture and across repeated ribs.
2. **Structure**  Face the ships along their paths, staggering depth and height.
3. **Surface and light**  Keep reflected sunrise on the same side of each hull.
4. **In context**  Frame the leading ship between window posts for part of the pass.
5. **Change**  ~~Align the parade with the view and give the ships believable relative motion.~~

### S059

**Tour completion titles and captions** · [scripts/completion.gd](../../current_dev/scripts/completion.gd)

1. **Observation**  The large title crowds the highest ship and the black backing masks part of the planet.
2. **Structure**  Align the location and title with the established opening displays.
3. **Surface and light**  Limit backing to the text area with a short falloff.
4. **In context**  Check the longest subtitle page, skip control and completion transition.
5. **Change**  ~~Frame the ending titles and captions consistently with the opening and preserve the view.~~
