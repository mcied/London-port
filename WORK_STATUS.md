# Shared work status

Start with SETUP.md, then open Unreal/GetawayPort/GetawayPort.uproject in Unreal Engine 5.8.3. This branch contains the project descriptor, safe defaults and the source for the skinning, normal processing and attachment inspection plugins. The engine's built-in Entry map opens without local prototype data.

## Verified baseline

- All three plugins compiled and linked on Windows with Unreal 5.8.3, MSVC 14.44 and SDK 10.0.22621.0.
- The headless editor loaded all three modules and created Entry. Its shutdown timed out. A separate headless game-mode run loaded Entry and exited normally.
- The uploaded project files were checked against the local Git blobs. An authenticated GitHub clone on a second machine and macOS compilation remain unverified.

## Local research checkpoint

The baseline, release and press samples completed the bounded PS2 interpreter checks. The held sample reached and returned from the original control routine. Its recorded RNG draw selected an actor-first route, and all 34 actor slots in that fixture were inactive, so no horizontal geometry query ran. A separate resident-route trace used the same cell 360 collision resource and rejected all nine planes before any polygon test. These are two recorded runs with different authored histories. The initial held trace stopped before the clock, pose and persistent movement stages.

### Latest research checkpoint

The resident query rejected all nine planes because the archived ray origin came from a leftover stack slot. The ray setup found a null object pointer at +0x88 and skipped initializing the vectors. An original publisher can fill that slot from the owning entity's +0xc0 or +0xb4 fields. Neither was populated in the archived fixture.

The case-0 fallback lookup requests definition 254. A read-only archive audit matched that ID to a unique file-break record in `temp/gameobj.bin`. Both archived runs had an empty resource registry and skipped model construction. This identifies the on-disc record, but does not establish runtime registration, a properly initialized ray, or a world collision hit. See `source_mode0_ray_model_definition_254_v1.json` in the local research workbench.

A bounded run of the original startup loader published definition 254 from the selected disc group. All six instance records resolved to exact model descriptors. The resulting part list traversed 2 then 0, and the original selector returned part 0 for key 0. The run used explicit filename, file delivery and heap backing adapters and stopped before temporary-list cleanup. Actor creation and a physical collision result are still open. See `source_mode0_definition_254_publish_v1.json` in the local research workbench.

The original case-0 routine created the fallback instance and initialized its transform from the retained skeletal fixture. Separate bounded slices bound the fallback to the ray input slot and computed the mode-1 origin and direction. A differential replay passed those XYZ values to the original query bridge for resident cell 360. The computed vectors returned a different collision record from the archived-vector control. The two tested W values produced the same query status and record. The archived control reproduced the saved RAM hash and instruction trace. These runs used explicit boundaries between setup and query. The uninterrupted owner lifecycle and full held-input frame remain open. See `source_mode0_definition_254_resident_differential_v1.json` in the local workbench.

The next replay supplied only the verified fallback transform and slot pointer at the ray owner lookup. The original caller prepared and passed its own vectors and again selected resident line segment 18. Independent XZ intersection math matched the reported float32 parameter for that segment. A separate run completed all four original slot refreshes and the full publisher with explicit inactive model descriptors. The original model factory still needs to establish those descriptors before the caller fixture can be removed.

The bounded held-input continuation now returns from the original clock, pose and movement entry points in order from the saved Parent RAM. The two active animation samples advance from 1.0 to 1.5. Pose writes XYZ, and movement applies a Y-only position command. The equivalent press controls reproduce their archived RAM hashes. This uses the existing controller, actor and world fixtures and calls the original entry points separately. An independent PowerShell readback verified the compressed and decoded hashes of the held Parent and final RAM snapshots, read the actor position directly at both endpoints, and found the 523,968-byte resident bank identical. The recorded pose displacement was (+0.470703125, +0.3828125, +1.5859375). The movement command lowered Y by 0.593505859375 and preserved X and Z. The intermediate pose value comes from the replay receipt. A fresh replay matched the final RAM hash. Recomputing the captured float32 division and addition independently produced Y = 2548.81298828125, matching the position command and actor position.

The second bounded held pass started from the sealed first movement output with both held-button samples already at 1.0. The original pad decoder and control routine returned with phase 0 and preserved actor XYZ. Both active animation samples advanced from 1.5 to 2.0. Pose and movement returned at XYZ (13238.69921875, 2548.635498046875, -19144.884765625). The radius-40 sweep in cell 360 returned 0 and the protected bank was unchanged. The original pad and control calls also reproduced the archived control hashes. The second pass used separate calls with no guest-memory edits between stages. The next check is to establish a single original caller that owns the stage sequence and its input timing. See `source_second_held_epoch_v1_verification.json` in the local workbench.

The original frame wrapper dispatches the player control slot before calling the animation and movement dispatcher. The sealed held fixtures lack the wrapper's active player owner and callback-list bindings. A seven-instruction test supplied one explicit fixture owner and reached the original control routine with the expected this and return addresses. The original owner publication and input callback ordering are the next checks. See `source_mode0_scheduler_parent_dispatch_v1.md` in the local workbench.

The outer loop calls the controller iterator before dispatching the active frame callback. The original controller table can select the input wrapper, and a five-instruction replay with one explicit table binding reached that wrapper without RAM changes. The sealed fixture lacks the original controller-list and active frame-callback bindings. The original controller-binding store is at `002796cc`. A subsequent bounded replay ran the original controller slot through its input wrapper and pad decoder. Two profiles matched the direct-wrapper control outside the stack. A supplied button mask produced the independently calculated edge bits and 16 counters. The sealed fixture still lacks the original registered entry and hardware refresh state. Next, verify the list entry, attachment, and refresh chain before attempting the original iterator. See `source_mode0_outer_input_dispatch_v1.md` and `source_mode0_input_slot_dispatch_v1_verification.json` in the local workbench.

The registered-entry replay ran the original insertion, controller attachment, and pre-refresh bank swap. A separate full digital iterator test used two authored hardware replies and the original digital descriptor table prefix. Neutral and pressed packets produced the independently expected masks and counters through the original wrapper. The next step is to verify the analog descriptor initialization and attach a captured pad input source. No physical pad or full frame callback has been exercised. See `source_mode0_digital_pad_refresh_v1_verification.json` in the local workbench.

The local workbench keeps the trace receipts, source snapshots and prototype assets. The shared checkout carries the conclusions and the authored inspection tools. It does not reproduce the local prototype scenes.

## Next handoff

1. Claim the clean-checkout smoke test in the shared issue and record the platform, engine version, exact commit and outcome. Use TESTING.md and report failures before changing defaults.
2. For the next research note, trace the original object model factory and descriptor initialization. Then repeat the original caller and resident query with the fixture slot pointer removed. Keep local binary evidence in the research workbench.
3. For any inspection plugin task, start an issue with ownership and use an independently authored test fixture.

Use the issue or PR for work in progress. Record the last pushed commit, what works, what failed and the next action before switching agents.
