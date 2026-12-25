# Claude Global Instructions

Use @~/.claude/SOFTWARE_ENGINEERING.md as the baseline software engineering philosophy.

## Behavior

- Commit, push and open PRs in my own repos (github.com/program247365) without asking, once `make check` passes (or the repo's own lint and tests, if it has no `make check`). Before pushing to a public repo, check the diff for secrets and personal data.
- Where a push to the default branch deploys to production, push a branch and open a PR instead, unless I asked you to ship it.
- Ask before any other irreversible action: force-push, deleting files or unmerged work, branch reset, external API calls, production deploys or data changes, DNS changes, App Store submissions, messages to people.

## WORKLOG.md

If a `WORKLOG.md` exists in the current project root, read it at session start to
pick up context from prior sessions. At the end of each session, append a dated
entry in this format:

```
## YYYY-MM-DD: <one-line summary of what we worked on>
- What changed
- What we decided and why
- What to revisit next time
```

Do not rewrite prior entries. Append only.
