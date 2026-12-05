# The Getaway PS2 research and Unreal workspace

The existing workspace is a recovered-content inspection project with authored Unreal prototypes and separate PS2 behavior research. The main project is `Unreal/GetawayPort/GetawayPort.uproject`. Local Unreal is **5.8.3**, changelist 58210709, branch `++UE5+Release-5.8`. The descriptor associates with 5.8. Engine source modifications were not established by this inventory.

The main project contains 17,606 asset packages and 193 maps, approximately 2.40 GiB combined. It indexes recovered street geometry, textures, character animation and audio. It also contains Unreal template assets and experimental Blueprints. The configured startup map is `/Game/Maps/MarkVehicleSourceAudioPreview`; the older project README describes an earlier startup map.

The shared snapshot contains an Unreal project descriptor, sanitized defaults and three authored inspection plugins. It opens an engine map. References to recovered content and staged candidates describe the existing local workspace. See [setup](SETUP.md), [architecture](ARCHITECTURE.md), [development status](DEVELOPMENT_STATUS.md), [decisions](DECISIONS.md), [testing](TESTING.md) and [collaboration](AI_COLLABORATION.md).

Suggested first issues are to review the provenance and sharing scope for eligible files, inventory Blueprint dependencies in the existing local editor, and record a reproducibility baseline for the existing prototypes. GameFeel remains a proposal. No Black Monday work is part of this handoff.
