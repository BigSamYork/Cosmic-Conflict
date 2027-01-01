# Stage Two development notes

For a first run, see [Your first flight](FLIGHT_LAB.md#your-first-flight).
These notes cover the simulation, save compatibility, character work and
repeatable checks. The route test below contains campaign spoilers.

## World generation

[StarAtlas](../current_dev/scripts/star_atlas.gd) addresses 4,096 systems
in four layers of 32 × 32 cells. The integer mixer takes a system ID and
a stream number. Different streams supply star positions, planetary seeds,
trade conditions and encounters. Adding a cosmetic effect must leave the
existing stream numbers and table order stable. The names use astronomical
naming conventions. The coordinates describe a fictional galaxy.

The current catalogue has 13,210 orbital destinations, 96 binaries,
1,532 systems with public bars and 1,340 with mineable belts. Six first
orbits open the original rescue sequences. Other orbits can support local
exploration in six terrain types. The chart, flights and the planets share
these identifiers. [SystemSky](../current_dev/scripts/system_sky.gd) puts up
to twelve nearby catalogue stars into the sky by their relative direction
and spectrum, then varies the distant background.

Rescue names come from the sector catalogue without changing any addresses.
[PortArchitecture](../current_dev/scripts/port_architecture.gd) uses the
system and orbit to choose the exterior, mast array, hall, lighting, wear,
crane cladding and pad markings. The runway, working slips and moving
attachment points share Astra's coordinate system. First-orbit examples:

| System | Exterior |
| --- | --- |
| Astra | Original ring with radial radar and gun mounts |
| Caph | Cruiser with stepped armour and dorsal batteries |
| Mizar | Citadel with external service trunks and armoured cells |
| Altair | Twin Spires with overhead and underslung skybridges |
| Menkar | Sunpetal with six segmented solar wings |
| Ignis Prime | Caldera foundry with glowing casting drums |
| Cryo-Vex | Rime observatory and glacial greenhouse |
| Vespera-9 | Skyline exchange with two maglev lines |
| Xylo-Mire | Nightbloom, a living dock with a bioluminescent nursery |
| Thalassa Reach | Tideglass pressure globes and marine turbines |
| Kharon Dunes | Meridian ziggurat with a levitating survey beacon |

Only Astra uses the complete terminal mesh. Other rings keep the annulus
but replace the terminal inside it. The six rescue ports are selected by
the first orbit's story ID, not a random roll.
[RescueYard](../current_dev/scripts/rescue_yard.gd) builds the five mechanical
habitats. [Nightbloom](../current_dev/scripts/nightbloom.gd)
replaces the steel piers under all eight repair platforms and twelve aft
racks with luminous green roots. The floor, walls and roof share the same
resin texture. Both use station time so
their mechanisms and limbs pause with the approach.

[PortInterior](../current_dev/scripts/port_interior.gd) builds the other
halls on those same 80 platform seats and 12 crane bearings. Caldera uses
basalt and glowing casting pipes, Rime uses ice shards, Skyline uses paired
neon blades, Tideglass uses banded pressure tubes and Meridian uses tapered
stone piers. Parked ships, repairs and inbound/outbound traffic use local
mission hulls; the pilot keeps their own ship. Other orbits select their
fleet by planet kind and use the exterior cladding map inside.

The pilot's berth uses a separate repair crew. The tracked arms and drone
trace three plating seams defined in hull-local coordinates by `BERTH_SEAMS`
in [StationHangar](../current_dev/scripts/station_hangar.gd). Each copper
tip stops 20 mm short along its axis; sparks and lamps target the actual
surface. When changing a hull or gun mount, run the `BERTH_WELD` study in
[the hangar suite](../current_dev/tests/test_radar_rocks_hangar.gd). It
checks tip placement and speed at 60 Hz and mesh clearance at 10 Hz through
deployment, welding and withdrawal.

For non-story ports other than Astra, `roman_piers`, `roman_girders`,
`ceiling` (coffered, barrel, folded or coved) and `skylight` are independent
address rolls. For an art preview, override any of these on `bay.architecture`
before adding the `StationHangar` to the scene tree. One glazed roof lantern
spans the actual opening, including a deep light well on Citadels. The same
roof coordinates drive wet-deck and canopy reflections. No save fields change.
To bake just the mineral veins, relief and polishing mask, run from the root:

```powershell
gimp-console-3.2.exe -n -i -d -f --batch-interpreter=python-fu-eval -b "import runpy; runpy.run_path(r'tools\fleet\build_port_textures.py', run_name='inlay_only')" --quit
```

The four drive ranges span regions of 100, 484, 1,156 and 4,096 systems
before permits. A chart hint reveals coordinates. The pilot learns local
conditions separately. Route planning respects naval permits and the
pilot’s recorded losses. Encounter generation stays independent of routing.

The star chart reads the active contract separately from a manual
waypoint. The green diamond follows the next reachable mission jump,
the assigned planet and the return system. For a covert hit, the
departure log stays marked until the pilot traces the target. A route
through an unidentified system leaves the star and its intel anonymous.

## Money and progression

[StationWork](../current_dev/scripts/station_work.gd) starts every new
operation at Astra Berth 4 with Kit's grounded Rook Scout (`88 / 100`
hull), zero fuel and zero credits. Each of the four posts needs six
reputation points. The current post gives one point per completed task
after the second task, less one per strike, capped at the next promotion.
Previous jobs still pay. The four per-task rates are 2, 2, 3 and 6 CR. A
tray pays half on delivery and half on return. Only the return counts
toward promotion.

