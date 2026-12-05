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

The registered-entry replay ran the original insertion, controller attachment, and pre-refresh bank swap. A separate full digital iterator test used two authored hardware replies and the original digital descriptor table prefix. Neutral and pressed packets produced the independently expected masks and counters through the original wrapper. The original analog descriptor initialization now returns and eight five-byte copies match their source buffers. Three authored analog packets passed through the bound controller iterator and matched an independent float32 axis and smoothing calculation. The next step is a captured pad source joined to verified actor-owner and frame-callback publication. No physical pad or full frame callback has been exercised. See `source_mode0_digital_pad_refresh_v1_verification.json` in the local workbench.

The original pad iterator and player control dispatch now pass the decoded analog fields to the same entity byte for byte in two bounded profiles, with no guest-memory edits between stages. Zero and positive input both returned in phase 0 with unchanged actor XYZ in this fixture. The original phase-10 startup gate also published the frame callback at timer 80 and withheld it at timer 81 with controlled state. The sealed fixture still lacks native actor and animation-list ownership. See `source_mode0_pad_parent_join_v1_verification.json` and `source_mode0_frame_callback_activation_v1_verification.json` in the local workbench.

The original actor and animation list initializers formed seven self-linked heads from a supplied free list. Two original insertion tails then appended an actor entry and its candidate animation descriptor, matching expected RAM changes outside the stack. These were separate bounded slices with authored pointers. A further bounded replay exercised the original actor-side dispatcher insertion. With only the descriptor list populated, it skipped the clock/pose call. With both lists populated by the original insertion tails, it entered the clock/pose wrapper with the expected descriptor and render actor. Six bounded profiles now verify ordinary descriptor selection and list insertion. The routine selects indexes 1, 2, or 3 for the tested near, middle, or far distance and rejects the tested out-of-range distances. See `source_mode0_schedule_descriptor_select_v1_verification.json` in the local workbench. See `source_mode0_scheduler_pair_dispatch_v1_verification.json` in the local workbench. See `source_mode0_animation_list_init_v1_verification.json` and `source_mode0_schedule_list_append_v1_verification.json` in the local workbench.

The ordinary-mode depth producer and descriptor selector now replay consecutively on the same RAM buffer. With an empty owner slot and authored camera vectors, the producer writes the transformed W component of the actor position with a 120-unit Y offset. Depths 100 and 1000 selected indices 1 and 2, negative depth was rejected, and depth 1 selected index 1. The descriptor table was also authored. The next check is to recover the startup-created camera state and descriptor table before replaying the outer frame callback. See `source_mode0_schedule_distance_v1_verification.json` in the local workbench.

A bounded startup replay now publishes the camera context from an authored allocator result and copies the global camera pointer to the context field read by depth production. The original depth producer and descriptor selector then reproduced all four prior profiles on the same RAM. The camera vectors and descriptor table were still supplied by the fixture. The next check is to recover the camera vector writers and replay their output. See `source_mode0_camera_context_v1_verification.json` in the local workbench.

The original camera compositor now produces the camera matrix consumed by the ordinary scheduler. Four bounded profiles used authored projections and a translated camera pose. Generated depths 88, 948, -88 and 1 selected indices 1, 2, no descriptor and 1 respectively, with no guest RAM edits between matrix composition and selection. The next check is to reproduce the original projection construction and caller before resolving the descriptor table. See `source_mode0_camera_vectors_v1_verification.json` in the local workbench.

A follow-up replay starts at the original projection caller, copies the supplied camera pose, runs both original projection builders, and returns from the first matrix composition call. The four resulting depths (88, 1000, -88 and 1) produce the expected descriptor results. The pose, lens inputs and descriptor table were authored. See `source_mode0_camera_vectors_v2_verification.json` in the local workbench.

A bounded constructor replay now supplies the original startup camera pose to the projection caller. The camera sits at (0, 0, 1000) with its Z axis reversed. Four profiles confirmed depth equals 1000 minus actor Z and reproduced the expected descriptor selection. Camera pointer publication was exercised separately, and the replay still supplies precomputed lens fields and the descriptor table. See `source_mode0_camera_vectors_v3_verification.json` in the local workbench.

The original startup caller and constructor prefix now supply lens fields to the bounded scheduler replay. The probe checks dimensions of 640 by 448, aspect ratio 4/3, near and far values of 4 and 100000, and focal length. Tangent and atan2 use explicit host adapters. Four profiles reproduce the prior depth and selection results. See `source_mode0_camera_vectors_v4_verification.json` in the local workbench.

The original type-7 model resource branch now checks out a descriptor table and initializes four records. The original actor copy instructions inherit the table pointer, and the scheduler links descriptor index 2 from that table at supplied depth 1000. The run used private free lists and zero-length copy adapters. Next trace type-5 population and verify the table against a decoded model resource. See `source_mode0_descriptor_factory_v1_verification.json` in the local workbench.

Nine decoded model link records matched their original resource bytes and reached their expected handler entries through the original parser and jump table. The bounded replay checks the descriptor and operation indices, bone field, and both name arguments at dispatch. The table pointer and string-length call were supplied by the fixture. The next check is handler execution with resolved resource pointers. See `source_mode0_descriptor_links_v1_verification.json` in the local workbench.

Three original operation-0 link records now pass through the original registration handler. The probe checks the resulting descriptor count, type and resource pointer slots, and both reference count increments. A follow-up executes the original string-length routine, hierarchy and mesh registry traversals, and name comparisons. The registry lists and payloads are authored fixtures. Next join descriptor allocation to registration and exercise the remaining handlers. See `source_mode0_descriptor_links_v3_verification.json` in the local workbench. See `source_mode0_descriptor_links_v2_verification.json` in the local workbench.

A joined replay now initializes four descriptors using the original allocator and registers three original model links in that same table. Registry fixtures supply the model resources for each record. A follow-up registers all nine byte-verified resource records through operations 0–3 on that table. It verifies type and resource slots, reference increments and operation-specific bone fields. Operations 1–3 stop before post-registration transforms. The next step is to replay those transforms and exercise the table through the outer frame. See `source_mode0_descriptor_links_v5_verification.json` in the local workbench. See `source_mode0_descriptor_links_v4_verification.json` in the local workbench.

The operation-1 descriptor handler now returns in two bounded replays using original model link records and authored mesh payloads. Both runs verify the selected joint word and all 16 transform values. Operations 2 and 3 reach their original rotation-builder call with the expected joint word. A follow-up replays both through the original rotation helper to their final stores. All nine byte-verified link records return, and the six matrices for operations 1–3 match independent expectations across all 16 values. Mesh payloads and pose arrays are authored fixtures. Next connect loader-produced mesh state and pass the populated table through the outer frame scheduler. See `source_mode0_descriptor_links_v7_verification.json` in the local workbench. See `source_mode0_descriptor_links_v6_verification.json` in the local workbench.

The original hierarchy graph linker, parent-table builder, local-pose prefix and both mesh constructors now replay for all nine player hierarchy entries. The probe checks all 117 parent slots and scaled local matrices against the decoded hierarchy and original resource bytes. The hierarchy allocation and registry are supplied. World composition and inverse bind are outside this replay. Next feed the constructed meshes into descriptor registration. See `source_mode0_mesh_constructor_v1_verification.json` in the local workbench.

The source-backed mesh constructors and descriptor handlers now run in one bounded replay. All nine model links use the original constructor outputs, and all six transform matrices match an independent calculation from resource bytes. The probe supplies allocator and registry nodes and render-node objects. Next pass the populated table through the actor scheduler. See `source_mode0_descriptor_links_v8_verification.json` in the local workbench.

A bounded replay from the outer callback's original dispatcher call now visits and sorts two resident entries through the original depth and comparator routines. It then links descriptor index 1 from the populated table and reaches attachment entry. The camera, resident entries, and list heads are fixtures. A follow-up continues through both original attachment calls and both list insertions into the original paired scheduler. It verifies the first clock/pose wrapper receives the nearer actor and populated descriptor index 1. Execution stops at wrapper entry. See `source_mode0_descriptor_links_v12_verification.json` in the local workbench. See `source_mode0_descriptor_links_v10_verification.json` in the local workbench.

The bounded mode0 dispatcher now returns to its original call site after both actor wrappers and both gameplay callbacks. On the approach fixture, the original near-actor query hits loaded object 923816 in cell 360. Reconstructing the plane from the original vertices and captured object transform predicts the committed body position within 0.0022 source units. The retreat control visits the same object and commits the unslid endpoint exactly. The original actor position command agrees with final XYZ in both runs.

The dispatcher return replay takes 91,221 guest instructions and restores the entry stack pointer. The far entity starts in state zero with a separately initialized collision component. The actor placement, prior component position, allocated backing, camera and empty secondary callback list are fixtures. The full outer frame, live input timing and Unreal behavior still need verification. Local receipts are source_mode0_wrapper_instance_controls_v42_verification.json and source_mode0_wrapper_far_position_v43_verification.json. The next bounded check is to include the outer caller's post-dispatch stage and then join its original PlayerCharacter Parent call.

The original active frame callback now runs from entry to return without a seam inside the callback. A joined loop slice uses the original registered controller and callback publication to take an authored analog hardware reply through PlayerCharacter Parent and both movement callbacks. With one and two supplied 60 Hz ticks, the original scheduler selects animation steps 1 and 2, and the position command changes accordingly.

Two consecutive loop slices also run on the same guest RAM, preserving the first callback's actor position, collision component and animation state for the second. Neutral stays in phase 0. Full right advances from phase 0 to phase 2 through the original hysteresis and commits a different second-frame actor position. Both inputs encounter the same original world object, and the retained world bank is byte-identical. Local receipts are source_mode0_wrapper_loop_tick_v48_verification.json and source_mode0_wrapper_persistent_loop_v50_verification.json. The scene, hardware replies, preceding clock input and reserve memory are fixtures. The next check independently verifies the second-frame contacts and then traces the remaining loop work.

The bounded mode0 trace now returns from the original primary camera visibility call after 153,869 guest instructions. The original portal traversal publishes resident cells 360 and 361. It reaches cell 362 through a second portal, where the fixture has no resident resource. The actor position and collision result match the preceding checkpoint. The camera and render-queue backing are authored. Auxiliary visibility, render submission, and frame acknowledgement remain open.

The original auxiliary visibility call returns an empty list under the inactive-region fixture. The primary presentation consumer then resolves cell 360 and returns from the first original render-list insertion after 154,438 guest instructions. The new node carries the resident drawable and its payload. Original instructions initialized the list and node pool using authored owner storage and allocator backing. The next branch processes the cell's object list. Remaining submissions and frame acknowledgement are open.

The original primary presentation consumer queues both visible cell drawables and ten attached objects, then returns after scanning 34 inactive vehicle slots and the empty dynamic lists in this fixture. The next original presentation call reaches player light configuration after 158,740 guest instructions. The original startup leases both light channels and the active player model appears in the first light queue. Camera and allocator backing are test fixtures. Light configuration, render submission, and frame acknowledgement remain open.

The original presentation callback now returns after configuring the player light and building its 15-entry draw list. The light strength in this fixture is zero. The outer camera routine identifies cell 361 as newly visible. The extended trace reaches 162,285 guest instructions and verifies auxiliary framebuffer setup, packet header writes, and publication of a render job targeting the original worker. The trace stops before cache flush and semaphore signaling. Camera and allocation backing are supplied by the test. Worker execution, DMA completion, and displayed output remain open.

The original auxiliary render notifier returns to its draw caller, and the original worker dequeues slot 0 and dispatches its recorded callback. In the replay the worker writes GIF mode 4, VIF1 QWC 0, TADR 0x93C000, and CHCR 0x145, then advances the consumer index to match the producer. PS2 kernel replies and the starting graphics interrupt are supplied by the test. Native DMA completion, the rest of the draw producer, and displayed output remain open.

The original auxiliary draw constructor initializes the 128-by-128 environment-map target and owns two render passes. In the continued replay the first original virtual call dispatches the opaque pass, which opens its packet contexts and emits a 752-byte setup packet. Independent checks match all six VIF uploads to their source bytes, verify the GS register payloads and primitive tags, and confirm the final DMA call tag. The constructor and packet pools use test-supplied memory at the continuation boundary. The pass adapter, second pass, and native display output remain open.

