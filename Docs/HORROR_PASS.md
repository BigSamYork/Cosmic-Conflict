# Cosmic Conflict • The second manifest

Astra’s machines believe an uploaded mind counts as a rescue. The pilot still has to get the people out. The six rescue routes keep their original outcomes, including the alternate pickups and the two-knock reply.

## Worlds

- [x] 01. Give each surface and time of day its own fog profile, continuous through transitions.
- [x] 02. Layer the sky and deepen the horizon.
- [x] 03. Carry the planet limb into reentry.
- [x] 04. Separate hot and cooled basalt on Ignis.
- [x] 05. Give Cryo snow and glacier ice distinct optical depth.
- [x] 06. Reflect city light on Vespera's wet ground.
- [x] 07. Distinguish Xylo mud, pools and vegetation.
- [x] 08. Resolve wind in Kharon's dunes and storm light across Thalassa's swells.

## Ships and hardware

- [x] 09. Differentiate painted armor, worn metal and clearcoat.
- [x] 10. Add reflective glazing and engine detail to the fleet.
- [x] 11. Give living boss shells and exposed hearts a wet finish.
- [x] 12. Improve the transition from intact armor to open damage.
- [x] 13. Give asteroids and fragments a more dimensional surface.
- [x] 14. Light the hangar and station hardware for depth.
- [x] 15. Improve cockpit finish and instrument glass without losing legibility.

## Creatures and ambushes

- [x] 16. Stage an approach before the Xylo predator hits.
- [x] 17. Make the canopy strike land with weight and recoil.
- [x] 18. Add close-range wet contact and skin detail.
- [x] 19. Stage the Glacier Mauler reveal out of the ice.
- [x] 20. Give stealth ships a disturbing reveal as the cloak breaks.

## Voices, story and sound

- [x] 21. Recast the Sovereign and remove the pitched-up boss voices.
- [x] 22. Master distinct radio signatures with controlled peaks and intelligible speech.
- [x] 23. Rewrite and record twelve arrivals around a rescue system that counts copies as survivors.
- [x] 24. Record three progressive damage reactions per boss that reveal what is inside.
- [x] 25. Connect the six rescue missions and the ending through human dispatches.
- [x] 26. Reveal the stolen voice through the radio identification as the beacon gives its jump order.
- [x] 27. Synchronize boss captions to recorded speech and distinguish the hostile channel.
- [x] 28. Turn the opening distress rhythm into a cockpit scare.
- [x] 29. Stage a second distinct visual intrusion during a boss encounter.
- [x] 30. Score the intrusions with positional sound, silence and recovery, respecting player settings.

## What to look for

The blockade stays in view as the blue LARK label changes to an amber SPOOFED BEACON. Lark comes back on her own channel to warn Vale. The inspection lens appears only on approach to the Vulcan Siege Runner and the Stealth Dreadnought Nyx. On approach to the Glacier Bore-Mech or the Storm Ark, listen for three taps traveling across the cockpit. A palm hits on the third tap and leaves a print in the condensation. The sights and warning instruments stay in front of both effects.

The friendly channel now sits below the sightline so the clinic keeper can speak without obscuring the parasite's mouth. The hostile channel sits just below the upper instrument. Its captions follow the recorded starts of the sentences. Reducing effects suppresses both cockpit interruptions, including their sound cues. Muting audio leaves the visual beats in place.

## Graphics audit

| Area | Finding | Change |
| --- | --- | --- |
| Approach and flight | A common fog density gave all worlds the same sight distance. | Sector and daylight tables drive the haze on both sides of each transition. Space stays clear. |
| Materials | Living boss hulls missed the wet finish. Splintered asteroids lost their geology. | The sealed and exposed states use matching surface coordinates. Fragments inherit the mineral seams. |
| Action | The charging guide could vanish during a decloak. The canopy strike lacked recoil. | The guide stays visible, the grip rebounds, and the serpent's jaw and pupils follow its attack. |
| Graphics compatibility | Repeated scenery, articulated insects and the egg field exhausted the OpenGL instance buffer. | Identical surfaces share one material per finish. Animated parts with individual state still have separate controls. |
| Voices | The Sovereign used an already high voice raised three semitones. | A lower adult profile and two short reflections give the Sovereign a measured delivery. The arrival median moved from about 280 Hz to 94 Hz. |

## Verification

Windows, Godot 4.7.2, GeForce RTX 4060. The test-only build passed 33 checks. Fourteen native suites passed with the Vulkan Mobile renderer. The opening, six-world surface, Xylo and boss render suites also passed under desktop OpenGL Compatibility. This does not measure frame rates on mobile hardware.

All 48 mono recordings were checked at 24 kHz. After retakes, automated transcription matched the script apart from two numbers written as digits. No samples clipped. The highest measured true peak was −0.89 dBTP.
