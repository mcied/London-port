# Decisions

- Use a separate documentation worktree directory for the first commit. Keep the original workspace and nested staging trees intact.
- Block all paths by default. Allow the reviewed handoff files, project descriptor, sanitized engine and game defaults, and source for the three inspection plugins. Review the full tracked tree before every push.
- Keep the disc, extracted members, recovered content, archives, research dumps, staging data, builds, symbols and original configuration local. The local engine defaults include an Android File Server security token. Review and sanitize eligible config before any future share.
- A prospective independent Unreal project should version its authored source, config, descriptors, plugins and authorized content. Exclude generated Binaries, Intermediate, Saved, DerivedDataCache and IDE caches. Review provenance and dependency closure before widening the allowlist.
- Use the existing workspace storage policy for retention and preserve matching symbols. GameFeel and any second project remain separate future decisions.
