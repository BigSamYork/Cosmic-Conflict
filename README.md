# Cosmic Conflict

Cosmic Conflict is a single-player, first-person 3D space combat game built with Godot 4. Launch from **Astra Station**, fly continuous planetary strike and evacuation runs across six worlds, battle twelve voiced bosses with destructible subsystems, and fight your way back through orbital blockades and asteroid/hive fields to dock at **Astra Market**.

**[Download the latest release](https://github.com/BigSamYork/Cosmic-Conflict/releases/latest)** · **[Player Guide](Docs/FLIGHT_LAB.md)** · **[Illustrated Manual (DOCX)](Docs/Cosmic_Conflict_Player_Manual_v1.0.0.docx)** · **[The Second Manifest](Docs/HORROR_PASS.md)** · **[Development Outline](Docs/Cosmic_Conflict_Development_Outline.md)**

![A Thalassa Reach flyover](Art/Thalassa%20flyover.gif)

## Start flying

- **Windows x64 (Installer):** Download `CosmicConflict-<version>-Setup.exe` from the [latest release](https://github.com/BigSamYork/Cosmic-Conflict/releases/latest) and run it. Installation is per-user (no administrator elevation required) with an optional desktop shortcut and OpenGL Compatibility Start-menu launcher.
- **Windows x64 (Portable):** Download `CosmicConflict-<version>-Windows-x64.zip`, extract the entire archive, and run `CosmicConflict.exe` (keep `CosmicConflict.pck` beside the executable).
- **macOS (Universal — Apple Silicon & Intel):** Download `CosmicConflict-<version>-macOS-universal.zip` from the [latest release](https://github.com/BigSamYork/Cosmic-Conflict/releases/latest), extract `Cosmic Conflict.app`, and launch it (the bundle is ad-hoc signed; use Finder **Open** on first launch if Gatekeeper prompts).
- **Android (ARM64 & x86_64):** Touch thumbstick + multi-touch canopy aiming are built in; see [Android build & install notes](Docs/FLIGHT_LAB.md#android).

For a first flight, choose **Launch Training Flight**—the 75-second proving range is non-lethal and introduces live weapon heat in the final 20 seconds. When ready, choose **New Operation / Choose Sector**. The flight computer handles undocking, hyperspace, and atmospheric entry seamlessly; you take the controls as the canyon run begins.

## Campaign, ships, and combat highlights

- **Six Atmospheric Worlds & *Two Knocks Home*:** Evacuate **Ignis Prime** (volcanic canyons), **Cryo-Vex** (glaciers & Glacier Mauler), **Vespera-9** (neon megacity & laser gates), **Xylo-Mire** (corrosive swamp, canopy parasites & living hive fleet), **Thalassa Reach** (storm ocean & lightning leaders), and **Kharon Dunes** (collapsing monoliths & siege walkers). First-tour rescues and boss transmissions uncover the story of Astra's *Second Manifest*.
- **Twelve Escalating Voiced Bosses:** Every sector features a distinct ground pursuit boss and orbital blockade capital ship with recorded radio arrivals, timed captions, injury reactions, destructible radar dishes/power feeds/launchers, and **Retaliating** / **Enraged** phases.
- **Five Flyable Hulls & Exterior-Matched Cockpits:** Fly the **Rook Scout**, **Vector Hawk**, **Aegis Titan**, **Nova Bastion**, and emergency **Rescue Skiff**. Each cockpit matches its exterior canopy (3D circular/elliptical arches or frameless clear bubble canopies), weathered with GIMP 3.2.8 soot, oil streaks, and scuffed metal while keeping all six live MFD/combiner instruments crisp. Primary upgrades (**Twin Pulse**, **Quad Plasma**, **Tachyon Beam**) sit in shrouded high-tech emitter cowlings with no exposed gun barrels blocking your view.
- **Progressive Battle Damage & Lived-In Fleet:** All player and enemy ship exteriors carry dirt, grease streaks, and scorched blaster craters. As your hull takes hits, dual-ply spiderweb glass cracks, chips, and frame dents spread across the canopy, followed by rising console smoke, short-circuit sparks, and active cabin fire.
- **Three Graphics Detail Levels & Curved 2/3 Enemy Shields:** Switch live between **Low** (optimized low-polygon performance mode for integrated/older hardware), **Medium** (balanced baseline), and **High** (designed for dedicated GPUs with 4x MSAA, higher-polygon terrain/oceans/asteroids/shields, 3D bump-mapped hull craters, aerospace clearcoat & sky reflections, 280 m ocean screen-space reflections, and up to 44 dynamic hangar lights). On **Medium** and **High**, shielded enemy gunships project curved 3D plasma domes wrapping 2/3 of the hull (with an animated hexagonal plasma lattice on **High**).
- **Overhauled Single-Screen Astra Market, Pilot Stats & Live Hangar View:** Dock at Astra Station to view all 16 ships, weapons, defenses, utilities, and reloads simultaneously on a single non-scrolling screen alongside a live 3D ship preview and full On-Board manifest. Switch directly between **Astra Market**, **Stats** (live projected rank/medal, 4 rating pillars, Lark's tactical coaching, 6-sector evacuation log, and Tour vs. Career ledger), and **Hangar** (which moves navigation to the upper right for an unobstructed panoramic view of overhead bridge cranes, repair robots & drones fixing damaged ships, and allied fighters taking off and docking).

## Controls

| Desktop control | Action |
| --- | --- |
| Mouse / WASD | Aim and steer / move independently of the reticle |
| Hold F | Hold current flight line while traversing guns freely |
| Left mouse / V | Fire primary weapon / toggle automatic thermal burst governor |
| Space | Fire selected secondary weapon (Concussion, Swarm, or EMP) |
| Shift / B | Emergency side-dash / barrel roll (timed **B** shakes off Xylo canopy parasites) |
| C / X | Deploy chaff/flare countermeasure / trigger shield surge (+34 heat) |
| 1 / 2 / 3 / 0 | Route reactor power to Weapons / Shields / Engines / Balanced |
| R / I | Cycle radar scope range (180 / 360 / 720 m) / repeat boss recon |
| G / [ / ] | Cycle graphics detail (**Low** / **Medium** / **High**) / step quality down or up |
| Right mouse or Esc | Pause, switch secondary weapon, adjust Graphics (`Low`/`Medium`/`High`) & audio settings, or Save / Load |
| F11 / `` ` `` | Toggle fullscreen / open developer testing panel |

See the [Player Guide](Docs/FLIGHT_LAB.md#controls) for full tactical details, sector rescue objectives, and custom computer-voice authoring.

## Documentation index

- **[Player Guide (`Docs/FLIGHT_LAB.md`)](Docs/FLIGHT_LAB.md)** — Complete controls, six-world rescue table, hazard & dogfight tactics, market economy, voice authoring, and build/benchmark commands.
- **[Illustrated Player Manual (`Docs/Cosmic_Conflict_Player_Manual_v1.0.0.docx`)](Docs/Cosmic_Conflict_Player_Manual_v1.0.0.docx)** — Illustrated step-by-step Word manual bundled with each release.
- **[The Second Manifest (`Docs/HORROR_PASS.md`)](Docs/HORROR_PASS.md)** — Atmospheric world lighting, boss radio recast, and cockpit intrusion reference.
- **[Game Design & Development Outline (`Docs/Cosmic_Conflict_Development_Outline.md`)](Docs/Cosmic_Conflict_Development_Outline.md)** — Current architectural specification and verified release baselines.
- **[Investigation & Development Roadmap (`Docs/INVESTIGATION_AND_ROADMAP.md`)](Docs/INVESTIGATION_AND_ROADMAP.md)** — Engineering history, benchmarks, and validation records.
- **[Licenses & Credits (`Docs/LICENSES.txt`)](Docs/LICENSES.txt)** — Music, sound effects, voice synthesis, artwork, and engine attributions.

## Run and build from source

1. Bootstrap the pinned Godot **4.7.2-stable** engine and export templates (or open `current_dev/project.godot` in Godot 4.7.2):
   ```powershell
   .\tools\bootstrap.ps1
   ```
2. Run the automated headless test suite or compile a full Windows release installer (requires Inno Setup 6):
   ```powershell
   .\tools\build.ps1 -TestOnly
   .\tools\build.ps1 -Version 1.0.21
   ```

The [game scripts](current_dev/scripts), [shaders](current_dev/shaders), and [automated test suites](current_dev/tests) live under [`current_dev/`](current_dev).

## License and credits

Released under the [GNU GPL v3 license](LICENSE). See [Docs/LICENSES.txt](Docs/LICENSES.txt) for complete music, audio, voice, artwork, and third-party engine credits.