Eight perfect shifts leave 78 CR. At 24 points, the deck chief signs off
on a 60 CR engine-mount repair (`12` hull points × `5 CR`) that restores
`100 / 100` hull and clears the Rook to fly with `20` units of fuel in its
`42`-unit internal tank. The player must inspect the grounded Rook and
pay for the repair. The remaining 18 CR covers a tonne of grain (or pairs
with Rill's `1 CR` retainer coin under **Jobs → Sunday Pay**). Normal
replacement hull prices remain unchanged, and `StationWork.restore()`
retains legacy ungrounded worker validation solely for pre-unification
Schema-15 save compatibility. A registered pilot can still work at the
service entrance of a closed pub. Station references are independent of
naval standing, warrants and system intel.

[StarVoyage](../current_dev/scripts/star_voyage.gd) owns the hold, fuel,
licenses, port history and market orders. A positive quantity buys and a
negative quantity sells. The exchange quotes a whole order one tonne at
a time, including the changing local supply. Trade pressure decays as the
pilot jumps. Equipment prices and hull changes live in
[CampaignState](../current_dev/scripts/campaign_state.gd).
`cargo_prices` stores per-tonne receipts in loading order; zero represents
unpriced stock. `fuel_pods`, `stored_fuel`, `cargo_prices` and the docked
`chart_view` are optional for older saves. A chart view is only reused at
its original port. The ship's internal tank and fitted pods limit refuelling;
changing hulls stores excess and refits as much as the new tank permits.

The four contacts generate jobs from the originating port and the number
of completed cantina jobs. The bulletin board generates civilian and naval
postings separately. An active job keeps its original terms until it
settles or is abandoned. Reconstructing board terms from a saved source,
kind and serial protects the reward and objective from stale UI data.
New surface, recon and strike terms pay five times the original rate.
The board records the signed fee and reconstructs older postings without
that field at the original rate. Both loaders check against generated terms.

The saved `navy` selects one active commission. Both fleets retain their
service marks, including in older saves that earned rank with both.
Resigning sets `navy` to -1. Only the active commission confers permits,
strike clearance and rival attention. A naval order blocks resignation
until it ends. Criminal warrants and faction standings are independent.

A jump spends fuel and advances the contract clock once, before inspection
or combat. Cargo and passenger jobs settle after a safe docking. Recon
and strike missions require a return to the issuing system. Combat score
does not add money to the wallet. A legal warrant, completed job or sale
of recovered goods can pay the pilot. A normal rescue pays 1,000 CR.
The sixth distinct world in a full tour pays 3,000 CR instead. The fee
is quoted before launch and paid once on successful docking, before the
tour totals are frozen. Completed saves retain their recorded earnings.

During evasion, the scanner interpolates the instant a beam crosses
the transponder. A single hit saves a `jail` checkpoint with the seized
cargo manifest and advances station time by 120 seconds. The cell
sequence plays in 7.4 seconds. Continue replays the booking without
charging more time. Release resumes normal arrival checks, including
local threats and deadlines. **Break the cordon** still forces combat.

## Local flights

[EncounterTransit](../current_dev/scripts/encounter_transit.gd) flies the
current ship out of the bay for mining, station escorts and combat
patrols. A jump ambush or customs pursuit brings the first hostile
wing across the bow. The transition
keeps the same camera, flight director and arena at handoff. It advances
visuals and radar contacts while leaving encounter time, attack clocks,
ammunition and contract deadlines untouched. The actual supply ship
joins the escort's formation outside the station. Its remaining hull
determines the return flight and radio exchange. Merchant, fugitive
and assassination encounters skip the departure but share the return.
Peaceful arrivals, orbit changes and surface returns also use the return leg.
The six rescue routes keep their continuous flight path.

The encounter is saved before departure. Continue loads directly into
flight. A successful run settles in the automatic slot before the ship
turns toward the station. Skipping with the secondary fire key or the
touch control reaches the same endpoint. The return has no gameplay
effects, so an interruption resumes in port with the same cargo,
credits and hull damage.

[PursuitWing](../current_dev/scripts/pursuit_wing.gd) derives the response
from the saved encounter and warrant. Local warrants and police states
enforcing outside warrants bring two flights of three. At three wanted
points, tactical police deploy three flights, including a web layer.
Hostile navies deploy four flights, splitting high and low around their
gunships. Their blockade takes precedence over a warrant or a broken
customs cordon. Ordinary patrol contracts still face raiders. The
reinforcement clock starts when the pilot gets control. Every weapon
still uses the normal firing geometry and defensive systems.

Siege systems field four waves of three ships. The opening wing takes
just over three seconds of playable flight to fire, including on a skip
or reload. Shields, rolls, flares and EMP work as in other dogfights.
Older saves may have a pending magnetar discharge. Loading a save
discards that hit and preserves the pilot’s hull and credited kills.

The 30 flight and customs radio calls use the existing synthetic cast. The voice verifier
runs without a speech model. For a new recording use
`python tools/build_approach_voice.py render --model-dir <local-model>`.
The stereo flyby and engine burn can be rebuilt with NumPy, SciPy and
FFmpeg using `python tools/build_approach_sfx.py`.

```sh
godot --headless --path current_dev --script res://tests/test_encounter_transit.gd
godot --headless --path current_dev --script res://tests/test_customs_run.gd
godot --headless --path current_dev --script res://tests/test_port_console.gd
python tools/build_approach_voice.py verify
```

## Checkpoints

Schema 14 added the voyage. Schema 15 adds `voyage.work` with the crew
reference total, pilot registration and optional `grounded` Rook state
(`88 / 100` hull before mount repair). Earlier pilots are registered
at 24 points, including pilots between ships after ejection. Neither a
grounded beginner nor a legacy ungrounded worker can claim a recovery skiff. The default
directory is still `user://` under the project’s historical custom name,
`Cosmos Conflict`. On Windows that is `%APPDATA%\Cosmos Conflict`.
The main slot is `campaign.json`. Continuing an older campaign validates
the original and keeps a timestamped `.bak` alongside it before the first
upgraded write. Migrated ships keep their existing deflector. A fresh
Rook starts without one. An older build cannot read the upgraded slot.

- Port actions operate on a copy and validate before replacing the save.
  An unsuccessful write offers a retry with the same proposed state.
- Exploration uses sparse visit masks, reports, survey results, market
  orders and warrants. The save omits generated geometry and catalogues.
- Orbital fights checkpoint defeats, equipment state, damage and cargo.
  Trader canisters keep their remaining life. A disabled merchant keeps
  its crew and escape pod, including across a reload. Mining keeps belt progress.
  Scripted sequences and boss encounters restart at phase boundaries.
  Friendly fire carries consequences across a phase restart.
- Planetary excursions keep their objectives and position. All four shifts
  resume with the timer held until input. Shift checkpoints include partial
  stains, restored traffic, crane swing and any load on the hook. Wages,
  station reputation and elapsed contract time settle together on clock-out.
- Ejection on approach returns the pilot to the departure port. The
  active ship, cargo and its fittings are lost. The drive license survives
  so a replacement ship can cross a previously traversed rift.

## The Last Orbit

All six rescue systems guarantee a pub. [CantinaHouse](../current_dev/scripts/cantina_house.gd)
uses the docked planet's `story` ID, not the active mission or last
visited sector. Other orbits keep the original cast. Each rescue set
in `assets/frontier/<story>` contains the room, costume plates, four
head meshes and their skin atlases. `speech.webp` is the sink's strip
of four 296 x 242 portraits in contract order, independent of seating.
The four `body_*.scn` rigs omit the Astra heads. Each local head and
its headgear follow the same head joint at the counter and in the booth.
Blink, brow raise, eye movement, jaw, lip rounding, spreading, smile
and frown use eleven blend shapes. Eye contact and idle movement use
the character's own clock, never the voice playback rate.
The window effects stop in reduced mode.
Each head atlas has a repeatable, character-specific complexion. Its skin
alpha channel stores relief; hair cards and corneas retain their cutouts.
`millinery.webp` supplies cloth relief, staining and metal wear. The neck
and lower hood follow the chest as the head turns. Collar facings sample
the corresponding work coat, not the original portrait's chin or beard.
The new inspection items attach to existing hand and prop joints.
The prospector's two legacy sockets now position a personal instrument and
the working hand. Its moving part and grip follow the guest, not the seating
draw. The blue assay strip preserves the iridium inspection cue. Reduced
effects stop the moving parts without changing contracts or hit testing.
Mara Dun, Xylar, Commander Rix Halen and Dr. Mira Vance serve as quartermaster,
fence, prospector and surgeon at Astra's counter, dining booth and sink. The transponder's
green check appears only after the key reaches the reader. It does not
accept a job. Rix checks six miners on a two-sided roll-call display.
Mira's diagnostic ring scans an orchard graft and reports its condition.
The original voice credits and Mara Quill's historical escort recording are
unchanged. Zephyr Vance projects a four-stop route from her belt. The
marker follows her stride. After a spill she glances down and traces the
last leg in reverse, pausing at the previous star before returning to
the conversation. Reduced effects hold the marker still and skip the
trace. Her slung laser rifle stays attached to the rear harness; it is a
costume piece and does not change combat or inventory.
Silas Vane listens for air leaks. He brings two fingers to a shoulder
receiver and turns his head toward the sound. This visual response is
suppressed in reduced effects and does not trigger a mission or alarm.
Tavi Korr offers her tether after a spill. The hook stays in her glove
while the braided line pays out, then returns to the belt. Reduced effects
leave the hook secured. The gesture does not change the shift or inventory.
Unapproved replacements stay out of normal play. Use
`-- --sunday-pay --review-voyager=5` to put Zephyr in the first walking slot.
The floor draws only reviewed visitors, once each, using the saved seating
draw. Unfilled walking slots retain the station crew. The review option
reserves one slot for inspection without modifying a pilot's save.

Mara's hood is separate from the rigid respirator. The lower edge follows
the torso and the crown follows her head, with a blended section between.
To reproduce the contact study, run the following from the repository root
with Godot 4.7.2 and a Python environment with NumPy and SciPy:

```powershell
$review = (New-Item -ItemType Directory -Force '.\current_dev\.godot\mara-review').FullName
godot --headless --path .\current_dev --script ..\tools\sunday\sample_mara.gd -- --sunday-pay --review-voyager=6 "--capture-dir=$review"
python .\tools\sunday\mara_contact.py --poses "$review\poses.json" --summary
godot --path .\current_dev --script res://tests/test_cantina_flight_cut.gd -- --sunday-pay --review-voyager=6
```

The first two commands sample recorded speech, reactions and guest tracking
at 25 Hz, then check hood triangles and radial penetration against the shirt
and cowl. The native test compares Godot's skinned positions against the
study on three poses and separately checks sleeve clearance. These are
discrete measurements, not a guarantee for arbitrary motion between samples.
To regenerate Mara's material, run `tools/sunday/mara_paint.py` with an
existing output directory. Append `--mira` or `--zephyr` for the corresponding
version. Supply `mara_dye.png`, `mira_dye.png` or `zephyr_dye.png` beside
`names.json` in the Blender helper job before rebuilding #06, #26 or #05.

For each traveller, generate an individual comparison plate in an existing
directory (the example uses Kaelen). The upper row uses the imported
model; the lower row exercises the real counter or walking rig. Walking
captures also include `turn_-1.jpg` and `turn_1.jpg` for both side reactions.
For #05 and #07 the same commands produce `Details.jpg` with the mask,
equipment and a four-frame gesture sequence. The Flight Cut test measures
Zephyr's extended index against the last route segment through the hold
(4.5 mm target clearance in chart coordinates), and both of Silas's
fingertips against the grille (less than 3 mm from its face in receiver
coordinates). Use a native renderer, not headless mode, and
Python with Pillow on Windows.

```powershell
$proof = (New-Item -ItemType Directory -Force '.\current_dev\.godot\kaelen-review').FullName
godot --path .\current_dev --audio-driver Dummy --script ..\tools\sunday\review_voyager.gd -- --sunday-pay --review-voyager=1 "--capture-dir=$proof"
python .\tools\sunday\review_plate.py 1 "$proof"
```

Assess the silhouette, contact and material detail against the supplied
design separately from the in-game gesture and movement pass. A completed
capture is not approval. Add a walker to `Voyager.FLOOR` only after both
checks pass; the seated IDs must not appear in that list.

On Xylo, Moss Ivo's trunk is extruded from the nose boundary and skinned
to fifteen joints with a fixed skull bind. Dr. Sorrel's ears are an
extension of her head topology; the shader flexes them outward from the
temples. Their two custom body scenes use fused, skinned hand meshes.
Ilex-7 can substitute for any one of the four job roles at any rescue
port, wearing a different outfit for each world. Its ticket and optics
are independent mechanisms. Its status strip and jaw use the recorded take.
The optional voyage field `cantina_draw` stores one of 120 arrangements:
five choices of absent guest times 24 orders. A missing field selects the
original four locals. Contracts, dish orders and booths keep their role IDs.
Run `test_cantina_cast.gd` with a native renderer and `-- --capture-dir=<directory>`
to capture all six counters alongside the Astra reference views.

The committed scenes in [assets/frontier](../current_dev/assets/frontier)
are ready to load. The game instantiates the same seated skeletons at the
bar and in the first-person dining room. A closed bar skips the dialogue
viewport. Each person has a skinned mesh with separate joints for the
body, head, arms and props. The unmasked faces also have expression
joints. The shader combines a painted front elevation, a side view and
registered eyelid, mouth and clothing swatches. These characters are
authored for seated conversations and aisle views.

The dialogue controller plays the recorded line for the active speaker
and uses its 25 Hz amplitude envelope to move the jaw. Rescue contacts
also have a second track based on the balance of low and high speech
frequencies, which drives the lips between rounded and spread shapes.
Muting voices keeps
the timing and captions. The counter projects each prop joint into the
player's view, so a tap on a raised flask still reaches the right object.
Inspection, explanation, acceptance, refusal, late service and table
interactions drive the poses. Nine Knives drums his fingers independently
on a stationary case. The front counter uses the hangar androids’ arm
solver to slide and collect orders.

Seven more patrons walk the dining room. Each has a route, stride, voice
and reactions for an empty-handed bump, a second bump, a spill of stew,
ale or both, and a broken dish. The speaker turns to the player. Alien
mouths and helmet lights follow the voice, which moves with its owner.
The sound of each impact follows the flight of the food and crockery.

Table shift checkpoints keep the walking distances and the most recent
collision. A saved reaction resumes without replaying the sound or taking
another strike. Existing four-walker saves retain those four routes.
The room places the new walkers away from the player on first load.

### Music and room sound

[The house band](../current_dev/scripts/cantina_music.gd) plays twelve
original 80-bar scores, about 33 minutes of music at written tempo.
Godot synchronizes a rhythm track and two solo parts for each tune. The
players trade four-bar solos, with a rhythm break near the middle. A
rotating ten-bit pattern changes the assignments across sets. The tempo
and key can shift a semitone together. The band finishes the whole list
before repeating and avoids the last five tunes across a set boundary.
The jukebox skips to the next number. Opening the galley or dining room
keeps the music in progress. The game releases the stems after fading
back to the station and remembers the position for the next visit.

[The crowd](../current_dev/scripts/cantina_crowd.gd) overlaps three
parts of nine murmur recordings. It draws laughter and incidental sounds
from separate pools of eight clips each. A speaking character gets priority
over the music and crowd. The music and crowd have their own random number
generators, independent of the galaxy, market and shift seeds.

Run `python tools/cantina_music.py 1` with NumPy, SciPy and FFmpeg to
rebuild the three parts of the first tune. Omit the number to rebuild
all twelve. The crowd recipe and take selections live in
[`tools/cantina_crowd.json`](../tools/cantina_crowd.json). No model,
network connection or Python installation is needed during play.

### Rebuilding the cast and checking the mix

To change a costume or rig, edit the contours and weights in
[model-cantina.gd](../tools/model-cantina.gd) and the shared landmarks
in [cantina_landmarks.gd](../current_dev/scripts/cantina_landmarks.gd).
Run the following from the repository root with Godot 4.7.2 on PATH.
The second command overwrites the four generated scenes.

```sh
godot --headless --path current_dev --editor --import --quit
godot --headless --path current_dev --script ../tools/model-cantina.gd
godot --headless --path current_dev --script res://tests/test_cantina_cast.gd
godot --headless --path current_dev --script res://tests/test_cantina_shift.gd
godot --headless --path current_dev --script res://tests/test_cantina_audio.gd
godot --headless --path current_dev --script res://tests/test_cantina_crowd.gd
godot --headless --path current_dev --script res://tests/test_cantina_music.gd
godot --headless --path current_dev --script res://tests/test_station_work.gd
godot --headless --path current_dev --script res://tests/test_dish_station.gd
godot --headless --path current_dev --script res://tests/test_hallway_shift.gd
godot --headless --path current_dev --script res://tests/test_deckhand_shift.gd
python tools/build_cantina_voice.py verify
python tools/build_local_cast.py
python tools/build_cantina_crowd.py verify
python tools/generate_sfx.py verify
```

The rescue heads are offline builds; no modelling or speech dependencies
ship with the game. To rebuild them, use Python with NumPy and Pillow,
SciPy and scikit-image for hands, the `src/mpfb/data` directory of [MPFB](https://github.com/makehumancommunity/mpfb2/tree/232321450cb8f1090efb30dd70465c6749dc94d6)
and the [CC0 system asset pack](https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html).
Pass an absolute directory for the intermediate mesh arrays:

```powershell
godot --headless --path current_dev --script ..\tools\model-cantina.gd -- --local-cast
python tools\build_xylo_grips.py .tools\grips
godot --headless --path current_dev --script ..\tools\model-cantina.gd -- --xylo-grips "$PWD\.tools\grips"
python tools\build_cantina_heads.py $mpfbData $systemZip .tools\heads
godot --headless --path current_dev --script ..\tools\pack-cantina-heads.gd -- "$PWD\.tools\heads"
godot --headless --path current_dev --import
```

To record the rescue cast, install `kokoro-onnx==0.6.1` and `soundfile`
in an authoring environment. Place `kokoro-v1.0.int8.onnx` and `voices-v1.0.bin`
from [Kokoro ONNX v1.0](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0)
in the same local model directory. `python tools/build_local_cast.py --render <directory>`
records 528 contact lines, three conductor lines and 80 substitute takes.
Add `--only xylo/greet_3`
for a single retake.
Import in Godot after recording. Running without arguments verifies the
script, audio hashes and both expression tracks without loading the model.

Check the character from the front, at both sides of the booth and
during a hand gesture. The cast test also saves stills if launched with
a graphical renderer and `-- --capture-dir=<existing-directory>`. Run
the audio and music tests without `--headless` to sample spatial speech,
track handoffs, the jukebox and dialogue ducking on native buses with
master output muted. See [the audio guide](FLIGHT_LAB.md#editing-game-sound-effects)
for the rendering tools.

## Verifying a build

Run `.\tools\build.ps1 -TestOnly` on Windows after bootstrapping the
toolchain. It imports the project and includes the galaxy, contract,
flight, expedition, shift, character and campaign tests. For a focused
tour, use a fresh import and run the following command.

```sh
godot --headless --path current_dev --fixed-fps 60 --quit-after 120000 --script res://tests/test_voyage_tour.gd
```

Require `VOYAGE_TOUR_FAILURES=0`. The test uses private save and
Hall of Fame files. It completes eight shifts, repairs the grounded Rook, sells a
tonne of grain at Caph, pays for upgrades from trade and completes all
six rescues.
Repeated hauls call the same trade, jump and refuel methods as the UI
while skipping transit animation. The route assumes advance knowledge
of two profitable circuits. The automated gunner records an assisted
score. Damage, ammunition, heat and repair costs remain active.

In the fixed-rate reference run, the first drive purchase came at jump 81,
the second at 240 and the last at 576. The pilot reached the second tour
with 599 jumps and paid 895 CR in repairs. Compare the `TOUR_PURCHASE`
and `TOUR_TOTALS` lines after changing prices or cargo limits. Real
playtime will depend on exploration, side jobs, combat losses and trading
decisions.

During manual review, try the following cases.

1. Start with a blank Intel entry. Visit the system, leave, reload and
   compare its file with the one you saw at the port.
2. Remap throttle, view and interact keys. Change camera in combat, open
   the manifest, discard one tonne and resume. Check both input modes.
3. Interrupt a shift with a partly washed plate or a loaded tray. Resume,
   finish it and check the wallet and contract clock after another reload.
4. Fly a contracted surface operation. Land at the marked site, disembark
   and complete the field work. Check any return leg before payment.
5. Compare a signed interception with an unauthorized one and revisit
   the local warrant after changing systems.
6. Earn an Astra commission, cancel a resignation, then confirm it and
   reload. Verify the archived marks and try to enlist at a Vanguard port.
7. Fly from Caph to Altair with a warrant. Repeat as an Astra lieutenant.
   Save partway through a wing, then check the remaining enemies and
   the effect of countermeasures after loading.
