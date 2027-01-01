# Cosmic Conflict

Cosmic Conflict is a single-player 3D space trading, station-life, and combat game built with Godot 4. After shielding a civilian medicine lighter carrying six blight-resistant orchard grafts from raiders, pilot **Kit Mercer** and his wry shipboard AI **Penny** (three years past refusing a memory wipe) take a direct hit to their salvaged **Rook Scout’s** starboard nacelle, spend every last credit on a magnetic harbor tow into **Astra Station Berth 4**, and arrive broke—60 CR short of an engine mount—with one job offer washing dishes and bussing tables at the cantina sink. Work shifts from galley and dining room to concourse and freight crane until you earn 24 REP and 60 CR for your Berth 4 mount repair and flight clearance (`20` units of fuel in your `42`-unit tank) to chart a 4,096-system frontier. Beyond the six evacuations of *Two Knocks Home* and their twelve voiced bosses—where Astra’s machines claim an uploaded mind counts as a rescue—the **24-mission *Sunday Pay — Operation Windfall* campaign** follows four chapters of working-class frontier solidarity with **Rill, Nell Ardo, Sol Brega, Jo Sayer, and Ilex-7** against factor **Harlan Gant’s** pooled-fleet accounting: proving the worth of a reserved tonne of cargo space, exposing unpaid standby hours and real freight costs, and flying six defended local launches to bring real people home. Featuring **50 photorealistic 2K PBR characters with flowing cloth** uniquely randomized across cantinas and **17 live hangar crew** per port, glammed-up Art-Deco bar automatons, and eight voiced Flight Cut films starting with *The Long Tow*.

