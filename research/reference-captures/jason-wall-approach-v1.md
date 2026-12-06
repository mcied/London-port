# The Getaway PS2 wall approach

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
