# Rebuilding the artwork

[Review and comparison frames](../ART_REVIEW.md) · [Runtime file index](sources.md) · [Blender libraries](../../Art)

The game loads the exported assets under `current_dev`. The [source scripts](../../tools/fleet) generate the meshes and editable Blender scenes. To change a design permanently, update its source or keep your edited scene in a different file. A full rebuild writes over the named exports and libraries.

Run these PowerShell examples from the repository root. The review used Blender 4.5.3 and Godot 4.7.2. Change the executable paths to match your installation. The standalone texture scripts use Python with NumPy and Pillow.

```powershell
$blender = '.\.tools\fleet\blender-4.5.3-windows-x64\blender.exe'
$godot = '.\.tools\godot\Godot_v4.7.2-stable_win64_console.exe'
$background = '--background', '--factory-startup', '--threads', '4', '--python-exit-code', '1'
```

Keep the thread count fixed when rebuilding the ice ridge. Blender’s voxel remesher can sample the surface in a different order when the worker count changes. The exported ridge uses four workers.

## Geometry

The fleet, attachment and scenery exports share a vertex color and finish convention. The shaders use the first UV coordinate to identify the finish. The second can hold part-specific data such as the engine flow position. Preserve both coordinates, mesh origins, vertex colors and named animation tracks on re-export. Each runtime mesh has one surface. Assembled models can use several independently animated meshes.

| To rebuild | Run in a fresh Blender process |
| --- | --- |
| Fleet hulls and the flyable ships | `& $blender @background -P tools/fleet/build_fleet.py` |
| Removable modules | `& $blender @background -P tools/fleet/build_boss_parts.py` |
| Small flight models and hive parts | `& $blender @background -P tools/fleet/build_field_models.py` |
| Three interchangeable pilot assemblies | `& $blender @background -P tools/fleet/build_player_guns.py` |
| Orbital tow craft, trailer and relay fittings | `& $blender @background -P tools/fleet/build_service_fittings.py` |
| Ground textures and installation gallery | `& $blender @background -P tools/fleet/build_ground.py -- --gallery` |
| All 125 ground GLBs, including moving rigs | `& $blender @background -P tools/fleet/build_ground_catalog.py` |

For a small change, pass just the required GLB stems. This example updates the bridge, load and carriage without writing the galleries.

```powershell
& $blender @background -P tools/fleet/build_ground_catalog.py -- hangar_bridge_girder hangar_crane_payload hangar_crane_trolley
```

After changing a player ship, check the parked cockpit alignment in `StationHangar.CABIN_FIT` and its gear through compression and lift-off. The saddles are fitted to the underside of each ship. Check the stowed pose and the deck contact at full weight on both the hangar and return stages.

When rebuilding `astra_terminal`, keep the annulus, its feet and fan trusses
in `grand_orbital_ring`. They carry a UV.y tag of 0.625; metal platform
legs and braces use 0.75 and the reusable deck uses 0.5. Nightbloom
replaces the steel supports with fluted mangrove roots. `FleetArt.rigid_links` splits the baked assembly once after import
without depending on face order. Run `test_radar_rocks_hangar.gd` to check
deck bounds, approach clearance and moving equipment for all eleven designs.

The [port hardware](../../tools/fleet/build_port_fittings.py) exports five
FreeCAD assemblies in metres. The [port materials](../../tools/fleet/build_port_textures.py)
batch generates the tiled shipyard, citadel, collector, chitin and strata
maps plus the worn lettering atlas. Rebuild from the checkout root:

```powershell
& "$env:LOCALAPPDATA\Programs\FreeCAD 26.3\bin\python.exe" .\tools\fleet\build_port_fittings.py
& "$env:LOCALAPPDATA\Programs\GIMP 3\bin\gimp-console-3.2.exe" -n -i -d --batch-interpreter=python-fu-eval -b "import runpy; runpy.run_path(r'tools\fleet\build_port_textures.py')" --quit
& $godot --headless --path .\current_dev --editor --import --quit
```

The other editable galleries use `build_astra_station.py`, `build_astra_equipment.py`, `build_siege.py`, `build_world_gardens.py`, `build_surface_life.py -- --gallery` and `build_walkers.py -- --gallery` in the same folder. The [FreeCAD layout studies](../../tools/fleet/build_freecad_assets.py) export to `Art/freecad-previews`. The standalone [terminal study](../../tools/fleet/build_astra_hangar_glb.py) writes a preview. Use the ground catalog for the game meshes.

