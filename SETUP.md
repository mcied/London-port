# Setup

The collaboration remote is [mcied/London-port](https://github.com/mcied/London-port). Keep repository visibility Private. The handoff branch adds documentation and the reviewed Unreal inspection snapshot to the existing README baseline.

For a clean documentation clone, run `git clone https://github.com/mcied/London-port.git` using your GitHub credentials through Git Credential Manager or another configured helper. To review the initial handoff before it merges, add `--branch docs/project-handoff` to the clone command. Confirm a clean working tree, inspect `git ls-tree -r --name-only HEAD`, and run `git lfs ls-files`. The editor build and launch checks are documented separately in TESTING.md.

The repository owner can invite the second developer from Settings → Collaborators → Add people once they have the correct GitHub username. Give the developer the least access needed, then verify access after they accept. Do not share credentials.

Git 2.56.0 and Git LFS 3.8.1 were available during setup. LFS attributes are predeclared for common Unreal binaries. The documentation baseline has zero LFS objects. GitHub documents a 10 GiB included LFS allowance for Free and Pro and 250 GiB for Team and Enterprise Cloud, with separate bandwidth and storage allowances. Versions and collaborator downloads affect usage. Verify the owner's plan, existing usage and budget before adding eligible binaries. [GitHub LFS billing](https://docs.github.com/en/billing/concepts/product-billing/git-lfs)

For local inspection, open the existing workspace's `Unreal/GetawayPort/GetawayPort.uproject` in Unreal Engine 5.8.3. Use a supported Unreal C++ toolchain when rebuilding editor plugins. The private repository is separate from the original local workspace and its prototypes.

## Open the shared Unreal project

From the repository, check out `docs/project-handoff` while PR #1 is open. Open `Unreal/GetawayPort/GetawayPort.uproject` with Unreal Engine 5.8.3 and a C++ toolchain supported by that engine. The project opens the engine's Entry map. It includes the three authored inspection plugins for skinning, normals and attachment arithmetic. Build the editor modules if prompted.

Use new, independently authored fixtures to exercise these modules. The checkout contains no recovered models, textures, audio, animations or maps. Local inspection and prototype paths in the architecture notes refer to the original workspace. The shared defaults disable Android File Server and use an engine map so they have no dependency on those local assets.
