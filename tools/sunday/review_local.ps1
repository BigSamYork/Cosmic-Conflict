[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateRange(1,50)][int]$Number,
    [Parameter(Mandatory)][string]$Folder,
    [Parameter(Mandatory)][string]$Revision,
    [int]$TileSize = 256,
    [switch]$SkipBuild
)
$ErrorActionPreference = 'Stop'
$repo = 'C:\temp\Cosmic_Conflict'
$studio = 'C:\temp\Sunday_Pay_Studio\FlightCut\ConsistencyReview\Voyagers'
$py = "$repo\.tools\sunday-render\Scripts\python.exe"
$godot = "$repo\.tools\godot\Godot_v4.7.2-stable_win64_console.exe"
$id = 'v{0:d2}' -f $Number

$out = (New-Item -ItemType Directory -Force -Path (Join-Path (Join-Path $studio $Folder) $Revision)).FullName

if (-not $SkipBuild) {
    & $py -B "$repo\tools\sunday\build_voyager_local.py" $Number --tile-size $TileSize
    if ($LASTEXITCODE) { throw "Local GLB build failed for $id" }
}

# Serialize Godot .godot/ import & native capture across competing parallel teams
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