The original auxiliary draw caller now returns from both opaque and semi-transparent passes. Their setup packets are published in render ring slots 1 and 2 with verified source uploads and distinct packet addresses. The original adapters encountered empty geometry lists in this fixture. Kernel notification replies are modeled, and the two jobs remain queued. The environment-map transfer is the next caller operation.

The original auxiliary camera tail returns after publishing environment-map resolve and readback jobs in slots 3 through 5. The descriptor specifies a 128-by-128 readback. An isolated run of the recorded transfer callback writes its first DMA request and stops at the completion poll. This run uses a blank fixture texture and modeled kernel and graphics registers. Completion and displayed output remain open.

The original graphics worker now consumes all five queued auxiliary jobs in order in the bounded replay. It issues the 4,096-quadword readback command, restores graphics register state, signals the gate, and advances the consumer to match the producer. Semaphore and DMA completion replies are supplied by the test. The destination pixel bytes stay unchanged. The next source path is the primary camera draw continuation.

The original primary camera dispatcher now selects its active light, configures the fourth camera, and publishes a 14-payload-quadword light target setup packet in slot 6. An inactive-light control reaches the original primary draw entry with the verified owner and camera. Camera backing and kernel replies remain fixture-supplied. Active light drawing, primary submission and frame acknowledgement are open.

The active light pass now queues its packet, reaches the attached player-model draw call, and returns through light resolve to the primary framebuffer job. The attached draw registry is empty in this fixture. The original primary owner constructs 17 initialized render passes. Original cell flags select an active scene-effect path. A separate no-effect control returns from the first primary pass and queues its packet with empty adapter input. Active-effect drawing, full drawable admission, and frame acknowledgement remain open.

The mode0 replay now follows the active scene effect through the original texture upload and rotation helpers. Its rotation matches an independent calculation, and the original code queues the effect preparation, effect draw, and first primary pass. Seven subsequent primary passes publish slots 14–20 in order 10, 1, 2, 5, 8, 11, 7. The trace reaches the original actor-band entry with the primary camera and model selector zero. Actor XYZ and the protected bank still match the preceding checkpoint. The blank texture, empty geometry adapters, and modeled device replies limit this to a queue and control-flow proof.

The fixture now dispatches all 17 primary passes, including the two environment-map passes and their preparation jobs. The original actor-band call traverses its empty registry, both shadow postpasses return, and the original 15-channel shadow owner constructor resolves an uninitialized state in the fixture. The trace reaches the next effect helper at 0x21A080 with producer 36 and consumer 6. Actor XYZ and the protected bank match the earlier checkpoint. Pixel output and populated draw adapters still need separate verification.

The mode0 trace now completes the original primary renderer and returns to its frame callback at 0x21427C. The final scene effect, camera commands and overlay publish slots 36–41. The verified replay carries both the earlier actor XYZ and the protected bank hash. A corrected allocator reply now returns guest pointers through v0 and asserts the shadow channel backing. The frame callback and worker acknowledgement remain the next boundaries.

The original presentation callback returns to the held wrapper at 0x29A34C, and the secondary camera publishes framebuffer slot 42 before entering UI. A copy of that guest state runs the original marker publisher and worker through all 38 pending jobs, with VIF1/GIF writes verified against the ring. The original marker changes from 1 to 0xFFFFFFFF and clears the active job label. This control uses modeled semaphore replies. The continuous UI return, the wrapper wait flag, and physical GPU output remain open.

The secondary UI replay reaches its original display-list helper at 0x24D8E0. Read-only references identify the wrapper wait flag writer in the separate frame timing thread. A one-tick control advances the original guest clock from 101 to 102 through that thread and reaches its descriptor helper. The wait flag remains zero at that boundary. Earlier callback, marker, actor position, and protected bank receipts match.

A bounded replay now executes the original frame timing wake through descriptor selection, display method 0x1F0B18, and the delay-slot write that sets 0x374208 to 1. It observes nine 64-bit writes through modeled device registers. This control supplies two authored descriptors and the original method table. The continuous secondary UI return and wrapper poll remain open.

The original descriptor initializer now supplies the display payloads. The continuous secondary UI returns to the frame wrapper and publishes marker slot 43. In the same fixture memory the original worker consumes 38 jobs and acknowledges the marker while the wrapper wait word stays zero. After the original timing thread sets the word, the wrapper passes its wait at 0x29A3C0. Thread scheduling and device replies are modeled. Earlier actor and protected bank checks pass.

After clearing the frame wait, the original mode0 wrapper writes the frame clock and reaches the next loop head at 0x29A128. A one-tick advance at 60 Hz stores 1/60 seconds and increments the frame counter from 1 to 2. A 24-tick control retains raw 0.4 seconds and caps the update delta at 0.2 seconds. The store of the raw delta executes in the branch delay slot. This checkpoint stops at the next loop head.

The next frame begins in the same guest memory and reaches 0x279748 after original maintenance and stream polling. The explicit pending stream reply matches the held fixture, and both graphics queue positions remain 44. Second-frame callback dispatch and presentation remain open.

The second frame scans eight original object slots, processes the held analog packet, updates the actor, and enters the primary camera. A private guest-memory fork reaches populated material classification using original pool constructors on supplied backing. The original VU path updates 130 vector W components. Each matches an independent maximum-absolute-coordinate calculation, and all other reference-bank bytes match. The next boundary is geometry command 0x20DD88.

The local workbench keeps the trace receipts, source snapshots and prototype assets. The shared checkout carries the conclusions and the authored inspection tools. It does not reproduce the local prototype scenes.

## Next handoff

1. Claim the clean-checkout smoke test in the shared issue and record the platform, engine version, exact commit and outcome. Use TESTING.md and report failures before changing defaults.
2. For the next research note, trace the original object model factory and descriptor initialization. Then repeat the original caller and resident query with the fixture slot pointer removed. Keep local binary evidence in the research workbench.
3. For any inspection plugin task, start an issue with ownership and use an independently authored test fixture.

Use the issue or PR for work in progress. Record the last pushed commit, what works, what failed and the next action before switching agents.

## World streaming checkpoint — cells 360 and 361

On Fedora, a bounded replay of the US executable kept cell 360 resident and observed the original lookup for 361 return zero at request acceptance, zero at transfer completion, a nonzero object pointer after publication, and zero after the retirement store. This is a reproducible instruction-level experiment with a supplied device reply. A portal crossing on a live PS2 has yet to be observed.

### Disc and portal evidence

| Local input | Bytes | SHA-256 |
| --- | ---: | --- |
| SCUS_971.33 | 3101036 | edd1a6b6472edca3b481eb17683ecf81aaac29c7248ab3b91b24389392e46afb |
| cell_360.bin | 32560 | 86d7467db5881650ea6a39ed6ab49047a26f901e030611503ff7512c71614752 |
| cell_361.bin | 28912 | 72bc52002f0ee9f4c8908551c3f8961ad3cab0fc99e5aa120d794d11c83aaa92 |

The offsets below are relative to each extracted cell. Cell 360's second portal starts at 0x60, names 361 at 0x64, and holds four 16-byte vertices at 0x70. Cell 361's first portal starts at 0x10, names 360 at 0x14, and holds the same four vertex records in reverse order at 0x20. This identifies the shared boundary independently of the loader.

The numeric bigfiles directory begins at PAK header offset 0xF30. Its first valid filename number is 1. The first 12-byte entry at PAK offset 0x3AF48 gives size 0x7FEB0 and relative sector 0x14C24. With 2048-byte sectors and PACK_EE.PAK beginning at ISO offset 1904394240, that sector starts at ISO offset 2078531584. The replay reads that complete group and checks that its leading bytes are cell 361 immediately followed by cell 360. The request unit here is bigfiles/1.big, not an individual cell. Physical file order alone does not establish gameplay load order.

### Instructions and observed states

- **Initialize and query.** The header receives its count at 0x26DE04 and entry-array pointer at 0x26DE10. The loop's delay-slot store at 0x26DE38 clears each entry before 0x26DE3C publishes the table header pointer at 0x0038A9B4. Lookup at 0x206688 bounds-checks the signed ID and returns array[id] through the return delay slot at 0x2066C8. Cell 361 is at array offset 0x5A4. The replay first poisons all 512 test entries and verifies the original loop zeroed them.
- **Request.** Starting at 0x26E050 with group ID 1, the original code selects the empty request slot at 0x003A44D8. At 0x26E128 it calls 0x2A69C8 with the group path, buffer, 0x80000 maximum size, callback 0x26DEB8 and slot pointer. On a supplied success, 0x26E134 stores the group tag and 0x26E170 records state 4.
- **Transfer completion.** The harness copies the real group bytes into the requested buffer and invokes the captured callback. Original stores at 0x26DEC0, 0x26DEC4 and 0x26DECC record the buffer, state 5 and byte count respectively. The consumer copies these to its cursor and remaining-count fields at 0x270210 and 0x27021C, and writes state 6 at 0x270328.
- **Publication.** The original fileEnd scan obtains ID 361 from the archive header at 0x2743FC–0x274400. The parser advances past exactly 28912 bytes. The consumer reloads the object ID and entry array at 0x270294–0x2702A0. The store at 0x2702A8, in the delay slot of a call, first makes the object visible to the lookup in this replay.
- **Retirement control.** A separate invocation of the removal block writes zero at 0x270500. Another clear site is visible at 0x205450. The experiment exercises the first store independently; it does not establish the scheduling decision that retires this cell during play.

| Observation | Request state | Entry 361 and original lookup result |
| --- | ---: | --- |
| Initialized; neighboring cell 360 seeded | 0 | 0 |
| Read accepted, no callback | 4 | 0 |
| Completion callback received | 5 | 0 |
| Consumer staged parse, no publication | 6 | 0 |
| Original publication store executed | 6 | 0x00B30000 |
| Separate retirement control | 6 | 0 |

### Reproduction and boundary

Use prepare_streaming_inputs.py as described in WORLD_STREAMING_HANDOFF.md. With Python 3 and unicorn==2.1.4, run the following against the same local disc and extracted inputs.

```text
python replay_world_residency.py "/path/to/disc.iso" "/path/to/streaming-inputs"
```

The replay uses original ELF instructions for the listed state changes. Supplied inputs include an empty request slot, resident-table capacity, heap and stack backing, a pre-existing cell 360 pointer (0x00B40100), group 1 as the request candidate, an accepted asynchronous call, and device delivery of the group bytes. The host models string formatting and comparison. It implements the low scalar lanes of EE quadword saves/restores and one EE multiply, skips per-chunk asset construction, and returns from three prepublication helpers. The object address 0x00B30000 is test allocator output. The earlier mode0 fixture addresses are not required. Ghidra imported the ELF as MIPS little-endian; generic MIPS decoding does not cover all Emotion Engine instructions.

**Next trace:** capture the original scheduler choosing the group from a real camera/player position and the actual I/O worker invoking its callback. Then remove the per-chunk and prepublication helper substitutions and exercise retirement from its caller. The shared group's layout makes it important to distinguish crossing a portal from issuing a new disk read.

## Scheduler, PAK resolution and EE completion worker

The follow-up executes the original scheduler for cell 361, numeric PAK filename resolver, EE queue submission, checksum loop and indirect completion callback. The earlier direct call to the completion callback and the unconditional successful queue-submission reply have been removed.

The packed groups.dat leaf at PACK_EE.PAK + 0x41DFA identifies sector 0x13192C and length 100808. The replay checks its length-seeded XOR checksum against the archive entry. Original table-address initialization at 0x26DD14–0x26DD90 exposes ten-byte cell records starting at ID 340. Cells 360 and 361 both carry group 1; 362 carries group 2. Their signed X/Z map coordinates scaled by 32 are (13984, -16480), (12064, -20608), and (10624, -23648), respectively.

Starting the mode-1 scheduling path at 0x271564 with current cell ID 361 and heading zero, 0x27159C reads the group from that record, 0x2715C8 enters the candidate scheduler and 0x26FF40 requests group 1. With an empty group-slot set, the original resolver maps bigfiles/1.big to sector 85028, size 523952 and checksum 0x66BDBE6E. The original queue submits 0x70 bytes at 0x2A2998. The EE descriptor also retains callback 0x26DEB8 at +0x74 (store 0x2A2A00) and user pointer 0x3A44D8 at +0x78 (store 0x2A29EC). These fields lie beyond the 0x70-byte submitted portion.

