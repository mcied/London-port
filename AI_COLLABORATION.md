# Collaboration

Work from main using feature/*, fix/* or docs/* branches. Check relevant issues and open pull requests at the start of each session. An issue should name an owner, objective, anticipated files, dependencies, acceptance criteria and current status. Coordinate an exclusive owner for a map or Blueprint before changing it.

Open a pull request with the problem, resulting behavior, changed files, verification and compatibility limits. Ask the other developer to review before merging. Use GitHub protection or a ruleset for main if the owner plan supports it. Do not rewrite shared history or automatically resolve overlapping binary changes. GitHub issues and review comments are the shared record. Agents have no assumed live synchronization.

## End-of-session handoff

Put this in the issue or pull request before handing work back:

- Owner and branch
- Last pushed commit
- Completed work and files changed
- Test commands, results and known failures
- Remaining work and first concrete next action

Use WORK_STATUS.md for cross-task checkpoints. Keep branch-specific details in the corresponding issue or pull request so both agents see the same record.

## Long-running parallel work

Give each work session a milestone with a visible result and a stopping condition. The coordinator checks the current PRs and chooses independent tasks, assigns file ownership, and integrates validated changes. When several agents are available, give each one a bounded deliverable and reuse the slot for the next ready task when it finishes.

For the current movement milestone, one agent can implement an authored Unreal fixture, another can write its independent telemetry check, and a third can review the evidence and handoff. The coordinator owns the test runner, local editor launches and Git integration. Use a separate branch or worktree for each writing chat. Keep Unreal builds and other jobs that write shared outputs under one owner per machine. Independent reads and offline verification can run alongside a build.

Jason's original-runtime capture has its own branch and runs on his PC. Share the observed readings, repeat steps and limitations in the capture PR. Keep the disc, BIOS, executable, save states and raw memory dumps local. Save the last verified commit and independent check results after each milestone so a later chat can resume from GitHub.
