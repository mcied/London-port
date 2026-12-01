# Shared work status

Start with SETUP.md, then open Unreal/GetawayPort/GetawayPort.uproject in Unreal Engine 5.8.3. This branch contains the project descriptor, safe defaults and the source for the skinning, normal processing and attachment inspection plugins. The engine's built-in Entry map opens without local prototype data.

## Verified baseline

- All three plugins compiled and linked on Windows with Unreal 5.8.3, MSVC 14.44 and SDK 10.0.22621.0.
- The headless editor loaded all three modules and created Entry. Its shutdown timed out. A separate headless game-mode run loaded Entry and exited normally.
- The uploaded project files were checked against the local Git blobs. An authenticated GitHub clone on a second machine and macOS compilation remain unverified.

## Local research checkpoint

The baseline, release and press samples completed the bounded PS2 interpreter checks. The held sample reached and returned from the original control routine. Its recorded RNG draw selected an actor-first route, and all 34 actor slots in that fixture were inactive, so no horizontal geometry query ran. A separate resident-route trace used the same cell 360 collision resource and rejected all nine planes before any polygon test. These are two recorded runs with different authored histories. The held-input clock, pose and persistent movement stages are still open.

The local workbench keeps the trace receipts, source snapshots and prototype assets. The shared checkout carries the conclusions and the authored inspection tools. It does not reproduce the local prototype scenes.

## Next handoff

1. Claim the clean-checkout smoke test in the shared issue and record the platform, engine version, exact commit and outcome. Use TESTING.md and report failures before changing defaults.
2. For the next research note, trace the cell 360 plane-side inputs and distinguish recorded ray conventions from face orientation. Keep any local binary evidence in the research workbench.
3. For any inspection plugin task, start an issue with ownership and use an independently authored test fixture.

Use the issue or PR for work in progress. Record the last pushed commit, what works, what failed and the next action before switching agents.