An identical group request while the tag is present produces no second submission. Polling with reply status -2 leaves the request in state 4, callback retained, lookup 361 still zero. With the real archive bytes supplied in RAM and reply status changed to zero, the original worker accepts the checksum at 0x2A2198 and calls through the descriptor at 0x2A22B0. Its delay slot supplies the byte count from descriptor +0x68. The callback advances the slot to 5. The worker clears the callback and returns the reply slot to -6. The original parser and its bounded controls then reproduce the publication and retirement observations above.

The current cell ID and heading, preloaded and relocated archive directory, RAM allocation, empty rings, successful RPC/cache operations, IOP buffer delivery, zero tail bytes and successful IOP reply are supplied. The experiment starts at the mode-1 cell path; it does not observe a player crossing or infer that every crossing produces a read. The replay uses scalar equivalents for R5900 stack spills and indexed multiplies on this path. Reproduction uses the same command above with Unicorn 2.1.4. The IOP work and the chunk-specific processing remain independent open boundaries.

## Cold publication of cells 361 and 360

Run the replay with `--cold-pair` to start both resident entries at zero. One successful group 1 read feeds both objects. In one execution of the state-6 update, the guest publishes 361 first and 360 second at the store in the delay slot at 0x2702A8. The loop limits each update to two objects at 0x270300. The cursor advances by 61472 bytes and the slot stays in state 6 with 462480 bytes remaining. Both IDs then resolve to distinct objects through 0x206688.

The original portal parser at 0x274E60 stores the list head in object +4. In both cells the second record moves from relative offset 0x50 to an absolute guest pointer and its terminal link changes from -1 to zero. Reading those lists from the published objects gives 361→360 in the first record and 360→361 in the second record of the other object. The replay executes the collision, line and instance chunk pointer assignments. It bypasses model and texture construction and the two instance-construction calls at 0x270270 and 0x27027C. The post-publication helpers run with empty optional registries. This test covers the cold pair in a bounded EE replay. Player movement and IOP delivery remain outside it.

The independent `--retry-control` option flips bit 15 in the supplied payload and delivers its final four bytes through the reply ring. At 0x2A2198 the first computed checksum is 0x66BD3E6E against 0x66BDBE6E. The worker queues a new descriptor, clears the old callback and keeps the slot in state 4 with no callback invocation. The corrected transfer calls 0x26DEB8 exactly once. The four-byte reply path also overwrites a deliberately mismatching destination word. Both controls run independently or together.

## Instance links across the two cells

The model chunk constructor at 0x274EB8, the instance list builder at 0x274DC0 and the instance model fixup at 0x275DC8 now run inside the cold-pair replay. The original pool routines allocate and release eight-byte list nodes from a supplied 64-node block. The model object allocator uses supplied 24-byte backing allocations. Each instance occupies 0x80 bytes. The list builder includes the terminal record before testing its +0x74 marker.

For each of the 91 records, the replay reads the original group-relative offset from instance +0x60 in the unmodified archive, checks the target chunk tag, and follows the relocated pointer in guest RAM to its constructed model. All 36 instances in cell 361 resolve to models stored in that cell. Of the 55 in cell 360, 16 resolve to models stored earlier in cell 361 and 39 resolve within 360. At 0x275E10 the guest reads the wrapper from group base + offset + 0xC, then stores it into instance +0x60 in the delay slot at 0x275E18. After both cells publish, the temporary list pool's allocation count is back at zero.

This narrows the previous construction boundary. Texture registration and higher-level scene object construction at 0x2059A0 still use bypasses. Model-to-instance pointer resolution and temporary list cleanup execute in the guest. The normal, retry, cold-pair, and combined replay controls all pass.

## PFS IOP delivery

Add `--pfs-iop` to the replay to execute the packed-disc path in PFS.IRX. The helper reads the US disc's module at sector 2191293 (45654 bytes, SHA-256 d5d6862c04dfa11a331da1c215fd4036b4efadcb01723e28c8f77903a2da9932). Its ELF symbol table identifies PFS_RpcServer and PFS_MainThreadInnerLoop. The EE binds service 0x791 through the client at 0x3AD008. PFS_RpcThread registers that ID with the server on the IOP. STREAM.IRX registers service 0x12345 for its own commands.

The EE initializer at 0x2A0678 sets all 64 descriptors' reply addresses and free statuses. The replay copies the submitted 0x70-byte message to the IOP RPC receive buffer. Original PFS_RpcServer command zero queues the request. Running PFS_MainThreadLoop repeatedly issues 16 reads of 16 sectors each, beginning at PACK_EE.PAK's base sector plus 85028. Fifteen 32768-byte DMA transfers and one 32384-byte transfer deliver the aligned payload prefix. A final 128-byte DMA returns 48 data bytes, a tail length of 48 and status zero. The last disc read includes sector padding. The assembled EE payload equals all 523952 archived bytes before parsing.

The disc and DMA imports deliver bytes from the ISO and between two emulated address spaces. The RPC bridge supplies message transport, disc-ready status, interrupt/cache calls, synchronization and the host memory-copy primitive. The EE's 48-byte copy is also supplied. The original PFS queue, chunk sizing, buffer alternation, sector progression, DMA descriptor assembly, completion record, EE checksum and callback run in the replay. A corrupt-bit control triggers a second PFS delivery before exactly one callback. All eight combinations of the PFS worker, retry and cold-pair options passed.

The local batch Ghidra export produced pseudocode files for 7585 recognized functions in the main executable's .text section. Their combined bodies cover 2217664 of 2309500 bytes. This is a listing-coverage measure. Individual replay observations above identify the behavior exercised. Generated listings and game binaries remain local.

## Complete group 1 publication and image cleanup

Run with `--pfs-iop --full-group` to follow all 523952 bytes after a single request. The loader allocates its resident array from the original groups.dat header, which specifies 8573 and yields 8701 entries after the guest adds 0x80. Twelve state-6 updates publish 23 cells in archive order. The final update publishes only cell 344, consumes the last byte and enters state 9. Each of the 23 IDs resolves through the original lookup. All 953 instance records point to their expected constructed model wrappers. Group 1 contains 376 model chunks.

The original image manager constructor initializes its ID range [3000, 22500). Image handling now runs in the guest, including pool allocation from supplied RAM backing. For the first two cells, each of the 43 distinct image IDs resolves to a record pointing to the corresponding chunk payload. Calling the game's image cleanup walker on cell 361 clears its 21 entries while all 22 entries for cell 360 remain live. Cleaning cell 360 then clears those 22. This tests image registration and release independently of a rendered frame or an in-game movement trigger. Higher-level scene object construction at 0x2059A0 remains bypassed. All twelve combinations of delivery, retry and publication depth pass.

## Scene construction and deferred retirement

Add `--scene` to run 0x2059A0, construct scene objects through the original pool and list routines, and execute the original registration before publication. The full-group replay checks each of the 96 scene matrix transfers against the untouched instance data and checks the identity matrix written back to each source. The replay supplies the underlying pool storage and a scalar model of the required R5900 quadword load/store and unpack instructions. Vector transform propagation at 0x1FED28 remains a boundary. Rendering and transformed vertex positions are outside the measurement.

With `--scene --full-group --pfs-iop`, the original retirement routine at 0x2703E8 runs after state 9. The control holds one constructed scene handle busy by clearing its self-link at +0x84. The first call returns 0 and leaves the group slot at -1. All 23 public entries have already been cleared, the retirement list contains the 23 distinct IDs, and the observed image entries remain allocated. Restoring the handle self-link and calling again returns 1, empties the retirement list, clears the group slot and releases the observed image entries. The independent image-only control remains available by omitting `--scene`. This retirement experiment invokes the original retirement function explicitly and supplies an empty optional object registry and inactive road-block records.

## Resident-neighbor scheduling and executable coverage

The scene control now compares three independent mode-1 scheduler entries at heading zero. Each starts from the same RAM and CPU snapshot with all 23 cells of group 1 already published, a free second slot and no request outstanding. Current cell 360 selects bigfiles/183.big. Cells 361 and 362 each select bigfiles/2.big. Each submits one request in the second slot while group 1 stays in state 9 and lookups for both 360 and 361 still succeed. These are independently supplied current-cell inputs. A continuous camera or player crossing remains unverified. For the second retirement call the original slot scanner at 0x2711E0 now selects the pending slot and dispatches the retry at 0x271228.

A follow-up Ghidra audit examined areas outside the initial function bodies. Ten direct call targets and eight aligned data-pointer targets with stack prologues yielded 18 additional decompiled function entries. The project now has listings for 7603 of 7603 recognized functions, with 2221068 of 2309500 .text bytes inside their bodies. This percentage describes the US main ELF. A whole-game rebuild and binary match remain unmeasured.

The three scheduler comparisons now enter through the original owner routine at 0x296090 twice. On the first call, it reads the supplied object's cell ID at +0x118 and orientation at +0xC4, sets the current cell and heading through 0x270008, enters mode 1, and returns before submission. On the second call, the complete 0x2710E0 update selects the same three successor groups. The fixture supplies an orientation equal to the guest quarter-turn constant, the owner cell ID, an active streaming flag and a mode source. Finding the owner input from observed movement remains open.

## Streaming owner allocation and publication

Ghidra and the full-group scene replay trace the owner back to the original initializer at 0x29AF58. With arguments (1, 0) the owner global stays zero. With (1, 0xFFFF) the guest requests 0x1D0 bytes at 0x29AFCC, initializes the object through 0x26AB18 and publishes its pointer to 0x3AAE70 at 0x29B028. With the allocation prefilled with 0xA5, the constructor clears the orientation at +0xC4 and leaves all four bytes at +0x118 unchanged. A later producer must supply the current cell ID.

Running the complete 0x2970D8 state-4 dispatcher twice now obtains the owner from that global through the load at 0x297494. The three independent current-cell controls still select groups 183, 2 and 2 for cells 360, 361 and 362. This adds the allocator call, original constructor, publication and state-4 dispatch to the verified chain. The replay supplies allocation backing, two 16-byte zero fills, the caller state, orientation and cell ID. All 24 combinations of publication depth, transfer backend, checksum retry and scene construction passed.

## Gameplay cell publication in the US executable

At 0x1395ec the update routine at 0x139140 forms subject+0x130 and calls 0x1c1ff8 at 0x1395f4 with the tracker at subject+0xf0 as source. The 48-byte copy at 0x1c1ff8 moves the source ID from subject+0x110 to subject+0x150. The aligned store at 0x1c2018 covers that ID. The following store restores the destination dispatch pointer at +0x154. Before copying, the update checks the trackers at +0x10 and +0xf0 for valid resident IDs. If subject+0x2c0 and global 0x35d708 are both nonzero, the call at 0x13961c can update the destination tracker again via 0x1c20b8 and 0x1c20e0.

The gameplay reader at 0x213988 follows global 0x3aae48 through offset +0xc. It requires a nonzero flag at subject+0x130 and an ID other than 0 or -1 at +0x150. Instruction 0x2139fc publishes the ID or -1 to 0x38ced4. The match is established by static EE disassembly and Ghidra. End-to-end gameplay execution with this subject, and any relationship to the startup owner's +0x118 field, are still open.

## Reciprocal gameplay cell transitions

With all 23 group-1 cells resident, the US EE replay now drives the subject update tail at 0x1395ec across the shared 360/361 portal in both directions. The fixture supplies a subject, source tracker and two endpoints four world units either side of the portal center. The native copy preserves the destination dispatch table. Traversal looks up the linked cell, stores its ID at 0x1c21b0, and the reader publishes it at 0x2139fc. A same-side segment and a segment crossing the plane outside the quad both retain cell 360. An inactive tracker and IDs zero and -1 all publish -1.

For each crossing the original scheduler entered at 0x2710e0 reads the new gameplay ID, moves from mode 2 to mode 3, and reaches 0x26f1e0 with group 1 and the destination cell. This test stops at selector entry. The replay models the VU portal-plane and four-edge sign calculations for these nondegenerate segments. Portal iteration, sign decisions, resident lookups, tracker stores and scheduler dispatch execute from the game code. The replay starts inside the subject update, with the earlier gameplay setup supplied by the fixture. It is independent of the startup owner's +0x118 field.

Run the existing replay with --pfs-iop --full-group --scene --retry-control. Radeon Qwen4's review identified invalid IDs as a control but gave incorrect subject offsets. The assertions use the EE stores and the destination dispatch pointer verified in execution.

