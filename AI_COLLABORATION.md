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