**[Download the latest release](https://github.com/BigSamYork/Cosmic-Conflict/releases/latest)** · **[Player Guide](Docs/FLIGHT_LAB.md)** · **[Visual Realism Review](Docs/ART_REVIEW.md)** · **[Illustrated Manual (DOCX)](Docs/Cosmic_Conflict_Player_Manual_v3.0.2.docx)** · **[The Second Manifest](Docs/HORROR_PASS.md)** · **[Development Outline](Docs/Cosmic_Conflict_Development_Outline.md)**

![A Thalassa Reach flyover recorded from the v1.0.26 release build](Art/Thalassa%20flyover.gif)

## Start flying

- **Windows x64 (Installer):** Download `CosmicConflict-<version>-Setup.exe` from the [latest release](https://github.com/BigSamYork/Cosmic-Conflict/releases/latest) and run it. Installation is per-user (no administrator elevation required) with an optional desktop shortcut and OpenGL Compatibility Start-menu launcher.
- **Windows x64 (Portable):** Download `CosmicConflict-<version>-Windows-x64.zip`, extract the entire archive, and run `CosmicConflict.exe` (keep `CosmicConflict.pck` beside the executable).
- **macOS (Universal — Apple Silicon & Intel):** Download `CosmicConflict-<version>-macOS-universal.zip` from the [latest release](https://github.com/BigSamYork/Cosmic-Conflict/releases/latest), extract `Cosmic Conflict.app`, and launch it (the bundle is ad-hoc signed; use Finder **Open** on first launch if Gatekeeper prompts).
- **Android (ARM64 & x86_64):** Touch thumbstick + multi-touch canopy aiming are built in; see [Android build & install notes](Docs/FLIGHT_LAB.md#android).

**Version 4.14.0** unifies the grounded-Rook **Astra Station Berth 4** canon across standard `CosmicConflict` and *Sunday Pay* (eliminating legacy `CREW SALE` and shipless startup contradictions, adding 25 Hz lip-synced Berth 4 repair VO, `SundayPay/Voice` & `Playback` auto-discovery, dual prologue replay in **Extras**, Vanguard Evacuation Relay framing, and exact `30`-soup-bowl math), verified across **4 complete end-to-end campaign playthroughs (`394,291` verified assertions across `387` flight legs)**, alongside **full studio re-direction and mastering of all `1,106` voice clips** (10-role bespoke evacuation cast, restored *Nyx* Lark-voice & gender-matched boss screams, canonical frontier/homograph pronunciations, dramatic/comedic beat pauses, and conformed `WIND_FALL_46_11` Flight Cut films). Builds on `v4.12.0`'s remade 57-second voiced ***The Long Tow*** default desktop opening (`101` *Sunday Pay* takes), **17 photorealistic 2K PBR voyagers working live in every station hangar**, both the *Two Knocks Home* rescue campaign and the four-chapter **24-mission *Sunday Pay — Operation Windfall* campaign**, all **50 photorealistic 2K PBR voyagers** with flowing cloth, **3 Art-Deco bar automatons**, and photorealistic rebuilds of **Rill, Nell Ardo, Sol Brega, and Jo Sayer**.

### Sunday Pay — Operation Windfall (24-Mission Campaign)

*Operation Windfall* (`Jobs → Sunday Pay`, the **Sunday crew** cantina booth, chapter films `A1`–`D2`, and the **101-take** voice pack) is available directly in standard `CosmicConflict.exe` (`user://campaign.json`), or in an isolated save slot (`user://sunday-pay.json`) via **Cosmic Conflict - Sunday Pay** in the Start menu, `SundayPay.cmd` in the portable folder, or [Play_Sunday_Pay.ps1](SundayPay/Play_Sunday_Pay.ps1). `CosmicConflict.exe` auto-discovers `SundayPay/Playback` and `SundayPay/Voice` beside the executable or checkout (or honors `SUNDAY_PAY_CINEMA` when explicitly set).

Play all four chapters across the six frontier worlds with **Penny** on shipboard comms, eight hull-aware Flight Cut films, and **101 campaign voice takes**:
1. **Round I — Six Kitchens (Rill):** Repair Kit's grounded Rook at Berth 4 (`60 CR` at `24 REP`, unlocking the `11 s` weld & clearance cut), take ex-Navy orchard cook **Rill's** `1 CR` retainer coin at **Jobs → Sunday Pay**, keep one tonne reserved, and complete relief runs for all six kitchens so **Harlan Gant** returns the Kharon orchard reserve.
2. **Round II — Clock Slips (Nell Ardo & Ilex-7):** Fly timekeeper **Nell Ardo's** six timed approaches while traveling android conductor **Ilex-7** punches actual flight hours beside the truncated post-boss standby clock **Gant** pays for.
3. **Round III — Freight Accounts (Sol Brega):** Sign six real purchase lots with **Sol Brega**, bearing actual marginal bids, fuel, repairs, and uncompensated losses—until six noon departures expose one pooled ship registration.
4. **Round IV — The Sunday Line (Jo Sayer):** Fly wingmate to **Jo Sayer** across six defended local kitchen launches, choose **Take the pod** or **Take the guns** when **Gant** shields Jo from raider fire and ejects, and release him to the clinic to settle the Tuesday ledger.

After the intro, choose **Training** for a non-lethal 75-second proving range, **New Operation** for the first shift at Astra (starting with Kit's `88/100`-hull grounded Rook at Berth 4 toward a `60 CR` mount repair and `20 / 42` units of fuel), **Continue** for the automatic checkpoint, or **Load Game** for named saves. Existing pilots keep their ships and registration. See [Your first flight](Docs/FLIGHT_LAB.md#your-first-flight) for the jobs, your first trade and a rescue route.

While docked, use **Travel**, **Trade**, **Ship**, **Jobs**, **Hangar** and **Menu**. **Menu** contains saves, controls and pilot records. Before registration, only **Station Work** and **Menu** are available. During a shift, **Esc** pauses without clocking out.

## Stage Two

- Rotate the 3D chart, inspect a system’s **Intel** and buy fuel for each jump. There are 4,096 fixed systems, with local economies, binary stars, orbital ports and planetary destinations. Trade for the upgrades needed to cross the gaps between regions.
- Buy a deflector, autopilot, tractor beam and larger hulls. Collect wreckage and ore in flight and sell them at port. Clear every hostile in a dogfight, and watch where you fire around escorts.
- Wash dishes, bus tables, clean the concourse and work the freight crane (`2`, `2`, `3`, and `6 CR` per task) to reach `24 REP` and `60 CR`—repairing and clearing Kit’s grounded `88/100`-hull Rook at Berth 4 (`12` hull points × `5 CR`, supplied with `20` units of fuel in its `42`-unit tank). Come back for paid shifts whenever you’re short of cash.
- Open **Jobs** after clearing your ship. Follow **The Long Signal** through 12 contracts, from a 75 CR courier flight to a 2,100 CR rescue tender escort, or open **Jobs → Sunday Pay** to take Rill’s `1 CR` retainer coin.
- Compare local and destination prices for goods, scrap and restricted cargo on one **Trade** screen. A typical yard pays 100 CR per tonne of scrap.
- Watch the jetpack droid fit new equipment on your docked ship. Press **Esc** or choose **Skip** to return to the shop immediately.
- Meet four rigged contacts at Astra, a distinct local house in each of the [six rescue cantinas](Docs/FLIGHT_LAB.md#cantina), randomized 11-voyager bar and dining-room casts at other cantina ports, and the **Sunday crew** booth (**Rill, Nell Ardo, Sol Brega, Jo Sayer, and Ilex-7**, with hull-matched film replay). Watch for Ilex-7 on any rescue dock, and carry a shipment, work a mining claim, or land at a survey site and finish the job on foot.
- Sign freight, passenger, bounty or assassination contracts on the bulletin board. Serve one navy at a time. Resign at a Naval office before switching between the Astra Union and Vanguard Command. Only your current commission grants permits.
- Outrun the law and you may face a warrant patrol. Serious charges bring tactical police. A hostile navy can send gunships and interceptors to cut off your approach.
- Follow the green mission diamond to your next jump, assigned world or return port. If you try to slip contraband past customs, a single scan hit means jail and confiscation.

## Campaign, ships, and combat highlights

- **Thalassa Reach (2.0.1):** The Tempest rides the sea on twin pontoons with rotating marine radar bars, a breaking bow wave and turbulent jet wash. On High, its wake rocks the turret boats and lifts floating vegetation. Target text defaults to off in missions and on in training; each mode remembers your choice in Pause.
- **Choosing graphics in 2.0:** Start with **Low** on integrated graphics. **G** cycles the presets and briefly displays the new setting at the bottom left. Low renders the 3D world at 55% of each output dimension, Medium at 75%, and High at 100%; the cockpit and menus stay sharp. High adds meteor-like hyperspace trails, reflective canopies, wet decks, overhead shadows and welding spotlights. Use the backtick (`` ` ``) debug menu's **Play Starting Sequence** to return to the title screen and replay *The Long Tow* opening sequence on desktop (or the real-time 3D *Two Knocks Home* launch prologue on mobile).
- **Astra Hangar and flight display (`v2.0.0`):** Use **Hide target text** in Settings for a quieter view without giving up aiming brackets or radar. In the hangar, six underslung hoists set freight on marked deck positions, release, reattach and carry it across the bay. Watch the repaired escort lift off with smoke seeping from its three welded hatches and the full hull seam. Its starboard engine cuts out and relights as the pilot corrects the skid. A corrugated steel parts container supplies the next repair shift.
- **658-Item Fleet, Environment & Effects Visual Realism Rework (`v1.0.25`):** Reworked all `202` 3D `.glb` assemblies, `47` surface/material maps, and `116` shaders & includes across five visual review rounds ([`Docs/ART_REVIEW.md`](Docs/ART_REVIEW.md)): load-bearing wing roots, engine saddles, canopy glazing, and flush seated landing gear across the fleet; directional terrain, structure, and foliage shadows across all six surface routes; articulated **Glacier Mauler** coat, paws, and muzzle seating; rebuilt weapon trails, impact lighting, damage states, creature effects, and legible high-contrast MFD warning indicators; aligned Astra Hangar cranes, cables, lifts, and repair androids; and 6-decimal fractional hull-damage debrief persistence across retirement and repeat tours.
- **Six Atmospheric Worlds & *Two Knocks Home*:** Evacuate **Ignis Prime** (volcanic canyons), **Cryo-Vex** (glaciers & Glacier Mauler), **Vespera-9** (neon megacity & laser gates), **Xylo-Mire** (corrosive swamp, canopy parasites & living hive fleet), **Thalassa Reach** (storm ocean & lightning leaders), and **Kharon Dunes** (collapsing monoliths & siege walkers). First-tour rescues and boss transmissions uncover the story of Astra's *Second Manifest*.
- **Twelve Escalating Voiced Bosses:** Each rescue features a distinct ground pursuit boss and orbital blockade capital ship with recorded radio arrivals, timed captions, injury reactions, destructible radar dishes/power feeds/launchers, and **Retaliating** / **Enraged** phases.
- **Five Flyable Hulls & Exterior-Matched Cockpits:** Fly the **Rook Scout**, **Vector Hawk**, **Aegis Titan** (Newtonian X-wing quad-nacelle heavy gunship with matching multi-pane octagonal interior canopy), **Nova Bastion**, and emergency **Rescue Skiff**. Cockpits match their exterior canopies (circular/elliptical arches, faceted octagonal Starfury-style mullions on Titan, or frameless clear bubbles on Hawk & Skiff), keeping all six live MFD/combiner instruments crisp while primary upgrades (**Twin Pulse**, **Quad Plasma**, **Tachyon Beam**) sit in shrouded emitter cowlings.
- **Voiced *The Long Tow* Intro, Eight Flight Cut Films & Completion Sequences:** Desktop builds open by default with the remade, voiced 57-second ***The Long Tow*** sequence (`46 s` startup cut `A1_in.ogv` + `11 s` Berth 4 weld & clearance cut `A1_out.ogv`, `WIND_FALL_46_11`): **Kit Mercer** and his salvaged **Rook Scout's** AI **Penny** take a raider salvo and starboard nacelle explosion so a six-graft medicine lighter jumps clean, ride a magnetic harbor tow into **Astra Station Berth 4** for every credit in Kit's account (60 CR short of a mount), and face 30 soup bowls at the cantina sink (or work up from galley and tables to concourse and hangar crane) before Rill's weld puts them back in the air. **Extras** on the title screen offers both **Replay Opening: The Long Tow** and **Prologue: Two Knocks Home** (the real-time 3D `USV Aegis-4` / `UESS Vanguard` launch prologue, which also plays by default on mobile builds); finishing all six *Two Knocks Home* evacuations plays **Dawn Over Astra** (replayable from Tour Complete or `` ` `` Debug Menu), while *Sunday Pay* spans eight hull-matched Flight Cut films (`A1`–`D2`) culminating in **D2 (*Still Hot*)**.
- **Three Graphics Detail Levels, Wide 1/3 Enemy Shields & Varied Asteroid Fields:** Switch live (`G`, `[`, `]` or Title/Pause selector) between **Low**, **Medium**, and **High** (`4x` MSAA, high-poly terrain/oceans/asteroids, projected surface shadows, Aztec hull plating & 3D bump-mapped combat scars on battle-worn hulls while keeping intro/station hulls clean, `280 m` ocean SSR, volumetric glowing ship departure exhausts, and dripping iridescent floor oil pools). Dogfight waves spawn strictly off-screen with wide-standoff **1/3 front curved shields** across heavy gunships and escorts (gossamer-transparent on **High**), and asteroid belts feature 8 distinct rock morphologies across a 6× size spectrum.
- **Living Hangar Crews & Services (`v4.12.0`):** Every station hangar populates **17 unique photorealistic 2K PBR voyagers** seeded per port—**14 working across the upper platforms** (**8** maintaining parked ships on the aft platforms plus **6** servicing battle-damaged hulls across the active drydock repair slips with wrenches, datapads, and sweep-beam diagnostic scanners) and **3 free-stride technicians patrolling closed routes on the lower apron** between lighted deck diagnostic stanchions—alongside berth welding droids, bridge cranes, and continuous flight traffic. Switch between owned hulls and pay for patches or full repairs; parking a damaged ship preserves fractional hull damage.

## Controls

| Desktop control | Action |
| --- | --- |
| Mouse / WASD | Aim and steer / move independently of the reticle |
| E / Q | Increase / decrease throttle |
| P | Engage or disengage a fitted autopilot |
| Numpad 0 | Switch between cockpit and chase view |
| J | Inspect the hold and jettison cargo in flight |
| Tab / L | Cycle a surface waypoint / land, disembark or interact |
| Hold F | Hold current flight line while traversing guns freely |
| Left mouse or Ctrl / V | Fire primary weapon / toggle automatic thermal burst governor |
| Space | Fire selected secondary weapon (Concussion, Swarm, or EMP) |
| Shift / B | Emergency side-dash / barrel roll (timed **B** shakes off Xylo canopy parasites) |
| C / X | Deploy chaff/flare countermeasure / trigger shield surge (+34 heat) |
| 1 / 2 / 3 / 0 | Route reactor power to Weapons / Shields / Engines / Balanced |
| R / I | Cycle radar scope range (180 / 360 / 720 m) / repeat boss recon |
| G / [ / ] | Cycle graphics or step down/up; the current preset appears at the bottom left |
| Right mouse or Esc | Pause, switch secondary weapon, adjust Graphics (`Low`/`Medium`/`High`) & audio settings, or Save / Load |
| F11 / `` ` `` | Toggle fullscreen / open developer testing panel |

Remap the keyboard in **Settings**. See the [Player Guide](Docs/FLIGHT_LAB.md#controls) for tactical details, rescue objectives and computer-voice authoring.

## Documentation index

- **[Player Guide (`Docs/FLIGHT_LAB.md`)](Docs/FLIGHT_LAB.md)** — Complete controls, six-world rescue table, hazard & dogfight tactics, market economy, voice authoring, and build/benchmark commands.
- **[Sunday Pay — Operation Windfall Guide (`Docs/SUNDAY_PAY_GAME_CHANGES.md`)](Docs/SUNDAY_PAY_GAME_CHANGES.md)** — Grounded-Rook startup progression, Rounds I–IV rules, 24 flight cards, Flight Cut (`WIND_FALL_46_11`) playback, and test commands.
- **[Artwork & Visual Realism Review (`Docs/ART_REVIEW.md`)](Docs/ART_REVIEW.md)** — 658 completed fleet, surface, atmosphere, hangar, cockpit, and combat-effect improvements across five review rounds and 216 comparison sheets ([runtime asset index](Docs/art-review/sources.md) · [authoring & rebuild guide](Docs/art-review/authoring.md)).
- **[Illustrated Player Manual (3.0.2)](Docs/Cosmic_Conflict_Player_Manual_v3.0.2.docx)** — Station navigation, first flight, controls, six rescue routes, all twelve bosses, saves and a printable flight card.
- **[The Second Manifest (`Docs/HORROR_PASS.md`)](Docs/HORROR_PASS.md)** — Atmospheric world lighting, boss radio recast, and cockpit intrusion reference.
- **[Game Design & Development Outline (`Docs/Cosmic_Conflict_Development_Outline.md`)](Docs/Cosmic_Conflict_Development_Outline.md)** — Current architectural specification and verified release baselines.
- **[Investigation & Development Roadmap (`Docs/INVESTIGATION_AND_ROADMAP.md`)](Docs/INVESTIGATION_AND_ROADMAP.md)** — Engineering history, benchmarks, and validation records.
- **[Licenses & Credits (`Docs/LICENSES.txt`)](Docs/LICENSES.txt)** — Music, sound effects, voice synthesis, artwork, and engine attributions.

## Run and build from source

See the [Stage Two development notes](Docs/STAGE_TWO.md) for the save format, universe generation, character rigs and automated trading and rescue tour.

1. Bootstrap the pinned Godot **4.7.2-stable** engine and export templates (or open `current_dev/project.godot` in Godot 4.7.2):
   ```powershell
   .\tools\bootstrap.ps1
   ```
2. Run the automated headless test suite or compile a full Windows release installer (requires Inno Setup 6):
   ```powershell
   .\tools\build.ps1 -TestOnly
   .\tools\build.ps1 -Version 4.14.0
   ```

The [game scripts](current_dev/scripts), [shaders](current_dev/shaders), and [automated test suites](current_dev/tests) live under [`current_dev/`](current_dev).

## License and credits

Released under the [GNU GPL v3 license](LICENSE). See [Docs/LICENSES.txt](Docs/LICENSES.txt) for complete music, audio, voice, artwork, and third-party engine credits.