## Mission record supplies the startup cell

The startup owner at 0x3aae70 receives its initial cell from a mission chunk named `startup`. The parser at 0x273518 compares the tag at 0x2738e8 and copies 0x70 payload bytes to owner+0xb0+index*0x70. Payload offset +0x68 supplies the cell ID. Index zero therefore writes owner+0x118. Index one writes owner+0x188. The final doubleword store completes in the branch delay slot at 0x2739c0.

The replay checksums two whole mission files from the US PAK, walks their chunk boundaries, and feeds each of their three startup chunks individually to the original callback at 0x271e20. The callback publishes the input pointer and length at owner+0x98 and +0xa0. The loader slice starting at 0x296204 calls the complete parser, which returns at 0x296224. The file at ISO offset 0xd47ea800 yields cell 3326 for indices zero and one. The file at 0xd4807000 yields cell 3940 for index zero. Every byte of each resulting 0x70-byte slot matches the disc payload. Parsing index one preserves slot zero.

Separate controlled inputs cover both branches of state-6 character placement. They propagate IDs 360 and 361 from owner+0x118 through the character at context+0x10, its tracker pointer at +0x288 and the subject trackers at +0x10, +0xf0 and +0x130. With owner Y=2500 the executable initializes the character tracker at 2575 and the subject target at 2800, also matching Qwen4's second review. The replay skips orientation normalization, transform notifications and subject reset in these bounded fragments. Full mission-file delivery and execution of the other mission chunk handlers are outside this check.

## Named mission delivery, residency and gameplay publication

The original named-file resolver and queue now open missions/10.bin and missions/11.bin. With --pfs-iop the PFS worker reads each whole file from the US disc, transfers it and returns status through the reply ring. The EE checksum worker invokes the real mission callback. The zero-tail case transfers the upper 64 bytes of the reply. The 16-byte-tail case transfers the whole 128-byte reply. The allocator supplies aligned backing for each payload.

With the whole-file pointer on the owner, the mode-zero loader dispatch at 0x299610 enters the parser. It processes the preceding chunks and reaches the first startup record in both files, and the second startup record in mission 10. The test stops this pass after the last startup copy and separately retains the isolated mode-one parser control.

| Mission | Startup cell | Requested group | Published cells | Two-cell updates |
| --- | ---: | ---: | ---: | ---: |
| 10 | 3326 | 100 | 34 | 17 |
| 11 | 3940 | 171 | 9 | 5 |

Starting from the resident group-1 control, the state-4 dispatcher consumes each mission's parsed owner, retires the previous cell 360 and reuses slot zero. Each selected group completes the EE/IOP transfer, enters parser state 6, publishes its cells in disc order and reaches state 9. Every cell resolves through the original lookup. With that group still resident, the bounded placement and gameplay publication path returns 3326 or 3940 from the mission's actual spawn coordinates and ID. The 24 existing replay configurations passed.

Radeon Qwen4 predicted the correct DMA lengths and tail sizes for mission 11. For mission 10 it added a nonexistent second payload chunk. The IOP trace recorded one CD read, one 27,584-byte payload DMA, and one reply DMA carrying the remaining 16 bytes.

## The gameplay cell reader follows the registered camera

The initializer allocates 0x470 bytes for the camera, calls its constructor at 0x137ae8, and stores the result in context+0xc at 0x295934. It registers the callback 0x139e50 with the literal name `cam` and priority 3, then stores the same camera pointer at callback-record+0xc. The replay builds the original callback pool, finds the registered entry through the game's lookup, and follows the dispatch loop at 0x2a3db8 into 0x139140 with that camera as the argument. The active flag is tested at entry. The inactive control returns to the caller.

The camera's source tracker can originate from the character, but the gameplay streaming reader dereferences the camera's published tracker. After constructing the default mode object, the replay also executes the camera reset at 0x137f20. It observes an inactive destination with ID -1 before the source is copied. The gated update reaches its copy only if both source trackers have active, resident IDs. Clearing either flag or replacing either ID with a nonresident ID preserves the old destination ID. Qwen4 proposed the two inactive-flag controls. The disassembly shows those branches skip their respective lookups.

The reproducible Ghidra script LabelGameplayCells.java names twelve functions using these tests and defines the mission completion and camera dispatch callbacks in the US EE project. Both recovered callback bodies were saved and decompiled. The project now contains listings for 7,605 recognized functions covering 2,221,144 of 2,309,500 main-executable text bytes.

## Portal traversal at the publication boundary

A controlled observer now runs between the two actual resident-table stores of the first group-1 parser update. It preserves the parser CPU frame and uses a separate stack. At the first publication, cell 361 is present and cell 360 is absent. A move from 361 through the shared portal returns zero and preserves all 48 bytes of the tracker. The parser resumes, publishes 360, and the identical move succeeds with destination ID 360. The EE/IOP file read and checksum have already completed before either attempt. This is an instrumented interleaving within one update, not a claim that the game schedules a frame between the stores.

The replay interprets the portal routines' VU0 macro instructions from the local executable, including the vector load in the taken branch's delay slot, lane masks, cross-product accumulator, Q normalization and the MAC sign bits consumed by the CPU. Integer control flow and the final accept/reject branches execute in Unicorn. Tests cover the center and one exterior point beyond each of the four edges for each disk winding. Each exterior point flips exactly the predicted lane sign bit. The vector model is bounded to the finite inputs in these tests and rounds register writes to binary32. Hardware timing and exceptional floating-point behavior are unverified.

Qwen4 predicted the two resulting IDs correctly, then attributed traversability to file transfer. The held parser and unchanged archive bytes distinguish publication as the event enabling the move. All 24 replay configurations passed.

## Camera transition across the resident seam

The replay now constructs the camera through the EE initializer at 0x13a0b0 and drives its registered callback through the event loop at 0x29a4c8. In each direction across the 360/361 portal, it supplies two positions eight units apart and clears the render translation before each tick. The original position stores reconstruct the translation. The public gameplay reader then returns the destination at elapsed times 0 and 0.25, and the source at 0.75 and 1.25 for a one-unit duration. The source tracker retains its original ID throughout. The inputs are controlled keyframes. Orientation, FOV and projection have adapters, so this test validates position and cell selection only.

Qwen4 reversed the scripted and source weights in all three predictions. The checked translations and IDs in both directions support scripted × (1 − t) + source × t, with t clamped to one for these positive elapsed times. All 24 replay configurations passed.

## Mission camera tracks on the US disc

The enabled transit parser branch at 0x27412c reads a pointer and logical length from the mission record, then starts the camera transition at 0x139668. A separate walk of the MTN9 mask fields agrees with all 121 decoded positions in mission 10 and all 181 in mission 11. The EE camera advance routine selected every sample in order at controlled sample times. The original initializer measured durations of 121/60 and 181/60 seconds.

The two chunks have 11 and 15 padding bytes beyond their logical ends. Replacing only that padding with valid one-byte frame masks preserved the native counts. Supplying the padded length as a positive control produced exactly 11 and 15 extra samples. Qwen4 predicted mission 10's count and duration. Its suggestion to check for unchanged padding could not detect a read, so the replay checks the resulting count instead. All 24 configurations passed. Four names were saved and their decompiled listings regenerated in the Ghidra project.

## Mission 10's transition changes the live streaming cell

With mission 10's own group 100 published, actor and source camera tracker start in cell 3326. The registered camera event uses the disc transition and a supplied 1/60-second delta after tick zero. Gameplay reads 3327 on ticks 0 through 43 and 3326 from tick 44 through transition expiry. The actor stays in 3326. The group selector receives group 100 and the live camera ID at ticks 0 and 44. Both cells belong to group 100. Mission 11's actor and camera remain in cell 3940, group 171, across its transition. These are bounded event replays using selected scheduler inputs.

