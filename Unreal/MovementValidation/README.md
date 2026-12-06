# Movement Validation

This standalone Unreal Engine 5.8 C++ project runs eleven automation tests with in-memory geometry. It needs no content assets.

## Play the controls sandbox

The sandbox builds one room from Unreal's stock cubes. Walk with WASD or the gamepad's left stick, look with the mouse, and press R to reset. Move forward from the start to reach the central barrier, then use either side to go around.

On Windows, build, cook and verify in a fresh `Saved/SandboxPackage-*` directory:

```powershell
.\Package-Sandbox-Windows.ps1
```

The script prints the packaged executable path after a native controller smoke test in an isolated directory. Simulated input moves the pawn into the wall, backs it away, checks for drift after release, turns the camera, and resets the pawn and heading. A separate simulated left-stick run strafes around the central barrier, passes it, and stops after release. The verification receipt records SHA-256 hashes for the launcher, game executable, debug symbols, cooked data and smoke log. Run the executable without arguments for an interactive keyboard or gamepad check.

To check a saved package against its receipt and replay both input tests, pass its run directory. Replay logs are written to a fresh local directory under Saved.

```powershell
.\Package-Sandbox-Windows.ps1 -ExistingPackageRun 'D:/handoff/SandboxPackage-EXAMPLE'
```

Add `-VerifyOnly` to check the eight package file hashes and the two original log hashes without launching the package. This works with the schema 3 receipt that contains the separate keyboard and gamepad runs. For a handoff, keep the Package, Smoke and GamepadSmoke directories alongside verification.json. Verify the package origin separately if you intend to run it.

## Run the Windows suite

From this directory, use PowerShell with Unreal Engine 5.8 and the Visual Studio C++ toolchain installed.

```powershell
.\Run-Validation.ps1
```

Use `-EnginePath` if Unreal is installed elsewhere. Use `-SkipBuild` to run an already-built editor module.

```powershell
.\Run-Validation.ps1 -EnginePath 'D:/Epic Games/UE_5.8' -SkipBuild
```

Each run saves its log and CSVs in a new `Saved/ValidationRun-*` directory. The runner prints the path to `verification.json` after checking all eleven test results and recording each CSV's row count and SHA-256. A failed build, missing test result, or missing telemetry stops the runner with an error.

## Run on macOS

This requires Unreal Engine 5.8.3, Apple's C++ toolchain supported by Unreal, and Python 3.10 or later. From this project directory, pass the Unreal install directory that contains `Engine`.

```sh
python3 tools/run_validation_mac.py "/Users/Shared/Epic Games/UE_5.8"
```

Use the path to your installed engine. The command builds the editor target with Epic's `RunUBT.sh`, starts the Mac editor headlessly, and verifies the current suite in a fresh `Saved/ValidationRun-Mac-*` directory. It preserves build and editor logs and prints the path to `verification.json` after all tests and telemetry pass.

The runner's orchestration was tested on Windows with controlled build and editor responses based on saved telemetry. Native Mac build and runtime verification are pending.

| Test | CSV | Data rows |
|------|-----|-----------|
| `MovementValidation.Collision.Sequence` | `telemetry.csv` | 96 |
| `MovementValidation.Collision.OffsetOrigin` | `offset_origin_telemetry.csv` | 84 |
| `MovementValidation.Collision.DirectionalPlane` | `directional_plane_telemetry.csv` | 84 |
| `MovementValidation.Collision.WorldTick` | `world_tick_telemetry.csv` | 192 |
| `MovementValidation.Collision.WallRelease` | `wall_release_telemetry.csv` | 48 |
| `MovementValidation.Collision.WorldTickHitch` | `world_tick_hitch_telemetry.csv` | 48 |
| `MovementValidation.Collision.AngledContactNormal` | `angled_contact_normal_telemetry.csv` | 56 |
| `MovementValidation.Collision.InitialOverlap` | `initial_overlap_telemetry.csv` | 2 |
| `MovementValidation.Collision.ObliqueSlide` | `oblique_slide_telemetry.csv` | 1 |
| `MovementValidation.Collision.AnalogInput` | `analog_input_telemetry.csv` | 10 |
| `MovementValidation.Collision.AnalogSweep` | `analog_sweep_telemetry.csv` | 30 |

Each run preserves its own output and uses the same receipt format as the Windows runner.

## Wall and trigger sequence

`MovementValidation.Collision.Sequence` writes `telemetry.csv`. Each case covers 48 steps at 60 Hz with identical input. The `wall` case sweeps a pawn into a solid box. The `trigger` case queries the geometry after each step and records entry and exit as the pawn moves through a nonblocking volume. Positions are world-space centimeters, and `hit_time` is Unreal's reported fraction of the requested step for a blocking sweep. A clear step reports 1. The collision box is the pawn's root, so both reported positions coincide in this fixture.

## Offset collision origin

`MovementValidation.Collision.OffsetOrigin` sweeps a child collision box while tracking a separate actor origin. Each case requests 4 cm of movement per step for 28 steps. The centered box and actor cross the 70 cm test plane together. The trailing box crosses three steps after the actor. In the wall case, the actor origin crosses while the trailing box stays below 70 cm. Each step advances the actor by the box's accepted sweep and checks that the authored offset stays fixed.

The offset fixture writes `offset_origin_telemetry.csv` with 84 samples and distinct before/after coordinates for each position.

## Directional collision plane

`MovementValidation.Collision.DirectionalPlane` uses an XY reference plane at `0.6*x + 0.8*y = 70` cm. The child's box center stays 12 cm behind the actor along the positive plane normal in all three scenarios. Both origins move 4 cm per step for 28 steps.

