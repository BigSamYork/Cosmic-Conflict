param([switch]$Check)
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$version = (Get-Content -Raw -LiteralPath (Join-Path $repo 'tools\toolchain.json') | ConvertFrom-Json).godot
$engine = Join-Path $repo ".tools\godot\Godot_v${version}_win64_console.exe"
$project = Join-Path $repo 'current_dev'
$media = Join-Path $PSScriptRoot 'Playback'
foreach ($file in @($engine, (Join-Path $project 'project.godot'), (Join-Path $media 'A1_in.ogv'),
        (Join-Path $media 'A1_out.ogv'), (Join-Path $PSScriptRoot 'Voice\Takes.json'))) {
    if (!(Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing preview file: $file" }
}
if ((Get-Content -LiteralPath (Join-Path $media 'FlightCut_v2.txt') -Raw).Trim() -cnotmatch '^WIND_FALL_(34|46)_11$') {
    throw 'Missing Windfall version marker.'
}
if ($Check) {
    foreach ($key in 'rill', 'nell', 'sol', 'jo', 'ilex') {
        if (!(Test-Path -LiteralPath (Join-Path $project "assets\sunday\$key.scn"))) { throw "Missing actor: $key" }
    }
    $clips = @('A1.ogv', 'A2.ogv', 'B1.ogv')
    foreach ($hull in 'rook', 'hawk', 'titan', 'bastion', 'emergency') {
        foreach ($code in 'B2', 'C1', 'C2', 'D1', 'D2') { $clips += "$hull\$code.ogv" }
    }
    foreach ($clip in $clips) {
        $file = Get-Item -LiteralPath (Join-Path $media "Theater\$clip")
        if (!$file.Length) { throw "Empty theater copy: $clip" }
    }
    Write-Output 'Flight Cut: engine, opening pair, voice manifest, five actors and 28 theater copies found.'
    return
}
$prior = $env:SUNDAY_PAY_CINEMA
try {
    $env:SUNDAY_PAY_CINEMA = $media
    if (!(Test-Path -LiteralPath (Join-Path $project '.godot\global_script_class_cache.cfg'))) {
        & $engine --headless --path $project --editor --import --quit
        if ($LASTEXITCODE) { throw "Godot import failed with code $LASTEXITCODE." }
    }
    & $engine --path $project -- --sunday-pay
    if ($LASTEXITCODE) { throw "Godot exited with code $LASTEXITCODE." }
} finally {
    $env:SUNDAY_PAY_CINEMA = $prior
}
