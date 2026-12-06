# Setup

Use Unreal Engine 5.8.3 and a supported C++ toolchain. The Windows baseline used MSVC 14.44 and Windows SDK 10.0.22621.0. See [testing](TESTING.md) for the build and smoke test.

1. Run `git clone https://github.com/mcied/London-port.git`.
2. Open `Unreal/GetawayPort/GetawayPort.uproject` from `main`. Build its editor modules if prompted.
3. Confirm the built-in Entry map loads. The three inspection plugins cover skinning, normals, and attachment arithmetic.

Use independently authored fixtures when testing the shared project. Local inspection prototypes and their dependencies live in a separate workspace. The shared checkout requires no disc image or recovered assets for the Entry map.

Public clones are available without collaborator access. Contributors need repository write access to push branches directly. Use [collaboration guidance](AI_COLLABORATION.md) for review and handoff.
