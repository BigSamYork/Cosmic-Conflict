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
1,528 systems with public bars and 1,340 with mineable belts. Six first
orbits open the original rescue sequences. Other orbits can support local
exploration in six terrain types. The chart, flights and the planets share
these identifiers. [SystemSky](../current_dev/scripts/system_sky.gd) puts up
to twelve nearby catalogue stars into the sky by their relative direction
and spectrum, then varies the distant background.

The four drive ranges span regions of 100, 484, 1,156 and 4,096 systems
before permits. A chart hint reveals coordinates. The pilot learns local
conditions separately. Route planning respects naval permits and the
pilot’s recorded losses. Encounter generation stays independent of routing.

## Money and progression

[StarVoyage](../current_dev/scripts/star_voyage.gd) owns the hold, fuel,
licenses, port history and market orders. A positive quantity buys and a
negative quantity sells. The exchange quotes a whole order one tonne at
a time, including the changing local supply. Trade pressure decays as the
pilot jumps. Equipment prices and hull changes live in
[CampaignState](../current_dev/scripts/campaign_state.gd).

The four contacts generate jobs from the originating port and the number
of completed cantina jobs. The bulletin board generates civilian and naval
postings separately. An active job keeps its original terms until it
settles or is abandoned. Reconstructing board terms from a saved source,
kind and serial protects the reward and objective from stale UI data.
Changing the offer algorithm requires a migration for jobs in progress.

A jump spends fuel and advances the contract clock once, before inspection
or combat. Cargo and passenger jobs settle after a safe docking. Recon
and strike missions require a return to the issuing system. Combat score
does not add money to the wallet. A legal warrant, completed job or sale
of recovered goods can pay the pilot.

## Checkpoints

Schema 14 adds the voyage to the existing campaign file. The default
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
- Planetary excursions keep their objectives and position. Table and dish
  shifts resume with the timer held until input. Tips and elapsed time are
  applied together when the shift ends.
- Ejection on approach returns the pilot to the departure port. The
  active ship, cargo and its fittings are lost. The drive license survives
  so a replacement ship can cross a previously traversed rift.

## The Last Orbit

The committed scenes in [assets/frontier](../current_dev/assets/frontier)
are ready to load. The game instantiates the same seated skeletons at the
bar and in the first-person dining room. A closed bar skips the dialogue
viewport. Each person has a skinned mesh with separate joints for the
body, head, arms and props. The unmasked faces also have expression
joints. The shader combines a painted front elevation, a side view and
registered eyelid, mouth and clothing swatches. These characters are
authored for seated conversations and aisle views.

The dialogue controller plays the recorded line for the active speaker
and uses its 25 Hz amplitude envelope to move the jaw. Muting voices keeps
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
python tools/build_cantina_voice.py verify
python tools/generate_sfx.py verify
```

Check the character from the front, at both sides of the booth and
during a hand gesture. The cast test also saves stills if launched with
a graphical renderer and `-- --capture-dir=<existing-directory>`. Run
the audio test without `--headless` to sample spatial speech on a separate
bus with master output muted. See [the audio guide](FLIGHT_LAB.md#editing-game-sound-effects)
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
Hall of Fame files. It starts a new operation, sells four tonnes of grain
at Caph, pays for upgrades from trade and completes all six rescues.
Repeated hauls call the same trade, jump and refuel methods as the UI
while skipping transit animation. The route assumes advance knowledge
of two profitable circuits. The automated gunner records an assisted
score. Damage, ammunition, heat and repair costs remain active.

In the fixed-rate reference run, the first drive purchase came at jump 77,
the second at 236 and the last at 572. The pilot reached the second tour
with 595 jumps and paid 580 CR in repairs. Compare the `TOUR_PURCHASE`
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
