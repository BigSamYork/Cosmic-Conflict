# Cosmic Conflict — restart handoff

**Paused at the user's request, 29 December 2026.** Resume only when asked. The game and authoring checkpoint is [b73a428](https://github.com/BigSamYork/Cosmic-Conflict/commit/b73a4280dcfec831eeed55c023fa370e71ac79f9) on [feature/sol-freight-ledger](https://github.com/BigSamYork/Cosmic-Conflict/tree/feature/sol-freight-ledger). This handoff follows that commit. No merge, release or installer change was requested. `main` and [v4.0.0](https://github.com/BigSamYork/Cosmic-Conflict/releases/tag/v4.0.0) are separate from this work.

**Read next:** [Full character roster, game progress, evidence and remaining work](Docs/COSMIC_CONFLICT_PROGRESS.md). All 50 new visitors have initial assets; **10 approved, 40 held**. The five original story principals have their own continuity review. The development campaign has 24 assignments, versus 12 in the released preview.

## Start here on the production laptop

1. The existing worktree is `C:\temp\Cosmic_Conflict`. Check `git status --short --branch` and `git log -2 --oneline` first. Use the development branch, not the historical release worktree. Six intentionally removed Word documents, drafts and local agent definitions were left untouched and out of the commits. Do not restore, publish or stage them with `git add .`.
2. **FreeCAD 26.3 and GIMP are installed on this PC.** FreeCAD: `%LOCALAPPDATA%\Programs\FreeCAD 26.3\bin\FreeCAD.exe`. GIMP 3: `%LOCALAPPDATA%\Programs\GIMP 3\bin\gimp-3.2.exe`. GIMP 2 is also installed. Use this PC for Godot, ordinary image processing and review. **All Blender work must run on the authorized helper**, not local Blender or local `bpy`.
3. The local studio is `C:\temp\Sunday_Pay_Studio\FlightCut\ConsistencyReview\Voyagers`. Start with `Cast_review.html`, `Cast_review.csv`, `StoryCast\Continuity.csv` and `08_Tavi\Refit3\Review.jpg`. Mateo's original design sheet is `08_Tavi\Design.png`. The studio, private references, editable project files and helper configuration are outside Git. Do not upload the unfiltered lore attachment or reference crops.

## Connecting to the Blender helper on this network

Run this **read-only** connection check from PowerShell on this laptop. It uses the existing local connection profile; it does not render, upload, overwrite models or modify the known-hosts file.

```powershell
Set-Location C:\temp\Cosmic_Conflict
$studio = (Resolve-Path '..\Sunday_Pay_Studio\FlightCut\ConsistencyReview\Voyagers').Path
$refit = Join-Path $studio 'ReviewTools\refit-one.ps1'
& $refit -CheckHelper
```

Verified at handoff: `/usr/bin/blender`, **Blender 4.0.2**, working directory ending in `cc4_art_f880cce/voyagers`. The helper is a Linux Docker environment. Cycles reported only CPU; do not infer GPU rendering from the host GPU.

- The laptop-only script above contains the current network address, Linux login, FreeCAD SSH identity reference, pinned host file, and exact SSH/SCP commands. Inspect its `$opts` and `Check` block locally if an interactive diagnosis is necessary. SSH uses `-p 2222`; SCP uses `-P 2222`. Use the existing identity for authentication only. The public repository intentionally contains no private network endpoint, key material or user-specific trust file.
- Keep `BatchMode=yes`, `IdentitiesOnly=yes`, `StrictHostKeyChecking=yes` and `UpdateHostKeys=no`. If the check fails, stop before exporting. Confirm the network, container and trusted host with the owner. Never bypass verification, replace the pin automatically, use an older network alias or fall back to local Blender.
- After the user resumes work, run **one ID at a time**. Example for the first new Theron proof, **after** wiring his runtime groups and checking the target folder is unused:

```powershell
$env:SUNDAY_PAY_CINEMA = (Resolve-Path '.\SundayPay\Playback').Path
& $refit -Number 9 -Folder 09_Theron -Revision Refit2 -Blender
```