Removing only the 3326-to-3327 portal from the resident source list makes tick zero publish 3326. Restoring the exact starting RAM and registers makes it publish 3327 with the identical camera translation and actor ID. Qwen4 suggested disabling the transition, which also changes the translation and cannot isolate this portal. Time-to-sample conversion uses truncation for the finite inputs, consistent with the [PCSX2 R5900 interpreter](https://github.com/PCSX2/pcsx2/blob/master/pcsx2/FPU.cpp). The same decoded sample (43) is active on ticks 43 and 44 in mission 10. The blend continues to change as time advances. All 24 configurations passed.

## Cutscene timing enables the mission transition

All 37 checksum-verified xmlpack files contain a CAM_DAT record. The parser at 0x27dca8 copies its end time to cutscene + 0x1478. For each record the EE comparison at 0x27f6e4 left both flags clear one millisecond before the end time minus the executable's half-second lead, then set both flags one millisecond after that threshold. Returning below the threshold preserved the set flags. The 129-second fixture also set the transition flag at exactly 128.5 seconds. The explicit reset at 0x297788 cleared it and advanced the companion state to 2. Both mission transition records skipped initialization while the flag was clear and entered the camera initializer after the producer set it. These paired tests use separate cutscene and mission fixtures and do not establish which cutscene precedes each mission in a playthrough.

Qwen4 correctly predicted persistence after a false comparison, but subtracted the lead twice and incorrectly described the comparison itself as a store. The two EE store instructions are at 0x27f70c and 0x27f710. All 24 replay configurations passed, including scene cleanup and retirement of all 23 cells.

The fixed-rate branch in 0x27a138 now advances the 129-second disc fixture from 128480 milliseconds with a supplied 60 Hz rate. The next two update times are 128496.6640625 and 128513.328125 milliseconds. The transition flag first sets on the second update. With the increment inhibited at 0x3a5f40, both updates remain at 128480 and the flag stays clear. The caller saves the new time at owner + 0x1260 and restores the previous global time on return. Qwen4 predicted the held case correctly and placed the active crossing one tick early due to an addition error. All 24 configurations passed.

## Campaign table links the preceding cutscenes to missions 10 and 11

The original campaign slot decoder and dispatch branch select cutseq/mark7/xmlpack.bin from row 9 slot 2. Advancing the position takes the mission branch and requests missions/10.bin. Row 11 slot 0 selects cutseq/mark8/xmlpack.bin, then advances within the row and requests missions/11.bin. Slots are zero-based. The EE archive resolver locates each camera pack and its checksum agrees with the data read from disc. The clock and mission transition replay now use that mission's preceding camera pack. The mission filenames and completion callbacks come from the game request path at 0x29618c. The tests begin at supplied campaign positions and skip intervening playback frames. Qwen4 independently decoded the two file indices and slot positions correctly. All 24 configurations passed.

## Pause dispatch and camera removal

Ghidra now recognizes the pause callback at 0x29a9b0. Registration puts it ahead of the camera event at priority zero, and repeating the registration consumes no additional entry. The replay holds input mask 0x800 with the normal update pointer installed. On the tenth dispatch the pause callback installs 0x29a808 and clears the normal update pointer. The camera callback still runs later in that event pass. In a separate pass with the camera removal flag set, the camera removes itself and returns its node to the free list. The pause callback remains reachable. Qwen4 predicted the ordering and duplicate-registration behavior. The dispatcher preloads the successor before the callback runs. All 24 configurations passed. The Ghidra project now has 7,606 functions with saved listings, covering 2,221,568 main-executable text bytes.

## Recovered dispatch bodies

RecoverGameplaySwitches.java expands three existing functions using checked jump-table slots and verified branch targets. The camera bootstrap at 0x2957e0 now decompiles into five cases, including allocation and registration of the gameplay camera in case 2. The 0x1812c8 and 0x251468 switches have nine and eight in-range slots. The EE replay checks every target and the out-of-range branches. Coverage is 2,222,380 of 2,309,500 text bytes across 7,606 functions with saved listings.

A fourth dispatch at 0x272668 has five slots. Indices 0 and 4 both enter 0x2726bc, and index 5 takes the fallback. The Ghidra override experiment omitted case 4 from the pseudocode, so that override was discarded. The machine-code test for the alias remains. Qwen4 flagged the risk from counting unique targets but also incorrectly equated indices 0 and 1 in its summary. All 24 configurations passed.

## Actor cell writes and camera following

The actor update at 0x1b19d8 copies its position from actor + 0x330. In the waypoint-consumption path the store at 0x1b266c writes the seed ID into actor + 0xe8. Movement through the portal updates the tracker reached through actor + 0x288. The store in the branch delay slot at 0x1b26b0 copies tracker + 0x20 back into actor + 0xe8 for queue lengths one and two. The native initializer squares a 50-unit threshold for the tested mode. Controlled movement at 12 and 49 units consumes a waypoint and crosses the 360/361 seam in both directions. At exactly 50 and 51 units the actor mirror and queue counts stay unchanged.

The tested camera mode follows the gameplay context's actor. Giving the actor mirror its stale source ID while keeping the tracker at the destination still makes the camera copy and publish the destination ID. The replay executes the actor position prologue and waypoint block, the camera mode's tracker setup, and the registered camera event. The intervening actor update work and camera mode selection are controlled. Qwen4 correctly identified the final store, the delay slot and the strict distance threshold. All 24 configurations passed.

## Crossing from resident group 1 into group 2

With group 1 resident and the startup ID deliberately left at 360, the registered camera and live scheduler select cell 361. The EE requests bigfiles/2.big into slot 1 at 0xa80000. The 521,520-byte transfer verifies against checksum 0x7d974b76. The IOP variant runs 16 CD reads, 17 DMA submissions and a 48-byte reply tail. The same 361-to-362 move fails before and after transfer completion and after the first parser update. The second update publishes 363 then 362, following 364 and 572 in the first update. The move then succeeds. The camera publishes 361 or 362 as appropriate even though its supplied target translation across the seam stays identical.

Nine parser updates leave all 17 group-2 cells and all 23 group-1 cells resident. Retiring only the second slot clears all 17 entries and leaves every group-1 table pointer identical. The same move then fails again, preserving the source tracker's 48 bytes. The replay supplies scratchpad memory for the original retirement routine at 0x1f6508. Qwen4 requested clarification about this scenario and supplied no verdict. All 24 replay configurations passed.

## Actor primary and secondary IDs at the 360/361 seam

Four callers copy an embedded tracker from actor + 0x1cc into a temporary tracker before moving it. The stores at 0x16d1f4, 0x16f304, 0x170834 and 0x18a474 write 361 into actor + 0xe8 after a successful crossing from 360. Each also writes 361 into actor + 0xec and initializes the actor's own tracker with that ID. Removing the resident entry for 361 makes all three destinations receive zero. The attachment tracker stays in 360 throughout. A fifth caller at 0x1684cc handles failure differently. Its primary ID stays at 360, and its secondary ID receives 361 on success or the primary ID on failure.

These tests execute the machine-code call-site blocks with controlled actor, attachment and stack inputs. Comparing the two residency cases distinguishes a tracker ID of 361 from the move routine's success return of one. Qwen4 identified the fifth caller's fallback and the earlier waypoint writer correctly. Several of its four temporary-tracker reviews misclassified the ID as a return value or an unrelated stack field. Another candidate at 0x2f8a18 is a stack store and was excluded. All 24 replay configurations passed.

### Full slot selection and replacement request

The retail scheduler at 0x26fcc0 scans eight 28-byte slots. With every slot occupied, the first pass takes the minimum signed score among occupied slots in states 5 and 9, including groups on the desired list. The candidate must beat that minimum by more than 15, or by more than 2 when either 0x3a433c or 0x3a4344 is set. The second pass protects desired groups and retains the first eligible slot on a score tie.

The replay supplies controlled desired lists and scores at the original selector boundary. A protected group sets the minimum at 4. Candidates 19 and 6 reach the rejection branch at their respective margins. Candidates 20 and 7 select group 13 in zero-based slot 3, ahead of a tied group in slot 4. Two busy slots with negative scores are skipped. Both flag addresses were exercised independently. Qwen4 correctly predicted the strict cutoffs, but its follow-up selected the wrong victim. Slot assertions use the original EE instructions.

A second case keeps actual group 1 and group 2 objects resident and fills the six remaining slots with controlled busy records. Under these conditions the selector calls 0x2703e8 on group 2, clears its 17 published cells, preserves all 23 group 1 object pointers, and submits bigfiles/183.big using the released slot and its 0xa80000 transfer buffer. The 361 to 362 probe closes again. The six-slot pressure condition is synthetic.

### Group 183 after transfer buffer reuse

After group 2 retirement the replacement RPC reads 521072 bytes from PACK-relative sector 106818 into the same slot-1 buffer. The original callback accepts checksum 0xcbfba9a6. All 14 group 183 IDs still resolve to zero through LookupResidentCell after the callback and again after parser initialization. Seven parser updates publish two cells each. The replay checks each lookup, the object's ID, all 23 surviving group 1 pointers, and the absence of the 17 retired group 2 entries at each update.

Two group 1 portals reach different cells in this archive. The replay derives a movement segment from each portal's retail vertices and tests the same segment before and after each publication. Movement from 344 to 5301 first succeeds on update six. Movement from 7657 to 349 first succeeds on update seven. The previous 361 to 362 connection stays closed after replacement. Both direct transfer and the replayed IOP path reach the same state. Qwen4 suggested checking absence at submission and lookup after registration. The trace locates the publication in the parser after callback completion.

### Aging an omitted resident group

The score refresh at 0x26fa54 first replaces a desired resident group's score with its desired-list value. Group 1 recovers from 0x80000000 to 42 in the controlled list. An omitted group's score drops by ten unless its incoming signed value is already below -1199. At -1199 the original store trace is exactly [-1209] on the first pass, followed by [0x80000000] on the second. Starting at -1200 yields only 0x80000000 on both passes. Qwen4 identified the signed threshold but incorrectly predicted a transient sentinel write on the untaken branch-likely path. An address-specific Unicorn guest-write hook checks the actual stores.

In scheduler mode 3 the loaded group 183 remains resident at the minimum score and both group 1 portal probes still cross. Mode 1's expired-score scan then calls the original retirement path, frees the slot, unpublishes the 14 cells and closes both portals. All 23 group 1 pointers survive. Modes and the incoming scores are controlled inputs in this test.

### Eight resident groups from one live camera sample

The registered camera supplied a group-1, cell-361 selector input while the startup mirror still held 360. Holding those sampled selector inputs fixed, the replay clears the initial resident group through original retirement and supplies a fresh contiguous arena for the eight 512 KiB buffers and separate allocator backing. The original selector chooses group 1, 2, 183, 6, 57, 3, 94 and 93 on eight successive passes. Each group uses a distinct slot, completes its checksum and publishes through the entire 0x2701b0 update routine. Each new group retains the prior groups' cell pointers.

Together these archives publish 134 distinct IDs. A ninth selector pass with the same camera inputs leaves all eight slots in state 9, all 134 pointers identical and the submission count unchanged. Qwen4 suggested injecting an unrelated request, which changes this control. The actual control repeats the identical camera sample. Timing here is per selector and parser pass, with transfer completion between group requests.

The independent archive audit recomputed all eight checksums over 4,061,744 disc bytes. For each request the replay cross-checks its size, sector and checksum against the original PACK directory, compares the completed buffer with the disc, and checks that all incoming IDs are absent before parsing. Each parser update preserves all earlier groups' pointers and publishes exactly the next prefix of archive IDs. All 24 replay configurations passed.

### Retirement boundaries and angular scoring

RetireWorldGroup refuses a state-4 slot with an outstanding read, preserves all 28 slot bytes, and permits the existing callback to complete. A state-5 slot can be discarded after transfer and before parsing. Its group, state and score clear, while the last 16 bytes remain identical. In state 6 with cells 361 and 360 published, retirement returns zero. Both pointers and the entire slot survive.

ComputeStreamingBearingDifference at 0x26e1b0 stores the bearing in a 4096-unit turn and returns the shorter angular separation. The original integer tail returns 2, 2048, 2047 and 0 for (heading,bearing) pairs (4095,1), (0,2048), (0,2049) and (1024,1024). Qwen4 predicted all four. The scorer at 0x26f6dc applies two separate adjustments. From an initial score of -15, angle-gap pairs (512,512), (513,1024), (1025,2) and (1024,1025) produce -3, -8, -7 and -11 in the original instructions. The replay also asserts the intermediate scores. Qwen4's four numeric predictions for this second calculation were all incorrect.

### Changed camera, score quantization and outstanding requests

The cell-360 camera sample changes the eight desired groups to 1, 2, 183, 57, 94, 93, 95 and 8. The cutoff first examines group 8 because it matches category zero. The desired list also contains category three, giving a two-point margin. Group 8 scores -280. Group 3 ages to -271, -281 and -291 on successive passes. The first two passes preserve all 134 cells. On the third, retirement clears group 3 from slot 5, then the first-missing scan submits group 95 using the same slot and buffer. Capturing the input at the caller and checking both function entries distinguishes the compared group from the requested group.

Thirteen scoped float-to-integer sites now preserve the original EE register operands while truncating finite, in-range inputs in the generic MIPS replay. Across 2,243 observations at twelve audited sites, 682 generic results previously differed from truncation. For the cell-361 camera sample, the corrected eight scores are 2147483647, -13, -185, -187, -219, -261, -370 and -236. The ordered IDs stayed the same across a 72-heading comparison. The test asserts the live score vector. [PCSX2's EE interpreter](https://github.com/PCSX2/pcsx2/blob/master/pcsx2/FPU.cpp)

At the EE request boundary, two distinct groups can be outstanding together. A duplicate preserves the existing slot and its score. Delivering group 2 before group 1 dispatches only group 2's callback and leaves all 523,952 group 1 bytes outstanding. Delivering group 1 next leaves both slots in state 5 with zero bytes outstanding. Completion order is supplied by this test in both its direct and IOP variants.

### Settling the second camera and measuring three different capacities

The original parser publishes group 95's three cells after the first eviction, leaving 110 resident IDs. Group 8 remains the desired missing group for six more calls without a new READ. The seventh retires group 6 from slot 3 and submits group 8. Its sixteen cells bring the total to 102. Another unchanged camera pass retains all pointers and the eight groups [1, 2, 183, 8, 57, 95, 94, 93].

The candidate workspace holds 64 group/score pairs. A controlled 63-entry list accepts one more unique group. At capacity the guest ignores an unseen group and can still improve a matching group's score. Starting from -90, proposals of -90 and -91 generate no stores, while -89 generates one store. The replay records destination, width and value and checks adjacent memory. Qwen4 incorrectly predicted a store on equality.

A separate baseline fixture executes the frame-loop active store and the original deferred dispatch call with a controlled SIF client. Eight busy world requests occupy the eight streaming slots. The ninth is refused while 56 generic RPC entries remain free. Once the client becomes idle, each pump dispatches one deferred request. Sixty-four occupied RPC entries refuse another submission without changing ticket or byte count. Completion frees an entry and a later allocation reuses it across the ring boundary.

### Map geometry, category limits and replacement portals

For the recorded live cell-361 camera, the first six outgoing edges contain twelve point records. Independent decoding of the original groups.dat reproduces all twelve group IDs, bearings and scores at the selector. The calculation uses signed X/Z grid coordinates, a bearing measured from +X toward +Z, and both the point and camera heading weights. Group 2 wins with -13. The three directed exclusions in the retail ELF contain cell pairs (3577,7288), (3579,7288) and (2830,1318). Through the disc metadata these correspond to candidate/parent groups (282,112), (113,112) and (74,73). Each excludes only its directed expansion after the seed. Two startup-cell samples exercise all three.

The category table contains seventeen 12-byte records. With cell 360 as the seed, group 94 is allowed at 0 of 3. Group 93 is refused at 3 of 3. From cell 343 the same group 94 is refused at 0 of 0. The replay also checks an actual nonzero-category case and a second-stage comparison at capacity. These are controlled startup inputs to the original selector.

For group 95, original tracker movement from either 3222 or 3227 to 3224 first succeeds on the second publication update. For group 8, 347 to 352 opens on the third update and 402 to 7676 on the eighth. The same portal-centred segment is tested before parsing and after each update.

Two equal-priority reads delivered to the same IOP instance before advancing the PFS worker complete in arrival order, group 1 then group 2. The EE poll and checksum callbacks see group 2 still outstanding at 521,520 bytes after group 1 completes. The direct-transfer control continues to deliver group 2 first to verify out-of-order EE polling independently.

### Multi-portal movement and character pose resampling

One call through the original camera movement path searches cells 361, 360 and 359 in order and publishes 359. The reverse segment publishes 361. Each portal search observes the starting tracker ID until the movement commits. With cell 360 absent, the first search fails to resolve its neighbor. With cell 359 absent, the search advances internally to 360 before failing. Both cases preserve all 48 bytes of the copied tracker and publish 361. A deliberately extended segment crosses six retail portals in one call and publishes cell 354.

At the character virtual movement dispatch, the game overwrites the supplied goal with the accepted position and adjusts Y by 75 units. An attempt toward unloaded cell 362 writes back the source position in cell 361. This remains the result after the first group 2 parser update. Submitting the overwritten position after cell 362 publishes keeps the character in cell 361. Running the parent update at 0x17afa0 then re-reads the same unchanged type-5 animation pose and crosses into 362. The actor and pose are controlled inputs to the original routines.

Qwen4 identified the missing-neighbor return and the goal's Y adjustment. The listing and replay put the tracker store before the virtual notification. Its portal-plane review also omitted the requirement that the higher-ID neighbor resolve to a resident object.

### Portal order and active camera heading

In a controlled two-portal fixture, the original portal search chooses the first qualifying node in linked-list order. It chooses that node even when another qualifying intersection is closer. If the chosen neighbor is absent, movement fails. A segment ending exactly on the plane does not cross, while one starting there and moving outward can cross. The reported crossing point is biased 0.1 units past the plane. A separate directed fixture revisits a cell and continues through another portal.

In mission 10 and 11 camera transition fixtures, rotating the active look vector from +X to +Z changes the original streaming selector's heading from zero to pi/2 with the tracked cell, scripted shot and displayed translation held fixed. The camera pose diagnostic checks pitch and yaw before the matrix boundary. Two scoped EE-to-Unicorn operand adaptations preserve the finite square-root and normalization calculations there.

### Portal relocation and camera matrix diagnostics

The cell 347 portal chunk contains four original link records. The tag handler at 0x274500 and relocation routine at 0x274e60 resolve offsets from the first record and replace the terminal -1 with null. In a copied chunk, changing only the links to visit records 0, 2, 1 and 3 changes neighbor order from 353, 365, 352, 346 to 353, 352, 365, 346. The replay compares every vertex byte and confirms the backward link. Qwen4's review treated offsets as relative to the current node. The original instructions and test show a fixed head base.

The diagnostic replay executes the original orientation basis calculation with bounded VU support for its matrix operations. It checks the three rows against the submitted look direction and roll, including a reflected side axis. The projection call still uses a harness boundary. The character pose test also checks that the parent fills the stack goal's XYZ from unchanged animation memory before dispatch. Qwen4 identified these two locations to compare.

### Resident cells without portal lists and camera return

Mission 11's group 171 publishes cell 4802. The retail constructor clears the portal-list head, and this object retains a null head through publication while exposing its instance and model resources. The same tracker input fails and preserves all 48 bytes before publication. After publication it succeeds and copies the endpoint while retaining cell 4802. The portal-search return distinguishes the cases: an absent source returns zero, and a resident source with an empty list returns its source object with no hit. Qwen4 predicted failure in both cases.

Returning to the original camera sample replaces groups 8 and 95 with groups 6 and 3 on successive passes. The original 134-cell set returns. The 51 reloaded cells receive fresh fixture allocations, while the 83 retained cells hold their original object pointers. The next unchanged pass issues no request. The orientation diagnostic also checks that the original caller copies all 64 pose bytes to the render target before downstream render matrix derivation.

### Explicit recovery from a stale camera cell ID

After group 2 retirement, cell 362 has no resident object. The original movement call returns zero and preserves all 48 bytes of its old collision tracker. The camera update skips the absent source and its publisher still writes 362.

The replay explicitly calls the actor reset at 0x1702d8 with a controlled reference actor whose primary cell 361 is resident and secondary cell 362 is absent. The original fallback at 0x170684 finds 361. Entering actor camera mode through 0x143650 then seeds both source trackers from the reset actor. The next published camera cell is 361. The tested reset is an explicit event in the fixture. Its normal gameplay trigger following retirement remains unverified.

### Camera lens input and transition FOV

The original startup caller supplies a 640 by 448 viewport, aspect ratio 4/3 and vertical field of view 56.36 degrees. The lens path reaches the original tangent call with half that angle in radians. A separate original depth routine reads the near and far distances as 4 and 100000.

For both tested mission transitions, the replay decodes the MTN9 field-of-view samples from the local disc and observes the value passed to the projection call. It verifies the blend of the scripted field of view and the active camera field of view at each active transition tick. The projection call used by the transition still ends at the diagnostic boundary.

### Reset sentinel and clipping-field controls

In the same actor state, the original update at 0x17b170 bypasses reset for zero and retired positive ID 362. ID -1 takes the real reset path and restores 361. Re-entering camera mode then publishes 361. This checks the caller's exact sentinel and leaves the producer of that sentinel after a stale positive ID as a separate question.

A controlled near-plane change from 4 to 8 reaches the original depth reader, while the tangent input stays at half the original field-of-view angle. Qwen4 predicted a narrower FOV and treated viewport fields as clipping distances. The original read addresses and register observations distinguish the clipping and angle paths.

### A state-transition caller can reset a stale positive primary ID

The linked-tracker update at 0x198774 was replayed with four trackers in the order established by the original constructor: two components, the actor's +0x894 tracker and the +0x288 primary as list owner and final member. With stale cells and a controlled collision result, all three auxiliary IDs become -1 while the primary stays 362.

A separate branch inside the original state routine at 0x169218 can recover the primary directly. Starting before the actor-kind call at 0x16a244, both tested kinds reach 0x1702d8 from the call at 0x16a278 with the primary still set to retired cell 362. The kind test controls a write to the collision flags at +0x40. The original reseed then writes 361 into the existing primary tracker and both actor mirrors. Qwen4 correctly identified that both kinds reach the call, but labeled the collision flags as an actor mirror. The replay checks the primary ID at tracker +0x20 separately. Upstream gameplay conditions that select this state transition immediately after an unload remain under investigation.

### How retirement leaves a stale primary, and how a queued waypoint repairs it

In the eight-group fixture, the ordinary selector uses the camera's cell 360 to protect group 1. It still retires group 3 containing cell 398, an independently seeded actor's primary ID. The original lookup loses 398 while both the actor's primary and its +0xe8 field retain that ID. With the groups loaded again, the original explicit reservation helper at 0x282408 processes a controlled prefix of one primary and zero secondary slots. Its first call retires group 1, including the camera's cell 360. Its second call reserves the freed slot with ID 0xffff and state 10.

The follower's original update queues a resident waypoint for cell 361 before the original game retires group 2. The waypoint survives that retirement. A controlled approach then reaches the original consumption path at 0x1b25c4. It updates the follower's primary tracker and +0xe8 to 361, leaves +0xec at 362, and removes the queue entry. The collision-checked enqueue helper separately rejects the same target when the source is already retired cell 362. The two cases use the original queue entry and lookup behavior.

Qwen4's first structured waypoint review repeated the question. A shorter register-store prompt correctly predicted the three final IDs as 361, 361 and 362. The replay checks all three fields against the original instructions.

### Destination retirement and vehicle-impact dispatch

Two followers queue targets in opposite directions before group 2 retires. Upon arrival, the follower targeting resident cell 361 recovers its primary. The follower starting from resident cell 361 still consumes its queued waypoint for retired cell 362. The move call returns zero, yet the original continuation keeps the newly seeded 362 in the primary and +0xe8, keeps 361 in +0xec, and removes the waypoint. This path can create a stale primary as well as recover one. Qwen4 traced the asymmetric stores, and the replay additionally checks the actual move return and both queue counters.

In a separate controlled contact fixture, the original actor dispatcher at 0x168924 skips the vehicle-impact state when contact type is zero. With contact type 0x200 it enters state 18 at 0x169218 while the primary still holds 362. The original reaction reaches the reseed call at 0x16a278 and returns with 361 in the primary and both actor mirrors. The fixture supplies the contact object and an empty sound catalogue. The replay uses scoped EE instruction adaptations for the original finite operands encountered on this path.

### Original contact producer and campaign reservation dispatch

The controlled vehicle footprint goes through the original containment test and collision sweep before actor dispatch. The centerline point at X=11 is outside the footprint, so no vehicle contact is queued. X=10 reaches the edge and queues type 0x200, but speed 4.999 does not arm the impact reaction. At X=0 and speed 5 the original speed test arms the reaction. The sweep retains stale primary 362 while preparing the contact. Only the completed state-18 reaction reseeds the primary to 361.

The original frame callback and campaign slot table choose the reservation path in the full-group fixture. A readiness value of 127 leaves the selector waiting. The original overlay update raises it to 128, after which the selector chooses the mission or cutscene callback appropriate to each tested campaign slot. Cutscene ID 11 requests no reserved slots and preserves the resident set. ID 8 requests one primary and four secondary slots. The first cutscene callback removes camera group 1 and all 23 of its cells. The next reserves slot zero and advances the cutscene phase. Campaign position, overlay state and the initial phase are controlled inputs.

Qwen4 correctly predicted which of the three contact cases enters the impact reaction. It also predicted a set speed flag in the outside case, but that case never reaches the original flag writer.

### Overlay readiness, lateral steering and the actor-list contact path

The overlay readiness control now runs the original initializer and animation update. At a supplied 1/60 second step, fourteen updates increment alpha to 126 and the campaign callback still waits. Update fifteen clamps alpha to 128 and clears the animation flag. The original callback then selects the tested campaign entries.

With an empty waypoint queue and stale mirror +0xe8=362, disabled lateral probes leave the mirror unread. With the steering flag enabled, both original probes read 362 from +0xe8 and use it as the source. Both fail, and the tested update leaves its primary tracker and the empty queue intact. The secondary mirror remains 361.

The controlled vehicle contact now enters through the original actor-list caller and uses a single enabled vehicle. The original list-building controls exclude actor kind -1, include kind -2, and include kind -3 at the tested stage 3 after excluding it at stage 2. The replay follows the kind -2 actor's native contact, movement-state change and tracker reseed.

### Active actor self-reference and cached campaign IDs

The context actor has a separate original vehicle-contact producer. It rejects the controlled point outside the XZ footprint and the point above the vertical overlap. The edge and height boundaries are accepted. When the context actor is also the reset reference, starting at the impact dispatch allows its existing +0xe8 to supply the fallback. The replay observes primary results 0, 362 and 361 for those supplied fallback values, with secondary 362 initially absent.

Starting the same actor update earlier changes the outcome. With initial +0xe8=361 and primary 362, the on-foot path at 0x1684a8 writes 362 into +0xe8. Its failed temporary move leaves +0xec at 362 as well. The later impact reaction runs the original reset yet leaves all three IDs at 362. This distinguishes a reset being reached from successful recovery. Qwen4 predicted that the absent secondary ID would resolve and suppress the fallback. The replay observes the fallback's effect in all three cases.

In the cutscene dispatch control, the actor and camera start with live ID 361. Campaign ID 11 preserves its lookup. ID 8 retires that cell, but both the actor primary tracker and the published camera ID still hold 361 after slot reservation. The next frame reaches phase-2 cleanup with the camera ID still cached. Qwen4 correctly identified that the publisher reads the valid tracker flag and stored ID without consulting residency.

### Attached actor mirror refresh

A separate case produces the same fast vehicle contact, then supplies the actor with an attachment in resident cell 361. The original attached path reads the attachment ID and updates both actor mirrors to 361. It reaches the continuation at 0x1690f0 without entering the impact or reseed path. The primary remains at retired 362. This control separates an actor whose mirrors follow its attachment from an actor whose primary tracker was actually recovered.

### Detach and the temporary resident mirror

The original detach call at 0x17a738 uses the vehicle's embedded tracker at vehicle +0x30. The fixture holds the outer vehicle ID at 361 throughout. With a resident embedded ID of 361, detach seeds the actor's primary and both mirrors to 361. With embedded ID 362 retired, or embedded ID 0 absent, it seeds all three to 0. The attachment pointer clears in every case. This is a distinct primary write path from the vehicle-impact reset. Qwen4 predicted the three observed outcomes and identified the embedded ID as the field to vary.

A separate original waypoint continuation can consume a queued 361 and set only the actor's +0xe8 while preserving all 48 bytes of its primary tracker at retired 362. The diagnostic supplies the segment-index result at the consumer boundary. The earlier on-foot update then copies 362 back into the primary mirror. In the alternate fork, the original explicit reset instead uses the temporary resident mirror and writes 361 into the primary and both mirrors. The two forks identify the effect of ordering. They do not establish an actual frame order that places reset between those writes.

A continuous diagnostic from the original follower callback entry at 0x1b1438 confirmed the waypoint mirror write before return to 0x1b18c4. The same call then reaches the common update at 0x176ff0, the original virtual call to 0x17d558, and character update entry at 0x167e78. The primary is still 362 and the mirror 361 on entry. This run stops in an unsupported vector instruction during the character animation read. The later on-foot overwrite is verified by the separate bounded replay above.

After the detach cases that produce cell ID zero, a controlled call through the ordinary reset guard keeps all three IDs at zero. The guard tests literal -1 even when zero came directly from the original detach.

### Native detach timing and cutscene archive transfer

The original animation query supplies progress to the detach state switch. The fixture provides an active four-frame channel. At frame three, a matching previous progress of 0.75 and a live attachment allow state 0x0f to call the detach method. Previous progress 0.9, progress exactly 0.5, a missing attachment or state 0x10 bypass it in their respective controls. The native path then produces the existing outcomes for resident, retired and absent embedded vehicle cells. Qwen4 predicted all five dispatch decisions from the tested conditions.

The campaign test separately resumes at the original phase-2 filename branch with controlled cutscene storage. Campaign entry 8 resolves the mark7 archive, issues its original read and completes with the expected checksum and first record header. Both direct and IOP delivery use the same lookup and EE completion path. The actor and camera still hold their stale IDs at the reservation boundary. The camera still holds 361 at the mark7 transfer boundary. This test stops before archive playback.

### The cutscene camera header and the cached cell

After the original mark7 read passes its checksum, the record reader consumes all nine leading CHARVIS records and reaches the CAM_DAT record. The replay matches the header bytes to the local disc and observes the original copy to cutscene +0x1474. Cell 361 still has no resident object and both the camera tracker and published camera ID remain 361 at that boundary. The diagnostic ends before camera-track playback.

### Original OutCar event and the effects-file read

The original animation decoder maps the retail OutCar tag to event 20. Its handler clears the actor's exit flag and keeps the attachment pointer while it reads the embedded tracker and writes the primary ID and both mirrors. With the vehicle's outer ID fixed at 361, a resident embedded ID 361 gives three IDs of 361. Retired 362, zero and -1 each give three IDs of zero. This event is separate from the later clip-driven detach that clears the attachment.

The phase-2 cleanup diagnostic supplies empty effects pools and idle DMA state, then lets the original EE request read CUTfx.txt. The 95,627-byte transfer has a direct portion of 95,616 bytes and an 11-byte reply tail. The original completion code assembles the file and verifies its checksum. Camera cell 361 is still cached with no resident object at the return from that read. The mark7 archive test starts separately at the filename branch, after this effects-parser boundary.

### Phase-4 hold and camera teardown

The original cutscene hold causes phase 4 to bypass camera publication while still reaching the streaming update. With hold set, the test plants an old global ID of 360 and the scheduler preserves it. The separate release-only control clears the hold, reaches the original publisher and publishes 361 even though cell 361 has no resident object.

The actual teardown caller at 0x299eac clears the hold and immediately invokes the camera subject reset at 0x299ebc. At return the camera tracker flag is zero and its ID is -1, while the published global still holds its old value 361. The separately seeded actor primary and mirror retain 361. A subsequent original camera publication writes -1 to the global. Qwen4 predicted the two global values. The observed source of the behavior is the software tracker and publisher, independent of the model's speculation about the graphics pipeline.

The US executable also resets the camera on a crane contact. The gameplay callback at 0x2af620 reaches the crane update through 0x2ad700 and 0x2bb050. A bounded state-2 replay started after the crane computed its contact frame, with a controlled horizontal basis and no cutscene object. Actor +0x74 had to be positive, actor +0x354 had to be strictly above the crane's height threshold, and both absolute horizontal projections had to be below 60 units. Equality on any tested boundary skipped the reset. An interior contact reached the actor helper at 0x167d20 and then the camera reset at 0x2b8374. The complete mission-11 crane dispatcher with no crane present returned without resetting the camera.

In the unattached actor control, the helper first stored state 2 at actor +0x50 (0x16aa30) when the previous state was 0. With state 2 already selected, the equal-priority request produced no actor writes. Both runs reached the same camera stores at 0x137fec and 0x137ff0, which set the output ID to −1 and its active flag to zero. The actor's primary ID remained 398. The cached camera ID stayed 361 until the next publication. Direct and IOP delivery agreed. A scan of direct jumps and calls in the US text section found one caller of the streaming-hold release 0x270a80, at 0x299eac in cutscene teardown. The crane calls the camera reset separately.

The normal gameplay frame calls its streaming scheduler at 0x29a528 before dispatching registered events at 0x29a560. With the camera-read guards open, the scheduler published 361. In a two-event replay the crane callback (priority 0) preceded the camera callback (priority 3). After the tested crane contact reset the output, its follow-up copied actor cell 398 into both camera sources. The camera callback produced active output 398 while the cached ID remained 361.

The outer frame invokes the primary viewport at 0x29a344. In draw mode 0, the renderer's own publisher call at 0x213df0 sampled 398 and updated the cache on the same frame. In mode 2 the viewport returned with cache 361. The next eligible gameplay scheduler then sampled 398. Both transports reproduced the order in bounded tests of the original call sites with a constructed primary viewport, a two-event registry and the controlled interior crane contact. The tests bypassed unrelated gameplay and graphics setup between the observed calls. They distinguish the renderer's additional publication from the once-per-gameplay-update scheduler poll.

### Held controller input and the vehicle-state request

The original pad decoder maps raw active-low bytes FF DF to the internal mask 0x20. The standard pad button field identifies that physical button as Circle. Release, D-pad Right and Triangle are independent controls. [PS2SDK pad definitions](https://github.com/ps2dev/ps2sdk/blob/master/ee/rpc/pad/include/libpad.h)

The tested actor class queries mask 0x20 in its held-button field at controller +8. Its original vehicle-method dispatch reaches the actor-state setter, which accepts state 0x0f in the controlled fixture. This observes the request before the later animation-driven detach. An input-inhibit control does not dispatch it. The default-class animation and detach controls are separate because the two classes use different virtual wrappers.

### Default camera recovery versus mission source selection

Before campaign cutscene ID 8 retires group 1, the original default-camera tick renders and publishes resident cell 361. With the camera still active after retirement, two successive ticks each copy the base tracker to the second source, then stop validating when the base lookup at 0x1394fc returns zero. Neither tick reaches the second lookup at 0x139534 or the output copy at 0x1395f4. The active output retains 361, which the publisher returns on both ticks.

The native campaign teardown subsequently resets the output tracker to inactive with ID −1. The cached global changes to −1 at its next publication. From that reset state the same missing base cell leaves the output inactive, while resident base 398 passes both lookups and becomes the rendered ID. The independent actor primary and mirror remain at 361 throughout the two post-reset controls. These results cover the original default-camera mode with the target override at subject +0x2c0 cleared.

The separate mission initializer ordinarily obtains the active actor's primary tracker. In the controlled stale case, it copies 361 to both camera sources even though the actor mirror is 398 and movement lookup fails. With both saved-camera flags supplied, it instead uses the original saved-camera record for 398. The replay observes the two branches before either continues into camera-mode selection. Normal activation of the second saved-camera flag remains unverified.

Qwen4 predicted the three observed IDs in the retired-default, resident-default and ordinary mission-source cases as -1, 398 and 361.

### Mission startup lookup and same-class detach

The start cell copied from the US startup record remains absent while the group is requested, after checksum completion and at parser startup. Mission 10 cell 3326 is the second publication in group 100 and first becomes resident on parser update one. Mission 11 cell 3940 is the fifth publication in group 171 and first becomes resident on update three. Both first lookups succeed while the group remains in state 6. The original campaign continuation still waits in streaming mode 1. With the same resident startup ID and a controlled mode 2, the continuation clears its wait flag and enters the next routine. Qwen4 predicted the publication updates from the batch size. The mode check is a separate observed requirement.

The input replay also retains the state-0x0f request on the same controller-driven actor class into a later supplied clip sample. The native class wrapper at 0x18a690 calls the detach routine. The tested auxiliary state value 2 suppresses dispatch. With it clear, embedded vehicle cell 361 reseeds the primary to 361 and retired cell 362 instead yields zero. The actor's outer vehicle ID remains 362 in both cases. Time is controlled between the input-state request and the clip sample.

In a separate unforced scheduler probe, mission 10 requested group 99 next and mission 11 requested group 180. The first group could reach state 9 while the next transfer remained unanswered. Repeating the campaign lookup with the already live start cell still waited. The writer at 0x271618 uses the pending-work fields from both selectors to change streaming mode. The start-cell lookup at 0x29610c is a separate guard.

### On-foot mode re-entry and the saved camera ID

After either tested mission camera-source path, the original on-foot mode selection enters 0x143650. Its first tracker update copies the active actor's retired primary 361 into both source trackers. This also overwrites the restored source 398 in the controlled saved-camera case. The saved bank still contains 398 at this boundary and the restore latch has not yet been cleared.

The US executable initializes both camera-source flag words to zero. Ghidra resolves one read of 0x3aae24 and no direct writes. In a separate native probe, the neighboring bitset's initialization and update write at 0x3aae28 and later offsets while preserving the adjacent selector word at 0x3aae24. No natural writer of the second saved-camera flag was verified. Runtime-computed addresses remain a possibility.

The scheduler's final store to streaming mode 2 was replayed independently at 0x271600. It runs when all three observed fields at 0x3a4334, 0x3a4338 and 0x3a4358 are zero. Positive primary work, a negative secondary status and a nonzero selector marker each prevent the store in separate controlled trials. This covers the final branch. A complete unforced transition also requires the earlier selector and asset processing to reach it.

### Unforced mission phase-4 readiness

Run the diagnostic with `--mission-ready 10` or `--mission-ready 11` in addition to the ISO and input directory. Add `--pfs-iop` to exercise the original IOP worker. The diagnostic runs to the first successful campaign gate and exits at the entry to 0x2aef40, before that routine has side effects.

A separate diagnostic continued through 0x2aef40 with 34 inactive vehicle slots. The cleanup scans the on-disc cell chains for world groups in slot state 9. For each published member, the stores at 0x2af194 and 0x2af198 clear three bytes at cell object offsets +0x80 through +0x82. In mission 10 the loop visited 37 published cells across groups 98 and 92. The startup cell 3326 stayed outside the loop because group 100 was still in state 6. In mission 11 the loop visited 33 cells across groups 171, 180, 204 and 170, including startup cell 3940. All eight slot records and the entire cell lookup array retained their previous contents as the caller entered phase 5. The actor and three camera tracker fixtures retained their active flags and IDs.

The four startup object bytes at +0x80 through +0x83 were initially zero in both missions. With four distinct marker bytes, mission 10 preserved all four and mission 11 cleared only the first three. Both checks also ran with the original bytes, using direct replies and the IOP worker. The campaign entered phase 5 with streaming mode 2 and the lookup latch cleared in all eight runs.

In the mission 11 continuation, the phase-6 camera reset returned at 0x2992b8 with the output tracker inactive and its ID −1. After the actor-to-camera copies at 0x2992d0 and 0x2992ec, both source trackers were active with ID 3940, while the output still held −1. The cached gameplay ID remained 360 until the diagnostic called the publisher. Its checks at 0x2139d4–0x2139ec read the output active flag and reject IDs 0 and −1, so this call published −1. The on-foot mode entry at 0x143650 retained those tracker states through the first unsupported geometry routine at 0x1caa20.

A separate run of the camera-update tail used those captured sources. Each source passed its active and ID checks and its resident lookup at 0x1394fc or 0x139534. The copy at 0x1395f4 transferred the second source into the output, making it active with ID 3940. The cached ID stayed −1 until a separate call to the publisher wrote 3940 at 0x2139fc. Direct and IOP delivery agreed. The observation establishes the order of the tracker and cache writes. The first complete on-foot camera event after startup remains unverified.

Starting at the first publication of the startup cell, the replay services the original scheduler's five additional BIG and eight TEG requests before their next ticks. It verifies the exact requested IDs, checksums and slot transitions. Neither replay sets mode 2 manually. Both reach it on scheduler tick 14 in this delivery schedule. Mission 10's startup BIG remains in parser state 6, while mission 11's has reached state 9. Both have a resident startup pointer when the original campaign guard succeeds.

A separate mission 11 diagnostic replayed both actor notifications through 0x101650. Tag 2 wrote the mission position to model +0x6d0. The original stores at 0x196cac, 0x196cb4 and 0x196cbc then set the model translation at +0xa0 through +0xa8. The diagnostic stepped over orientation normalization and the rotation helper at 0x30d960. It restored the camera source vtable 0x3c8d68 captured from the original constructor, replacing a base vtable supplied earlier by the fixture. With those inputs, the on-foot mode entry queried collision geometry at (304496.71875, 728.07709, 82303.13281). It made no calls to 0x1caa20 before reaching the joint matrix load at 0x110b78. That load selected matrix 0 at model +0x2360. All 64 bytes in the supplied model were zero, and the camera output tracker remained inactive with ID −1. Direct and IOP delivery agreed. The first complete on-foot camera event still requires a populated character model.

### Mission 11 first player update

The phase-6 startup stores write cell 3940 to the actor's mirrors at +0xe8 and +0xec and its primary tracker at +0x20. In a bounded phase-7 continuation, the startup routine clears the transition callback at 0x29942c and the completion path registers the frame callback at 0x23d34c. The first replayed frame calls the streaming scheduler, vehicle audio, event registry and registered camera callback before dispatching the context actor's virtual update at 0x29a58c into 0x193508. That update reads the +0xe8 mirror and looks up 3940 at 0x19359c. The lookup returns the resident object with flags 0x33. The three actor IDs remain 3940 through the call to 0x195990. Direct EE and PFS/IOP with retry control agree. The phase-6 pose and phase-7 transition use bounded instruction slices and a supplied actor and camera fixture.

Seven further controls start after the mission decoder. Clearing the resident pointer skips the cell classifier and advances the timeout, while still reaching the movement function at 0x167e78. Exactly 4.0 preserves the latch, and a value above 4.0 runs cleanup and clears the timer. The second cleanup runs only when the latch was set. The classifier uses flag bit 1 when bit 0 is set and checks for the case-sensitive substring `ArtInte` in the cell name when bit 0 is clear. All controls preserve the three actor IDs at movement entry. The cleanup controls supply empty teardown lists and a zeroed metric buffer.

The Mission 11 preload reads the `Mark` cast entry from the startup chunk. A bounded catalog replay verifies the native record insertion, name lookup and separate per-actor runtime allocation. The Mark binding record resolves its high-detail body through `GENERICMALE_BODY_HI`, a 22-joint hierarchy from the local disc. With that original descriptor supplied at the caller boundary, the virtual dispatch at 0x112dcc calls 0x120aa8 and sets the runtime XYZ scale to 150. This verifies the source of the scale consumed by the pose decoder. Automatic descriptor selection remains beyond this trace.

A separate diagnostic loads the original animation archive and deliberately selects a matching 22-track body clip. The native evaluator at 0x11cfd0 computes 22 joint matrices. At 0x118a2c, the original copy moves 1,408 bytes from EE scratch into the actor runtime at +0x2360. Evaluating frame 15 through the original time setter changes all 22 matrices from frame 0, and the runtime bytes match the scratch results at both times. The mission’s own first-clip selection remains open.

In two further Mission 11 controls, the original on-foot camera read all 64 bytes of the evaluated joint 0 at 0x110b78–0x110bac and copied them to the decoder stack. The first rotation row differed between frames 0 and 15. Both had translation (0, 15450, 0), which the decoder divided by the body scale of 150 to obtain (0, 103, 0). Direct and IOP delivery agreed at the call to 0x111b18. These controls use deliberately selected source frames and stop before camera publication.

### Mission 10 startup vehicle request

The phase-5 continuation reaches the original slot-0 initializer for cell 3326. With the model catalog empty, it stops at the model dereference in 0x2e1390 even though the vehicle’s outer and embedded trackers have already received 3326.

A separate bounded diagnostic initializes the original catalog at 0x2dd030 with verified `cars/getaway.car` and `cars/cars.csv` data and supplied allocation backing. The game creates 129 entries. Its name normalizer converts the mission’s `jake` to `JAKE`, and the exact-name lookup at 0x2dcf88 returns entry 126. The native request at 0x2c1ef8 then queues `cars/JAKE.bnt`. The direct and IOP profiles both deliver its 277,872 bytes, pass checksum 0xb19df025 and advance the model slot from state 2 to state 3. The parser at 0x275430 constructs 46 model wrappers and returns a model associated with entry 126. The original completion routine registers the model and advances its streaming slot to state 1. Resuming the bounded phase-5 continuation with the game-normalized name lets its original lookup find that model. The slot-0 initializer reads its catalog pointer and passes it to 0x2c28e8. Both vehicle trackers hold 3326 at that call. The continuation supplies vehicle physics and tracker backing and points the distance query at the initialized camera fixture. The original 0x2c4420 then creates and links the live vehicle instance. The caller stores it at vehicle +0xf0 and returns with the outer and embedded IDs still at 3326. Direct and IOP delivery agree through this boundary.

A further continuation constructs the query object used by the vehicle initializer through the original 0x1c6190 startup routine. The original initializer then returns to the campaign wrapper, which advances mission 10 from phase 5 to phase 6. Both vehicle trackers remain 3326. Direct and IOP delivery agree. This replay uses a controlled terminal asset poll with the verified vehicle model already registered, and executes the original phase-5 initialization that follows it.

The mission 10 phase-6 wrapper passes the context actor, the initialized slot-0 vehicle, the startup position and cell 3326 to 0x196a98. From separately seeded marker values, the original stores at 0x196b5c and 0x196b64 write 3326 to the two actor mirrors. The pose notifications execute before 0x1c1fcc writes 3326 to the primary tracker. Direct and IOP traces agree on the arguments, write order and values. This trace stops after the initial actor tracker update.

A continuation with the original actor probe constructors and spawn rotation reaches the same joint decoder at 0x110b78 during mission 10. The startup record also names Mark. The supplied actor runtime's joint 0 at +0x2360 is still zero, and the actor is still unattached at this boundary. All three actor cell IDs remain 3326. Direct and IOP delivery agree.

### Vehicle camera entry and first lookup

The vehicle camera's mode threshold uses the attached object's dimension. At the controlled boundary of 1000, regular vehicle-camera entry copies the tracker from the vehicle indexed by the actor, even when the attachment pointer refers to a different object. At 1001, the large-vehicle entry returns immediately and preserves the provisional camera ID. The replay tests the threshold with both a stale actor source and a supplied saved camera source. The actual mission 10 vehicle dimension remains outside this control.

On the first update, regular mode looks up the indexed vehicle's current cell, including changes after entry. Large mode instead looks up the preserved camera source. In a separate original name-matched DDBUS control, an invalid tracker permits the pose lookup to recover resident cell 362. A syntactically valid tracker with retired ID 361 skips that pose lookup and its cell lookup returns zero. The first-tick controls stop before camera publication. Qwen4's predicted entry IDs at dimensions 1000 and 1001 matched the native stores.

The named DDBUS tick now runs through the original dispatcher return. With retired 361, the failed movement preserves the 48-byte target, and the unconditional copy at 0x13c8c4 leaves both the base and working IDs at 361. The rendered tracker retains 398. The pose-recovery control instead completes with rendered ID 362. For large mode with retired 361, both moves fail and set the subject flag at +0x64. The working ID remains 361 and rendered ID remains 398. The large resident control reaches collision processing at 0x1cd530. The first regular-mode move touches only the stack tracker.

The full regular-mode tick uses the original 64-bin camera initialization and a supplied table of 34 inactive traffic entries. With resident cell 398, the second move gives both subject trackers ID 398. The two resident checks pass and the tracker copy at 0x1395f4 changes the rendered ID from 362 to 398. The cached gameplay ID stays 362 until the separate original reader stores 398 at 0x2139fc. With retired 361, the moves leave 361 in the subject trackers, the base lookup skips the rendered copy, and the later reader keeps 362. Direct and IOP replays agree.

The streaming scheduler calls the original camera reader again and consumes its return at 0x271308. In the startup fixture, both rendered values lead to the startup cell 361 in group 1. With streaming and gameplay both set to mode 2, the same return selects group 3 for 398 and group 2 for 362 from the disc map. In each active control, the selector changes the selected resident slot priority from −2147483648 to 2147483647 by 0x26fb08. Direct and IOP delivery agree.

Continuing the active scheduler step with rendered cell 398 retires group 2 from slot 1 and clears all 17 resident cell pointers in that group. With preserved rendered cell 362, the same step retires group 94 from slot 6 and clears its 10 pointers. Each branch queues group 1 in the vacated slot, keeps the rendered cell resident and leaves slot 0 reserved. The request reaches state 4 with a pending timer of 100. Both storage profiles confirm this EE request.

The replacement in each slot reads the same 523,952-byte group and passes the original checksum 0x66bdbe6e. The completion callback puts the slot in state 5 and changes the pending group field to −1. The first parser call initializes the slot in state 6. On the next call, the delay-slot store at 0x2702a8 publishes cell 361. Cell 360 is still absent at that boundary. The rendered and cached camera IDs remain at their respective values of 398 and 362.

A full next-frame replay shows that group 1 publishes cells 361 and 360 while the primary pending field still holds −1. The signed guard at 0x271504 allows ranking again. Camera cell 398 leads to a request for group 9 in slot 2, and camera cell 362 leads to group 8 in slot 7. In each case the store at 0x26e174 replaces −1 with the new positive group ID. Subsequent ticks skip ranking while that request is pending and still let group 1 publish all 23 cells in disc order and reach state 9. Both storage profiles withhold the second reply, and finishing group 1 leaves the second request pending.

When the second reply arrives on the next tick, the scheduler polls the original read queue and verifies the group checksum. The callback changes the primary pending ID to −1. The empty queue check lets 0x27118c clear it to zero in the same tick and ranking resumes. With camera cell 398, the selector retires group 57 and requests group 5 in primary slot 4. With camera cell 362, it leaves the primary slots occupied and requests texture archive 17 in secondary slot 4. Both storage profiles end with the third request pending and the arriving primary group at parser state 6.

In a separate direct and IOP replay of those third replies, both loaders verify the disc checksum and leave their slots in state 5. The primary callback marks the primary request complete with −1 at 0x26ded4. The secondary callback marks the secondary request complete at 0x26de9c. When the read queue is empty, the scheduler clears the respective field at 0x27118c or 0x2711dc. The primary parser then moves group 5 into state 6 and publishes cell 423 at 0x2702a8.

Texture archive 17 contains 19 GIM records. The secondary parser at 0x270118 passes the buffer and its 509,040-byte length to 0x275970. Image 3858 reuses its existing registry record and links the new image at buffer offset 0x6510. All 19 image records are linked while the slot is still in state 5. The stores at 0x270178 and 0x27017c then set the slot state to 9 and the word at slot + 0x18 to 1. This isolated replay supplies separate secondary-buffer backing and invokes the original texture-list constructor at 0x2a5b08.

Cell 362 is the only groups.dat entry mapped to texture archive 17. Before cutscene playback, 0x27d2f0 passes nearby VISIMAT candidates to 0x270d40. For a cell absent from the accepted list, the helper reads the matching secondary slot's ID and state. State 9 appends cell 362 at 0x3a47f0 and returns 1. State 5 returns 0. Setting or clearing the word at slot + 0x18 has no effect in either case. Once listed, the cell still returns 1 if the slot goes back to state 5. A candidate at distance 1,000,000 skips the helper. Direct and IOP replays use a controlled VISIMAT record for these checks. The 37 campaign VISIMAT chunks contain 979 records and 3,608 active cell entries, with no entry for cell 362.

A separate saturated-list control supplies 32 accepted entries with 362 first and 361 second. The full-list guard returns −1 before checking for a duplicate. The cutscene prefetch caller reaches 0x271048, which removes 362, shifts 361 to the head and changes the count to 31. The shifted entry is skipped in that pass. The original cutscene-hold transition clears the count at 0x270a68 while leaving 361 in the backing memory. Direct and IOP replays agree. Ghidra also shows the eviction selector reading the accepted entries at 0x270f40 to protect their corresponding texture slots.
