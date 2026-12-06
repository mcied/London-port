# The Getaway PS2 wall approach

## Debugger rerun

Jason ran four more approaches on the same disc and PCSX2 build. The original slot 1 checkpoint was loaded at startup and reloaded three times. The first captured game frame of each pass was 11007, and the player XYZ at that frame matched across all four passes. The Xbox analog trajectories and the delay before moving differed. The trace uses read-only guest memory and register observations at PCSX2 debugger hooks with cheats and patches still disabled. Debugger overhead can affect host pacing.

The [debugger CSV](jason-wall-approach-debugger-v1.csv) includes 12 consecutive game frames around the first forward-axis sweep correction in each pass. Step zero is the first frame with a corrected Z endpoint, tracker word `+0x50 = 1`, and tracker word `+0x58 = 2` while the sampled left-stick Y is zero (full forward). On the preceding frame in every pass, sweep output Z equaled requested Z and those words were zero. The raw and effective game delta at the loop boundary was about 0.0333333 seconds throughout the listed windows. The actor and component both stayed in cell 5306 in those windows.

| Pass | First full-forward game frame | First sweep correction frame | Requested Z | Sweep output Z | Last full-forward game frame |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 11586 | 11614 | -209883.125 | -209867.78125 | 11656 |
| 2 | 11027 | 11054 | -209871.703125 | -209865.578125 | 11101 |
| 3 | 11026 | 11055 | -209864.6875 | -209863.703125 | 11092 |
| 4 | 11026 | 11053 | -209872.640625 | -209865.1875 | 11094 |

All four show correction while the pad still requests full forward. The return register `v0` was zero at the monitored sweep return in all 48 listed frames, including uncorrected frames. The outer tracker movement return was one throughout the same windows. The corrected endpoint and two output words distinguish those frames in this trace. The exact geometry object, surface normal and lower-level hit return are unavailable.

### Debugger sampling points

- At guest PC `0x29A128`, read the game frame counter at `0x3ADF38`, raw and effective deltas at `0x3741FC` and `0x374200`, and the player pointer from the context at `[0x3AAE48] + 0x10`. Player XYZ comes from actor `+0x330`. Component XYZ and cell come from `+0x10` and `+0x20` of the tracker pointed to by actor `+0x288`. The after columns are samples at the next game-loop boundary.
- At `0x2A365C`, read the 18-byte game pad packet at `sp + 2` for the active pad object. Left X and Y are byte indices 4 and 5. The CSV lists the guest game frame and the separate emulator VBlank count at the frame boundary.
- At `0x1C4880`, match the sweep to the player tracker by its output argument (`a3 = tracker + 0x40`). Sample start XYZ from `a0` and requested displacement from `a1`. Requested endpoint equals start plus displacement. At the paired return to `0x1C2750`, read output XYZ from `sp + 0x10`, `v0`, and tracker words `+0x50` and `+0x58`. Read the player tracker movement return at `0x1684D4`. The pass ID distinguishes game frame counters reused after reload.
- For a fresh rerun, use the checkpoint procedure below, start debugger logging at the idle stance, and hold the physical stick straight forward through contact for about one second. Reload the checkpoint and repeat. Compare the pad packets before treating the positions as frame-for-frame repeatable.

## Original video-only session

Jason recorded three on-foot approaches on December 6, 2026. In each pass, the player closed the gap to the same wall panel, then settled facing it at the base of the wall. The footage shows no visible passage through the wall. An exact contact frame and the collision routine's return are unavailable.

## Run setup

| Setting | Observed value |
| --- | --- |
| Disc | North America, NTSC-U/C, SCUS-97133, disc version 1.00 |
| Boot executable | `SCUS_971.33`, SHA-256 `edd1a6b6472edca3b481eb17683ecf81aaac29c7248ab3b91b24389392e46afb` |
| Emulator | PCSX2 v2.8.2 for Linux, game CRC `E21404E2` |
| Timing | NTSC 59.94, nominal speed 100%, EE cycle rate 0 and cycle skip 0, MTVU off, VSync off, host refresh sync off, skip duplicate frames off. The status bar showed approximately 30 FPS and 60 VPS during the on-foot segment. |
| Display capture | Vulkan at native 1× (640 × 448 reported). Silent 1160 × 808 emulator-window recording requested at 60000/1001 samples per second. Video timestamps are relative to recording start. |
| Guest configuration | PCSX2 cheats, compatibility patches, widescreen patches, no-interlacing patches and game fixes disabled. No debugger writes, memory edits or in-game unlock code used for the recording. |
| Input | Xbox Series Controller on emulated controller port 1. The operator used forward movement by hand. |

## Repeat the run

1. Boot the North American disc with the settings above. Use a North American memory-card save that exposes **08 · A Touch of Class** in **Load Game**. Choose the entry by its title. The recording used the mission, with Free Roaming unused.
2. Let the opening scene finish. At the starting forecourt, get on foot and find the gray building façade. With the wall ahead, the wide blue-gray garage door is on the left and a brown entrance beside glazing is on the right. Aim for the plain panel between them, behind the low curb and narrow light-colored strip.
3. Stand a few steps out on the rectangular paving, just left of the straight seam leading toward the curb near the brown door. Face into the plain panel with the camera behind the actor. The companion is visible to the left in the recorded starting view. Capture an idle moment before moving.
4. Save an emulator checkpoint at that stance. Move straight forward until the character reaches the wall, then hold forward briefly before releasing. Keep recording through the first stationary frames.
5. Reload the same checkpoint and repeat with the same intended input. PCSX2 logged one save to slot 1 before attempt 1 and two loads from that slot between attempts. The recreated setup can use a new local checkpoint. Exact cross-machine starting coordinates and pad samples are unavailable.

## Observations

| Attempt | Approach visible by | Wall arrival and settling window | Stationary by | Visible differences |
| --- | --- | --- | --- | --- |
| 1 | 03:09.673 | 03:10.607–03:10.707 | 03:10.707 | The forward stride transitions to a square stance near the base of the panel. The companion arrives from screen left afterward. |
| 2 | 03:17.264 | 03:18.248–03:18.382 | 03:18.382 | The running pose persists slightly farther into the visible transition. The player ends upright at the same panel. |
| 3 | 03:24.087 | 03:25.038–03:25.155 | 03:25.155 | After the second checkpoint reload, the actor again reaches the base of the panel and settles. The companion later obscures part of the lower body. |

The arrival windows bracket a visible change from forward motion to the stance at the wall. Camera follow and animation continue across these windows. The low curb and the façade are both visible at the endpoint. The video cannot assign the stop to either collision surface or distinguish a blocked movement command from the exact time of stick release. The three starts match the checkpoint and visible landmarks. Input timing and small differences in the final world positions remain unmeasured.

The [CSV](jason-wall-approach-v1.csv) contains 12 consecutive decoded capture samples around each arrival. `capture_frame_index` is the zero-based index in FFprobe's decoded video frame list. `capture_pts_seconds` is its presentation timestamp and `capture_interval_ms` is the difference from the preceding listed sample in that attempt. Repeated game images can appear in adjacent PC capture samples.

## Capture boundary

Emulated frame ID, controller samples and hold duration, guest frame delta, actor XYZ before and after movement, collision-component XYZ before and after movement, collision geometry or hit result, and cell publication are unavailable. No debugger trace was recorded for this session. The capture ends at 03:35.582 with the player and companion still by the wall. No fourth approach is visible before the recording stops.

The retained local evidence is the 3:35.582 emulator-window video of the December 6 session, the emulator log and the slot 1 checkpoint. The first frame sequence starts about 3:09 into that video. This report and its CSV are the shareable observations.
