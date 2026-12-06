#requires -Version 5.1

[CmdletBinding()]
param([string]$EnginePath = 'C:/Program Files/Epic Games/UE_5.8')

$ErrorActionPreference = 'Stop'
$project = Join-Path $PSScriptRoot 'MovementValidation.uproject'
$uat = Join-Path $EnginePath 'Engine/Build/BatchFiles/RunUAT.bat'
if (!(Test-Path -LiteralPath $uat -PathType Leaf)) {
    throw "Unreal Automation Tool missing at $uat"
}
if (Get-Process UnrealEditor*,MovementValidation* -ErrorAction SilentlyContinue) {
    throw 'Close Unreal and any sandbox instance before packaging.'
}

$id = '{0}-{1}' -f [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss'), [Guid]::NewGuid().ToString('N').Substring(0, 8)
$run = Join-Path $PSScriptRoot "Saved/SandboxPackage-$id"
New-Item -ItemType Directory -Path $run -Force | Out-Null
$stage = Join-Path $run 'Stage'
$archive = Join-Path $run 'Package'
$log = Join-Path $run 'BuildCookRun.log'
Write-Host "Packaging the original sandbox. Run directory $run"

$arguments = @(
    'BuildCookRun'
    "-project=$project"
    '-target=MovementValidation'
    '-platform=Win64'
    '-clientconfig=Development'
    '-map=/Engine/Maps/Entry'
    '-build'
    '-cook'
    '-stage'
    '-pak'
    '-archive'
    "-stagingdirectory=$stage"
    "-archivedirectory=$archive"
    '-nocompileeditor'
    '-nocompileuat'
    '-ubtargs=-NoUBA'
    '-nop4'
    '-unattended'
    '-utf8output'
)
& $uat @arguments | Tee-Object -FilePath $log
if ($LASTEXITCODE -ne 0) {
    throw "Unreal packaging failed with exit code $LASTEXITCODE. See $log"
}
$executable = Join-Path $archive 'Windows/MovementValidation.exe'
$artifactPaths = @(
    'Package/Windows/MovementValidation.exe'
    'Package/Windows/MovementValidation/Binaries/Win64/MovementValidation.exe'
    'Package/Windows/MovementValidation/Binaries/Win64/MovementValidation.pdb'
    'Package/Windows/MovementValidation/Content/Paks/MovementValidation-Windows.pak'
    'Package/Windows/MovementValidation/Content/Paks/MovementValidation-Windows.ucas'
    'Package/Windows/MovementValidation/Content/Paks/MovementValidation-Windows.utoc'
    'Package/Windows/MovementValidation/Content/Paks/global.ucas'
    'Package/Windows/MovementValidation/Content/Paks/global.utoc'
)
$artifacts = @(foreach ($relativePath in $artifactPaths) {
    $item = Get-Item -LiteralPath (Join-Path $run $relativePath)
    if ($item.PSIsContainer -or $item.Length -le 0) {
        throw "Expected a nonempty package file at $($item.FullName)"
    }
    [ordered]@{
        path = $relativePath
        bytes = $item.Length
        sha256 = (Get-FileHash -LiteralPath $item.FullName).Hash.ToLowerInvariant()
    }
})

function Invoke-ControlSmoke {
    param(
        [string]$Name,
        [string]$Flag,
        [string]$Milestones,
        [int]$ExpectedCount
    )

    $output = Join-Path $run $Name
    New-Item -ItemType Directory -Path $output | Out-Null
    $smokeLog = Join-Path $output 'Standalone.log'
    $smokeArguments = @(
        '-unattended'
        '-windowed'
        '-RenderOffscreen'
        '-ResX=960'
        '-ResY=540'
        '-nosplash'
        '-UseFixedTimeStep'
        '-fps=60'
        '-seconds=5'
        $Flag
        ('-UserDir="{0}"' -f $output)
        ('-abslog="{0}"' -f $smokeLog)
    )
    $process = Start-Process -FilePath $executable -WorkingDirectory (Split-Path -Parent $executable) -ArgumentList $smokeArguments -WindowStyle Hidden -PassThru
    if (!$process.WaitForExit(90000)) {
        $process.Kill($true)
        $process.WaitForExit()
        throw "Packaged sandbox $Name timed out. See $smokeLog"
    }
    if ($process.ExitCode -ne 0 -or !(Test-Path -LiteralPath $smokeLog -PathType Leaf)) {
        throw "Packaged sandbox $Name did not exit cleanly with a log. See $smokeLog"
    }
    if (Select-String -LiteralPath $smokeLog -Pattern 'Ensure condition failed|Assertion failed|Fatal error|LogTemp: Error: MovementSandbox' -Quiet) {
        throw "Packaged sandbox $Name failed. See $smokeLog"
    }
    $checks = @(Select-String -LiteralPath $smokeLog -Pattern $Milestones | ForEach-Object { $_.Line })
    if ($checks.Count -ne $ExpectedCount -or $checks[-1] -notmatch '; passed$') {
        throw "Packaged sandbox $Name did not record the expected milestones. See $smokeLog"
    }
    Write-Host "Packaged sandbox $Name passed. Log $smokeLog"
    [ordered]@{
        log = "$Name/Standalone.log"
        log_sha256 = (Get-FileHash -LiteralPath $smokeLog).Hash.ToLowerInvariant()
        observations = $checks
        exit_code = $process.ExitCode
    }
}

$keyboard = Invoke-ControlSmoke -Name Smoke -Flag '-MovementSandboxSmoke' -Milestones 'MovementSandbox smoke: (wall contact|reverse X=|stationary X=|reset X=)' -ExpectedCount 4
$gamepad = Invoke-ControlSmoke -Name GamepadSmoke -Flag '-MovementSandboxGamepadSmoke' -Milestones 'MovementSandbox gamepad smoke: (strafe X=|bypass X=|stationary X=)' -ExpectedCount 3
[ordered]@{
    schema_version = 3
    executable = 'Package/Windows/MovementValidation.exe'
    artifacts = $artifacts
    simulated_input = $true
    keyboard_mouse = $keyboard
    gamepad = $gamepad
} | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $run 'verification.json') -Encoding UTF8
Write-Output $executable
