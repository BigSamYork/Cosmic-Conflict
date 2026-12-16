# Combat and damage effects

[Back to the checklist](../ART_REVIEW.md#combat-and-damage-effects) · 89 / 89 completed

Fire, warnings, shields, impacts, structural breakup and individual encounter patterns.

**Starting frames**

[01 Flight](views/before-effects-01-flight.jpg) · [02 Electric](views/before-effects-02-electric.jpg) · [03 Ordnance](views/before-effects-03-ordnance.jpg) · [06 Boss A](views/before-effects-06-boss-a.jpg) · [07 Boss B](views/before-effects-07-boss-b.jpg) · [08 Field](views/before-effects-08-field.jpg) · [09 Spray](views/before-effects-09-spray.jpg) · [10 Breach](views/before-effects-10-breach.jpg) · [11 Blast](views/before-effects-11-blast.jpg) · [12 Loss](views/before-effects-12-loss.jpg) · [14 Profiles](views/before-effects-14-profiles.jpg) · [19 Active](views/before-effects-19-active.jpg) · [20 Active](views/before-effects-20-active.jpg) · [21 Active](views/before-effects-21-active.jpg) · [22 Collapse](views/before-effects-22-collapse.jpg) · [Axis Center](views/before-effects-axis-center.jpg) · [Axis Edge](views/before-effects-axis-edge.jpg) · [V123 Supp Shield 0](views/before-effects-v123-supp-shield-0.jpg) · [V123 Supp Shield 1](views/before-effects-v123-supp-shield-1.jpg)

**Revised frames**

[Charge](views/after-effects-charge.jpg) · [Contact](views/after-effects-contact.jpg) · [Ejection](views/after-effects-ejection.jpg) · [Serpent](views/after-effects-serpent.jpg) · [Shields](views/after-effects-shields.jpg) · [Sightline](views/after-effects-sightline.jpg)

## Implementation and checks

- The escape study starts with two in-game views and follows the Hawk on a neutral background. The 110-frame sequence per renderer covers five hulls, both effect settings and eleven times through the loss of the ship.
- [Expansion](../../current_dev/tests/test_expansion.gd) checks the contact between engine, fire and light, the message changes and the recovery sequence. [Debris fade](../../current_dev/tests/test_debris_fade_render.gd) checks fragment depth, surface contact, source colors and fading.
- Compatibility and Mobile also ran the combat effects and optics checks. The emitter settings now travel with their own materials to avoid exhausting the per-instance uniform buffer when several effects overlap.
- A motion check caught a gap between the Coronal Pincer glow and its mount. [Three checks](../../current_dev/tests/test_boss_weapons.gd) reproduced the gap before the correction. The contact is now continuous from charge to release while the gameplay path remains unchanged.
- E019 is visible against the bright Xylo sky on both renderers. The [cockpit check](../../current_dev/tests/test_burrow_serpent.gd) hides each channel separately. In the 640 × 360 comparison frames the weaker channel rose from 17 to 38 distinct red pixels on Compatibility and from 25 to 28 on Mobile. The endpoints and attack timing are unchanged.

## Five rounds

### E001

**Twin pulse fire** · [scripts/main.gd](../../current_dev/scripts/main.gd)

1. **Observation**  Two thin amber wires look painted across the windshield.
2. **Structure**  Seat tapered flashes on both forward apertures and soften the convergence point.
3. **Surface and light**  Add a warm white inner filament with a weaker amber feather.
4. **In context**  Keep both muzzle paths clear at point blank and visible against bright terrain.
5. **Change**  ~~Render two warm, tapered muzzle filaments and check convergence from each cockpit.~~

### E002

**Quad plasma bolts** · [scripts/plasma_bolt.gd](../../current_dev/scripts/plasma_bolt.gd)

1. **Observation**  The four bolts look like straight bars clipped square at both ends.
2. **Structure**  Give each a compact head and a tapering trail behind its actual position.
3. **Surface and light**  Use a bright yellow head cooling to copper at the trailing edge.
4. **In context**  Resolve all four converging filaments without overexposing the shared endpoint at every quality setting.
5. **Change**  ~~Round the four hot bolt heads and test their copper tails against bright skies.~~

### E003

**Tachyon stream** · [shaders/tachyon_beam.gdshader](../../current_dev/shaders/tachyon_beam.gdshader)

1. **Observation**  All four beams have the same rigid width and brilliant chalk center.
2. **Structure**  Keep each convergent axis visible through a softer scattering envelope.
3. **Surface and light**  Concentrate cyan-white energy in the center with faint blue dispersion.
4. **In context**  Fade the overlap gently while retaining a visibly brighter beam than either lower tier.
5. **Change**  ~~Add a blue scattering skirt and verify brightness and width at both effects settings.~~

### E004

**Local light from player fire** · [scripts/main.gd](../../current_dev/scripts/main.gd)

1. **Observation**  Warm shots cast blue light and cold shots cast amber light.
2. **Structure**  Pair the projected flash with the visible primary emitter color.
3. **Surface and light**  Match nearby surfaces to warm pulse, golden plasma and ice-blue tachyon light.
4. **In context**  Let nearby reflected light decay within the existing pulse and respect the reduced light budget.
5. **Change**  ~~Match the three muzzle light colors to their shots and confirm reduced mode stays dark.~~

### E005

**Enemy fighter laser** · [scripts/main.gd](../../current_dev/scripts/main.gd)

1. **Observation**  A straight pink stripe starts beyond the ship and ends abruptly.
2. **Structure**  Extend the visible origin to the nose and fade the ionized path.
3. **Surface and light**  Give the hostile red filament a restrained pale core and absorbent edges.
4. **In context**  Hold the red path at range and fade any section approaching the canopy.
5. **Change**  ~~Anchor a red, soft-edged filament to the nose and test head-on fade.~~

### E006

**Launch, deflection and intercept flashes** · [scripts/main.gd](../../current_dev/scripts/main.gd)

1. **Observation**  The same rigid twelve-spoke sun symbol hangs motionless at every event.
2. **Structure**  Replace spokes with a short directional puff and an expanding energy core.
3. **Surface and light**  Show brief hot sparks cooling through orange into transparent ash.
4. **In context**  Expand briefly away from contact and fade before the next pooled event.
5. **Change**  ~~Replace the radial spokes with a fading flash and irregular ejecta aligned to the event.~~

### E007

**Exhaust and missile wake** · [shaders/engine_wake.gdshader](../../current_dev/shaders/engine_wake.gdshader)

1. **Observation**  Fifteen obvious pearls of light detach from every exhaust.
2. **Structure**  Overlap the stream along its axis with denser emission at the nozzle.
3. **Surface and light**  Layer a compact white throat over cooler transparent turbulence.
4. **In context**  Flow rearward with flight age and suppress the entire wake under reduced effects.
5. **Change**  ~~Blend the plume samples into one tapered, flowing wake and verify reduced mode.~~

### E008

**Concussion torpedo exhaust** · [scripts/player_torpedo.gd](../../current_dev/scripts/player_torpedo.gd)

1. **Observation**  The cyan tail overtakes the casing when seen from aft.
2. **Structure**  Limit the bright core to the jet and taper its expansion.
3. **Surface and light**  Keep the light cyan sheath brightest at the nozzle.
4. **In context**  Attach the jet to the nozzle through turns with a short startup ramp.
5. **Change**  ~~Fit the cyan core to the exhaust aperture and check side and rear views.~~

### E009

**Swarm rocket exhaust** · [scripts/player_torpedo.gd](../../current_dev/scripts/player_torpedo.gd)

1. **Observation**  The smaller rockets inherit a full-size plume that hides each body.
2. **Structure**  Derive plume scale and offset from the reduced hull.
3. **Surface and light**  Give the three jets separate short amber gradients with subdued aft glare.
4. **In context**  Keep all three miniature wakes separate through steering and close crossings.
5. **Change**  ~~Scale the three amber jets with their smaller hulls and check steering clearance.~~

### E010

**Hostile missile exhaust** · [scripts/enemy_missile.gd](../../current_dev/scripts/enemy_missile.gd)

1. **Observation**  The warm wake has the same evenly spaced beads as friendly shots.
2. **Structure**  Give the hostile jet a concentrated amber throat and turbulent falloff.
3. **Surface and light**  Balance warm thermal scatter against the red navigation tint.
4. **In context**  Keep the incoming red silhouette legible against the jet from both ends.
5. **Change**  ~~Add a short hot throat and a cooler turbulent tail behind the hostile casing.~~

### E011

**Frost missile vapor** · [scripts/enemy_missile.gd](../../current_dev/scripts/enemy_missile.gd)

1. **Observation**  Pale blue orbs look like a recolored standard exhaust.
2. **Structure**  Condense the cold stream into a widening translucent veil.
3. **Surface and light**  Break pale frost into blue-white streaks with a soft translucent tail.
4. **In context**  Break up and dissipate the plume as it expands behind the turning missile.
5. **Change**  ~~Render a fading condensation plume and verify the frost silhouette during turns.~~

### E012

**Spore missile trail** · [scripts/enemy_missile.gd](../../current_dev/scripts/enemy_missile.gd)

1. **Observation**  The living round emits the same hot engine flame as machinery.
2. **Structure**  Shed a fine, uneven secretion trail from its rear membrane.
3. **Surface and light**  Use muted, wet green particulate scatter without incandescent white beads.
4. **In context**  Let droplets separate smoothly in flight without resembling additional incoming spores.
5. **Change**  ~~Replace the jet with a fine, irregular green secretion trail attached to the membrane.~~

### E013

**EMP nova** · [scripts/emp_pulse.gd](../../current_dev/scripts/emp_pulse.gd)

1. **Observation**  Three precise orbital circles turn into a huge cyan crosshair.
2. **Structure**  Model a thin expanding disturbance with a broken luminous edge.
3. **Surface and light**  Catch blue-white light in irregular filaments along the spherical wavefront.
4. **In context**  Keep the growing front legible while it crosses the camera without blocking threats.
5. **Change**  ~~Render a broken spherical wavefront and verify cockpit visibility throughout the 220 metre expansion.~~

### E014

**Chaff and flares** · [scripts/flare_cloud.gd](../../current_dev/scripts/flare_cloud.gd)

1. **Observation**  Floating plus signs travel in mirrored lines and stay rigid.
2. **Structure**  Eject distinct glowing heads with trailing embers and slight ballistic separation.
3. **Surface and light**  Give each ember a white ignition point, gold tail and smoke falloff.
4. **In context**  Stagger brightness across diverging paths and extinguish by the existing 2.2 second cutoff.
5. **Change**  ~~Replace crosses with bright cooling embers and stagger their curved outward travel.~~

### E015

**Volatile asteroid fuse** · [scripts/volatile_blast.gd](../../current_dev/scripts/volatile_blast.gd)

1. **Observation**  A small pink and blue double circle floats over the asteroid.
2. **Structure**  Concentrate an unstable glow around the detonation center during the fuse.
3. **Surface and light**  Build a violet precursor glow with a thin cyan leakage rim.
4. **In context**  Concentrate intensity during the 0.65 second fuse without implying an early detonation.
5. **Change**  ~~Replace both circles with an intensifying violet flare and retain the exact fuse.~~

### E016

**Volatile chain detonation** · [scripts/volatile_blast.gd](../../current_dev/scripts/volatile_blast.gd)

1. **Observation**  Two polygonal hoops expand like a diagram then vanish.
2. **Structure**  Turn the rim into a dispersed, expanding mineral pressure front.
3. **Surface and light**  Layer uneven, fading cool dust behind a brighter fragmented front.
4. **In context**  Disperse over the existing 28 metre chain radius without enlarging the pilot damage zone.
5. **Change**  ~~Disperse a broken, dusty shock front and verify chain timing and final fade.~~

### E017

**Thermal sweep warning** · [scripts/thermal_sweep.gd](../../current_dev/scripts/thermal_sweep.gd)

1. **Observation**  Disconnected amber dashes blink out across the threatened corridor.
2. **Structure**  Emit a faint scanning fan with persistent edges from the thermal lens.
3. **Surface and light**  Blend low-intensity warm scatter into the three targeting lanes.
4. **In context**  Sustain all three lanes for 1.6 seconds with a softer crest before discharge.
5. **Change**  ~~Project three tapered preview lanes from the lens and remove them at ignition.~~

### E018

**Thermal sweep discharge** · [scripts/thermal_sweep.gd](../../current_dev/scripts/thermal_sweep.gd)

1. **Observation**  Three red and amber rails fuse into a flat bar.
2. **Structure**  Spread incandescence around a single core threaded through the emitter.
3. **Surface and light**  Carry a pale hot stripe inside the red thermal haze.
4. **In context**  Preserve the three second arc and fade the volume around the pilot.
5. **Change**  ~~Replace three rails with one thermal channel and inspect head-on clipping across the arc.~~

### E019

**Twin serpent eye beams** · [shaders/burrow_eye_beam.gdshader](../../current_dev/shaders/burrow_eye_beam.gdshader)

1. **Observation**  The two red rods have hard cylindrical sides and blunt caps.
2. **Structure**  Reduce visible tube edges with an optically dense center and soft corona.
3. **Surface and light**  Let a crimson envelope attenuate quickly outside the near-white center.
4. **In context**  Keep the two eye paths distinguishable at emergence and through their close pass.
5. **Change**  ~~Soften and taper both eye discharges while retaining their original endpoints.~~

### E020

**Ground battery warning** · [scripts/ground_turret.gd](../../current_dev/scripts/ground_turret.gd)

1. **Observation**  A small red box gets buried inside the rotating gun head.
2. **Structure**  Illuminate the actual paired bores through the existing warning window.
3. **Surface and light**  Let a restrained red-amber glow build inside both ports.
4. **In context**  Track both moving ports and extinguish at launch, disable or destruction.
5. **Change**  ~~Attach two ramping amber lights at the battery ports and check alignment throughout rotation.~~

### E021

**Ground spitter warning** · [scripts/ground_turret.gd](../../current_dev/scripts/ground_turret.gd)

1. **Observation**  No clear warning appears through the surface of the organic head.
2. **Structure**  Infuse the two visible openings with a growing acid glow.
3. **Surface and light**  Use yellow-green translucent gland glow against the dark inner tissue.
4. **In context**  Keep the organic warning attached while the head turns and stop it on stun.
5. **Change**  ~~Seat two acid glows inside the spitter openings and test the full warning cycle.~~

### E022

**Boss launcher warning** · [scripts/boss_turret.gd](../../current_dev/scripts/boss_turret.gd)

1. **Observation**  Six orange disks drift meters away from the launcher as they expand.
2. **Structure**  Keep the assembly at unit scale and ramp brightness at each port.
3. **Surface and light**  Ramp lens color from red to hot amber within each socket.
4. **In context**  Hold all six lights fixed through peak intensity and reset immediately on launch.
5. **Change**  ~~Hold the six-lens assembly at unit scale and drive its warning through emission.~~

### E023

**Boss spitter warning** · [scripts/boss_turret.gd](../../current_dev/scripts/boss_turret.gd)

1. **Observation**  Wireframe green globes grow well beyond both organic tubes.
2. **Structure**  Embed luminous gland surfaces inside the paired tips and fix their positions.
3. **Surface and light**  Darken the wet outer tissue around a soft acidic core.
4. **In context**  Pulse inside the sockets and extinguish cleanly on stun, launch or destruction.
5. **Change**  ~~Replace expanding globes with fixed, illuminated tissue inside both openings and inspect at maximum charge.~~

### E024

**Boss charge and target lanes** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  The tiny dotted ring hides in the emitter and identical dashes resemble road markings.
2. **Structure**  Anchor the charge to the active socket and diffuse the projected lanes.
3. **Surface and light**  Ramp the source against subdued moving guide light without obscuring targets.
4. **In context**  Keep all projected lanes legible through the countdown and remove them on the firing frame.
5. **Change**  ~~Anchor the luminous charge and animate faint approach guides that disappear exactly on release.~~

### E025

**Wide shield plate** · [scripts/enemy_fighter.gd](../../current_dev/scripts/enemy_fighter.gd)

1. **Observation**  A solid blue polygon dwarfs the smaller escort and hangs far in front.
2. **Structure**  Feather concentric vertex opacity across a smooth shallow plate inside the new bounds.
3. **Surface and light**  Use a faint transparent center with a soft perimeter of scattered blue light.
4. **In context**  Preserve the new flat shield standoff and avoid hiding escorts against bright terrain.
5. **Change**  ~~Feather the new plate and verify both hull sizes at low quality.~~

### E026

**Forward third shield** · [scripts/enemy_fighter.gd](../../current_dev/scripts/enemy_fighter.gd)

1. **Observation**  Bright radial spokes run from a pointed apex to an opaque cyan border.
2. **Structure**  Remove hard spokes and follow the new forward third with corrected surface normals.
3. **Surface and light**  Grade grazing light along the transparent dome and soften its open edge.
4. **In context**  Preserve the forward third coverage and new standoff while the craft banks.
5. **Change**  ~~Correct ellipsoid normals and replace the wire spokes with an illuminated, transparent rim.~~

### E027

**Escort lattice** · [shaders/enemy_shield.gdshader](../../current_dev/shaders/enemy_shield.gdshader)

1. **Observation**  The oversized honeycomb pinches into a bright star directly ahead of the cockpit.
2. **Structure**  Filter cells in transverse space and reveal detail only where the field is stressed.
3. **Surface and light**  Reduce cell contrast and retain thin glints near stressed areas.
4. **In context**  Filter the lattice by projected size and verify readability against bright skies.
5. **Change**  ~~Filter the high-quality lattice away from the bow singularity and check both hulls.~~

### E028

**Escort shield deflection** · [shaders/enemy_shield.gdshader](../../current_dev/shaders/enemy_shield.gdshader)

1. **Observation**  The entire forward dome turns milky white and hides the ship on impact.
2. **Structure**  Project the incoming contact onto the front and send a local ripple outward.
3. **Surface and light**  Light the contact point and a fading outward ripple without bleaching the entire shield.
4. **In context**  Keep the response within the current flash window and retain visibility across quality tiers.
5. **Change**  ~~Localize each shield strike and compare exposure at neutral and peak impact.~~

### E029

**Vespera cloak** · [shaders/stealth_surface.gdshader](../../current_dev/shaders/stealth_surface.gdshader)

1. **Observation**  Overlapping translucent engines and hull surfaces form a flat teal ghost.
2. **Structure**  Break up the wash with edge shimmer following the hull curvature.
3. **Surface and light**  Attenuate internal surfaces and pick out broken glancing highlights.
4. **In context**  Keep silhouettes broken at range and readable close up without an opaque pop.
5. **Change**  ~~Replace the flat tint with fragmented edge shimmer and inspect overlapping surfaces.~~

### E030

**Cloak collapse** · [shaders/stealth_surface.gdshader](../../current_dev/shaders/stealth_surface.gdshader)

1. **Observation**  A broad dark stripe precedes a sudden pink hull reveal.
2. **Structure**  Draw a narrow, unstable collapse front that hands off to the hull discharge.
3. **Surface and light**  Mix a cool rim into a brief warm failure seam.
4. **In context**  Carry the dissolve into the existing reveal flash without delaying targeting.
5. **Change**  ~~Move a narrow failure seam across the shell and verify reveal timing.~~

### E031

**Nearby impact flash** · [scripts/combat_lighting.gd](../../current_dev/scripts/combat_lighting.gd)

1. **Observation**  Flash illumination blends into already bright hull finishes.
2. **Structure**  Concentrate reflected light near contact and cool the flash as it decays.
3. **Surface and light**  Give the bright contact a softer, cooler decay across nearby surfaces.
4. **In context**  Constrain the flash to the current light pool and falloff window.
5. **Change**  ~~Add temperature decay to pooled flashes and verify all three light budgets.~~

### E032

**Hull and drydock impact scars** · [shaders/impact_scar.gdshader](../../current_dev/shaders/impact_scar.gdshader)

1. **Observation**  Wide fiery zigzags cover whole cabins and repeat on hangar craft.
2. **Structure**  Center the torn edge on each strike and confine spall to the local surface.
3. **Surface and light**  Break the soot lip into dull steel edges with isolated hot embers.
4. **In context**  Anchor scars during motion and repair while limiting overlap from repeated hits.
5. **Change**  ~~Constrain soot and torn edges around the impact and verify hangar repair removal.~~

### E033

**Living impact wound** · [shaders/impact_scar.gdshader](../../current_dev/shaders/impact_scar.gdshader)

1. **Observation**  A broad red circular stamp reaches into unrelated legs and plates.
2. **Structure**  Reduce the wound footprint and draw finer gravity-driven rivulets.
3. **Surface and light**  Use a dark central tear with subtle wet glints along tension edges.
4. **In context**  Keep surface drips grounded and suppress the downward pull on orbital wounds.
5. **Change**  ~~Localize tissue tears and compare gravity-driven streaks against suspended orbital wounds.~~

### E034

**Metal impact spray** · [shaders/impact_spray.gdshader](../../current_dev/shaders/impact_spray.gdshader)

1. **Observation**  Flat orange diamonds scatter out of beige dust.
2. **Structure**  Send short hot streaks along the ejection velocity with cooler metal flakes.
3. **Surface and light**  Separate hot decaying fragments from a cooler gray vapor cloud.
4. **In context**  Decelerate the spray and cool the brightest fragments first across quality tiers.
5. **Change**  ~~Shape sparks around their flight vectors and break up the cooler vapor.~~

### E035

**Stone chip spray** · [shaders/impact_spray.gdshader](../../current_dev/shaders/impact_spray.gdshader)

1. **Observation**  The chips use the same diamond cutouts as hull fragments.
2. **Structure**  Break up the outline of rotating grit and roll dust away from the strike.
3. **Surface and light**  Vary mineral albedo by facet and shade the recessed dust side.
4. **In context**  Roll fragments independently while dust expands, then fade the entire group.
5. **Change**  ~~Replace diamonds with angular mineral chips and mottled, rolling dust.~~

### E036

**Tissue impact spray** · [shaders/impact_spray.gdshader](../../current_dev/shaders/impact_spray.gdshader)

1. **Observation**  Equal-sized glossy drops appear together in a dense bunch.
2. **Structure**  Stretch the first jet along impact pressure and taper secondary droplets.
3. **Surface and light**  Use blood absorption in thick beads and finer translucent vapor at the edges.
4. **In context**  Shed small drops early and slow the suspended mist before it disappears.
5. **Change**  ~~Launch narrow pressure jets into scattered droplets and verify a clean fade.~~

### E037

**Fluid bead and mist shading** · [shaders/blood.gdshaderinc](../../current_dev/shaders/blood.gdshaderinc)

1. **Observation**  Every drop has an identical teardrop silhouette and a fixed bright glint.
2. **Structure**  Vary asymmetry, absorption and fractured mist coverage with particle phase.
3. **Surface and light**  Feather mist into fine strands and vary wet highlights by droplet thickness.
4. **In context**  Smooth the transition from dense drops to mist without popping near the camera.
5. **Change**  ~~Vary droplet profile, wet highlights and mist breakup over each particle’s lifetime.~~

### E038

**Damaged subsystem venting** · [shaders/boss_breach.gdshader](../../current_dev/shaders/boss_breach.gdshader)

1. **Observation**  The glowing point often hides inside intact mechanical modules.
2. **Structure**  Start the vent on exposed casing and let gas escape outward before rising.
3. **Surface and light**  Glint at the opening and cool the escaping gas along the plume.
4. **In context**  Track moving hardpoints through damage and dim the smaller leak on destruction.
5. **Change**  ~~Place the glowing vent at the visible casing and taper its escaping gas.~~

### E039

**Destroyed subsystem smoke** · [shaders/boss_breach.gdshader](../../current_dev/shaders/boss_breach.gdshader)

1. **Observation**  The surviving mount has a small, nearly invisible smudge.
2. **Structure**  Use broader curling smoke tied to the exposed surface as the wreck moves.
3. **Surface and light**  Retain embers close to torn armor under cooler smoke billows.
4. **In context**  Keep the vent attached after detachment and disperse outward in orbit.
5. **Change**  ~~Enlarge the trailing smoke at the attached breach and check rolling wrecks in both environments.~~

### E040

**Broken sacs and exposed heart** · [shaders/boss_breach.gdshader](../../current_dev/shaders/boss_breach.gdshader)

1. **Observation**  Large isolated red beads hang between the organ and hull.
2. **Structure**  Eject narrow connected spurts at the pressure source before separating them into drops.
3. **Surface and light**  Tie wet highlights to extruded liquid and dim thin detached spray.
4. **In context**  Maintain a persistent source while the boss moves and avoid covering the exposed target.
5. **Change**  ~~Join the first fluid jet to the opening and verify detached droplets thin downstream.~~

### E041

**Xylo organ rupture** · [shaders/blood_rupture.gdshader](../../current_dev/shaders/blood_rupture.gdshader)

1. **Observation**  The rupture looks like a tidy flower of identical drops.
2. **Structure**  Start irregular spray fans at the wound with more varied fragment sizes.
3. **Surface and light**  Let absorbing droplets and feathered mist share the local pressure pulse.
4. **In context**  Expand fast from the opened organ and leave the vulnerable tissue legible.
5. **Change**  ~~Emit an uneven, fast spray from the rupture and preserve the exposed silhouette.~~

### E042

**Xylo body rupture** · [shaders/blood_rupture.gdshader](../../current_dev/shaders/blood_rupture.gdshader)

1. **Observation**  A second cloud grows from the same single point as the first burst.
2. **Structure**  Separate the delayed pressure release into nearby staggered tears.
3. **Surface and light**  Light distant mist more softly than the early dense jets.
4. **In context**  Stagger the larger pressure release and clear all mist before encounter cleanup.
5. **Change**  ~~Offset later spray origins and compare early and late organic destruction frames.~~

### E043

**Blast flash and fireball** · [shaders/blast_cloud.gdshader](../../current_dev/shaders/blast_cloud.gdshader)

1. **Observation**  A single soft yellow blob stays intact for too long.
2. **Structure**  Form multiple uneven burning pockets around the actual failure point.
3. **Surface and light**  Progress from a pale flash through orange combustion into opaque soot.
4. **In context**  Peak at ignition and leave space for the silhouette as the fire cools.
5. **Change**  ~~Break the fireball into uneven cooling pockets and check the initial flash at both budgets.~~

### E044

**Blast smoke** · [shaders/blast_cloud.gdshader](../../current_dev/shaders/blast_cloud.gdshader)

1. **Observation**  Every cloud rises and spreads in the same direction, including in orbit.
2. **Structure**  Separate atmospheric buoyancy from a dispersing orbital plume.
3. **Surface and light**  Modulate density with irregular, self-shadowed lobes that dissipate in thinner air.
4. **In context**  Let smoke rise on the surface and diffuse radially in vacuum before fading.
5. **Change**  ~~Separate atmospheric lift from orbital expansion and vary the density of smoke lobes.~~

### E045

**Incandescent debris** · [shaders/blast_cloud.gdshader](../../current_dev/shaders/blast_cloud.gdshader)

1. **Observation**  Yellow darts fan out toward one side at nearly identical sizes.
2. **Structure**  Distribute sparks independently from smoke with velocity-aligned tails and cooling tips.
3. **Surface and light**  Draw narrow white tips with amber, then darkening trails.
4. **In context**  Vary speed independently from emission direction and fade fast sparks first.
5. **Change**  ~~Decouple direction from particle type and check that cooling streaks scatter across the full blast.~~

### E046

**Single impact chip** · [scripts/breakup_effect.gd](../../current_dev/scripts/breakup_effect.gd)

1. **Observation**  A tiny hollow triangle breaks away even from dense metal.
2. **Structure**  Keep the source fragment and let a folded edge catch the light.
3. **Surface and light**  Show painted faces meeting a subdued, torn metal edge.
4. **In context**  Preserve one chip per light impact and the existing source color.
5. **Change**  ~~Give the retained triangle a folded torn edge and verify one chip per impact.~~

### E047

**Hull breakup and tower debris** · [scripts/breakup_effect.gd](../../current_dev/scripts/breakup_effect.gd)

1. **Observation**  A loose spray of outlined paper triangles dissolves instead of tumbling chunks.
2. **Structure**  Give source-colored fragments thickness, edge shading and varied spin axes.
3. **Surface and light**  Preserve original pigments and lower the glow on exposed edges.
4. **In context**  Keep fragment budgets fixed, vary angular speed by size and preserve opacity decay.
5. **Change**  ~~Extrude source triangles into tumbling fragments and verify color, count and opacity decay.~~

### E048

**Player engine breach** · [scripts/player_destruction.gd](../../current_dev/scripts/player_destruction.gd)

1. **Observation**  The isolated flame erupts off one wing with no light on adjacent hull sections.
2. **Structure**  Seat the burst on rendered aft plating and let it light the failing ship.
3. **Surface and light**  Reflect the warm flare off nearby panels before they separate.
4. **In context**  Follow the rolling ship through the breach at 0.35 seconds until the main fracture.
5. **Change**  ~~Attach fire and local light to aft plating and inspect the drifting wreck before breakup.~~

### E049

**Player reactor breakup** · [scripts/player_destruction.gd](../../current_dev/scripts/player_destruction.gd)

1. **Observation**  Large panels fly apart with pristine finishes and identical linear drift.
2. **Structure**  Blacken newly exposed cuts and vary tumble by the size of each piece.
3. **Surface and light**  Expose a narrow scorched rim around the retained hull finish.
4. **In context**  Retain the 1.85 second break, panel count and reduced-effects fragment budget.
5. **Change**  ~~Darken fracture edges and vary panel tumble while preserving the existing sequence.~~

### E050

**Reactor shock ring** · [shaders/reactor_shock.gdshader](../../current_dev/shaders/reactor_shock.gdshader)

1. **Observation**  A nearly perfect flat gold hoop expands across the escape camera.
2. **Structure**  Break the sharp line into a broad disturbed sheath and trailing ripples.
3. **Surface and light**  Diffuse an amber shock front into blue-gray disturbed vapor.
4. **In context**  Expand once, fade before the cut and keep the ring hidden under reduced effects.
5. **Change**  ~~Replace the gold hoop with a diffuse expanding wave and check reduced mode.~~

### E051

**Siege Shells** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  An orange faceted ball floats inside detached circular trim.
2. **Structure**  Launch successive dense slag cores trailing ablated material.
3. **Surface and light**  Show dark crust split by orange heat fissures and bright forward rims.
4. **In context**  Separate the three arrivals by the existing 0.23 second intervals and cool each tail.
5. **Change**  ~~Render three sequential, crusted slag bodies with cooling fissures and inspect their stagger.~~

### E052

**Furnace Rake** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  Three diverging orange rails obscure the target during the sweep.
2. **Structure**  Bind a single tapered heating channel to the moving emitter.
3. **Surface and light**  Use a white spine diffusing outward through turbulent amber haze.
4. **In context**  Track the full lateral sweep and fade near the pilot without masking cover.
5. **Change**  ~~Sweep one amber heat channel and verify the firing path respects cover.~~

### E053

**Incendiary Cluster** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  Five outlined balls form a static plus sign.
2. **Structure**  Stagger the apparent burn phases within the radial group.
3. **Surface and light**  Separate each core with a short sunlit tail and hotter fissures.
4. **In context**  Spread five distinct hot bodies out of one flash without obscuring the central lane.
5. **Change**  ~~Vary incandescent cracks across the five live cores and compare each visible path.~~

### E054

**Solar Lance** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  A direct hit fills the windshield with dark polygonal wedges.
2. **Structure**  Use a transparent shaft and draw the source separately at head-on angles.
3. **Surface and light**  Shape a hot center with rapid camera-proximity fade and pale solar glare.
4. **In context**  Retain the source when aimed at the cockpit and stop the shaft at cover.
5. **Change**  ~~Fade the near solar shaft and verify an unobstructed cockpit directly under the lance.~~

### E055

**Plasma Broadside** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  Three identical brown circles flatten into a row of coins.
2. **Structure**  Give the broadside progressively heated, streaming wakes.
3. **Surface and light**  Use a molten center with cooling orange filaments around each shot.
4. **In context**  Resolve all three lateral paths at launch and fade only the hot wake near impact.
5. **Change**  ~~Give the three plasma bodies heated filaments that taper immediately behind them.~~

### E056

**Coronal Pincer** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  Opaque beam faces and rail lines overlap across the hull.
2. **Structure**  Separate two coherent energy cores through their crossing paths.
3. **Surface and light**  Reduce near-camera opacity and leave a diffuse corona on each arm.
4. **In context**  Keep both rays visible through convergence and avoid additive wash at the crossing.
5. **Change**  ~~Blend two soft solar channels and inspect the crossing for opaque cockpit wedges.~~

### E057

**Ice Shards** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  The three ice pieces look like marked paper diamonds.
2. **Structure**  Fracture each body into irregular tapered planes without detached rings.
3. **Surface and light**  Combine cool transmission with glints along fresh edges.
4. **In context**  Keep the shards separate across all three lanes even against pale ice.
5. **Change**  ~~Create three asymmetric ice shards with chipped reflective edges and no floating rings.~~

### E058

**Bore Spiral** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  The spinning outlines fail to show the direction of the spiral.
2. **Structure**  Orient broken ice along the actual curved path with trailing vapor.
3. **Surface and light**  Raise transmitted blue light at edges and darken the denser axis.
4. **In context**  Rotate along the curved path as the three shots tighten near the pilot.
5. **Change**  ~~Turn the faceted shards and cold wakes along the sampled spiral tangent.~~

### E059

**Glacial Lance** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  An opaque tube blocks the entire scene on axis.
2. **Structure**  Keep only the illuminated core and a soft cold scattering volume.
3. **Surface and light**  Fade the near section and retain the distant glacial emitter.
4. **In context**  Preserve a bright source through head-on approach without whiteout on pale ground.
5. **Change**  ~~Render a blue-white scattering channel and check the glacial source through a direct encounter.~~

### E060

**Frost Torpedoes** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  The same flat cyan shard repeats at each launch delay.
2. **Structure**  Give the staggered ice masses a longer frozen profile.
3. **Surface and light**  Vary the frost cover and trail vapor along each tapered aft surface.
4. **In context**  Keep each delayed shot visible as its predecessor approaches the cockpit.
5. **Change**  ~~Elongate the three staggered ice bodies and verify their separate vapor wakes.~~

### E061

**Crystal Pincer** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  Two flat white beams stretch over the carrier.
2. **Structure**  Narrow the active columns around their paired tracked axes.
3. **Surface and light**  Blend pale centers into cool edges with short refractive highlights.
4. **In context**  Maintain two distinct axes and soften the intersection through the full crossing.
5. **Change**  ~~Soften both icy beams and inspect their crossing from the pilot’s position.~~

### E062

**Shard Bloom** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  Five stamped cyan crystals and their wire circles hide the boss.
2. **Structure**  Scatter uneven frozen fragments around the expanding pattern.
3. **Surface and light**  Give each facet a distinct glint with a faint mist tail.
4. **In context**  Separate five glints quickly at launch and keep cold tails clear of the center.
5. **Change**  ~~Scatter broken ice facets across all five trajectories and vary the trailing glints.~~

### E063

**Prism Lance** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  Large violet triangles replace the view during a direct hit.
2. **Structure**  Confine the visible ray to a slender channel with a bright source.
3. **Surface and light**  Taper sapphire and violet edge dispersion before reaching the camera.
4. **In context**  Retain the emitter through direct approach and avoid opaque clipping on nearby glass.
5. **Change**  ~~Feather a violet spectral fringe and verify no opaque wedge appears head-on.~~

### E064

**Prism Scissors** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  The twin blades separate into ruler-straight purple bands.
2. **Structure**  Maintain intersecting cores with narrow optical fringes.
3. **Surface and light**  Keep the crossing translucent enough to see the radar source.
4. **In context**  Keep both violet arms readable at the crossing and stop each one at cover.
5. **Change**  ~~Cross two partially transparent violet channels and test each beam against cover.~~

### E065

**Defense Grid Sweep** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  Opaque and transparent purple rails give conflicting positions.
2. **Structure**  Follow the moving emitter with one coherent plasma filament.
3. **Surface and light**  Shift the violet fringe along a white center instead of drawing rails.
4. **In context**  Follow the moving source smoothly while sweeping across the camera and skyline.
5. **Change**  ~~Project a single violet sweep and check source tracking through the whole pass.~~

### E066

**Ambush Fan** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  Flat purple copies of Cryo shards share circular outlines.
2. **Structure**  Launch three polished, elongated prisms with beveled noses.
3. **Surface and light**  Differentiate dark mirrored faces from violet refractive seams.
4. **In context**  Separate the three reflections early without hiding incoming bodies against neon scenery.
5. **Change**  ~~Bevel the three prism noses and check readable reflections against city lights.~~

### E067

**Phase Rake** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  A broad purple wedge masks the distant orbital radar.
2. **Structure**  Let a fine beam sweep under a wider translucent phase fringe.
3. **Surface and light**  Fade the fringe by view angle and attenuate it near the cockpit.
4. **In context**  Fade the near section continuously as the beam sweeps across the canopy.
5. **Change**  ~~Move a soft interference fringe with the rake and inspect near-camera fade.~~

### E068

**Phantom Spiral** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  Purple crystal tips rotate independently from their helical travel.
2. **Structure**  Aim each prism along the local trajectory tangent.
3. **Surface and light**  Catch alternating violet edge glints against almost black glass.
4. **In context**  Align each prism with the helical path while preserving convergence and cover hits.
5. **Change**  ~~Rotate dark refractive bodies along the sampled spiral and verify close convergence.~~

### E069

**Acid Spit** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  Tiny green ovals resemble polished seeds without liquid movement.
2. **Structure**  Pull viscous material behind each staggered shot.
3. **Surface and light**  Give the trailing film a wet highlight and darker absorbing center.
4. **In context**  Keep the delayed droplets distinguishable against foliage and end their trails at impact.
5. **Change**  ~~Shape three staggered, glossy droplets with a stretched green tail and check impact cleanup.~~

### E070

**Spore Bloom** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  Identical striped pods disappear into the creature silhouette.
2. **Structure**  Shed fine droplets outward from the moving group.
3. **Surface and light**  Backlight each membrane edge with restrained yellow-green secretion.
4. **In context**  Spread five individual membranes without veiling the central incoming spore.
5. **Change**  ~~Expose translucent membrane rims and short secretion trails on all five spores.~~

### E071

**Venom Spray** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  Three hard seed shapes fan out with no visible spray.
2. **Structure**  Thread a narrow fluid streak behind each separated pod.
3. **Surface and light**  Vary transmission through thin green mist and denser membranes.
4. **In context**  Keep three green shots separate across the fan and end mist before contact.
5. **Change**  ~~Add narrow translucent streaks behind the three green pods and check fan separation.~~

### E072

**Brood Spiral** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  The rotating pods point away from their orbital arc.
2. **Structure**  Align each spore and trailing secretion with the spiral tangent.
3. **Surface and light**  Taper translucent streaks away from wet reflective heads.
4. **In context**  Follow the tightening curve without twisting the tails across the other paths.
5. **Change**  ~~Orient the three wet bodies and secretion trails along the actual spiral tangent.~~

### E073

**Spine Volley** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  The broadside repeats blunt oval seeds with toy-like stripes.
2. **Structure**  Elongate the attacking spines and seat each trail at its root.
3. **Surface and light**  Catch side light on the spines against a darker fluid tail.
4. **In context**  Align all three spines with their trajectories and prevent excessive trail overlap.
5. **Change**  ~~Taper all three spines and attach dark trails at their roots.~~

### E074

**Brood Eruption** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  Five uniformly lit pods separate with no visual residue.
2. **Structure**  Carry a brief membrane trail outward from the sac release.
3. **Surface and light**  Mix thin translucent strands with darker flecks behind the pods.
4. **In context**  Let the initial cloud separate into five readable bodies before they approach.
5. **Change**  ~~Stream thin, broken secretion trails behind five divergent bodies and preserve the center lane.~~

### E075

**Pressure Fan** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  Blue polygon spheres resemble recolored Ignis rounds.
2. **Structure**  Enclose dense cores in rounded, fluid envelopes.
3. **Surface and light**  Catch broken white specular highlights on a cyan edge.
4. **In context**  Resolve three translucent caps against the ocean from launch through close approach.
5. **Change**  ~~Build three rounded pressure caps with broken cyan highlights and check ocean contrast.~~

### E076

**Tidal Rake** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  Multiple cyan stripes wash across the walker.
2. **Structure**  Unify the active sweep around one turbulent forward path.
3. **Surface and light**  Use soft aqua scattering around a narrow bright filament.
4. **In context**  Keep one bright axis across the lateral sweep and fade near the cockpit.
5. **Change**  ~~Render one coherent aqua filament and verify smooth near-camera attenuation.~~

### E077

**Depth Charges** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  Rigid blue polyhedra descend in evenly spaced steps.
2. **Structure**  Stretch a dense rounded body behind each blunt pressure cap.
3. **Surface and light**  Darken the center under a bright wet rim and faint aerated trail.
4. **In context**  Maintain staggered arrival timing and avoid overlapping the preceding fluid wake.
5. **Change**  ~~Wrap each delayed dark core in a wet pressure rim and fading aerated wake.~~

### E078

**Arc Pincer** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  Two beams fan into oversized white wedges at the cockpit.
2. **Structure**  Confine both arcs to their actual sweeping paths.
3. **Surface and light**  Wrap a wavering electrical sheath around the blue discharge cores.
4. **In context**  Track two distinct axes past one another without obscuring the safe edges.
5. **Change**  ~~Cross two narrow electric sheaths and inspect visibility at their brightest intersection.~~

### E079

**Lightning Lance** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  A dark triangle fan hides the entire Ark during a direct strike.
2. **Structure**  Resolve the turbine flash and the bolt as separate luminous features.
3. **Surface and light**  Fade the bolt near the viewer and retain a sharp electric core.
4. **In context**  Preserve a legible distant source when the central bolt crosses the camera.
5. **Change**  ~~Separate the turbine flare from the soft electric shaft and inspect head-on clipping.~~

### E080

**Ion Cyclone** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  Blue wire-banded orbs rotate like identical decorations.
2. **Structure**  Seat elongated ion wakes on the helical path tangent.
3. **Surface and light**  Build a cool inner glow behind a brighter rippled leading edge.
4. **In context**  Keep the three wakes aligned as they close in and spread apart.
5. **Change**  ~~Align rippled leading edges and blue tails with the turning flight path.~~

### E081

**Solar Rake** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  A bright yellow ribbon spreads into three straight rails.
2. **Structure**  Sweep one focused light column with narrow thermal scatter.
3. **Surface and light**  Keep a nearly white center and sparse gold fringe against dusty skies.
4. **In context**  Fade the near field during the full lateral crossing against bright terrain.
5. **Change**  ~~Taper the gold channel and check the camera stays clear across the entire sweep.~~

### E082

**Focusing Lenses** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  Parallel gold bands merge and hide both focusing points.
2. **Structure**  Join each lens source to one converging ray.
3. **Surface and light**  Keep the two centers distinct under an attenuated warm halo.
4. **In context**  Keep the two beams legible at convergence and avoid a solid yellow flash.
5. **Change**  ~~Attenuate paired gold rays at the crossing and test independent cover clipping.~~

### E083

**Sunburst** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  Five hollow cages fan out from the center.
2. **Structure**  Replace cages with solid tapered dense bodies and short trails.
3. **Surface and light**  Use dark metal sides with gold reflections and heated noses.
4. **In context**  Fan the five silhouettes outward while maintaining their existing radial spacing.
5. **Change**  ~~Replace all five wire cages with tapered, hot-nosed metal bodies and short wakes.~~

### E084

**Mass Driver** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  A wire tube with a floating ring has no visible mass.
2. **Structure**  Shape each staggered projectile as a solid, stepped metal dart.
3. **Surface and light**  Distinguish the hot leading shoulder from recessed, darker surfaces.
4. **In context**  Preserve the timed spacing of three rounds and remove spent trails on contact.
5. **Change**  ~~Shape the three staggered rounds as stepped, solid metal darts with glowing shoulders.~~

### E085

**Magazine Broadside** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  The gold wire outlines flatten into repeated wheel shapes.
2. **Structure**  Give each outgoing round a dense, contoured shoulder and taper.
3. **Surface and light**  Highlight the circumferential shoulder without outlining the entire body.
4. **In context**  Read all three dark bodies against space from launch through close broadside.
5. **Change**  ~~Use three solid rounds with contoured shoulders and compare both side lanes.~~

### E086

**Obelisk Lance** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  Golden wedges fill the canopy when struck directly.
2. **Structure**  Use a narrow radiant path and retain the emitter on axis.
3. **Surface and light**  Feather the shaft near the pilot and hold amber around the origin.
4. **In context**  Keep the golden source visible on axis without a near-plane wedge.
5. **Change**  ~~Feather the golden shaft near the pilot and verify the obelisk remains visible.~~

### E087

**Emergency Discharge** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  The emergency salvo repeats the same five outlined rounds.
2. **Structure**  Drive the burst from the exposed core with sector-specific solid bodies.
3. **Surface and light**  Boost the initial core flare and decay into the usual sector colors.
4. **In context**  Use the existing five lanes and avoid a new flash obscuring the charge deadline.
5. **Change**  ~~Add a brief core flare before five sector-specific bodies split into their original paths.~~

### E088

**Cardiac Rupture** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  Five intact spores emerge without a visible pressure release.
2. **Structure**  Emit the ordinary five paths through a brief visceral spray.
3. **Surface and light**  Replace space-fire colors with a wet, acidic glow during release.
4. **In context**  Keep the five organic trails separate while the exposed heart remains readable.
5. **Change**  ~~Give the exposed heart a wet pressure burst and verify all five organic paths.~~

### E089

**Blind Barrage** · [scripts/boss_attack.gd](../../current_dev/scripts/boss_attack.gd)

1. **Observation**  Both random-looking salvos still present identical clean dashes.
2. **Structure**  Preserve the unguided lane while showing uneven emitter intensity.
3. **Surface and light**  Dim the charge rhythm and retain each sector's legible payload.
4. **In context**  Maintain fixed unguided lanes and the longer countdown through both alternating patterns.
5. **Change**  ~~Vary source intensity while retaining the original blind lanes and both attack timings.~~
