# Development status

| Area | Evidence and limits |
| --- | --- |
| Locomotion and rotation | Stored tests cover template movement, grounded collision and authored street locomotion/camera probes. The staged and main project variants differ. Complete running and sprinting parity is unverified. |
| Animation | Inspection maps and pose, clock and skin tests exist. A complete runtime animation system is unverified. |
| Interaction and driving | Stored tests cover prototype driving, acceleration, stopping, handbrake, camera toggle and route drive/exit/walk. Suspension and wheel experiments exist. Tire behavior, damage and complete handling parity are unverified. |
| Combat, health and AI | No complete aiming, shooting, cover, health, enemy AI, pedestrian or traffic system was verified. |
| World and collision | Partial street geometry and collision probes exist. The latest PS2 held trace skips horizontal collision because the actor-manager fixture has empty slots. It provides no populated-scene collision result. |
| Missions, interiors, streaming, cutscenes and saves | Research includes cutscene data. No complete runtime mission, interior, streaming, cutscene or save workflow was verified. |
| Audio | Converted audio and bounded engine and footstep previews exist. Complete runtime music and audio behavior are unverified. |
| Platforms | Local Windows prototype builds and matching symbols are retained. No fresh clean-clone Unreal build or macOS validation was performed. |

Controls, difficulty and tactical AI were requested as future design topics. For an original project, Enhanced Input mapping contexts can separate controller and keyboard/mouse profiles from difficulty. Input settings can own sensitivity, dead zones and remapping. AI Perception and EQS can support line-of-sight, last-known position and cover tests. Difficulty can tune behaviors through configuration. These are proposals only.
