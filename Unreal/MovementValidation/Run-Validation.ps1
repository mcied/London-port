#requires -Version 5.1

[CmdletBinding()]
param(
    [string]$EnginePath = 'C:/Program Files/Epic Games/UE_5.8',
    [switch]$SkipBuild
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$engine = (Resolve-Path -LiteralPath $EnginePath).Path
if (Test-Path -LiteralPath (Join-Path $engine 'Engine') -PathType Container) {
    $engine = Join-Path $engine 'Engine'
}
$project = Join-Path $PSScriptRoot 'MovementValidation.uproject'
$builder = Join-Path $engine 'Build/BatchFiles/Build.bat'
$editor = Join-Path $engine 'Binaries/Win64/UnrealEditor-Cmd.exe'
$module = Join-Path $PSScriptRoot 'Binaries/Win64/UnrealEditor-MovementValidation.dll'
if (!(Test-Path -LiteralPath $editor -PathType Leaf)) {
    throw "UnrealEditor-Cmd.exe is missing from $engine"
}
if (!$SkipBuild -and !(Test-Path -LiteralPath $builder -PathType Leaf)) {
    throw "Build.bat is missing from $engine"
}
if ($SkipBuild -and !(Test-Path -LiteralPath $module -PathType Leaf)) {
    throw "The test module has not been built. Run this script without -SkipBuild."
}

$runId = '{0}-{1}' -f [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss'), [Guid]::NewGuid().ToString('N').Substring(0, 8)
$runRoot = Join-Path $PSScriptRoot "Saved/ValidationRun-$runId"
New-Item -ItemType Directory -Path $runRoot | Out-Null
Write-Host "Run directory $runRoot"

if (!$SkipBuild) {
    $buildLog = Join-Path $runRoot 'UnrealBuild.log'
    & $builder MovementValidationEditor Win64 Development "-Project=$project" -WaitMutex -NoUBA -MaxParallelActions=2 |
        Tee-Object -FilePath $buildLog
    if ($LASTEXITCODE -ne 0) {
        throw "Unreal build failed with exit code $LASTEXITCODE. See $buildLog"
    }
}

$automationLog = Join-Path $runRoot 'UnrealAutomation.log'
$arguments = @(
    ('"{0}"' -f $project)
    '-unattended'
    '-NullRHI'
    '-nosplash'
    '-NoSound'
    '-nop4'
    '-stdout'
    ('-UserDir="{0}"' -f $runRoot)
    ('-abslog="{0}"' -f $automationLog)
    '-ExecCmds="Automation RunTests MovementValidation.Collision"'
    '-TestExit="Automation Test Queue Empty"'
)
$process = Start-Process -FilePath $editor -ArgumentList $arguments -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput (Join-Path $runRoot 'UnrealEditor.stdout.log') `
    -RedirectStandardError (Join-Path $runRoot 'UnrealEditor.stderr.log')
try {
    if (!$process.WaitForExit(300000)) {
        $process.Kill()
        throw "Unreal automation timed out after five minutes. See $automationLog"
    }
    if ($process.ExitCode -ne 0) {
        throw "Unreal automation exited with code $($process.ExitCode). See $automationLog"
    }
}
finally {
    $process.Dispose()
}
if (!(Test-Path -LiteralPath $automationLog -PathType Leaf)) {
    throw "Unreal automation did not write its log in $runRoot"
}

$expected = @(
    @{ Test = 'MovementValidation.Collision.Sequence'; File = 'telemetry.csv'; Rows = 96 }
    @{ Test = 'MovementValidation.Collision.OffsetOrigin'; File = 'offset_origin_telemetry.csv'; Rows = 84 }
    @{ Test = 'MovementValidation.Collision.DirectionalPlane'; File = 'directional_plane_telemetry.csv'; Rows = 84 }
    @{ Test = 'MovementValidation.Collision.WorldTick'; File = 'world_tick_telemetry.csv'; Rows = 192 }
    @{ Test = 'MovementValidation.Collision.WallRelease'; File = 'wall_release_telemetry.csv'; Rows = 48 }
    @{ Test = 'MovementValidation.Collision.WorldTickHitch'; File = 'world_tick_hitch_telemetry.csv'; Rows = 48 }
    @{ Test = 'MovementValidation.Collision.AngledContactNormal'; File = 'angled_contact_normal_telemetry.csv'; Rows = 56 }
    @{ Test = 'MovementValidation.Collision.InitialOverlap'; File = 'initial_overlap_telemetry.csv'; Rows = 2 }
    @{ Test = 'MovementValidation.Collision.ObliqueSlide'; File = 'oblique_slide_telemetry.csv'; Rows = 1 }
    @{ Test = 'MovementValidation.Collision.AnalogInput'; File = 'analog_input_telemetry.csv'; Rows = 10 }
    @{ Test = 'MovementValidation.Collision.AnalogSweep'; File = 'analog_sweep_telemetry.csv'; Rows = 30 }
)
$resultPattern = 'LogAutomationController: Display: Test Completed\. Result=\{(?<result>[^}]+)\} Name=\{[^}]+\} Path=\{(?<path>MovementValidation\.Collision\.[^}]+)\}'
$completions = @(Select-String -LiteralPath $automationLog -Pattern $resultPattern)
$queuePattern = "LogAutomationCommandLine: Display: \.\.\.Automation Test Queue Empty $($expected.Count) tests performed\."
if ($completions.Count -ne $expected.Count -or !(Select-String -LiteralPath $automationLog -Pattern $queuePattern -Quiet)) {
    throw "Unreal automation did not report all $($expected.Count) expected tests. See $automationLog"
}

$csvDirectory = Join-Path $runRoot 'Saved/MovementValidation'
$artifacts = foreach ($item in $expected) {
    $completion = @($completions | Where-Object { $_.Matches[0].Groups['path'].Value -ceq $item.Test })
    if ($completion.Count -ne 1 -or $completion[0].Matches[0].Groups['result'].Value -cne 'Success') {
        throw "Unreal did not report exactly one success for $($item.Test). See $automationLog"
    }
    $csv = Join-Path $csvDirectory $item.File
    if (!(Test-Path -LiteralPath $csv -PathType Leaf)) {
        throw "Missing telemetry $csv"
    }
    $rows = (Get-Content -LiteralPath $csv | Measure-Object).Count - 1
    if ($rows -ne $item.Rows) {
        throw "Expected $($item.Rows) samples in $csv, found $rows"
    }
    [ordered]@{
        test = $item.Test
        csv = 'Saved/MovementValidation/' + $item.File
        rows = $rows
        sha256 = (Get-FileHash -LiteralPath $csv -Algorithm SHA256).Hash.ToLowerInvariant()
    }
}

$receipt = [ordered]@{
    schema_version = 1
    build_skipped = [bool]$SkipBuild
    automation_log = 'UnrealAutomation.log'
    tests = @($artifacts)
}
$receiptPath = Join-Path $runRoot 'verification.json'
[IO.File]::WriteAllText($receiptPath, ($receipt | ConvertTo-Json -Depth 4) + [Environment]::NewLine)
Write-Output $receiptPath
