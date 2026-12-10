---
name: repo-report
description: Use when Kevin runs /repo-report or asks for a review, audit or status report across all the git repos on a machine: what is unpushed, uncommitted, failing, stale or left unfinished in past agent sessions, written up as one HTML page.
---

# repo-report — one page on the state of every repo

Two scripts do the work. `collect.py` gathers every fact and decides each
repo's state by rule. `render.py` fills `template.html`. Your part is the
short notes file in between: the things a script can't judge.

The review is read-only apart from `git fetch`. Never commit, push, pull,
stash, prune or delete as part of it. The report recommends; Kevin decides.

## 1. Collect

```
scripts/collect.py [--skip TEXT]... DIR...
```

Pass every directory that holds Kevin's repos (look, don't ask): the code
folders under the home directory, plus any repo that lives outside them,
such as a dotfiles checkout. A directory that is itself a repo works. Unless
Kevin names the directories, scan them all, and list what was scanned under
Limits in the reply. It fetches
every remote, asks GitHub through `gh`, reads TODO and WORKLOG files and the
newest Claude sessions per project, writes a facts file, and prints a digest.

- **Before running, check memory and rules for projects whose data must not
  be read into a session.** Pass each as `--skip name`: its transcripts,
  `WORKLOG.md` and TODO file stay unread and it is reported from git state
  alone. Do not open those files yourself either.
- `--no-fetch` and `--no-gh` are for working offline or when Kevin asks for no
  network. The report's footer says so by itself.
- Do not rerun git, `gh` or transcript reads by hand to double-check the
  digest. If a fact looks wrong, fix the script.

What the script decides, so you don't:

| State | Rule |
|---|---|
| red | Work only on this disk (no remote, remote gone, commits the remote lacks, modified files), a workflow failing on every recent run, a diverged branch, or a tracked `.env` |
| amber | Any other fact: behind the remote, untracked paths, stashes, open PRs, merged branches, a second checkout that is behind |
| green | None of the above |

It also sets the filter tags (`disk`, `ci`, `branches`), groups checkouts that
share a remote into one repository, and writes each fact as a sentence.

## 2. Write the notes file

Read the digest once and write a JSON file. Every key is optional; leave out
what you have nothing to say about.

```json
{
  "lede": "Two or three sentences: overall state and the number that matters most.",
  "priorities": [
    {"title": "repo: the action, as an imperative.", "body": "The evidence.", "tag": "disk"}
  ],
  "repos": {
    "repo-name": {"state": "red", "notes": ["One loose end, with its date."]}
  },
  "across": [{"title": "Pattern", "body": "What it is, where, and the cheapest fix."}],
  "footer": "What else was not read or not confirmed."
}
```

- **priorities:** five to eight, ordered by what is lost if the disk dies, then
  by what blocks a release, then by age. `tag` is `disk`, `ci`, `branches` or
  absent. Without this key the script lists the red repos.
- **repos.notes:** only what the digest's `session`, `worklog` and `todo`
  lines add beyond the facts. Look for sessions that ended on an unanswered
  question, were interrupted, shipped something never seen working, or listed
  their own loose ends. A note on a green repo makes it amber.
- **repos.state:** override only when the rule misses something a human would
  not, such as a blocked release. Do not downgrade a red.
- **across:** patterns over several repos. The merged-branches card is added
  for you.
- A session's claim is as old as the session. If the digest's facts contradict
  it (the branch is merged, the commit is pushed), drop it. If you can't tell,
  keep it and say when it was written.
- Use `backticks` for code. Full sentences, each with its evidence (counts,
  dates, names). No emojis.
- Do not restate facts, counts or tags in notes: the script owns those.

## 3. Render

```
scripts/render.py FACTS.json NOTES.json -o repo-report-YYYY-MM-DD.html
```

Write it to the directory the session started in unless Kevin names another
place, then open it. The script computes the four numbers at the top from the
same tags the filters use, so they always agree. It refuses notes for a repo
it did not scan.

Never edit the output or `template.html` by hand: the template is what makes
one report comparable with the last. The report holds private project
details, so do not publish it or send it to any service.

## 4. Reply

1. The path to the report.
2. "Do first": the priorities, one line each.
3. A table with one row per repo: name, state, what is outstanding.
4. Patterns across repos.
5. Limits: what was skipped, not fetched, or not confirmed.
