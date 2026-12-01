# Setup

The collaboration remote is [mcied/London-port](https://github.com/mcied/London-port). Keep repository visibility Private. The handoff branch adds documentation and Git policy files to the existing README baseline.

For a clean documentation clone, run `git clone https://github.com/mcied/London-port.git` using your GitHub credentials through Git Credential Manager or another configured helper. To review the initial handoff before it merges, add `--branch docs/project-handoff` to the clone command. Confirm a clean working tree, inspect `git ls-tree -r --name-only HEAD`, and run `git lfs ls-files`. This verifies the documentation only.

The repository owner can invite the second developer from Settings → Collaborators → Add people once they have the correct GitHub username. Give the developer the least access needed, then verify access after they accept. Do not share credentials.

Git 2.56.0 and Git LFS 3.8.1 were available during setup. LFS attributes are predeclared for common Unreal binaries. The documentation baseline has zero LFS objects. GitHub documents a 10 GiB included LFS allowance for Free and Pro and 250 GiB for Team and Enterprise Cloud, with separate bandwidth and storage allowances. Versions and collaborator downloads affect usage. Verify the owner's plan, existing usage and budget before adding eligible binaries. [GitHub LFS billing](https://docs.github.com/en/billing/concepts/product-billing/git-lfs)

For local inspection, open the existing workspace's `Unreal/GetawayPort/GetawayPort.uproject` in Unreal Engine 5.8.3. Use a supported Unreal C++ toolchain when rebuilding editor plugins. The present workspace and documentation clone are separate. No provisioning recipe for a clean Unreal clone has been verified.
