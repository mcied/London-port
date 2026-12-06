# Shared work status

Open the shared project with [Setup](SETUP.md). Follow [Testing](TESTING.md) for the Windows baseline and [Collaboration](AI_COLLABORATION.md) for branch handoff.

| Work | Verified scope | Next step |
| --- | --- | --- |
| Shared Unreal checkout | The three authored inspection plugins built on Windows UE 5.8.3 and loaded into Entry in a headless editor smoke test. Editor shutdown timed out in that run. A separate headless game-mode run exited normally. | Repeat the shared checkout build on a clean clone and verify macOS separately. |
| Mission and camera research | The latest shared checkpoint verifies bounded Mission 10 camera handoff and Mission 11 frame return behavior. | Start with the [checkpoint and its test record](https://github.com/mcied/London-port/pull/24). |
| Held-input and world collision | The movement research branch records a bounded mode0 replay through frame 1,024 and separates actor-origin crossing, collision-center crossing, and cell membership. | Capture corresponding input and motion in an independent PS2 run. |
| Unreal movement validation | A standalone local testbed passed three Windows headless tests using synthetic geometry. It checks wall and trigger behavior, offset centers, and directional crossings. | Compare equivalent movement stages against independent reference telemetry. |

The detailed [movement branch checkpoint](https://github.com/mcied/London-port/blob/ba341866154774622b7f94c788856f7453d2aa49/WORK_STATUS.md) and the [full prior shared research log](https://github.com/mcied/London-port/blob/ac317d1a95f4f0186e97c5edca9227ca52d9ec9a/WORK_STATUS.md) are preserved as permanent links. Use those records for source addresses, fixture conditions, and earlier results.

Keep this page focused on current milestones and project-wide blockers. Put detailed evidence and branch-specific handoffs in the corresponding issue or pull request.
