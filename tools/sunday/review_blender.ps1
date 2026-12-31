[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateRange(1,50)][int]$Number,
    [Parameter(Mandatory)][string]$Folder,
    [Parameter(Mandatory)][string]$Revision,
    [ValidateSet('team1','team2','team3')][string]$Team = 'team1',
    [string[]]$ExtraModules = @(),
    [string[]]$Textures = @()
)
$ErrorActionPreference = 'Stop'
$repo = 'C:\temp\Cosmic_Conflict'
$studio = 'C:\temp\Sunday_Pay_Studio\FlightCut\ConsistencyReview\Voyagers'
$py = "$repo\.tools\sunday-render\Scripts\python.exe"
$godot = "$repo\.tools\godot\Godot_v4.7.2-stable_win64_console.exe"
$id = 'v{0:d2}' -f $Number

$opts = @(
    '-o','BatchMode=yes','-o','IdentitiesOnly=yes',
    '-i',"$env:USERPROFILE\.ssh\id_ed25519_freecad",
    '-o','StrictHostKeyChecking=yes',
    '-o',"UserKnownHostsFile=$repo\.tools\blender-2222.known_hosts",
    '-o','UpdateHostKeys=no','-o','ConnectTimeout=15'
)

$remoteDir = "cc4_art_f880cce/voyagers/$Team"
$charDir = (New-Item -ItemType Directory -Force -Path (Join-Path $studio $Folder)).FullName
$out = (New-Item -ItemType Directory -Force -Path (Join-Path $charDir $Revision)).FullName

# Upload core + character-specific Python modules
$sources = @("$repo\tools\sunday\voyagers.py", "$repo\tools\sunday\voyager_pbr.py")
$autoMod = "$repo\tools\sunday\voyager_c$('{0:d2}' -f $Number).py"
if (Test-Path $autoMod) { $sources += $autoMod }
$namedMods = @{
    8  = @('voyager_tavi.py')
    9  = @('voyager_theron.py', 'voyager_theron_face.py')
    10 = @('voyager_leo.py')
    25 = @('voyager_apex.py', 'voyager_mouth.py')
}
if ($namedMods.ContainsKey($Number)) {
    foreach ($nm in $namedMods[$Number]) {
        $p = "$repo\tools\sunday\$nm"
        if (Test-Path $p) { $sources += $p }
    }
}
foreach ($m in $ExtraModules) {
    if (Test-Path $m) { $sources += $m }
}
scp -P 2222 @opts @sources "foam@192.168.1.106:$remoteDir/"
if ($LASTEXITCODE) { throw "Module upload failed for $id" }

# Upload character PBR textures if present
$texFiles = @()
foreach ($suffix in @('albedo','normal','orm','dye')) {
    $p = "$repo\tools\sunday\textures\${id}_${suffix}.png"
    if (Test-Path $p) { $texFiles += $p }
}
foreach ($t in $Textures) {
    if (Test-Path $t) { $texFiles += $t }
}
if ($texFiles.Count -gt 0) {
    scp -P 2222 @opts @texFiles "foam@192.168.1.106:$remoteDir/textures/"
    if ($LASTEXITCODE) { throw "Texture upload failed for $id" }
}

# Run Blender 4.0.2 on Helper PC inside isolated team workspace
ssh -p 2222 @opts foam@192.168.1.106 "set -e; cd ~/$remoteDir; blender -b --factory-startup --python-exit-code 5 --python voyagers.py -- $Number > $id.log 2>&1 || { tail -n 20 $id.log; exit 1; }; grep VOYAGER $id.log"
if ($LASTEXITCODE) { throw "Helper PC Blender build failed for $id" }

# Retrieve GLB + editable .blend archive
scp -P 2222 @opts "foam@192.168.1.106:$remoteDir/exports/$id.glb" "$repo\current_dev\assets\voyagers\"
if ($LASTEXITCODE) { throw "GLB retrieval failed for $id" }
scp -P 2222 @opts "foam@192.168.1.106:$remoteDir/exports/$id.blend" "$charDir\"
if ($LASTEXITCODE) { throw "Blend source retrieval failed for $id" }

# Serialize Godot import + native capture via shared mutex
$mutex = New-Object System.Threading.Mutex($false, 'Local\CosmicConflictGodotMutex')
$acquired = $false
try {
    $acquired = $mutex.WaitOne([TimeSpan]::FromMinutes(6))
    if (-not $acquired) { throw "Timed out waiting for Godot mutex" }

    $importLog = "$repo\current_dev\.godot\$id-$Revision-import.log"
    & $godot --headless --path "$repo\current_dev" --editor --import --log-file $importLog --quit *> $null
    if ($LASTEXITCODE) {
        Get-Content $importLog -Tail 20 -ErrorAction SilentlyContinue
        throw "Godot import failed for $id"
    }

    $capLog = "$repo\current_dev\.godot\$id-$Revision-capture.log"
    & $godot --path "$repo\current_dev" --audio-driver Dummy --resolution 320x180 --log-file $capLog --quit-after 650 --script ..\tools\sunday\review_voyager.gd -- --sunday-pay "--review-voyager=$Number" "--capture-dir=$out" *> $null
    if ($LASTEXITCODE -or !(Select-String -SimpleMatch "VOYAGER_REVIEW_CAPTURED=$Number" -Path $capLog -Quiet)) {
        Select-String -Path $capLog -Pattern 'ERROR:|WARNING:' -Context 0,1 | Select-Object -First 8
        throw "Godot native capture failed for $id (see $capLog)"
    }
} finally {
    if ($acquired) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
}

& $py -B "$repo\tools\sunday\review_plate.py" $Number $out
if ($LASTEXITCODE) { throw "review_plate.py failed for $id" }
Get-Item "$out\Review.jpg" | Select-Object FullName, Length