`-Blender` sends the generator and the selected modules, runs the helper, retrieves the GLB and editable project, imports into Godot, and captures a native proof. It replaces that ID's game GLB; preserve the old proof first. Omit `-Blender` for runtime-only recaptures. The remote job already contains `names.json`, `packages` and `exports`. Custom dye maps need a separate upload. Never run the generator without an ID: that rebuilds the cast, including approved models.

## First work after the pause

**Do not confuse source with a finished model.** The current game still has the initial GLBs for 09, 10 and 25. New Python sources passed syntax checks, not Blender export, live animation or visual approval. No timed visor reveal is active yet.

1. **09 Captain Theron Vance:** [costume and visor](tools/sunday/voyager_theron.py), [portrait](tools/sunday/voyager_theron_face.py). The portrait builder is called at helmet height 1.633 m. Mount `Visor`, `Portrait`, `Iris0` and `Iris1` under the actual head. Include the leg-mounted `Flap0/1` and articulated `Digits0/1`. Raise the hinged visor, show the healed facial distortion, animate rapid alternating bloodshot eye movements about the eye pivots (start around ±14°), then close. Check the axes after glTF conversion.
2. **25 Apex-7:** [armor and motion shapes](tools/sunday/voyager_apex.py), [mouth](tools/sunday/voyager_mouth.py). Mount `Visor`, `Beak` and `Tendril0` through `Tendril7`. No eyes. Open fully before extension; animate the eight `Wave`/`Curl` pairs out of phase for four seconds. Retract both lateral spread and depth before closure. Check at least two cycles, including off-axis views. Use elapsed game time, not stride distance. Respect pause and reduced effects.
3. **10 Leo Kross:** [model](tools/sunday/voyager_leo.py) and [paint](tools/sunday/leo_paint.py). The local `10_Leo\leo_dye.png` predates the final paint correction. Regenerate it, check alignment, add the module and dye to the generator and helper workflow, and wire the speaking face and fingers. Do not use the old atlas as a final.
4. Continue the held IDs and the five returning principals. Keep the new designs separate from the existing released characters. The coordinator owns shared files and exports. Elias Ward and Mateo Reyes handle character beats and art direction; Ines Navarro, Julian Park, Rafael Ortiz and Sora Chen contributed specialist sources. The former Editor was stood down and did not confirm stopping. All assigned production and review agents were idle at the checkpoint. A new session must not assume old agents or jobs are active.

Use [the generator](tools/sunday/voyagers.py), [registry](current_dev/scripts/voyager_registry.gd), [walker](current_dev/scripts/cantina_walker.gd) and [capture tool](tools/sunday/review_voyager.gd). For both visor reveals add timed close-up evidence, since the existing short walking plate cannot prove their duration. Keep each candidate review-only until independent art **and** motion reviewers pass the same revision. Update `FLOOR`, the local `ReviewTools\cast_review.py` approval map and notes together, then regenerate the gallery and ZIP.

## Checks and outstanding game work

From the repository root with the cinema path set as above:

```powershell
$g = '.\.tools\godot\Godot_v4.7.2-stable_win64_console.exe'
& $g --headless --path .\current_dev --check-only --script res://scripts/main.gd
& $g --headless --path .\current_dev --quit-after 500 --script res://tests/test_cantina_flight_cut.gd
& $g --path .\current_dev --audio-driver Dummy --resolution 320x180 --quit-after 500 --script res://tests/test_cantina_flight_cut.gd -- --sunday-pay
& $g --headless --path .\current_dev --quit-after 6000 --script res://tests/test_cantina_shift.gd
& $g --headless --path .\current_dev --script res://tests/test_sunday_line.gd -- --sunday-pay --with-line-takes
```

All five checks passed at the checkpoint, including the Tavi grip, payout and return, standard and Sunday rosters, and 36 finale paths. Check exit status, `FAILURES=0` and absence of script errors. All 100 imported maps matched their GLBs. The full assisted 24-job tour passed earlier on the guns route; it was not rerun for this handoff.

Next game tests: personal scoop with missed pass and retry, hold capacity, clinic settlement exactly once, and three repeat-watch variants. Finish the environment review, remaining voice work and bespoke hazards. The optional carrier and in-game visitor gallery remain proposals, not delivered features. See [Sunday Pay details](Docs/SUNDAY_PAY_GAME_CHANGES.md) and [station testing](Docs/STAGE_TWO.md).
