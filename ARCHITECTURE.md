# Architecture

The project descriptor and defaults are in `Unreal/GetawayPort/GetawayPort.uproject` and `Unreal/GetawayPort/Config/`. The descriptor enables Python Script Plugin, Editor Scripting Utilities, Geometry Scripting and Chaos Vehicles. Main-project native code lives in plugins. The generated targets in Intermediate are not source.

| Local workspace path | Observed role |
| --- | --- |
| `Unreal/GetawayPort/Plugins/GetawaySourceSkin/Source/GetawaySourceSkin/` | Blueprint-facing skin inspection library and skin arithmetic |
| `Unreal/GetawayPort/Plugins/GetawaySourceNormals/Source/GetawaySourceNormals/` | Normal processing library and arithmetic |
| `Unreal/GetawayPort/Plugins/GetawaySourceAttachments/Source/GetawaySourceAttachments/` | Attachment inspection library, transforms and inverse arithmetic |
| `Unreal/GetawayPort/Content/ThirdPerson/Blueprints/` | Template character, controller and game mode |
| `Unreal/GetawayPort/Content/VehicleTemplate/Blueprints/` | Template Chaos vehicle pawn, controller and game mode |
| `Unreal/GetawayPort/Content/Vehicles/SportsCar/ABP_SportsCar.uasset` | Vehicle animation Blueprint |
| `Unreal/GetawayPort/Content/Recovered/Prototype/StreetInteraction/BP_StreetVehicleInteraction.uasset` | Existing interaction prototype asset |
| `Unreal/GetawayPort/Content/Maps/` | Inspection and prototype levels |
| `Unreal/GetawayPort/Content/Python/` | Editor import, prototype construction and verification scripts |
| `Unreal/GetawayPort/Content/SourceData/` | Resource and vehicle parameter reference tables |
| `.staging/SourceOrdinaryRootReleaseCandidate/Plugins/` | Candidate-specific SourceControl, SourceControlBridge and SourcePhaseV2 plugin source alongside inspection plugins |
| `research/status.json`, `research/NEXT_STEPS.md` | Research verification history and handoff notes |

Asset names and stored results establish broad roles. Internal Blueprint graphs and full dependency closure were not inspected during this setup. Candidate code may differ from the main editor project.

For an original Unreal project, the proposed GameFeel seam is an opt-in observer at input sampling, movement updates, vehicle physics steps, collision events, camera updates and animation transitions. Use synchronized monotonic timestamps, frame and substep IDs, explicit units, and a versioned capture schema. Record gameplay events where an implementation exists. No GameFeel dependency or format is currently verified. Reusable modules can stay independent of game-specific maps, art, narrative and tuning tables.

## Shared checkout

The shared descriptor explicitly enables the three inspection plugins. Their C++ source is preserved from the main local project. The editor starts on the installed engine's Entry map. Candidate-only modules and recovered content are available only in the original local workspace, so the shared branch is suitable for working on the inspection libraries with independent test content.