| Scenario | Actor crosses | Collision box crosses |
|----------|---------------|-----------------------|
| Forward | Frame 18 | Frame 21 |
| Reverse | Frame 11 | Frame 8 |
| Tangent | Never | Never |

The plane measures crossings and has no physical collision. The test verifies the true world-space displacement and projected positions after every sweep, then writes 84 samples to `directional_plane_telemetry.csv`.

## World tick timing

`MovementValidation.Collision.WorldTick` advances a scratch game world once per editor frame through Unreal's tick scheduler. The pawn's native `Tick` callback moves at 240 cm/s using its received delta. The test checks one callback per submitted step and logs both delta values and elapsed world time.

Four cases combine open space or a wall with a fixed or mixed schedule. Each has 48 steps totaling 0.8 seconds. The fixed schedule uses 1/60-second steps. The mixed schedule repeats 1/120, 1/60, and 1/40 seconds. Open-space cases travel 192 cm. Wall cases reach the same face with different pre-contact positions and cumulative times, and may settle at slightly different positions due to the sweep pullback. The test writes 192 samples to `world_tick_telemetry.csv`.

## Wall release and recontact

`MovementValidation.Collision.WallRelease` reuses the same hit result through the complete sequence. Forward motion first blocks on frame 20. The box retreats across four steps, then approaches the wall again. Clear steps 25 through 31 report the full signed movement and hit time 1. Frame 32 blocks again against the same wall. The test records 48 samples in `wall_release_telemetry.csv`.

## Wall contact during a longer tick

`MovementValidation.Collision.WorldTickHitch` uses the same native tick probe with a separate wall schedule. The pawn reaches 72 cm after 18 steps. Step 19 receives 1/30 second and requests 8 cm, so it reaches the wall one step earlier than the fixed schedule. Steps 20 and 21 each receive 1/120 second to keep the run at 0.8 seconds. The test writes a separate 48-row `world_tick_hitch_telemetry.csv`.

## Contact normal on an angled wall

`MovementValidation.Collision.AngledContactNormal` sweeps a sphere toward both faces of a wall whose horizontal normal is (0.6, 0.8). Each run first blocks on frame 20. Both reported normals point outward from the face and oppose the requested motion. The 56 rows in `angled_contact_normal_telemetry.csv` include requested and accepted displacement, hit fraction, penetration flag, sweep normal and impact normal.

## Compare telemetry

Use the included Python tools to check the authored trajectories or compare aligned samples from two runs. The `tools/audit_unreal_wall_release.py`, `tools/audit_unreal_world_tick.py --hitch` and `tools/audit_unreal_angled_contact.py` audits check the corresponding CSVs. [Trace comparison](TRACE_COMPARISON.md)

## Verify a saved run

With Python 3.10 or later, run the following from the testbed directory. Pass the output directory that contains UnrealAutomation.log and Saved/MovementValidation.

    python tools/verify_validation_run.py Saved/ValidationRun-EXAMPLE

The verifier checks all eleven automation results and audits all 651 current telemetry rows. It also recognizes the earlier four- through seven-test suites and the nine- and ten-test suites. It also verifies the hashes in verification.json when present. The manual macOS run can be checked with the same command. The verifier prints JSON on success and exits nonzero on missing or invalid data. It leaves the saved run untouched.

## Compare two saved runs

Run from the testbed directory with both completed Unreal suite outputs available.

    python tools/compare_validation_runs.py PATH_TO_BASELINE_RUN PATH_TO_CANDIDATE_RUN

Both runs must first pass the saved-run verifier and use the same fixtures. The per-fixture audits enforce their own validity ranges before the comparison applies its tolerances. The output includes the engine version and platform when found, log and CSV hashes, and whether a build was skipped when a receipt is present. Record the source commit separately for cross-machine review. The JSON identifies every difference beyond tolerance by test, scenario, frame and CSV column. Comparisons use exact numeric equality by default. Use `--position-tolerance-cm`, `--time-tolerance-s` and `--unitless-tolerance` to set independently justified absolute tolerances for numeric fields. Normal tolerances apply per component. Hit fractions are unitless and event flags must match exactly. The command exits 0 for a match, 1 for differences beyond tolerance and 2 for invalid input. Use this command with two runs of the same Unreal fixtures.

## Initial overlap and oblique slide

`MovementValidation.Collision.InitialOverlap` starts a sphere 2 cm inside a wall. A direct inward sweep blocks at zero hit time. A separate outward sweep accepts all 4 cm and clears the overlap. The two rows include the direction and depth of the minimum translation required to separate the shapes.

`MovementValidation.Collision.ObliqueSlide` sweeps a sphere toward a broad wall with a (120, 40) cm request. The approach blocks. Unreal's slide helper accepts the remaining sideways movement, finishing at Y = 40 cm with no further X displacement or overlap. The single row contains the approach and slide results.

## Analog input to pawn movement

`MovementValidation.Collision.AnalogInput` delivers ten authored gamepad axis events through Unreal's legacy player input stack. The fixture applies a 0.2 dead zone, consumes the bound axis from a possessed pawn, and uses the consumed amount to move the pawn. The CSV records submitted, raw, processed and consumed values alongside pre/post X. The control covers small inputs, sustained partial input, full input, reversal and release in open space. It starts at the Unreal input event and uses a test movement step.

## Analog input through a native swept tick

`MovementValidation.Collision.AnalogSweep` submits an authored axis event to Unreal's input stack immediately before each scratch-world tick. The possessed pawn consumes that input in its native tick and moves with a collision sweep. The wall first blocks on step 21. Neutral input on step 23 leaves position unchanged and reports a clear result. Reversing backs away from the wall, then forward motion blocks again on step 28. The 30 samples in `analog_sweep_telemetry.csv` include the submitted, processed and consumed axis, received tick duration, position and hit result.
