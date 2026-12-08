# Each script records its own event, and only from the copy the session loaded

Status: accepted

Supersedes ADR-0001.

Each of interphase's recording scripts, the guard, the record check, the render, the spec check and the items check, appends its own event to the metrics store as it exits, with its own exit code and the counts of the findings it printed, through one shared recording module; the hook records only what no script sees, a read-back answer and the dispatch of interphase's own agents. A script records only when the INTERPHASE_PLUGIN_ROOT variable, which interphase's SessionStart hook writes into the session's environment file, names the plugin folder the script runs from, so the test suite run from a checkout or a worktree never writes into the owner's store.

## Considered options

- Keep the hook reading Bash commands and teach its parser more command shapes. Rejected: the hook sees one exit status per command, so it cannot know one script's exit when another command follows it or shares the command.
- Let a script record whenever a Claude Code session id is set. Rejected: every test suite run inside a session would write runs into the owner's store.

## Consequences

A session started before this change records no script events until its next session start, compaction or clear, and a session that loads interphase from a checkout with --plugin-dir records that checkout's test runs.
