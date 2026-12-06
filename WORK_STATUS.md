# Shared work status

Open the shared project with [Setup](SETUP.md). Follow [Testing](TESTING.md) for the Windows baseline and [Collaboration](AI_COLLABORATION.md) for branch handoff.

| Work | Verified scope | Next step |
| --- | --- | --- |
| Shared Unreal checkout | The three authored inspection plugins built on Windows UE 5.8.3 and loaded into Entry in a headless editor smoke test. Editor shutdown timed out in that run. A separate headless game-mode run exited normally. | Repeat the shared checkout build on a clean clone and verify macOS separately. |
| Mission and camera research | The latest shared checkpoint verifies bounded Mission 10 camera handoff and Mission 11 frame return behavior. | Start with the [checkpoint and its test record](https://github.com/mcied/London-port/pull/24). |
| Held-input and world collision | The movement research branch records a bounded mode0 replay through frame 1,024 and separates actor-origin crossing, collision-center crossing, and cell membership. | Capture corresponding input and motion in an independent PS2 run. |
| Unreal movement validation | Eleven Windows tests passed across two builds. All 651 telemetry rows matched. The suite covers analog movement, native tick timing, wall sweeps, contact normals, initial overlap and sliding. [Movement testbed](https://github.com/mcied/London-port/pull/26) | Run the same suite on a Mac and collect the saved run receipt. |
| Standalone controls sandbox | A separate Windows package loads an original room made from engine primitives, reaches a wall with a simulated forward key, and resets its pawn. [Sandbox package recipe](https://github.com/mcied/London-port/pull/27) | Verify physical controls and native macOS. |

See the movement branch checkpoint for the retained Windows street prototype's startup and scripted walk, drive and exit checks. Its verified package stays in the research workspace. [Current movement checkpoint](https://github.com/mcied/London-port/blob/0b6851aed8adb8c21e225da35aa4583890129dd0/WORK_STATUS.md) · [Full prior shared research log](https://github.com/mcied/London-port/blob/ac317d1a95f4f0186e97c5edca9227ca52d9ec9a/WORK_STATUS.md)

Keep this page focused on current milestones and project-wide blockers. Put detailed evidence and branch-specific handoffs in the corresponding issue or pull request.
