# HANDOFF: Cosmic Conflict — 2.0.0 working build

Current player references: [flight guide](FLIGHT_LAB.md) and [illustrated manual](Cosmic_Conflict_Player_Manual_v2.0.0.docx). The graphics presets now scale the 3D world separately from the HUD; G shows a timed bottom-left notice. Debug can replay startup. High adds meteor wakes, hangar work lights and reflections. The ship and crane motion checks are in `test_radar_rocks_hangar.gd`; use `test_opening.gd` and the native `test_planet_arrival_render.gd` for replay and warp. Performance measurements and their limitations are in [the roadmap](INVESTIGATION_AND_ROADMAP.md).

The remaining sections record earlier releases and are not publication claims for 2.0.0.

Read this document first when resuming work, alongside [`README.md`](../README.md), [`Docs/FLIGHT_LAB.md`](FLIGHT_LAB.md), [`Docs/ART_REVIEW.md`](ART_REVIEW.md), and [`Docs/INVESTIGATION_AND_ROADMAP.md`](INVESTIGATION_AND_ROADMAP.md).

All user-requested features and PR merges through `v1.0.25` (including merged **PR #39**: *Rework fleet, environments and effects for visual realism*) are **implemented, verified across all 35 automated build suites + native render suites + exported `--smoke-test` with 0 errors, packaged into `CosmicConflict-1.0.25-Setup.exe` and `CosmicConflict-1.0.25-Windows-x64.zip`, and published as `v1.0.25` (`Latest`) on GitHub Releases**.

---

## 0A. Summary of `v1.0.25` Deliveries (`PR #39` + Release Docs & Executables)

1. **658-Item Fleet, Environment & Effects Visual Realism Rework (`PR #39`, [`Docs/ART_REVIEW.md`](ART_REVIEW.md), [`Docs/art-review/sources.md`](art-review/sources.md), [`Docs/art-review/authoring.md`](art-review/authoring.md)):**
   - Reworked all `202` `.glb` assemblies, `47` runtime PNG textures, and `116` shaders & includes across five visual review rounds and 216 comparison sheets.
   - Joined load-bearing wing roots, engine saddles, cockpit interiors/glazing, weapon cowlings, and flush seated landing gear across all playable and NPC hulls.
   - Added directional terrain, street, and foliage shadow projection across all six surface routes; seamlessly joined the Cryo ridge and articulated the **Glacier Mauler**'s moving coat, paws, and muzzle.
   - Rebuilt weapon trails, impact lighting, damage states, serpent dual-eye lighting, and legible high-contrast MFD warning indicators; aligned Astra Hangar bridge crane hoist cable slots, winch carriages, scissor lifts, tracked crawlers, and service androids.
   - Rounded sealed campaign hull-damage totals to six decimal places (`7c7829d`) so fractional damage debriefs round-trip cleanly across retirement and repeat tours, and synchronized audio shutdown in native test fixtures.

---

## 0. Summary of `v1.0.24` Deliveries

1. **Hangar Crane Textures Fixed Solidly to Moving Cranes (`current_dev/scripts/surface_rig.gd`, `current_dev/scripts/station_hangar.gd`, `current_dev/shaders/scenery_hull.gdshader`, `tools/fleet/build_freecad_assets.py`):**
   - `SurfaceRig.model` now converts skinned rigid glTF assemblies (`cargo_gantry`, `field_rover`) into per-bone `BoneAttachment3D` unskinned child `MeshInstance3D` nodes transformed into bone-local rest space (`Rail`, `Carriage`, `Cable`, `Container`), preventing skeletal skinning from mutating `VERTEX` prior to `vertex()` and eliminating all triplanar texture swimming as cranes slide and hoist.
   - Replaced the untextured `GeometryBatch` bridge crane beams and loads with full FreeCAD 26.3 `.glb` models (`hangar_bridge_girder.glb` and `hangar_crane_payload.glb`) paired with `hangar_crane_trolley.glb` and dynamic 4-rope steel hoist cables, and gated combat blaster-crater overlays (`battle_scarred = false` in `scenery_hull.gdshader`) off indoor cranes and hangar equipment.
2. **High-Detail Ship Textures in High Graphics Mode (`tools/fleet/build_gimp3_textures.py`, `current_dev/assets/textures/hull_high_detail.png`, `current_dev/shaders/hull_finish.gdshaderinc`, `current_dev/shaders/completion_pbr.gdshader`, `current_dev/scripts/opening_stage.gd`, `tools/fleet/build_freecad_assets.py`):**
   - Authored a mipmapped `1024×1024` seamless GIMP 3.2.8 spacecraft hull detail map (`hull_high_detail.png`) packing staggered aerospace armor seams, inspection hatches, radiator louvers, subtle perimeter fasteners, per-plate Aztec satin-titanium reflectance, and pre-baked analytical tangent bevel slopes (`dH/du`, `dH/dv`).
   - Enabled High-Graphics (`graphics_tier > 1.5`) triplanar armor plating, ceramic TPS nose tile grids, sunlit plate-edge bevel glints, and 3D bevel normal perturbation on **both** pristine and weathered hulls in `hull_finish.gdshaderinc` and `completion_pbr.gdshader`.
   - Added longitudinal nacelle armor strakes, copper cryo-fuel lines, and ceramic saddle shields to FreeCAD `titan.glb`, and fixed mirrored-shape outward normal orientation in `build_freecad_assets.py` + `FRONT_FACING` normal handling in `cull_disabled` shaders.
3. **`2.0×` Hangar Scaling for Smaller Playable Ships (`current_dev/scripts/station_hangar.gd`, `current_dev/scripts/main.gd`):**
   - Updated `StationHangar.hangar_scale_for` so `Rook Scout` (`rook`), `Vector Hawk` (`hawk`), and `Rescue Skiff` (`emergency`) render at **`2.0×`** scale (`12.2 m` and `14.0 m` fighter spans) on the central hangar berth (`z = +4.0`), updated `[4] MY SHIP` camera framing in `main.gd`, and verified zero interference across all 5 playable hulls in the Hangar Motion Study (`test_radar_rocks_hangar.gd`).

---

## 1. Current Repository & Release State

- **Repository:** `https://github.com/BigSamYork/Cosmic-Conflict`
- **Local path:** `C:\temp\Cosmic_Conflict`
- **Current verified release:** `v1.0.25` (`Cosmic Conflict 1.0.25`, marked `Latest` on GitHub Releases)
  - `CosmicConflict-1.0.25-Setup.exe` (`171,245,308` bytes, SHA-256 `92F8DC226B95E65E5BFE7D64142CCB6F0BD69860B16EA98C41BAF1615ECB27B0`)
  - `CosmicConflict-1.0.25-Windows-x64.zip` (`186,606,552` bytes, SHA-256 `23CA5A922D1BF996BFF51DF2A4405DE7F0E27B4C268CA6C4F7C24A9979659510`)
  - `CosmicConflict-1.0.25-macOS-universal.zip` (`207,132,050` bytes, SHA-256 `ED73D68F6EF7912E953596021EDE177B9B58D073D17B38325194C8D26786B7C0`)
  - `CosmicConflict-1.0.25-Android-preview.apk` (`181,712,723` bytes, SHA-256 `33F7B9DED086A2D20CFB5082CAFB9043F6A0E76EAA968D913B06EE1800B94F09`)
- **Pinned toolchain on this PC:**
  - Godot 4.7.2-stable console binary: `C:\temp\Cosmic_Conflict\.tools\godot\Godot_v4.7.2-stable_win64_console.exe`
  - FreeCAD 26.3 Python CAD solid builder: `C:\Users\lakdu\AppData\Local\Programs\FreeCAD 26.3\bin\python.exe` (`tools/fleet/build_freecad_assets.py`)
  - GIMP 3.2.8 console: `C:\Users\lakdu\AppData\Local\Programs\GIMP 3\bin\gimp-console-3.2.exe` (`tools/fleet/build_gimp3_textures.py`)
  - Inno Setup 6.7.3 compiler: `C:\Users\lakdu\AppData\Local\Programs\Inno Setup 6\ISCC.exe`
  - **Blender is NOT installed** on this PC.
  - **`gh` CLI is NOT on `PATH`**; GitHub PRs and Releases use `git credential fill` + PowerShell `Invoke-RestMethod` against `https://api.github.com/repos/BigSamYork/Cosmic-Conflict/...` (authenticated as `BigSamYork`).

---

## 1A. Summary of `v1.0.23` Deliveries

1. **Photorealistic FreeCAD 26.3 + GIMP 3.2.8 Intro Sequence (`tools/fleet/build_freecad_assets.py`, `tools/fleet/build_gimp3_textures.py`, `current_dev/scripts/opening_stage.gd`, `current_dev/scripts/opening.gd`):**
   - Built 4 new FreeCAD 26.3 `.glb` models (`usv_aegis_colony_ship.glb`, `blockade_dreadnought.glb`, `orbital_jump_gate.glb`, and `astra_launch_catapult.glb`) and 3 new GIMP 3.2.8 textures (`intro_orbit_panorama.png`, `intro_ascent_panorama.png`, and `intro_apron_pbr.png`).
   - Upgraded `opening_stage.gd` & `opening.gd` to `TONE_MAPPER_ACES`, `RADIANCE_SIZE_256` PBR sky reflections, Schlick-GGX metallic specular (`completion_pbr.gdshader`) with zero hull blaster scars, `MSAA_4X` on `High`, three-quarter bow reveals, wet-reflective spaceport apron, 4-screen live Tactical Holo-Table, and high-altitude stratospheric ascent with volumetric quad-engine exhausts.
2. **Debug Menu (`` ` ``) All-Ships Selector & Completion Launcher (`current_dev/scripts/hud.gd`, `current_dev/scripts/main.gd`):**
   - Added buttons to immediately equip all 5 flyable hulls (`Rook Scout`, `Vector Hawk`, `Aegis Titan`, `Nova Bastion`, `Rescue Skiff`), unlock all ships to the hangar (`all_ships`), and launch the Ending Completion Sequence (`play_completion`).
3. **Hangar Traffic Persistence, Centered Platform Seating, Mouse-Wheel Zoom & `2×` Docking (`tools/fleet/build_astra_hangar_glb.py`, `astra_terminal.glb`, `station_hangar.gd`, `flight_director.gd`, `main.gd`):**
   - Rebuilt `astra_terminal.glb` so its 8 widened `29 m × 36 m` repair platforms and `19.5 m × 28.5 m` aft parking platforms align 1-to-1 with `StationHangar.REPAIR_SLIPS` (`plat_margin >= 4.18 m` on all sides, zero overhang).
   - Outbound takeoff ships enter off-screen from the enclosed aft hangar bay (`z = -152 m`), while inbound docking ships land on port pads (`z = 72, 134`) and remain permanently parked (`landed = true`) without disappearing.
   - Added mouse-wheel zoom (`18°–96°` FOV) in Hangar Observation Mode and doubled Astra Station docking duration (`8.0 s + 8.0 s = 16.0 s` total at `9.0 m/s` ring handoff speed).

---

## 1B. Summary of `v1.0.22` Deliveries

1. **FreeCAD 26.3 X-Wing Aegis Titan & Matching Octagonal Canopy (`tools/fleet/build_freecad_assets.py`, `build_cockpits_and_guns.py`, `render_cockpit_foredecks.gd`, `titan.glb`):** Rebuilt `Aegis Titan` (`19,430` tris, `10.28 m × 5.14 m × 8.56 m`) as an original Newtonian X-wing quad-nacelle heavy space superiority gunship inspired by hard-sci-fi quad-pod fighters, paired with a matching faceted multi-pane octagonal interior cockpit (`titan.png`) and baked 3D exterior foredeck (`foredecks/titan.png`).
2. **Clean Undamaged Fleet Option & Intro Sequence (`hull_finish.gdshaderinc`, `fleet_art.gd`, `opening_stage.gd`):** Encoded `pristine_hull` in `hull_detail_transform.w < 0.0` (consuming 0 extra GLES3 instance uniform slots) so all ships in the Intro Sequence, Completion Sequence, Market/Title showcase, berthed player hull, and ~50% of patrol/hangar ships render crisp and undamaged while battle-worn hulls and repair bays keep full grime & blaster scars.
3. **FreeCAD 26.3 Intro Command Cruiser (`intro_cruiser.glb`, `opening_stage.gd`):** Replaced the intro pilot ship in `departure` & `answer` with a `30 m`-span industrial modular Command Cruiser / Destroyer (`10,344` tris) featuring a recessed forward launch bay, CIC superstructure, spinal truss/radiators, point-defense turrets, and quad-bell fusion engines with volumetric glowing exhaust on `High`.
4. **High-Detail Hangar Machinery, 8 Repair Bays, `3×` Battleships, Oil Pools, Glowing Exhaust, Crane Load Cam & Motion Study (`station_hangar.gd`, `oil_slick.gdshader`, `engine_plume.gdshader`):**
   - Reduced repair ships to **8** (4 per side), upgraded arc-welding with HDR cores + parabolic golden slag showers, added FreeCAD `hangar_crane_trolley.glb`, `hangar_scissor_lift.glb`, `hangar_tracked_robot.glb`, and one articulated bipedal **`hangar_humanoid_bot.glb`** actively welding at Port Bay 3.
   - Scaled **Aegis Titan (`3.0×`, `30.8 m` span)** and **Nova Bastion (`3.2×`)** in the central hangar berth right between the repair slips.
   - Added GIMP 3.2.8 `hangar_oil_pool.png` + `oil_slick.gdshader` dripping iridescent floor oil pools and `engine_plume.gdshader` volumetric Mach-diamond departure exhausts on `High`, and mounted `[2] CRANE LOAD CAM` directly onto Crane 0's moving suspended payload.
   - **600-Frame Hangar Motion Study (`test_radar_rocks_hangar.gd`):** Verified zero collisions across a full 60 s cycle (`crane_gap = 34.93 m`, `hook_clr = 16.32 m`, `traffic_gap = 21.62–23.16 m`, `wingtip_gap = 8.08–13.45 m`, `robot_clr = 1.85 m`).
5. **Off-Screen Dogfight Spawns, Wide `1/3` Transparent Shields & 8-Variant Asteroids (`mission_world.gd`, `enemy_fighter.gd`, `enemy_shield.gdshader`, `asteroid_art.gd`):** All dogfight waves spawn strictly behind the camera plane (`rel.z > 0`); 5 of every 6 dogfight ships carry wide-standoff curved shields extending exact `1/3` (`33.3%`) around the bow (gossamer-transparent `alpha <= 0.34` on `High`); asteroid belts use 8 distinct rock shapes across radii from `2.3 m` to `26.0 m`.
6. **Photorealistic Happy-Ending Completion Sequence (`completion.tscn`, `completion.gd`, `completion_stage.gd`, `completion_pbr.gdshader`, `astra_promenade_dome.glb`):** Triggered automatically upon completing all 6 levels (and replayable via `REPLAY COMPLETION SEQUENCE`), staging 4 ACES-tonemapped shots (`armada`, `flyby`, `touchdown`, `promenade`) with GIMP 3.2.8 golden dawn sky reflections and FreeCAD architecture.

---

## 2. What Is Already Implemented & Verified in the Working Tree (`v1.0.21`)

### A. Three Graphics Detail Levels: `Low` (`0`), `Medium` (`1`, Default), and `High` (`2`)
- **Project & Core State (`current_dev/project.godot`, `current_dev/scripts/vector_art.gd`, `current_dev/scripts/main.gd`, `current_dev/scripts/opening.gd`):**
  - Added global shader uniform `graphics_tier = 1.0` (`0.0` = Low, `1.0` = Medium, `2.0` = High).
  - Added `graphics_quality` setting (`0` / `1` / `2`, default `1 = Medium`) persisted in `user://settings.cfg` and synced bidirectionally with `reduced_effects` (`Low` <-> `reduced_effects = true`; `Medium`/`High` <-> `reduced_effects = false`) so all legacy tests that toggle `settings["reduced_effects"]` continue to work identically.
- **Medium (`1` — Baseline Parity):**
  - Preserves exact prior visuals, `2x` MSAA, glow (`intensity 0.85`, `hdr_threshold 1.05`), 5 combat point lights, 28 hangar point lights, and exact `tools/benchmark-asteroid-art.gd` SHA-256 mesh hash parity.
- **Low (`0` — Optimized for Integrated / Lower-Performance Hardware):**
  - Viewport anti-aliasing disabled (`MSAA_DISABLED`, `SCREEN_SPACE_AA_DISABLED`) and post-process HDR glow disabled (`glow_enabled = false`).
  - Polygon counts cut across streamed terrain and space hazards:
    - Canyon / Cryo terrain (`vector_art.gd`): `9×13` grid (`192` faces/chunk vs. `768` Medium).
    - Thalassa storm ocean (`frontier_art.gd`): `48×12` grid (`1,152` faces/chunk vs. `4,608` Medium).
    - Kharon desert dunes (`frontier_art.gd`): `8×16` grid (`256` faces/chunk vs. `1,024` Medium).
    - Cratered asteroids (`asteroid_art.gd`, `asteroid.gd`): `14×28` UV grid (`728` faces vs. `3,024` Medium) with `50%` distant backdrop culling (`belt_backdrop.gd`).
  - Dynamic lighting & particle reductions: `0` dynamic combat flash `OmniLight3D`s (`combat_lighting.gd`), `7` essential hangar `OmniLight3D`s (`station_hangar.gd`), `0` weather particles (`surface_weather.gd`), `18` explosion plumes (`destruction_effect.gd`), `36` breakup shards (`breakup_effect.gd`), and single-tap hull/water/ground shader fast paths skipping secondary normal/scar lookups and deck reflections.
- **High (`2` — Designed for Dedicated GPUs with Abundant VRAM/RAM):**
  - `4x` MSAA (`Viewport.MSAA_4X`) + `SCREEN_SPACE_AA_FXAA` (automatically guarded off on `gl_compatibility` to avoid engine warnings), boosted HDR bloom (`glow_intensity = 1.26`, `glow_bloom = 0.13`, `glow_hdr_threshold = 0.90`).
  - High-polygon tessellation with live mid-flight chunk/target/asteroid rebuilding when toggled:
    - Canyon / Cryo terrain (`vector_art.gd`): `33×49` grid (`3,072` faces/chunk — 4× Medium, 16× Low).
    - Thalassa storm ocean (`frontier_art.gd`): `160×40` grid (`12,800` faces/chunk).
    - Kharon desert dunes (`frontier_art.gd`): `32×64` grid (`4,096` faces/chunk).
    - Cratered asteroids (`asteroid_art.gd`): `44×88` UV grid (`7,568` faces/rock).
  - High-end lighting & reflections:
    - Dual `DirectionalLight3D` key + rim lights (`high_sun_light`, `high_rim_light` with `SKY_MODE_LIGHT_ONLY`), extended `215–220 m` headlamp/muzzle spot range, up to `16` simultaneous dynamic combat `OmniLight3D`s (`CombatLighting.HIGH_LIMIT`), `44` Astra Hangar `OmniLight3D`s (including overhead crane spotlights and animated pulsing runway chase beacons), `260` weather particles, `110` explosion plumes, and `216` hull breakup fragments.
    - `current_dev/shaders/hull_finish.gdshaderinc`: Screen-space `dFdx`/`dFdy` 3D relief bump normals from blaster craters and brushed alloy grain, dual-lobe aerospace clearcoat + procedural sky/nebula reflections, dichroic gold-cyan canopy sheen, smoldering hot crater rims, Mach shock-diamond thruster plasma cones, and polished wet-floor reflections on the Astra Hangar deck.
    - `current_dev/shaders/storm_water_surface.gdshaderinc`: `280 m` screen-space structure reflection range (`24`-step SSR in `screen_reflection.gdshaderinc`), micro-capillary wave normals, choppy crest subsurface scattering, horizon Fresnel sheen, and crisp solar glitter.
    - `current_dev/shaders/ground_surface.gdshader` & `sky.gdshader`: Wet-ice/rain-slick Vespera neon grazing reflections, micro-mineral sparkle, and deep second-octave twinkling starfield.

### B. Curved 2/3-Surrounding Enemy Shields (`Medium` & `High`)
- **Files:** `current_dev/shaders/enemy_shield.gdshader` *(new)*, `current_dev/scripts/enemy_fighter.gd`.
- On **`Low`**, shielded heavy gunships retain a lightweight 16-segment flat directional shield cone/plate (`EnemyFighter._create_flat_shield`).
- On **`Medium`** and **`High`**, `EnemyFighter._create_curved_shield` fits a 3D ellipsoidal dome around the enemy ship's actual hull `AABB` (`_hull_shield_bounds()`), sweeping axially from the bow apex (`u = +1.0` at `-Z`) to `u = -1/3` aft (`+1/3` of the rear semi-axis) — covering **exact `66.7%` (`2/3`)** of the ship's axial length and ellipsoidal surface area (`1,024` triangles on `Medium`, `3,136` triangles on `High`), accented with curved vector meridian/rim ribs.
- `enemy_shield.gdshader` renders translucent cyan Fresnel energy with a bright 2/3 aft emitter boundary ring and hit-flash pulse; **`High`** adds an animated hexagonal plasma lattice, traveling harmonic wave ripples, and chromatic violet-cyan Fresnel sheen.

### C. Keyboard Shortcuts & Pause / Title Graphics Selector
- **Files:** `current_dev/scripts/main.gd`, `current_dev/scripts/hud.gd`.
- Added input actions & live hotkeys (active anywhere outside text-entry `NAMED_GAMES`):
  - **`G`**: Cycle graphics detail (`Low -> Medium -> High -> Low`) with HUD banner confirmation.
  - **`[`** / **`]`**: Step graphics detail down or up (`Low` <-> `Medium` <-> `High`).
- Added `GraphicsQualitySelector` (`Graphics [G]: Low / Medium / High` `OptionButton`) on both the **Pause** and **Title** screens (`FlightHUD._add_settings`), placed inline on the same horizontal row as `Flight response` so Pause and Title menus remain compact and pass all `1920×1080` viewport enclosure assertions.

### D. Ground-Up Single-Screen Overhaul of `Astra Market` + Docked `Stats` Screen
- **File:** `current_dev/scripts/hud.gd` (`show_market`, `show_station_stats`, `_build_station_header`, `_build_ship_preview_card`).
- Replaced the old narrow scrolling store (`EquipmentScroll` removed) with a full-width `1832 px` docked console (`x = 44, y = 128`) that fits **completely inside `1920×1080` with zero scrollbars**:
  - **Top Station Command Bar:** Arrival/sector status, `FIRST RESCUE / +200 CR` badge (preserving `test_secondary_systems.gd` contract), Lark arrival dispatch, wallet credits + tour world counter, and prominent docked navigation buttons: **`ASTRA MARKET`**, **`STATS`**, **`HANGAR`**, **`SECTOR MAP / DEPART`**, **`SAVE / LOAD`**, and **`TITLE`**.
  - **Left Column (`ON BOARD & CURRENT SHIP`):** Lit 3D `SubViewport` preview of your equipped hull & weapon cowlings (or `CLAIM FREE RESCUE SKIFF` button when stranded), hull/shield/handling/ordnance/flare vitals, active Secondary Weapon `OptionButton` (kept as the **first** `OptionButton` in `hud.menu` for `test_secondary_systems.gd`), and a complete slot-by-slot equipped & parked-fleet manifest.
  - **Right Area (`MarketCatalogGrid`):** Categorized **4×4 single-screen grid** showing **all 16 purchasable ships, battleships, primaries, ordnance launchers, defenses, utilities, and reloads simultaneously**, preserving every custom `MarketIcon` and item description with clear `ON BOARD`, `ON BOARD / MAX LEVEL`, `IN HANGAR / SWITCH FREE`, `BAY FULL`, and `BUY / X CR` buttons + purchase count badges.
- **Docked `Stats` Screen (`show_station_stats`):**
  - Three-column `1920×1080` dossier displaying:
    1. **How You Are Doing (Live Tour Standing):** Scaled `CampaignMedal` (`campaign_medal.gd`), projected rank & medal, total rating (`0–1000`), points needed for next rank, 4 visual progress bars (`Marksmanship /300`, `Combat Score /300`, `Survival & Hull Integrity /250`, `Best Combat Streak /150`), and dynamic **Flight Computer Lark Performance Assessment** coaching.
    2. **Last Sortie & Six-Sector Evacuation Log:** Last sortie shots/hits/accuracy/streak + status cards and `SectorIcon`s for all 6 sectors (`✓ EVACUATED` + convoy route vs. `BLOCKADED / PENDING`).
    3. **Mission Telemetry Ledger (`This Tour` vs. `Career`):** 20 tracked combat, objective, salvage, hazard, and credit metrics side by side.

### E. Docked `Hangar` Button & Live Hangar Activity (Cranes, Robots, Drones & Ship Traffic)
- **Files:** `current_dev/scripts/hud.gd` (`show_station_hangar`), `current_dev/scripts/station_hangar.gd`, `current_dev/scripts/main.gd`.
- Clicking **`HANGAR`** while docked:
  - Moves **all station navigation buttons** (`ASTRA MARKET`, `STATS`, `HANGAR`, `SECTOR MAP / DEPART`, `SAVE / LOAD`, `TITLE` + wallet badge) into a compact **upper-right bar** (`pos (932, 16), size (964, 87)` at `1920×1080`) with a second compact row of 4 camera presets (`[1] OVERVIEW`, `[2] CRANES & ROBOTS`, `[3] FLIGHT TRAFFIC`, `[4] MY SHIP`) + mouse-drag and `WASD`/Arrow panning.
  - Hides `$CockpitArtworkLayer` while observing the hangar (automatically restored when returning to `ASTRA MARKET`, `STATS`, `TITLE`, or launching).
  - Animates a living orbital hangar in `StationHangar`:
    - **3 cross-concourse `82 m` overhead traveling bridge cranes** (`_build_bridge_cranes`) rolling fore/aft with traversing yellow hoist trolleys and suspended starship engine/armor payloads, alongside the 6 animated wall cargo gantries.
    - **10 tracked articulated repair robots** + **10 hovering quad-thruster diagnostic/welding drones** (`_build_repair_crew`) patrolling the 10 battle-damaged hulls on repair cradles, swiveling turrets, articulating welding booms, shooting arc-weld sparks, and projecting green hull-scan beams.
    - **4 autonomous allied starships** (`_build_flight_traffic` / `_advance_traffic`) continuously spooling up, lifting off from the central illuminated runway (`y = -20.2`), retracting landing gear, blasting out the `384 m` hangar portal into space, and banking in from space to flare and touch down on the deck—plus the player's own equipped starship berthed at `(0, -20.2, -32)`.

### F. Automated Tests & Visual Captures Already Verified
- Created [`current_dev/tests/test_graphics_shields_store.gd`](../current_dev/tests/test_graphics_shields_store.gd) (31 assertions covering Low/Medium/High polygon counts, hotkeys, MSAA/glow/light scaling, Low flat shield vs. Medium/High exact `66.7%` curved 2/3 shield, Pause selector 1080p fit, single-screen 16-card Astra Market 1080p fit, Stats screen, and Hangar upper-right nav + moving cranes/robots/drones/traffic) and wired it into `tools/build.ps1`.
- Updated `current_dev/tests/test_secondary_render.gd` and `current_dev/tests/test_countermeasure_render.gd` from the retired `EquipmentScroll` check to `MarketCatalogGrid == 16` + full `1920×1080` viewport enclosure.
- Verified passing with **0 errors / 0 failures**:
  - `test_graphics_shields_store.gd` (both `--headless` and native OpenGL `--rendering-method gl_compatibility --rendering-driver opengl3`)
  - `test_campaign.gd`, `test_secondary_systems.gd`, `test_radar_rocks_hangar.gd`, `tools/benchmark-asteroid-art.gd` (headless)
  - `test_secondary_render.gd`, `test_countermeasure_render.gd`, `test_primary_render.gd`, `test_detail_render.gd` (native OpenGL)
- Visually inspected rendered `1920×1080` PNGs (`01_thalassa_low_flat_shield.png` through `09_hangar_flight_deck_traffic.png`).

---

## 3. Exact Step-by-Step Plan to Finish & Publish `v1.0.21` Next Session

When the user returns and is ready to finish/release `v1.0.21`, execute these steps in order:

### Step 1 — Verify Working Tree & Run the Full 34-Suite Build + Installer (`v1.0.21`)
Run the full automated validation and Windows installer build (takes ~3–5 minutes; runs story-audio check, Godot asset import, all 34 headless test suites + `--editor-exit-test`, exports `CosmicConflict.exe`, compiles `CosmicConflict-1.0.21-Setup.exe` with Inno Setup 6, and packages `CosmicConflict-1.0.21-Windows-x64.zip`):

```powershell
Set-Location C:\temp\Cosmic_Conflict
& .\tools\build.ps1 -Version 1.0.21
```

Confirm:
- Exit code `0`, with zero `SCRIPT ERROR:` or `ERROR:` lines.
- Artifacts exist and are non-empty under `C:\temp\Cosmic_Conflict\release\1.0.21\`:
  - `CosmicConflict-1.0.21-Setup.exe`
  - `CosmicConflict-1.0.21-Windows-x64.zip`
  - `Windows\CosmicConflict.exe` and `Windows\CosmicConflict.pck`

### Step 2 — Update Remaining Release Documentation for `v1.0.21` (if publishing)
`README.md` and `Docs/FLIGHT_LAB.md` are already updated for `v1.0.21`. Before opening the release PR, do a quick sync pass on:
1. `Docs/Cosmic_Conflict_Development_Outline.md`, `Docs/INVESTIGATION_AND_ROADMAP.md`, and `Docs/RELEASE_1.0.0_HANDOFF.md` — add a concise `v1.0.21` section documenting the 3-level graphics system (`Low`/`Medium`/`High`), curved 2/3 enemy shields, `G`/`[`/`]` + Pause graphics selector, single-screen Astra Market, docked `Stats` dossier, and docked `Hangar` live observation mode.
2. `Docs/Cosmic_Conflict_Player_Manual_v1.0.0.docx` and `Docs/Cosmos_Conflict__Game_Design_&_AI_Development_Outline.docx` — update version/feature summary paragraphs via Python `zipfile` + `xml.etree.ElementTree` (preserving existing Word styles/relationships) and re-run `.\tools\build.ps1 -Version 1.0.21` if bundled docs changed so the `.zip` and `Setup.exe` carry the latest manual.

### Step 3 — Create Feature Branch, Commit, Push, Open PR, and Merge on GitHub
> **CRITICAL:** Do **NOT** `git add -A` blindly! Leave the two pre-existing untracked local files (`CosmicConflict-1.0.7-Setup.exe` and `Docs/Continued work on CC.docx`) unstaged and untouched.

1. Create branch off `main`:
   ```powershell
   Set-Location C:\temp\Cosmic_Conflict
   git checkout -b feat/v1-0-21-graphics-shields-market-hangar
   ```
2. Stage only the `v1.0.21` code, shader, test, build, and doc files:
   ```powershell
   git add README.md Docs/ tools/build.ps1 current_dev/project.godot current_dev/scripts/ current_dev/shaders/ current_dev/tests/
   git reset HEAD "Docs/Continued work on CC.docx" 2>$null
   git status -s
   ```
3. Commit (including the required `Co-authored-by` trailer) and push to `origin`.
4. Check for any open PRs on `https://api.github.com/repos/BigSamYork/Cosmic-Conflict/pulls?state=open`, open the `v1.0.21` PR via REST API using credentials from `git credential fill`, merge it into `main`, and pull `main` locally (`git checkout main; git pull --ff-only`).

### Step 4 — Publish `Cosmic Conflict 1.0.21` (`Latest`) on GitHub Releases
Using the `BigSamYork` token from `git credential fill`:
1. `POST https://api.github.com/repos/BigSamYork/Cosmic-Conflict/releases` with `tag_name = "v1.0.21"`, `target_commitish = "main"`, `name = "Cosmic Conflict 1.0.21"`, `make_latest = "true"`, and detailed release notes covering:
   - 3-tier Graphics Detail (`Low` / `Medium` / `High`) + `G`, `[`, `]` & Pause/Title controls
   - Curved 2/3-surrounding 3D enemy shields on `Medium` and `High`
   - Ground-up single-screen `Astra Market` (all 16 items + 3D ship preview + On-Board manifest, zero scrolling)
   - New docked `Stats` screen (projected medal/rank, 4 rating pillars, Lark coaching, 6-sector evacuation log, Tour vs. Career ledger)
   - New docked `Hangar` observation mode (upper-right nav bar, 4 camera presets, moving overhead bridge cranes, repair robots & drones, and launching/docking starship traffic)
2. Upload both `CosmicConflict-1.0.21-Setup.exe` and `CosmicConflict-1.0.21-Windows-x64.zip` to the release's `upload_url`, and verify HTTP `200` + non-zero asset sizes on `/releases/latest`.

---

## 4. Modified & Added Files Summary (27 Tracked + 4 New Files)

| File | Role in `v1.0.21` |
| --- | --- |
| `current_dev/project.godot` | Adds global shader parameter `graphics_tier = 1.0`. |
| `current_dev/shaders/enemy_shield.gdshader` *(new)* | Curved 2/3 enemy shield spatial shader (Fresnel dome, aft rim, hit flash, High hex plasma lattice). |
| `current_dev/scripts/enemy_fighter.gd` | Hull-fitted `2/3` ellipsoidal curved shield (`Medium` `16×32`, `High` `28×56`) + `Low` flat shield + live tier refresh. |
| `current_dev/scripts/vector_art.gd` | `graphics_quality` (`0`/`1`/`2`), `graphics_tier` uniform sync, line halo scaling, 3-tier canyon/ice tessellation (`9×13` / `17×25` / `33×49`). |
| `current_dev/scripts/frontier_art.gd` | 3-tier Thalassa ocean (`48×12` / `96×24` / `160×40`) and Kharon dune (`8×16` / `16×32` / `32×64`) tessellation. |
| `current_dev/scripts/asteroid_art.gd`, `asteroid.gd`, `belt_backdrop.gd` | 3-tier cratered asteroid tessellation (`14×28` / `28×56` / `44×88`), live `Asteroid.refresh_quality()`, and `Low` 50% backdrop rock culling. |
| `current_dev/scripts/combat_lighting.gd`, `surface_weather.gd`, `destruction_effect.gd`, `breakup_effect.gd` | Scales combat point lights (`0` / `5` / `16`), weather particles (`0` / `116` / `260`), explosion plumes (`18` / `55` / `110`), and breakup shards (`36` / `96` / `216`). |
| `current_dev/shaders/hull_finish.gdshaderinc`, `storm_water_surface.gdshaderinc`, `ground_surface.gdshader`, `sky.gdshader` | `Low` single-tap fast paths and `High` 3D crater bump normals, aerospace clearcoat/sky reflections, `280 m` ocean SSR, wet-surface sheen, and deep starfield. |
| `current_dev/scripts/station_hangar.gd` | Scales hangar point lights (`7` / `28` / `44`), adds 3 traveling `82 m` overhead bridge cranes, 10 articulated repair robots, 10 hovering scan/weld drones, player docked hull berth, and 4 launching/docking runway traffic ships. |
| `current_dev/scripts/hud.gd`, `campaign_medal.gd` | Pause/Title `GraphicsQualitySelector`, single-screen 4×4 `Astra Market`, docked `Stats` screen, docked `Hangar` upper-right nav bar + 4 camera presets, proportional `MarketIcon` / `SectorIcon` / `CampaignMedal` scaling. |
| `current_dev/scripts/main.gd`, `opening.gd` | `graphics_quality` persistence & `reduced_effects` sync, MSAA/FXAA/glow/sun+rim light switching, `G`/`[`/`]` hotkeys, live ground-chunk rebuild, and Hangar observation camera presets & mouse/keyboard panning. |
| `current_dev/tests/test_graphics_shields_store.gd` *(new)*, `test_secondary_render.gd`, `test_countermeasure_render.gd`, `tools/build.ps1` | Automated headless + native OpenGL verification of all `v1.0.21` features; added to `build.ps1` test runner. |
| `README.md`, `Docs/FLIGHT_LAB.md`, `Docs/HANDOFF.md` *(new)* | Updated player & developer documentation and this session handoff plan. |

---

## 5. Critical Invariants & Gotchas (Do Not Break)

1. **Never call `RenderingServer.global_shader_parameter_get(...)` at runtime:** Under `gl_compatibility` (OpenGL 3), Godot logs `ERROR: Parameter "p_name" not supported...`, and `tools/build.ps1` fails on any output matching `SCRIPT ERROR:|^ERROR:`. Always read `VectorArt.graphics_quality` or `StationHangar.graphics_quality` in GDScript.
2. **Guard `Viewport.screen_space_aa` on `gl_compatibility`:** Only set `vp.screen_space_aa` when `RenderingServer.get_current_rendering_method() != "gl_compatibility"` (already done in `main.gd:2658`).
3. **Strict GDScript type inference:** Godot 4 fails script compilation if `:=` is used with untyped Dictionary/Variant expressions (e.g., `dict[key]` where `dict` is untyped `const Dictionary`). Always write explicit types (`var x: String = ...`, `var y: float = ...`).
4. **Preserve UI test contracts in `hud.gd`:**
   - On `Astra Market`, the Secondary Weapon `OptionButton` (`_add_secondary_selector`) **must remain the first `OptionButton`** inside `hud.menu`, and `"FIRST RESCUE / +%d CR"` must appear in a `Label` when `state.debrief.get("rescue", 0) > 0` (`test_secondary_systems.gd`).
   - `hud.mode` stays `"market"` across `station_tab` values `"market"`, `"stats"`, and `"hangar"` (`test_campaign.gd`).
   - Pause, Title, Market, Stats, and Hangar menus must all satisfy `viewport.get_visible_rect().encloses(hud.menu.get_global_rect())` at `1920×1080`.
5. **Preserve `Medium` (`graphics_quality == 1`) geometry & shader parity:** `tools/benchmark-asteroid-art.gd` checks exact vertex/line SHA-256 hashes on default settings; keep `Medium` asteroid rings/sectors at `28×56` (`14×28` distant).
6. **Leave untracked user files alone:** `C:\temp\Cosmic_Conflict\CosmicConflict-1.0.7-Setup.exe` and `C:\temp\Cosmic_Conflict\Docs\Continued work on CC.docx` belong to the user—do not stage, commit, modify, or delete them.
