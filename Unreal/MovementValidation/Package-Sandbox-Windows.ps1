#requires -Version 5.1

[CmdletBinding(DefaultParameterSetName = 'Build')]
param(
    [Parameter(ParameterSetName = 'Build')]
    [string]$EnginePath = 'C:/Program Files/Epic Games/UE_5.8',

    [Parameter(Mandatory, ParameterSetName = 'Existing')]
    [string]$ExistingPackageRun,

    [Parameter(ParameterSetName = 'Existing')]
    [switch]$VerifyOnly
)

$ErrorActionPreference = 'Stop'
if (!$VerifyOnly -and (Get-Process UnrealEditor*,MovementValidation* -ErrorAction SilentlyContinue)) {
    throw 'Close Unreal and any sandbox instance before running package smoke tests.'
}

$id = '{0}-{1}' -f [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss'), [Guid]::NewGuid().ToString('N').Substring(0, 8)
if ($ExistingPackageRun) {
    $packageRun = (Resolve-Path -LiteralPath $ExistingPackageRun).Path
    $run = Join-Path $PSScriptRoot "Saved/SandboxReplay-$id"
    $original = Get-Content -LiteralPath (Join-Path $packageRun 'verification.json') -Raw | ConvertFrom-Json
    if ($original.schema_version -ne 3 -or $original.simulated_input -ne $true) {
        throw 'Expected an existing sandbox package with a schema 3 verification receipt.'
    }
} else {
    $project = Join-Path $PSScriptRoot 'MovementValidation.uproject'
    $uat = Join-Path $EnginePath 'Engine/Build/BatchFiles/RunUAT.bat'
    if (!(Test-Path -LiteralPath $uat -PathType Leaf)) {
        throw "Unreal Automation Tool missing at $uat"
    }

    $run = Join-Path $PSScriptRoot "Saved/SandboxPackage-$id"
    $packageRun = $run
    New-Item -ItemType Directory -Path $run | Out-Null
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
}
$packageRoots = @('Package', 'Package/Windows' | Where-Object {
    Test-Path -LiteralPath (Join-Path $packageRun "$_/MovementValidation.exe") -PathType Leaf
})
if ($packageRoots.Count -ne 1) {
    throw "Expected exactly one packaged launcher under Package or Package/Windows in $packageRun"
}
$packageRoot = $packageRoots[0]
$launcherPath = "$packageRoot/MovementValidation.exe"
$executable = Join-Path $packageRun $launcherPath
$artifactPaths = @(
    "$packageRoot/MovementValidation.exe"
    "$packageRoot/MovementValidation/Binaries/Win64/MovementValidation.exe"
    "$packageRoot/MovementValidation/Binaries/Win64/MovementValidation.pdb"
    "$packageRoot/MovementValidation/Content/Paks/MovementValidation-Windows.pak"
    "$packageRoot/MovementValidation/Content/Paks/MovementValidation-Windows.ucas"
    "$packageRoot/MovementValidation/Content/Paks/MovementValidation-Windows.utoc"
    "$packageRoot/MovementValidation/Content/Paks/global.ucas"
    "$packageRoot/MovementValidation/Content/Paks/global.utoc"
)
$artifacts = @(foreach ($relativePath in $artifactPaths) {
    $item = Get-Item -LiteralPath (Join-Path $packageRun $relativePath)
    if ($item.PSIsContainer -or $item.Length -le 0) {
        throw "Expected a nonempty package file at $($item.FullName)"
    }
    [ordered]@{
        path = $relativePath
        bytes = $item.Length
        sha256 = (Get-FileHash -LiteralPath $item.FullName).Hash.ToLowerInvariant()
    }
})

if ($ExistingPackageRun) {
    if ($original.executable -cne $launcherPath) {
        throw 'The packaged launcher path does not match the original receipt.'
    }
    if (@($original.artifacts).Count -ne $artifactPaths.Count) {
        throw 'Unexpected artifact count in the original receipt.'
    }
    foreach ($artifact in $artifacts) {
        $expected = @($original.artifacts | Where-Object { $_.path -ceq $artifact.path })
        if ($expected.Count -ne 1 -or $expected[0].bytes -ne $artifact.bytes -or $expected[0].sha256 -ne $artifact.sha256) {
            throw "Artifact does not match the original receipt: $($artifact.path)"
        }
    }

    $logChecks = @(
        @{ control = $original.keyboard_mouse; path = 'Smoke/Standalone.log' }
        @{ control = $original.gamepad; path = 'GamepadSmoke/Standalone.log' }
    )
    foreach ($check in $logChecks) {
        $originalLog = Join-Path $packageRun $check.path
        if ($check.control.log -cne $check.path -or $check.control.exit_code -ne 0 -or
            (Get-FileHash -LiteralPath $originalLog).Hash -ne $check.control.log_sha256) {
            throw "Original smoke log does not match the receipt: $($check.path)"
        }
    }

    if ($VerifyOnly) {
        Write-Output "Verified eight package files and two smoke logs in $packageRun"
        return
    }

    New-Item -ItemType Directory -Path $run | Out-Null
}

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
$verification = [ordered]@{
    schema_version = 3
    executable = $launcherPath
    artifacts = $artifacts
    simulated_input = $true
    keyboard_mouse = $keyboard
    gamepad = $gamepad
}
if ($ExistingPackageRun) {
    $verification['original_package_run'] = $packageRun
}
$receipt = Join-Path $run 'verification.json'
$verification | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $receipt -Encoding UTF8
Write-Host "Verification receipt $receipt"
Write-Output $executable
