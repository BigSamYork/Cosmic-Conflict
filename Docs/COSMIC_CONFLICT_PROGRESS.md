# Cosmic Conflict | Development checkpoint

**29 December 2026** · Sunday Pay / Operation Windfall · **Paused by request.** See the [restart handoff](../progress.md) for the published checkpoint, local tools and Blender helper.

## At a glance

| Area | Verified so far | Still open |
| --- | --- | --- |
| Public Windows release | [v4.0.0](https://github.com/BigSamYork/Cosmic-Conflict/releases/tag/v4.0.0) includes the base game and an optional 12-job Sunday Pay preview. | No new build has been published from the development branch. |
| Campaign | The development build completed all 24 Sunday assignments on the assisted guns route, including the rescue, clinic handoff and reload. | Fly the personal pickup route, failure cases and repeat watches end to end. |
| New characters | All 50 have initial models and individual reviews. **10 approved for ordinary play; 40 held.** | Refine and test each held character. A model export is not approval. |
| Five returning principals | Rill, Nell, Sol, Jo and Ilex-7 have separate continuity assessments. | Bring all five up to the new visual standard without changing their identities. They are not included in the 50. |
| Presentation | Eight films, ship-specific playback, new station performances and regional lighting work are in place. | Complete the remaining voice and environment consistency work. |

GitHub branch `feature/sol-freight-ledger` contains `f880cce` (Sol's freight accounts) and [b73a428](https://github.com/BigSamYork/Cosmic-Conflict/commit/b73a4280dcfec831eeed55c023fa370e71ac79f9) (Jo's finale, character work, tests and unfinished design sources). It has not been merged into `main`. **Back up a named save before moving between development and v4.0.0.** A save advanced into the later chapters is not a safe downgrade test.

## Character production

The game uses four approved Astra contacts and a rotating selection of approved walkers. Other walking slots retain the existing crew. Review-only models require an explicit preview; they do not enter the normal rotation. Each new character needs both an independent sculpt/material review and an in-game performance/contact review.

### Approved and active in development

| ID | Character | Revision | What makes the performance distinct |
| --- | --- | ---: | --- |
| 01 | Kaelen Vash | 5 | Split, leg-mounted tunic panels clear opposite strides; hood, pack and mask move with the traveller. |
| 02 | Jaxen “Scrap” Thorne | 3 | Shoulder searchlight, salvage harness and articulated rescue gloves. |
| 03 | High Navigator Orin Voss | 3 | Engraved compass crown and separate ceremonial cloth panels. |
| 04 | Commander Rix Halen | 3 | Astra prospector. Six gloved button presses record six crew confirmations, then ALL CLEAR. |
| 05 | Zephyr Vance | 6 | Downward cyan visor lights, sun damage, facial creases and a slung laser rifle. She traces her chart back to a remembered star. |
| 06 | Mara Dun | 10 | Astra quartermaster. Flask grip and a hood whose hem stays anchored to the coat while the crown follows her head. |
| 07 | Silas Vane | 4 | Recessed violet optics and cyan filters. He touches the shoulder pickup with two fingers, then turns toward the sound. |
| 08 | Tavi Korr | 3 | Sealed visor and collar, climbing harness and articulated lifeline. She catches the brass snap, offers the line, then returns it to her belt. Minor forearm strap polish remains. |
| 18 | Xylar | 4 | Astra fence. Four hands and a transponder that confirms only when the key reaches its reader. |
| 26 | Dr. Mira Vance | 6 | Astra surgeon. A moving diagnostic ring scans the graft before GRAFT OK appears. |

### Current work and review queue

| ID | Character | What must be demonstrated before approval |
| --- | --- | --- |
| 09 | Captain Theron Vance | Suit, split coat, moving visor and portrait sources are committed, not yet exported or animated. Periodically raise the visor, reveal the asymmetrically scarred face and bloodshot eyes, dart the gaze from side to side, then close it. |
| 10 | Leo Kross | Face, hair, suit and atlas sources are committed. Regenerate the corrected atlas, wire the generator and verify speech and blink alignment in Godot. |
| 25 | Apex-7 | Armor, visor and creature sources are committed, not yet exported or animated. Reveal only a beak and **eight** octopus arms, no eyes. Extend, wiggle for **four seconds** (requested range 3–5), retract fully, then close. Check timing and clearance on repeated cycles. |

The remaining queue is grouped by the supplied character sheets. These are existing concept identities, not replacement names or extra cast members.

| Group | Remaining IDs outside the current work above | Principal fixes |
| --- | --- | --- |
| Astral organics | 11–17, 19–20 | Distinct anatomy for Lyra and Astraea, whose first passes shared the same geometry. Replace rigid fins, uniform armor and spikes with appropriate membranes, growths, chitin or crystal; correct gait and cloth clearance. |
| Cybernetic envoys | 21–24, 27–30 | Pressure seals, facial response, articulated equipment, working tool arms and independent garment panels. |
| Void scholars | 31–40 | Gown, sleeve and knee clearance; convincing grips on staffs; controlled glow; orbit ribbons clear of the hands. |
| Planetary specialists | 41–50 | Species-specific anatomy, gait and gestures, including webbed feet, talons, beak, pincers, tendrils, multiple hands and tails. |

**Returning principals:** Rill needs organic skin and working chef clothing around six arms. Preserve Nell's antennae and compound eyes; Sol's flexible trunk and rigid tusks; Jo's copper scales, ray silhouette and turquoise eyes; and Ilex-7's numbered cap, grille and spring mechanism. All five have an art hold. Ilex-7 passed the preliminary motion review; the other four require motion review after restyling.

### Review evidence and working method

- The original four Astra patrons have been replaced at the counter, dining booth and sink. Contract logic, inspection hit targets and original recording credits are preserved.
- The repeated rock-painting action was removed. Regional tools now include a pressure valve, cold trap, shortwave radio, seedling, impeller and sun mirror.
- Mara: **0 affected poses in 5,644 samples across 48 clips** after the hood fix. The measured native skinning discrepancy was below 0.024 mm. These are sampled poses, not a guarantee between samples.
- Zephyr: the extended index was tested across 20 positions at 4.5 mm target clearance. Silas: the largest measured fingertip-to-grille gap was about 1.15 mm. Both special gestures are suppressed in reduced effects.
- Elias Ward develops the story beats with lead designer Mateo Reyes. Ines Navarro handles costume and equipment, Julian Park portrait and hair work, Rafael Ortiz the scarred portrait, and Sora Chen the eight-arm creature. The former Editor is no longer assigned. Model preparation can overlap; exports and independent sign-offs are tracked by character and revision.
- Blender work runs on the authorized helper. Local Godot imports and captures prove what actually appears in play. The helper's current Cycles device check reported CPU only; GPU rendering is not assumed.

## Game and campaign

Each round returns to the same six worlds for a different reason. The through-line is the value of a spare tonne of cargo space and the local crews ready to help when a ship cannot.

| Round | Lead and objective | Implementation |
| --- | --- | --- |
| I — Six kitchens | Rill gets Kit's damaged Rook back to work and supplies the orchard crews. | Released preview. Actual trade lots, reserved capacity, customs and legal Spore silk versus restricted Firearms. |
| II — Clock slips | Nell and Ilex-7 expose the cost of unpaid standby time. | Released preview. Six timed arrivals, throttle-dependent approaches, dispatches and a clock ledger. |
| III — Freight accounts | Sol Brega shows what a run actually costs. | Development only. Real purchase lots, sales, fuel, repairs and losses. A loss still counts; there is no automatic reimbursement. |
| IV — The Sunday Line | Jo Sayer proves the need for six local launches. Gant becomes the passenger who needs rescue. | Development only. Six defended launches, rescue choice, custody, clinic settlement, saved statement and repeat-watch paths. |

**Cinematics and stations.** The eight-film Flight Cut includes new opening and chapter sequences, original audio, 93 campaign voice takes and ship-aware variants. Sol's trunk was rebuilt around 168 poses without moving the tusks. The Sunday crew booth supports conversations and replay. Travel and Trade share destination selection. Hangar navigation retains four camera views and consistent station-menu returns.

### What has passed, and what has not

| Evidence | Scope and limitation |
| --- | --- |
| Assisted 24-mission tour | Completed the guns route through Jo's rescue, clinic settlement and saved statement. It did not fly the alternative personal pickup. |
| 36 finale-state cases | Six possible final ports × two rescue roles × three service histories, including JSON save and reload. This is a state test, not 36 live flights. |
| Cantina regression checks | Both standard and Sunday modes passed with all ten approved guests. The shift and Tavi's payout, grip, return and reduced-effects checks passed. All 100 extracted texture maps matched their 50 GLBs. Re-run after each roster change. |
| Earlier presentation and audio checks | Four hangar cameras, 22 menu return paths, 120 regional seating arrangements and 611 ordinary mission recordings checked. Recording validation is not completion of the rewrite. |

## Work remaining, in priority order

1. **Character production:** finish the active designs, capture close-ups and native motion, test attachment and clearance, and release only reviewed revisions into the roster. Continue through the held characters and five returning principals.
2. **Rescue and postgame:** fly Kit's personal scoop with a missed first pass, retry, full hold, clinic handoff, reload and duplicate-payment checks. Exercise all three repeat-watch variants in actual play.
3. **World and station continuity:** finish the scenery, station and hangar comparison against the approved cast. Confirm the environment review before signing it off. Regional portrait lighting alone is not full scene approval.
4. **Mission and dialogue polish:** finish remaining legacy rewrites, recordings, attribution and playback checks. Some encounters still use the regional courses. Finish bespoke hazards and decide whether to retain the optional carrier and in-game visitor gallery. Neither is counted as delivered.
5. **Release readiness:** the development checkpoint is on GitHub. Before any merge, re-run campaign, save compatibility, audio, station and export tests. Build and verify a new installer and portable package only when a new release is authorized. Do not overwrite v4.0.0.

## Where to look

- [Sunday Pay design and implementation status](SUNDAY_PAY_GAME_CHANGES.md#8-current-implementation-status--opt-in-desktop-preview)
- [Station work, cast testing and hood study](STAGE_TWO.md)
- [Flight and station controls](FLIGHT_LAB.md)
- [Live cast registry](../current_dev/scripts/voyager_registry.gd)
- [Cantina pose and equipment checks](../current_dev/tests/test_cantina_flight_cut.gd)
- [Finale-state tests](../current_dev/tests/test_sunday_line.gd) and [assisted flight tour](../current_dev/tests/test_voyage_tour.gd)

On the production laptop, the separate studio evidence is under `Sunday_Pay_Studio\FlightCut\ConsistencyReview\Voyagers` alongside the repository. Open `Cast_review.html` for the visual gallery, `Cast_review.csv` for individual findings, or `Cosmic_Conflict_Cast_Review.zip` for the offline copy. These are development evidence, not public release files.