## Material maps

The scripts below regenerate their named maps. Run only those you need. The [GIMP batch](../../tools/fleet/build_gimp3_textures.py) can also populate missing base maps for the hull, hangar and cinematics. Use its documented command from the project root. Run the cockpit damage and plating scripts after that batch to keep the revised channels.

```powershell
python tools/build_sector_sky.py
python tools/build_sea_texture.py
python tools/build_ignis_basalt.py
python tools/build_cryo_snow.py
python tools/build_regolith.py
python tools/build_serpent_scales.py
python tools/build_cabin_contact.py
python tools/build_cabin_damage.py
python tools/fleet/build_hull_plating.py
```

For the hull map, red stores the joint mask, green controls surface sheen and blue and alpha encode signed slopes. Import this map as data and preserve its mipmaps. The [panel shader](../../current_dev/shaders/hull_plating.gdshaderinc) filters detail by screen coverage and material. Keep markings, glass, lighting and soft tissue out of the ceramic and painted-panel finishes.

## Cockpit and interface

The pilot library uses a calibrated perspective camera. Keep that camera fixed when checking an instrument surround or making a replacement trim mask. Run the cockpit script without `--only` to save the complete Blender library. The market render creates twelve intermediate equipment portraits under `.tools/fleet/catalogue`. Godot then assembles the equipment, ships and destination views into two atlases.

Check the rendered portraits against a dark background at their in-game size. The light beams, shield and flare trails use the alpha channel for their falloff. Cycles can produce small shading differences across devices. The cooling unit in the editable library uses a single surface on each end tank to prevent overlapping faces from rendering black on the CPU.

```powershell
& $blender @background -P tools/fleet/build_cockpits_and_guns.py -- --assets-dir current_dev/assets
& $blender @background -P tools/fleet/build_cockpit_trim.py
& $blender @background -P tools/fleet/build_catalogue.py
& $blender @background -P tools/fleet/build_campaign_medals.py
```

## Godot import and verification

Reimport changed files before rendering dependent assets. The foredecks, catalog and terrain silhouettes require a renderer. The silhouette sheet holds eight views per caster. Rebuild it when a model or the order in `TerrainContact.shadow_casters()` changes. Keep its mipmaps enabled. The icon and coat mesh library can be built headlessly.

```powershell
& $godot --headless --path current_dev --editor --import --quit
& $godot --headless --path current_dev --script "$PWD/tools/fleet/build_glacier_mauler.gd"
& $godot --headless --path current_dev --script "$PWD/tools/fleet/build_application_icon.gd"
& $godot --path current_dev --rendering-method mobile --script "$PWD/tools/fleet/render_terrain_profiles.gd"
& $godot --path current_dev --rendering-method mobile --script "$PWD/tools/fleet/render_cockpit_foredecks.gd"
& $godot --path current_dev --rendering-method mobile --script "$PWD/tools/fleet/render_catalogue.gd"
& $godot --headless --path current_dev --editor --import --quit
```

For a visual check, use each renderer with the same test and compare the corresponding frames. For example, this runs the five-ship console test in separate output folders. Replace the test name with `test_orbital_arrival.gd` for the six handoffs or `test_v1022_upgrades.gd` for the hangar and cinematics.

```powershell
foreach ($method in 'mobile', 'gl_compatibility') {
    $out = New-Item -ItemType Directory -Force -Path ".tools/art-check/$method"
    & $godot --path current_dev --rendering-method $method --audio-driver Dummy --script res://tests/test_console_layout.gd -- "--capture-dir=$($out.FullName)" --screenshots $out.FullName
    if ($LASTEXITCODE -ne 0) { throw "Art check failed on $method" }
}
```

[The station test](../../current_dev/tests/test_radar_rocks_hangar.gd) checks moving attachments and clearances headlessly. [The flight guide](../FLIGHT_LAB.md) lists additional gameplay and rendering tests. Check the silhouette in motion, feet or wheel contact, panel alignment across moving parts and the same subject at flight distance before approving a change.
