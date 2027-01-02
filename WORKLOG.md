# WORKLOG

## 2026-07-29: qmd/search review — fixed staleness + recency, added daily sync, 10x'd --deep

- What changed
  - search repo: stale-index auto-update now stats the bear-sync manifest
    (the old index-sqlite mtime signal could never fire); doctor 1.50s → 0.03s.
  - bear-sync stamps mirror file mtimes with note modified times; parseQmd
    stats them, so qmd hits finally participate in recency decay. Backfilled
    with one full resync (6,279 notes).
  - tools/qmd/install.sh installs com.kevin.qmd-sync: launchd daily 5:00 AM
    `search update qmd` (runs on wake if asleep), log ~/Library/Logs/qmd-sync.log.
  - qmd context summary attached to the bear collection (and in installer).
  - --deep: forced QMD_LLAMA_GPU=metal (auto-detect falls back to CPU on
    Apple Silicon, 2.5-4x slower) + --no-rerank (fuse() re-ranks across
    sources anyway; only 5/20 hits differed). 27-58s → ~2-4s cached,
    5-30s once per novel query (expansion, cached forever).
  - Metal forced in three contexts: search adapter env, launchd plist,
    zsh/config.zsh export. Full system documented in
    ~/.kevin/code/search/docs/architecture.md.
- What we decided and why
  - Rejected a vsearch middle tier (8.3s vs 11s full query — model load
    dominates, not worth a third mode) and the qmd MCP daemon (CLI never
    routes through it; it only serves MCP clients).
  - Kept the >7d search-time auto-update gate as backstop behind the
    launchd agent; doctor reports true sync age. Three freshness layers.
- What to revisit next time
  - Headless 5 AM run de-risked: kickstarted the agent with Bear quit —
    bearcli read the DB fine, embed ran, exit 0. Log worth one glance after
    the first real unattended run anyway.
  - Consider filing the Apple Silicon GPU auto-detect fallback upstream
    (tobi/qmd) — QMD_LLAMA_GPU=metal shouldn't be necessary.
  - Plan checklist lives in Bear: "QMD for Bear Notes" note (all items done).

## 2026-07-29: search install.sh stoa failure — bun compile naming bug

- What changed
  - stoa-mono 932ba9f: build.ts used `compile: true, naming: "stoa"`, but
    Bun.build ignores `naming` for compiled executables (bun 1.3.x names
    them after the entrypoint → dist/src). Fixed with
    `compile: { outfile: "stoa" }`. Pushed.
  - Fast-forwarded this machine's search checkout
    (~/.kevin/personal-code/search) to 4d90f57; installer now builds
    search 0.3.0 with all nine sources ok per `search doctor`.
- What we decided and why
  - Root cause was in stoa-mono, not install.sh — the installer's
    `cp dist/stoa` was correct; fixing the copy path would have papered
    over the misnamed binary. build.ts also hardcodes its
    "Built dist/stoa" log line, which is why the build "succeeded".
- What to revisit next time
  - `search doctor` here flags bear sync never ran — run
    `search update qmd` once on this machine.
  - Work machine still needs a dot run to pick up both fixes; verify
    `search doctor` there (first real test of parsePi).

## 2026-08-02: Email triage via spark CLI — inbox/trash analysis and deletion report

- Dumped unified inbox (4,175) and recent trash (1,000) with `spark emails`; aggregated senders in scratchpad
- Found <k@kbr.sh> mirrors <kridgway@gmail.com> — 3,477 of 4,175 inbox msgs are the mirror backlog; 1,800 msgs are from 197 senders Kevin already routinely deletes
- Wrote triage report (scratchpad/email-triage-report.md) with Spark search strings per delete bucket; all accounts read-only so no actions taken
- Revisit: grant Spark triage access for agent-driven cleanup; fix kridgway→<k@kbr.sh> duplication at the source

## 2026-08-04: search rule updated for reminders source, doctor upgrades, web UI

- What changed
  - agents/claude/rules/search.md now covers: reminders source (open todos
    only, `--completed` opts in; same Full Disk Access grant as imessage),
    `reminders` in the `--source` list, `--list`, streaming picker with
    session-resume on enter, doctor's FDA probes + stale-binary rebuild,
    and a one-liner on the web PWA (`make serve`, port 3847;
    `make install-launchdaemon` for the login server — renamed mid-session
    from install-agent).
  - Verified every claim against search 0.5.0 (`--source imessage,reminders`
    works despite the help text) and GREEN-tested with a fresh-agent
    retrieval quiz on the updated file.
  - Fixed the upstream stale help too: cli.ts USAGE `--source` list now
    derives from DEFAULT_CONFIG.sources (search repo 4f9feea, not pushed).
  - After Kevin added `search sources`, the rule delegates the source
    roster to `search sources --json` instead of hardcoding 11 names —
    same single-source-of-truth fix as cli.ts.
- What we decided and why
  - Kept the web UI to one line marked "for Kevin's use, not agents" —
    the rule loads into every session, so lines cost permanent context.
  - Rule keeps source *concepts* in prose (quirks like `--completed`,
    session-source semantics) but not the name list, which changes with
    every new source and goes stale.
- What to revisit next time
  - Push search repo 4f9feea (and Kevin's sources/Makefile work) when ready.

## 2026-08-10: OOO meeting catch-up — meeting summaries into a Bear note

- Confirmed OOO window Jul 30–Aug 9 (last recording + last commit Jul 29; back Aug 10).
- Found NO meeting recordings exist for that window (own capture off, no teammate
  captures visible; the recorder's own Aug 6 brief confirms the transcription gap).
- Reconstructed gists from daily personal brief emails (Spark IDs 5122–5192) and
  calendar recaps; wrote Bear note 71297200-58CD-4D11-ACEC-A51758B5A596
  ("OOO Catch-up: Jul 30 – Aug 9, 2026", the work `_today` tag).
- Learned: the meeting recorder's MCP `list meetings` only returns own captures; meeting URLs are
  on its web app under /meetings/<id>; brief emails wrap all links in SendGrid trackers
  (underlying URLs unrecoverable without following redirects).

## 2026-08-11: Tweet notes enrichment run (/notes-organize-tweets)

- Enriched 22 Bear tweet notes: 18 fresh saves got structured bodies (12 tweet-text,
  6 link-only), 18 images (7 embedded photos + 11 Playwright tweet-card screenshots),
  18 inbox tags; 12 notes got topical tags from the existing taxonomy.
- 4 thread-check notes (shadcn, lucasmeijer, jamonholmgren, kappaemme1926) stamped
  thread:auth-needed — no X cookies at ~/.config/notes-organize-tweets/x-cookies.json.
  Run refresh-x-cookies.sh then re-run the workflow to backfill threads.
- System Python lacks playwright; ran x-screenshot-fetcher.py via
  `uv run --with playwright` and installed the Chromium headless shell
  (~/Library/Caches/ms-playwright). Consider baking uv invocation into the workflow.

## 2026-08-11: iCloud conflict cleanup + sync guard for /notes-organize-tweets

- Today's run collided with iCloud sync: the 4 thread-check notes had already been
  thread-enriched on the other machine, but that version hadn't synced down. Local
  auth-needed stamps + late-arriving cloud versions made CloudKit duplicate all 4
  (red fork icon in Bear). Kept the enriched "(thread: N tweets)" copies, trashed
  the 4 stale originals (tags/attachments were identical across each pair).
- bearcli has no sync command (verified: app subgroup is only open/get-selection),
  so added Step 0 to commands/notes-organize-tweets.md: ensure Bear is running
  (open -g -a Bear) and wait 60s cold / 15s warm before the audit.
- Uncommitted: notes-organize-tweets.md edit + earlier WORKLOG entries.

## 2026-08-11: Cleared persistent Bear conflict icons by recreating notes

- Bear's fork icon is driven by ZSFNOTE.ZCONFLICTUNIQUEIDENTIFIER, stamped on the
  conflict-created copy; bearcli trash/overwrite never clears it (verified in DB).
  Bear's FAQ says deleting one version or editing the note resolves it — that logic
  evidently lives in Bear's UI layer, and CLI writes bypass it.
- Fix: recreated all 6 flagged notes (4 tweet threads + Learn Voice + Learn Piano)
  under fresh IDs via bearcli (content + attachments + tags verified identical),
  trashed the flagged originals. DB now has zero conflict stamps.
- Caveat: recreated notes have new IDs and today's created date; wiki links are
  title-based so they survive.

## 2026-08-11: Baked sync/conflict knowledge into bear-notes skill + tweet workflow

- bear-notes SKILL.md: new "iCloud Sync Conflicts" section — conflict-stamp mechanics
  (ZCONFLICTUNIQUEIDENTIFIER), why bearcli can't clear it, read-only detection query,
  recreate-under-fresh-ID recipe, double-save vs conflict discriminator, prevention.
  Softened the "no sync" bullet that implied sync couldn't bite.
- notes-organize-tweets.md: Step 0 now points at the skill section; pre-check gained a
  duplicate guard (groups notes by tweet status id, excludes pairs from the run); Step A3
  now invokes the screenshot fetcher via `uv run --with playwright`; added a post-run
  read-only conflict check before the final report.
- Validation run of the new pre-check surfaced 6 pre-existing DUPLICATE pairs (12 notes)
  — double-saves (created days apart, no conflict stamps), not sync conflicts: shadcn,
  Dan Koe, Machina, Dwarkesh, Thariq, Jerry Liu. Two copies (Thariq 045E9892, Jerry Liu
  3D4D3DD9) have a leading-blank-line bug → empty Bear titles. Pending user decision on
  dedupe.

## 2026-08-11: Deduped 6 double-save tweet note pairs

- Kept the richer/intact copy per pair (shadcn 48187426, Dan Koe 1950EEB2, Machina
  13FF51C0, Dwarkesh DB48F2F2, Thariq 9B937759, Jerry Liu 76CB9816), merged missing
  topical tags into keepers, trashed the 6 others. Guarded against losing My-note
  blocks; only diff found was a redundant parent-tag line (Dwarkesh).
- Post-dedupe audit: zero duplicate pairs. 4 brand-new saves (businessbarista,
  unslothai, shannholmberg, aakashgupta) + 12 thread_checks await the next
  /notes-organize-tweets run (thread backfill still blocked on X cookies).

## 2026-08-18: Herdr setup — integrations, skill, and dotfiles adoption

- Read <https://herdr.dev/agent-guide.md>; Herdr 0.8.0 was already installed (Homebrew, Brewfile) and this session runs inside a Herdr pane (HERDR_ENV=1), so setup was verification + gap-filling.
- Installed integrations for claude/codex/pi (`herdr integration install <agent>`) — adds native session restore; state detection stays screen-based. The claude installer wrote a SessionStart hook through the settings.json symlink, so agents/claude/home/settings.json is modified in the repo.
- Installed the herdr skill via `npx skills add herdrdev/herdr --skill herdr -g`. The CLI's relative symlink broke through the ~/.claude/skills dotfiles symlink; repointed it absolute to ~/.agents/skills/herdr. Saved as a memory (skills-cli-relative-symlink).
- Added herdr/ (config.toml + install.sh): symlinks only config.toml into ~/.config/herdr (runtime state stays machine-local), then runs the integration installs idempotently and reloads the server config. Uses install.sh so script/install auto-discovers it; the install.zsh files (starship, mise, warp) are the older manually-run generation. Needed because the committed SessionStart hook references ~/.claude/hooks/herdr-agent-state.sh, which only the integration install creates on a fresh machine.
- The adopt step caught live-config drift (agent_panel_sort = "spaces" appeared after the initial copy) — reconciled. ~/.config/herdr/config.toml.pre-dotfiles is a redundant backup, safe to delete.
- Revisit: commit Brewfile, settings.json, skills/herdr symlink, and herdr/ together; decide whether other machines want the same integrations.

## 2026-08-18: Adopted QuickMD as the live markdown viewer for agent-written files

- Added `b451c/quickmd` tap + cask to Brewfile, installed it (needed new `brew trust`), and verified live reload against appends, wipes, and atomic temp-file renames.
- Wrote `agents/claude/home/skills/quickmd/SKILL.md` via the writing-skills TDD loop: baseline agent misread "watch the markdown file" as a polling watcher; with the skill it opens QuickMD instead. Committed as 221c6eb.
- Revisit: brew flagged 10 pre-existing untrusted taps (heroku, stripe, anthropics/tap, illegalstudio, noahgorstein…) it now ignores — trust the ones in use or `brew bundle` will skip them.

## 2026-08-19: pi moved to @earendil-works scope; enabledModels provider ids corrected

- npm deprecated `@mariozechner/pi-coding-agent` in favor of `@earendil-works/pi-coding-agent`.
  A scope rename is a *new* package to pnpm, so `pnpm add -g` the new one would have left both
  installed, each declaring a `pi` bin and racing for the same symlink. agents/pi/install.sh now
  removes the deprecated package first, guarded by a `pnpm ls -g` grep so a fresh machine doesn't
  trip `pnpm remove -g` under `set -euo pipefail`. Verified: 0.73.1 → 0.84.2, deprecation warning
  gone, ~/.kevin/bin/pi relinked, second install.sh run is a no-op. Commit 45adafe.
- enabledModels in agents/pi/home/settings.json had three dead entries, and they were dead for
  two different reasons — worth separating because the symptom is identical:
  - `anthropic/claude-sonnet-4-5` → stale id, replaced with `anthropic/claude-opus-5` (correct
    Opus 5 id; takes no date suffix).
  - `openai/gpt-5.4` → **wrong provider name**. pi's provider is `openai-codex`, not `openai`;
    `pi auth check --provider openai-codex` was `ready` the whole time while the entry warned on
    every startup. Now `openai-codex/gpt-5.5`.
  - `google/gemini-2.5-pro` → removed. Provider id `google` is real (it's in the package), but
    Google has no credentials here and pi's model catalog is auth-filtered, so the entry could
    only ever warn. Commit 753be88; both pushed.
- pi's model catalog is auth-filtered: before credentials, `pi --list-models anthropic` returned
  nothing, so an unauthenticated provider is indistinguishable from a nonexistent one. Also
  `pi auth check` returns `not_ready` for *any* string including nonsense, so it can't confirm a
  provider name — grep the installed package under `$(pnpm root -g)` for provider ids instead.
- Ollama pull failed 4× with an opaque `Error: EOF`. Not network, not the server: attempt 1
  stalled mid-transfer and left 2 of 16 per-chunk resume journals
  (`blobs/sha256-<layer>-partial-0` and `-partial-4`) truncated to 0 bytes. Every retry then read
  a journal claiming a byte range was complete when it wasn't and died instantly at manifest.
  Deleting the 17 `*-partial*` files fixed it first try. A 46MB probe model pulling fine while the
  4.7GB one failed is what isolated it to the cached blobs.
- Gotcha for scripting pi: it reads stdin when stdin isn't a TTY, so from a non-interactive shell
  it blocks waiting for EOF — pass `< /dev/null`. Warnings go to stderr, the answer to stdout, so
  `pi -p ... 2>/dev/null` stays parseable.
- Revisit: no Google credentials on this machine — if Gemini is ever set up, re-add a *verified*
  id rather than the old 2.5-pro string. `pnpm approve-builds -g` is still pending for
  @google/genai and protobufjs.

## 2026-08-24: Researched + verified codebase-memory-mcp (DeusData); Bear note written

- Cloned, built from source, and tested the C-based code-graph MCP server: 15 tools / 158 grammars / 43 client surfaces all check out; indexed ~/.dotfiles (2,730 nodes) correctly; MCP calls 13–47ms warm; zero network sockets at runtime.
- Full security sweep (subagent): clean — no telemetry, download code compiled out of release builds, credential-path indexing denylist, fail-open hooks, reversible config writes. Nits: install appends PATH to shell rc without uninstall cleanup; curl|bash configures all detected agents unless --skip-config.
- Marketing vs paper gap: README says 120x fewer tokens/ms indexing; their own arXiv (2603.27277) says 10x tokens with 83% vs 92% answer quality vs plain file exploration. Dejan's "Claude ignores MCP tools" claim: Claude half supported (repo issue #69, shipped Grep/Glob hooks), ChatGPT half unverified.
- Bear note "codebase-memory-mcp — verified research note" (29DDF584); test artifacts in /tmp/codebase-memory-mcp + /tmp/cbm-test-cache (disposable).
- Revisit: if adopting, install with --skip-config and hand-add only the Claude Code entry; watch issue #1654 (large-repo OOM) before pointing it at supermono.

## 2026-08-25: Tweet-enrichment skill — closed the untagged bare-link hole, enriched 94 notes

- Verified the reported hole: 47 untagged notes held tweet URLs invisible to the classifier, which only recognized title-starts-with-URL or existing inbox tag. Four miss shapes: annotation-first saves ("Make agents.md! <url>"), share-sheet markdown-link saves ("[Name (@handle) 107 likes](url)"), enriched bodies whose literal #inbox/saved-tweets line Bear never promoted to a real tag (external-pipeline writes), and twitter.com-domain URLs.
- Rewrote the pre-check recognition in agents/claude/commands/notes-organize-tweets.md as four signals (title prefix, inbox tag, enriched-body footprint, bare-link residual ≤300 chars); genuine project notes that merely reference a tweet go to a printed manual-review list instead of being rewritten. Residual text becomes the **My note** annotation so user words survive body rewrites.
- Also fixed: URL regex swallowing `)` and `<!--` after query strings; /statuses/ legacy paths; reference_existing_attachments now percent-encodes filenames (Bear rejects writes whose attachment refs contain raw spaces — 7 notes failed on `Screenshot ... PM.png` before the fix); Step C now falls back to reading tweet text from the enriched body, since extra_tags-only notes are never in the current run's syndication batch.
- Ran the full pipeline: 46 bodies built (39 single + 4 tombstone + 3 link-only), 37 thread upgrades via Tier 2 cookies, 35 head images + 22 Playwright card screenshots + 19 thread photos, 73 inbox tags, 37 topical tags. Zero iCloud conflicts.
- Left for Kevin: 2 manual-review notes ("Agents in Stoa" 7DB6A7F7, Dwarkesh podcast note C3C6928A) and 6 tweets skipped in tagging for lack of a taxonomy fit (tferriss patience letter, Dostoevsky letter, Logitech alternative, SahilBloom video, thekitze paperclip, maxedapps thanks).
- Skill edits are uncommitted in ~/.dotfiles (agents/claude/commands/notes-organize-tweets.md).

## 2026-08-26: Tweet-enrichment re-run — idempotence confirmed, stale-marker cleanup

- Re-ran the full workflow: zero new enrichment work needed — yesterday's pass fully converged (no new tweet saves, no iCloud conflicts).
- Found and fixed a marker-hygiene bug: Step B's settle path stripped only *trailing* thread markers, but an attachment ref appended after `<!-- thread:unchecked -->` pushes it mid-body, where it survived. 63 notes carried a stale unchecked marker alongside their settled one — all cleaned; both settle regexes in the skill now strip markers anywhere in the body.
- Settled 3 of the 6 tag-skipped notes: tferriss/Coach Sommer + Dostoevsky letters → writing/quips; maxedapps (links dmmulroy/anti-slop) → learn/ai.
- Permanently skipped (no taxonomy fit, will keep listing under extra_tags): sahilbloom motivational video EA4A9989, almonk openlogi.org rec 4FFE26C4, thekitze paperclip 134E3490. Tag manually or add a taxonomy branch if they grate.
- Manual-review pair unchanged: "Agents in Stoa" 7DB6A7F7, Dwarkesh podcast note C3C6928A.
- Skill edits still uncommitted in ~/.dotfiles.

## 2026-08-26: Tweet notes enrichment run — clean corpus, settled the 3 tag-skipped notes

- Ran /notes-organize-tweets. Audit found zero notes needing body/image/thread work — Steps A/A2/A3/B all no-ops. No duplicate pairs, post-run conflict query clean.
- Tagged the 3 notes the 2026-08-25 session had left as "no taxonomy fit": sahilbloom EA4A9989 → personal/motivational; almonk 4FFE26C4 → personal/technology; thekitze 134E3490 → projects/developer-productivity. Judged these existing tags close enough — remove/retag if they grate. They no longer surface under extra_tags.
- Manual-review pair unchanged: "Agents in Stoa" 7DB6A7F7, Dwarkesh podcast note C3C6928A.

## 2026-08-26: Updated impeccable skill v3.5.0 → v4.1.2

- Ran `npx impeccable update --yes --no-hooks`; it writes through the ~/.claude/skills symlink straight into the vendored copy at agents/claude/home/skills/impeccable. First pass landed 4.1.1 because impeccable.style's bundle lagged the skill-v4.1.2 GitHub release (tagged this morning); re-ran with IMPECCABLE_BUNDLE_PATH pointed at the release's universal.zip to get 4.1.2 exactly.
- The v3.6.0 npm CLI's update path silently skipped installing the four shipped subagents (asset-producer, documenter, finish-reviewer, manual-edit-applier) into ~/.claude/agents — a bug the v4.1.2 notes confirm ("Claude subagents install correctly again"). Copied them from the release bundle by hand; they now live in agents/claude/agents/.
- Deliberately skipped the design hook install (--no-hooks) — the skill works without it; revisit if post-edit detector reminders sound useful (`/impeccable hooks on`).
- Push required a rebase over 4 remote commits (pi scope rename etc.); autostash conflicted in WORKLOG.md, resolved by keeping both sides chronologically. Commit 4a68c68, pushed.
- Added durable-skip convention to the Step C tagging pass in notes-organize-tweets.md: when no taxonomy tag fits, apply catch-all `learn/misc` instead of leaving the note untagged — any topical tag settles it so it stops resurfacing under extra_tags every run. Uncommitted alongside the existing skill edits.

## 2026-08-27: herdr-ticket-campaign skill reviewed, hardened, committed

- Code-reviewed the untracked skill (10 findings, 2 confirmed by executing the monitor loop): false agent-"gone" events, comm fed numeric sort, phantom slot-free on failed owner.json reads, silent gh blindness, invisible no-PR completions, <slug> naming contradiction, unquoted recap interpolation, unchained spawn block, /tmp brief purge risk, missing phase hooks for repo standing orders. All fixed; the rewritten monitor was re-verified against mocked failure scenarios before committing.
- Work privacy: dotfiles is PUBLIC — the work repo's reference file (repo slug, issue-tracker conventions, tracker page id, shared-environment behavior, resource-lock protocol) is now gitignored via references/*-repo.md and stays machine-local. SKILL.md/brief-template genericized to `<repo>-repo.md`. Standing rule going forward: no work repo names, ticket numbers, or real ticket subjects in WORKLOG or any committed file, even as examples.
- Briefs relocated /tmp/port-briefs → ~/.herdr/briefs; all 25 existing briefs copied over (originals left in /tmp for any in-flight agent).
- Committed (skill + .gitignore only) and pushed. The first push carried a real ticket id in a naming example; per the new privacy rule the tip two commits were squashed into one clean commit (9d4047e) and main force-pushed (guard-destructive.sh blocks agent force-pushes, so Kevin ran the push himself). Old SHAs may linger in GitHub's cache until GC — contact GitHub support if that ever matters.
- Revisit: other machines running campaigns need their *-repo.md reference file copied by hand; consider a private sync channel for those files if that gets old.

## 2026-08-27: Tweet enrichment run + extracted workflow scripts from command md

- Ran /notes-organize-tweets: 12 fresh saves enriched (11 bodies + 1 link-only, 12 images — 3 embedded photos, 9 Playwright screenshots, 12 inbox tags). Second convergence pass settled threads: 2 upgraded to real thread bodies (@mattshumer_, @patrick_oshag), 9 settled count=1, 11 topically tagged. Corpus fully settled (pre-check now reports 0).
- Resolved a double-save (no conflict stamp): trashed the bare Aug-26 re-save of the Matt Ronge tweet; the enriched April copy survives.
- Token-efficiency refactor (Kevin's ask): the command md embedded ~36KB of Python that got loaded into context AND re-typed to /tmp every run. Extracted all 9 scripts verbatim into agents/claude/tools/notes-organize-tweets/ and slimmed the command md 44KB → 11KB, keeping all prose knowledge (four-signal recognition, marker semantics, conflict playbook). step_c_apply.py now reads /tmp/tweet_tag_assignments.json instead of an inline dict. Added an explicit "convergence pass" section so one session fully settles fresh saves.
- Next time: manual-review notes 7DB6A7F7 ("Agents in Stoa") and C3C6928A (Dwarkesh episode) still untagged — tag by hand or decide they're fine. Changes uncommitted — review and commit when ready.

## 2026-09-04: Retired the claude() shell-function updater; moving to the native installer

- Root-caused the intermittent `zsh: permission denied:` on launch. The wrapper called `mise which 'npm:@anthropic-ai/claude-code'`, but `mise which` takes a *bin name*, not a tool spec, so it always errored. The first call had a `whence -p claude` fallback; the post-upgrade re-assignment did not, leaving `claude_bin=""`. zsh execing an empty string returns exactly `permission denied:` (exit 126) — so every time mise found an update, the launch died instead of starting Claude.
- Claude Code self-updates now (native *and* npm-global installs check on startup and periodically; only brew/winget/apt/dnf/apk don't). The whole update block was redundant, and worse: `npm config get prefix` pointed at mise's *node* install, so Claude's own updater wrote there while our `mise upgrade` wrote to the npm-backend dir. Two updaters, two 200MB copies, and the PATH winner wasn't the one mise managed. Plus a stale 2.1.252 npm global under /opt/homebrew.
- Decided (with Kevin): standardize on the native installer — the npm package now ships the same native binary and no longer runs on Node, which was the entire reason for the 2026-06-10 mise-npm migration. Wrapper keeps only the Warp tab rename; no update logic, accepting a one-launch lag.
- Changed: `system/env.zsh` adds ~/.local/bin to PATH (lands at position 4, ahead of mise and brew); `zsh/aliases.zsh` claude() slimmed to title-rename and now propagates the exit code via `rc` (not `status` — that's a special zsh param aliased to `$?`); new `migrations/2026-09-04-claude-code-native-installer.zsh`.
- Found while writing it: `bin/dot` runs migrations under `set -e`, and the 2026-06-10 migration's verification step fails today (the leftover /opt/homebrew/bin/claude is an npm global, not the cask it uninstalls) — so `dot` has been aborting before `kit index`. Neutered that migration to an early `exit 0`; the new one skips (exit 0, not 1) when `$CLAUDECODE` is set and no-ops once already native.
- Not run yet: the migration refuses to run inside a Claude session because the installer rewrites ~/.claude.json. Run `./migrations/2026-09-04-claude-code-native-installer.zsh` from a plain shell, then `reload!`.
- Follow-up same day: the migration broke Kevin's already-open terminal with `claude:41: permission denied:`. Cause: that shell still held the OLD claude() function in memory (functions are snapshots taken at source time), and the migration had just deleted every binary that function knew how to find — so `mise which` returned empty (as always) AND the `whence -p claude` fallback returned empty too. `claude:41` is function-relative offset 41 from the opening brace = `"$claude_bin" "$@"`, confirmed against `git show HEAD:zsh/aliases.zsh`. `reload!` was the whole fix; the re-run of the official installer was a no-op. Migration now ends with a loud reload warning.
- Kevin's `echo 'export PATH=...' >> ~/.zshrc` landed inside the repo (~/.zshrc is the symlink to zsh/zshrc.symlink), duplicating system/env.zsh:9 — removed. A clean shell has ~/.local/bin exactly once, at position 5.
- Audited the fresh-machine path afterwards and found three more stale spots, none of which the on-this-machine verification would have caught: `node/install.zsh:10` still did `mise use --global 'npm:@anthropic-ai/claude-code'`; `agents/shell.zsh` ccu() upgraded a mise tool that no longer exists; and nothing in `script/install` installed the CLI at all (agents/claude/install.sh only symlinks config). Note `script/install` runs `find . -name install.sh` — the install.zsh files are the older manually-run generation and never execute, so node/install.zsh had been dead code for a while.
- Fixed: CLI install now lives in agents/claude/install.sh (idempotent — installs only when ~/.local/bin/claude is missing, since Claude self-updates after that), node/install.zsh comments why Claude isn't there, ccu() calls `command claude update`. Verified both branches of the install block and ccu against the live install.
- Revisit: the install.zsh vs install.sh split is a trap — three files that look like installers never run. Worth collapsing to one convention.

## 2026-09-25: Re-assessed the uncommitted native-installer work; slimmed ccu; committed

- Verified the 2026-09-04 migration took: `claude` -> ~/.local/bin/claude (2.1.281, installMethod native), and it self-updated from 2.1.260 on 09-23 without help.
- Fixed a wrapper bug: claude() emitted OSC title escapes even when stdout was a pipe, corrupting `claude -p ... | jq` output. Both printfs are now gated on `[[ -t 1 ]]`.
- Replaced the 50-line ccu() with `alias ccu="claude update"` — it had become a wrapper around a built-in. Release notes: `/release-notes` in-session.
- Split the pile into three commits: native-installer switch, notes-organize-tweets script extraction, settings + tldraw-offline node helpers.
- Revisit: a leftover npm global (2.1.260) lives in mise node 22.23.2, created 26 min after the native install (likely an old session's npm auto-updater). Still second on PATH. Removal was blocked for the agent; run `npm uninstall -g --prefix ~/.local/share/mise/installs/node/22.23.2 @anthropic-ai/claude-code`. The migration's early "already migrated" exit skips its leftover check, so it won't catch this.
- Revisit: ~/.claude.json still says `autoUpdates: false`; native installs appear to ignore it (binary has `autoUpdatesProtectedForNative`), but confirm with `claude doctor`. Also confirm `autoCompactEnabled: false` in settings.json is intended.
- Follow-up: Kevin ran the npm uninstall for the leftover 2.1.260 copy; `whence -ap claude` now returns only ~/.local/bin/claude and no mise node install holds a claude binary.
- Correction to 2026-08-27: the squash to a clean single commit was never force-pushed. origin/main still carries the original commit plus a follow-up that genericized the naming example, so the real ticket id remains in public history. Pushed today by rebasing onto origin/main and dropping the local squash (identical tree). Scrubbing it would need a force-push of main, which Kevin must do himself if he wants it.

## 2026-09-27: /doctor health check and cleanup

- Disabled 22 unused plugins (posthog, compound-engineering, cloudflare, slack, datadog, duplicate review/commit/frontend plugins, 3 LSPs, etc.) and 30 unused user skills via `enabledPlugins`/`skillOverrides` in agents/claude/home/settings.json — the skill listing was over budget and truncating entries to names only.
- Fixed broken hooks: fast-code-reviewer PostToolUse path moved to ~/.kevin/code/fast-code-reviewer; removed tldraw-offline SubagentStart hook (script no longer exists). Removed dangling skills/herdr symlink.
- Removed leftover Claude copies (Homebrew-node npm global 2.1.220, mise npm tool 2.1.283); `claude install` set installMethod=native.
- Revisit: something outside dotfiles re-added `npm:@anthropic-ai/claude-code` to ~/.config/mise/config.toml today at 12:15 — find the culprit if it reappears. monarchmoney/msgvault MCP servers fail to connect and are unused; run `/mcp disable` or fix them.

## 2026-09-27: Audit Claude symlinks against install.sh

- All install.sh symlinks resolve correctly (~/.claude/{CLAUDE.md,settings.json,commands,statusline.sh,rules,agents,skills,SOFTWARE_ENGINEERING.md}, ~/.dotfiles/.claude, ~/.dotfiles/SOFTWARE_ENGINEERING.md); no broken links inside linked dirs.
- Removed stale vercel-vercel-plugin marketplace (pointed at missing ~/.cache path) and uninstalled the plugin; dropped duplicate statusLine from project settings.local.json; gitignored .playwright-mcp/; deleted Feb/Jul ~/.claude backups.
- Note: /auto-mode-setup wrote an `autoMode.environment` block into agents/claude/home/settings.json — this repo is public, so review it before committing.
- ~/.claude/hooks/herdr-agent-state.sh is intentionally outside dotfiles (created by herdr/install.sh).

## 2026-09-28: notes-organize-tweets runs (09-25 and 09-28)

- 09-25: enriched 23 tweet notes (15 new bodies, 10 thread upgrades, 15 images, 23 tagged). Step A3 crashed because Playwright updated and needed a new Chromium; installed it with `uv run --with playwright playwright install chromium`.
- Gap found: precheck.py:144 flags `image` only when a note has no body, so a failed A3 is never retried once Step B writes the body. Backfilled the 12 affected notes by hand-adding `image` to /tmp/tweet_todo.json. Script not changed yet.
- 09-28: trashed the bare copy from each of two duplicate pairs (double-saves, not sync conflicts), then enriched the surviving copy (2-tweet thread, screenshot, tags).
- Revisit: postrun_conflict_check.sh fails with "authorization denied" on Bear's Group Container DB (macOS TCC, not the sandbox). Grant Full Disk Access or switch the check to bearcli. Fix the image-retry gap in precheck.py.

## 2026-09-28: Fix fast-code-reviewer hook path regression

- The 09-27 /doctor "fix" pointed the PostToolUse hook at ~/.kevin/code/fast-code-reviewer, which doesn't exist; every Edit/Write raised a blocking hook error. Restored the original path ~/code/tools/fast-code-reviewer (verified the script runs, exit 0).
- Lesson: check that a "moved" path exists before repointing config to it.
- Scrub abandoned: origin/main had the unscrubbed history again (another clone pushed yesterday's prune commit on top of it). Kevin chose to rebase onto origin/main rather than force-push, so the 08-27 ticket id stays in public history. Dropped the local scrub note and the duplicate prune commit during the rebase.
- Correction: scrub re-done and completed. Found a second leak, a team-prefixed ticket id in the /workday skill (still in the current tree), plus the 08-27 one. Ran `git filter-repo --replace-text` in a fresh mirror clone, swapping each id for fictional placeholders on main and claude/plan-port-management-2g6XE; that emptied the old genericizing commit, so it was dropped. The only tip change is the example id in workday/SKILL.md. Kevin force-pushed both branches with pinned leases, reset this checkout, and deleted the three local backup branches.
- Revisit: the other clone must fetch and hard-reset to origin/main before it pushes, or the old history comes back. stash@{0} is still built on the pre-scrub history (local only). GitHub may still serve the old commit hashes until it garbage-collects them; contact GitHub Support if that matters.

## 2026-09-28: Make fast-code-reviewer hook path machine-independent

- 09-27 and 09-28 "fixes" fought each other: the reviewer lives at ~/.kevin/code/fast-code-reviewer on one machine and ~/code/tools/fast-code-reviewer on the other, so any hardcoded path breaks one of them. The PostToolUse hook now tries both and exits 0 silently if neither exists (verified: resolves on this machine; HOME=/nonexistent exits 0).
- Added `"tui": "fullscreen"` (set via /config).
- Revisit: settings.json `mcpServers.msgvault` is likely dead config — the live msgvault server is defined in ~/.claude.json. Confirm against the settings schema before deleting.

## 2026-09-28: Make pi a daily driver that shares Claude Code's rules and skills

- Default model is now openai-codex/gpt-5.5 (flat subscription) instead of local qwen2.5-coder:7b, which couldn't follow a simple instruction in testing. Opus 5.5 added to enabledModels; per-model thinking levels set.
- New extensions in agents/pi/home/extensions (loaded via settings `extensions`): shared-rules.ts injects claude/home/CLAUDE.md, the philosophy, and claude/rules/*.md (minus tool-use.md) as a system prompt section; claude-skills.ts adds only the ~/.claude/skills pi doesn't already discover (the 23 overlaps with ~/.agents/skills are identical copies; synced/ is skipped as Claude-only); confirm-irreversible.ts gates push/reset --hard/branch -D/clean -f/rm/sudo and blocks them without a UI.
- Roles via vendored preset.ts + presets.json (explore/plan/work/critic/promote). Changed preset.ts to use a prompt section instead of replacing the whole system prompt, which had silently dropped the shared rules.
- ~/.claude/commands added as pi prompts, so /notes-organize-tweets works in pi.
- Anthropic in pi is always billed per token (subscription auth draws extra usage), so Opus-heavy work belongs in Claude Code; in pi, hand off between roles via /new + the plans/ file so Opus doesn't re-read the worker's transcript.
- Revisit: promote preset -> claude-sonnet-5-5 and showCacheMissNotices; gemma4:e2b is in enabledModels but not pulled; `rm -f /tmp/...` in notes-organize-tweets triggers the gate each run.

## 2026-09-29: Routine notes-organize-tweets run

- Enriched 1 new save (karpathy on the Sutton pod): body, tweet-card screenshot, inbox tag; convergence pass upgraded it to a 3-tweet thread; tagged learn/ai/research + learn/ai/llm.
- No conflict pairs pre- or post-run; no script changes.
- Revisit: 2 untagged notes reference tweets but look like project notes (manual-review list) — they resurface every run until tagged by hand.

## 2026-09-29: notes-organize-tweets captures long-form tweets, quotes, and links at full fidelity

- A long-form "note tweet" was saved truncated at ~280 chars: syndication returns only a note_tweet id, and Tier 2's searchTweets also returns legacy full_text. Only getTweet (TweetDetail) carries the full text and the quoted tweet.
- Step A records is_note_tweet/quoted_id; A2 routes those through Tier 2 even with no replies; the fetcher re-fetches every chain tweet via getTweet (failure = transient, note stays unsettled). Switched to ErrorRateLimitStrategy: the default silently sleeps up to 15 min on a rate limit (caused a hung probe).
- Step B renders a **Quoting @handle** block, expands t.co links (drops media/quote self-links), adds body_full_text for settled single tweets, carries **My note** through rebuilds (the enrich path previously dropped it), skips re-attaching existing thread photos (made `tweet_3 2.png`), and re-adds only leaf tags.
- Pre-check now keys on the `**@handle** · [View on X]` footer: the quote link higher in the body made a re-run rebuild the note as the quoted author's thread (caught in verification, note restored).
- Revisit: the Tier 3 embed screenshot still stops at "Show more" for long-form tweets (the body text is now complete, so the screenshot is just the visual card). Fixing that would mean screenshotting x.com with cookies. Only 1 note on this machine has a thread marker, so there's no local backfill; run FORCE_THREAD_RECHECK=1 on the other machine if its corpus differs.

## 2026-10-01: dotfiles main conflict check and pi version bump

- What changed
  - Fetched origin/main and verified main had no outstanding merge conflicts; local main is ahead only.
  - Committed the pending Pi `lastChangelogVersion` bump to 0.99.2.
- What we decided and why
  - Kept the Pi settings diff minimal by preserving existing JSON formatting and adding only the version change.
- What to revisit next time
  - Push the two local commits to origin/main after confirmation.

## 2026-10-12: ast-grep-codemods skill, built and tested with baseline/green runs

- What changed
  - New skill `agents/claude/home/skills/ast-grep-codemods/SKILL.md`: when to reach for ast-grep (many-file mechanical rewrites, repo-wide structural CI rules), global-only install, a verified migration codemod and CI lint rule for 0.50, gotchas, and the rationalizations agents used to avoid it.
  - Installed ast-grep 0.50 globally via brew (`sg` alias is deprecated; use `ast-grep`).
- What we decided and why
  - Without the skill, fresh agents on a hard fixture (multi-line calls, nested args, same-named foreign method, comment/string decoys) got correct results but by hand-rolling a 148-line tokenizer or adding acorn plus a 60-77 line walker; none installed ast-grep even when they named it as missing. With the skill, an unprompted agent discovered it, installed globally, and finished with a 3-rule YAML file matching the reference exactly.
  - ast-grep is never added to a repo's package.json or lockfile; CI installs it in its own pinned step. Rule files may live in the repo. The skill asks before a global install rather than running it.
  - The first fixture was too uniform (line-anchored regex was actually correct), so the baseline was redone on a harder one before writing the skill.
- What to revisit next time
  - Watch whether agents rewrite semantically-unsafe shapes (variable log level) instead of leaving them; the skill now requires listing those sites either way.
  - Skill is 1k words; trim if it starts loading too often.

## 2026-10-08: Fix neovim treesitter errors after a plugin update; move maestro PATH to zshrc.local

- What changed
  - Moved the installer-appended `~/.maestro/bin` PATH line from zsh/zshrc.symlink to ~/.zshrc.local (machine-specific).
  - Committed Claude `"model": "opus"` and pi changelog bumps (1.0.4, 1.1.0) as minimal diffs; pi keeps reformatting its arrays and dropping the trailing newline on every update.
  - neovim 0.11.3 -> 0.12.5 (brew). nvim-treesitter main needs 0.12; on 0.11 plugins failed to load and lazy rewrote lazy-lock.json without ~15 plugins. Restored the committed lock + `Lazy! restore`.
  - Installed tree-sitter-cli (now in Brewfile) and rebuilt stale Oct-2025 parsers — the noice `Invalid node type "tab"` error was the old vim.so against new queries.
- What we decided and why
  - Never commit a lazy-lock.json that drops plugins while lazyvim.json extras are unchanged — it means the machine failed to load them.
- What to revisit next time
  - `jsonc` parser no longer exists upstream; LazyVim json extra still requests it (harmless warning).
  - Other machine: confirm neovim >= 0.12 and tree-sitter-cli installed (`brew bundle`).

## 2026-10-15: Researched landing-page skills; drafted `landing` skill; dogfooded on Side Projects
- Added `agents/claude/home/skills/landing/` (SKILL.md + references/conversion.md, references/deploy.md) on branch `feat/landing-page-skill` (worktree `~/.dotfiles-worktrees/landing-page-skill`, outside the repo because `.worktrees` isn't gitignored and `.claude` is a symlink that blocks native worktrees).
- Decided to build a thin orchestrator instead of adopting one: no existing skill is monorepo-, impeccable-, and Vercel-CLI-aware. Borrowed rules from coreyhaines31/marketingskills, Paldom/landing-page-builder-skills, Pieter Levels' formula; design is delegated to impeccable.
- Dogfood: 3 variants in sideprojects worktree (`~/.kevin/code/sideprojects-worktrees/landing`, branch `feat/landing-page`, `marketing/`), preview-deployed to Vercel project `sideprojects-marketing`. Nothing committed in either repo.
- Revisit: pick a variant, wire WAITLIST_WEBHOOK_URL (logs-only storage now), enable Web Analytics, real OG image, then commit both branches.
- Later same day: shipped. Kevin picked variant B + A's bullets; live at https://getsideprojects.app (Namecheap → Vercel nameservers, www 308 → apex). Waitlist → Resend segment "Side Projects waitlist" via a dedicated full-access key stored only as a Vercel prod secret. Web Analytics on (plain-HTML `/_vercel/insights/script.js`).
- Found and fixed: re-creating a Resend contact resets `unsubscribed`, so the function now adds existing contacts to the segment and only creates new ones (verified live). Skill references updated with this, the deploy-then-attach-domain order, and analytics path.
- Revisit: real OG image; Resend sending domain for getsideprojects.app (records via `vercel dns add`); whether custom events record on Hobby; delete or keep /a /b /c variants.

## 2026-10-15: Per-machine Brewfile selection in bootstrap
- Added `homebrew/select-brews`: sk multi-select over every brew/cask/mas line, everything preselected; deselected entries are saved to `~/.config/dotfiles/brew-skip`. `homebrew/install.zsh` runs it on the first interactive bootstrap (no skip file yet, stdin is a TTY), installs `sk` first if missing, and pipes the filtered Brewfile to `brew bundle --file=-`. `dot --select-brews` reopens the picker.
- Decided to persist skips rather than picks so new Brewfile entries install everywhere by default. Kept the skip file under `~/.config` so it survives a re-clone and never hits git.
- First draft was named `select.zsh`, which `zshrc.symlink`'s `*/*.zsh` glob sourced on every shell start, launching the picker. Renamed to an extensionless script like `bin/dot`. Anything under a topic dir ending in `.zsh` that is not meant to be sourced must be added to the filter on `zsh/zshrc.symlink:23` or renamed.
- Revisit: verified the picker logic with a stubbed sk and the real sk's UI under a piped stdout, but could not drive keypresses through expect reliably; worth one real run on the next fresh machine. kbr.sh/dotfiles still redirects to the GitHub page, not a script, so `curl | sh` bootstrap would need a new route.
- Later: new-Mac bootstrap stalled at the picker. Homebrew installs skim 5.7.4 now, which draws its UI on stderr (0.20.5 used /dev/tty), and bootstrap merges stderr into the pipe it reads line by line, so the picker ran invisibly. Fixed by running sk with `2>/dev/tty`; reproduced and verified against both versions with the 5.7.4 bottle extracted into a scratch dir. 5.7.4 also dropped `toggle-all`, so ctrl-a is `select-all`.
- Also fixed in the same pass: bootstrap's printf helpers used `$1` as the format (any `%` in dot output errored), the Homebrew installer's "Next steps" block is filtered since the script already does those steps, and the `.zprofile` append now runs once instead of every `dot`.
- Later: new-Mac bootstrap spewed nine "Could not write domain .../Containers/com.apple.Safari" errors. Safari's prefs are sandboxed and need Full Disk Access for the terminal. set-defaults.zsh now probes with the first Safari write and, if denied, skips the block with one line saying what to grant; `dot` applies them on a later run.
- Later: Brewfile cleanup after bootstrap errors on the new Mac. Dropped the deprecated `homebrew/bundle` and `homebrew/cask-fonts` taps (bundle is built in, fonts live in homebrew/cask), renamed `docker` to `docker-desktop` and `font-source-sans-pro` to `font-source-sans-3`. Picker: ctrl-a select-all was a no-op on an all-selected list, so ctrl-d now clears; a Python pty driver (scratchpad) was the only harness that delivered keys to sk, expect never did.
- Later: more new-Mac bundle failures. `1password-cli` and `fantastical` are casks, not formulae. Homebrew 6 refuses third-party taps until `brew trust`ed and a fresh machine trusts none, so install.zsh now trusts every tap the Brewfile declares or references before bundling. herdr's `start_service: true` made bundle mark the whole entry failed when the service start errored; herdr/install.sh now starts it via brew services only if the server isn't already running. keeper-cli is a private repo cloned over SSH, so its installer probes GitHub SSH access non-interactively and skips with a hint when there is no key yet.
- Later: `illegalstudio/tap/lazyagent` moved from a formula to a cask in its tap; Brewfile entry is now `cask`. This machine already has it as the cask.
- Later: "node not found" from the QMD installer traced to script/install only running files named install.sh, so mise/install.zsh, node/install.zsh and starship/install.zsh never ran on a fresh Mac. Renamed them to install.sh, made script/install run installers sorted (mise before tools/) with mise shims on PATH, and turned QMD's prerequisite errors into skips. Left macos/install.zsh (App Store + softwareupdate) and warp/install.zsh (non-idempotent ln -s) dormant on purpose.
- Picker: `dot --select-brews` now forces the picker (the new Mac had a skip file from the blind run) and continues into the normal dot flow, so selections get installed. After saving, select-brews lists deselected entries that are installed and asks [y/N] on /dev/tty before `brew uninstall`ing them. Verified under the pty driver with stubbed brew/sk.
- Later: Pi installer failed with "pnpm not found" because installers ran alphabetically and agents/ came before mise/. script/install now runs mise then node explicitly before the sorted rest.
- Later: Pi installer hit ERR_PNPM_GLOBAL_BIN_DIR_NOT_IN_PATH on the new Mac: pnpm refuses `add -g` unless ~/Library/pnpm is on PATH, which only the interactive zshrc does. The installer now exports PNPM_HOME and prepends it itself.
- Later: Warp theme didn't come through on the new Mac. Warp Settings Sync only carries the theme *selection*; custom theme YAML lives locally in ~/.warp/themes and never syncs, and warp/install.zsh never ran (script/install only runs install.sh). Replaced it with an idempotent warp/install.sh that symlinks each warp/themes/*.yaml into ~/.warp/themes. Ran it twice here; both Synthgreen files linked.
- Revisit: confirm Warp picks up Synthgreen after a restart; if the synced selection still shows the default, pick it once in Settings > Appearance.

## 2026-10-15: Add Tailscale cask to Brewfile
- Added `cask 'tailscale-app'` to the Brewfile. `brew info --cask tailscale` now resolves to `tailscale-app`, so the Brewfile uses the current name.
- Revisit: not installed on this machine yet; `dot` or `brew bundle` will pick it up.

## 2026-10-15: Point gwt and fresh at $PROJECTS
- `gwt` (functions/functions.zsh) and `bin/fresh` now use `$PROJECTS` instead of hardcoded `~/code`, which doesn't exist on this machine.
- Fallback when `$PROJECTS` is unset is `~/.kevin/code`, matching zsh/zshrc.symlink, so non-interactive shells behave the same.
- Revisit: installers and agents/claude/home/settings.json still hardcode `~/.kevin/code` / `~/.kevin/personal-code`; the work machine could set `PROJECTS` in ~/.localrc.

## 2026-10-15: Create ~/.kevin dirs on dot
- `script/custom_dirs.zsh` was never called by anything. `bin/dot` now runs it first, and it also creates `~/.kevin/code` so `$PROJECTS` exists on a fresh machine.
- It runs before macos/set-defaults.zsh, which points screenshots at ~/.kevin/screenshots.

## 2026-10-15: Make dot survive a fresh machine
- herdr/install.sh: `herdr status server` exits 0 even when stopped, so `reload-config` failed and `set -e` killed every installer after herdr. It now checks `--json` for `"running":true`, and a failed `brew services start` only warns.
- script/install runs every installer, collects the failures, and exits 1 at the end with a list. bin/dot still runs migrations and `kit index`, then exits with the install status.
- bin/dot: removed the second `brew update` (homebrew/install.zsh already ran one) and added `brew shellenv` so a fresh machine has brew on PATH.
- Brewfile: added bun (search, keeper-cli, qmd) and rust (livediff, bh). bearcli, livediff and search now skip with a note when a prerequisite is missing, the same way keeper-cli and qmd already did.
- node/install.sh: `--allow-scripts=dev-browser` silences the npm install-scripts warning.
- Revisit: Pi's pnpm "Ignored build scripts" (@google/genai, protobufjs) warning; git-all.config.local still has to be created by hand per machine; Safari defaults still need Full Disk Access.

## 2026-10-15: App Store apps via Brewfile mas lines
- Moved Amphetamine, Bear, Flow and Plash out of macos/install.zsh (which dot never runs) into the Brewfile as `mas` lines. `brew bundle` skips apps already installed, and select-brews already offers mas lines.
- Spark: the old ID 1176895641 is Spark Classic. Switched to Spark Mail (6445813049), the Spark Desktop app that provides the spark CLI search uses.
- Left Xcode out on purpose (10+ GB). macos/install.zsh keeps only softwareupdate, xcode-select and brew upgrade, and still isn't run by dot.
- Revisit: confirm the mas installs work on the next fresh machine; they need App Store sign-in first.

## 2026-10-15: Second fresh-run pass on dot
- script/install now reads the installer list on fd 3. keeper-cli's `ssh -T` read stdin and swallowed every installer after it (kit, starship, bearcli, livediff, qmd, search, warp silently never ran).
- herdr: the formula ships no service and there is no `herdr server start`, so `brew services start` can never work. It now prints a note; the server starts on the first `herdr`.
- LazyVim migration was not idempotent: `[ -d ~/.config/nvim ]` is true for its own symlink, so a re-run would move config and ~/.local/share/nvim plugins to .bak. It now exits early when the link is in place, and no longer clones the starter just to delete it.
- Claude skills migration marked superseded (agents/claude/install.sh owns ~/.claude/skills; its glob over the removed .dotfiles/.claude/skills aborted dot).
- bin/dot: a failing migration is reported and dot keeps going; exit status reflects it.
- Revisit: migrations have no "already ran" record, so each one must guard itself. Consider a stamp file per migration if more get added.

## 2026-10-15: livediff link failure was a half-updated Command Line Tools
- `cargo install livediff` failed with `tapi error: malformed file ... unknown architecture arm64e.x1-macos`. The MacOSX27.0 SDK had been installed (xcrun picks the newest) while ld was still ld-1267 from CLT 26.6, so every native link failed, even a C hello-world.
- Fixed on the machine, not in the dotfiles: `sudo softwareupdate -i "Command Line Tools for Xcode 27.0-27.0"` (ld is now ld-27037.1). Needs a real terminal; `!` in Claude Code has no TTY for sudo. Avoid `-i -a`, which also pulls the macOS update.
- Revisit: if this recurs on another machine, check `ld -v` against `xcrun --show-sdk-version` before blaming dot.

## 2026-10-15: Picked up the interrupted Side Projects launch session
- Confirmed both repos' `main` branches are merged and pushed (`sideprojects` 3f90f28, dotfiles ce20da4); kept the unrelated `agents/pi/home/settings.json` change untouched. The OG card is live (200), old variants return 404, and analytics script returns 200 when routed to Vercel's current IP.
- Resend DNS records are publicly visible; domain verification was pending at the end of the prior session. The local macOS DNS cache still resolves the apex to Namecheap's old 162.255.119.119, making ordinary curl time out, while public resolvers and Vercel authoritative DNS return current Vercel IPs. No launch email sent.
- Revisit: check Resend domain status with permission, resolve local DNS cache, and clarify intended launch email audience/content before sending.

## 2026-10-19: Fixed qmd missing from PATH (search fell back to stale index)
- `~/.kevin/bin/qmd` was a dangling symlink into mise's node 24.14.1, pruned ~Oct 12; the qmd index in `~/.cache/qmd` was empty too. Reinstalled `@tobilu/qmd` 2.8.3 with Homebrew npm and rebuilt the index via `search update qmd`.
- `tools/qmd/install.sh` now installs with Homebrew's npm and writes `~/.kevin/bin/qmd` as a wrapper that execs `/opt/homebrew/bin/node`. Reason: qmd's `#!/usr/bin/env node` resolves to mise shims first under launchd PATH (dead shim, or the wrong ABI for native modules).
- The first rebuild failed on a full disk (ENOSPC); Kevin freed 15 GB.
- Revisit: `~/.config/mise/config.toml` wants node 24 but 24.22.0 isn't installed (`mise install node@24`, or drop it). A brew node major upgrade may need `npm rebuild -g @tobilu/qmd`.

## 2026-10-19: Cleared the per-prompt `mise WARN missing: node@24.22.0`
- `~/.config/mise/config.toml` (generated by `mise/install.sh`, untracked) pins `node = "24"`, which resolves to 24.22.0, and nothing satisfied it after 24.14.1 was removed. Ran `mise install`; a fresh `zsh -i` is quiet and `node` resolves to mise's 24.22.0.
- No repo change needed: `mise/install.sh` already runs `mise use --global node@24`, which installs it on a fresh machine.
- Revisit: `mise activate zsh` runs twice (`mise/path.zsh` and `zsh/zshrc.symlink:93`). It's harmless today; drop one if shell startup time matters.
- Follow-up: removed the duplicate `mise activate zsh` at `zsh/zshrc.symlink:93` (added 2026-03-26, before `mise/path.zsh` existed). Verified `node` resolution and mise's position in PATH are the same with only `mise/path.zsh` activating.

## 2026-10-19: Added /make-check-repo skill
- New skill `agents/claude/home/skills/make-check-repo/SKILL.md`: surveys a repo's CI config and tooling, builds a non-mutating `make check` that mirrors CI (format, lint, typecheck, tests, build, etc.), runs it until green, and writes a Verification section into the repo's AGENTS.md (plus `@AGENTS.md` in CLAUDE.md).
- New rule `agents/claude/rules/make-check.md`: suggest the skill right after a repo is created, or in repos with CI but no `make check`; run `make check` before calling work done.
- Inspired by Cory House's "strict check script" post (tsc, cspell, test, knip, e2e build, lint, format:check).
- First run: triage (no hosted CI). `make check` went from tsc-only to typecheck (now incl. test/, scripts/), `bash -n`, `swiftc -typecheck`, `bun test`, and a demo-data server smoke test; green in ~2s, pushed as triage ace82a5. The run showed that Claude Code only auto-loads CLAUDE.md, so the skill now creates a `@AGENTS.md` CLAUDE.md when none exists.
- Revisit: triage has no formatter/linter (proposed biome, not added). Codex/pi don't get the skill or rule yet. Overlaps with /local-ci: make-check-repo builds `make check`; local-ci runs the GitHub Actions workflows.

## 2026-10-19: Added /local-ci skill
- New skill `agents/claude/home/skills/local-ci/SKILL.md`: wires Local CI (redwoodjs/local-ci, formerly agent-ci; npm `run-local-ci`, pinned exact) into a repo, adds a `make ci-local` target next to `make check`, gitignores `.env.local-ci`, runs it until green, and writes a Local CI section into AGENTS.md.
- Decided: name the check workflows with `--workflow` and don't use `--all`, because `--all` also selects deploy workflows, and secrets fall back to same-named shell env vars, so a local run could really deploy. Our skill replaces the upstream `npx skills add` skill.
- Revisit: not yet run against a real repo, because Docker Desktop wasn't running. Codex/pi don't get it yet.

## 2026-10-19: Swapped Docker Desktop for OrbStack
- Brewfile: replaced `cask 'docker-desktop'` with `cask 'orbstack'`, and installed OrbStack 2.2.4. `docker` now uses the `orbstack` context (`docker info` reports OrbStack 29.8.2).
- New `docker/env.zsh` exports `LOCAL_CI_DOCKER_HOST=unix://$HOME/.orbstack/run/docker.sock` when that socket exists. Local CI ignores docker contexts and defaults to `/var/run/docker.sock`, which OrbStack only creates in admin mode. Chose the env var over enabling admin mode, so no sudo is needed.
- Verified: a one-job workflow passed with `npx -y run-local-ci@0.18.1` on OrbStack. The skill now covers `orb start`, the socket, and the first-run image pull.
- Revisit: Docker Desktop.app is still installed and owns `/usr/local/bin/docker`. Uninstall it (`brew uninstall --cask docker-desktop`), then open OrbStack.app once so it links its own `docker` CLI.
- Follow-up: uninstalled Docker Desktop. The uninstall also removed `/usr/local/bin/docker`, and OrbStack didn't link its CLI. New `docker/path.zsh` appends `/Applications/OrbStack.app/Contents/MacOS/xbin` (docker, docker-compose, buildx, kubectl) to PATH, which needs no sudo. Also symlinked `~/.docker/cli-plugins/{docker-compose,docker-buildx}` to the xbin copies; that's machine state outside the repo. Verified `docker run hello-world` and a Local CI run from a fresh shell.

## 2026-10-19: Added mole to Brewfile
- Brewfile: added `brew 'mole'` (tw93/Mole, Mac deep-clean/optimize CLI, in homebrew-core). Committed and pushed as ccdb2b9.
- Installed mole 1.61.0; it provides both `mo` and `mole`.

## 2026-10-19: Switched dotfiles project instructions to AGENTS.md
- Claude Code 2.1.277 (Sep 2026) reads a repo's `AGENTS.md` natively when there's no `CLAUDE.md`/`CLAUDE.local.md` on the path (default "Project instructions" = `claude-md-or-agents-md`). User-level instructions are still `~/.claude/CLAUDE.md` only, so that stays.
- New committed root `AGENTS.md` (layout, conventions, verify, worklog). Deliberately no root `CLAUDE.md`. Verified with `claude -p` from the root and from `zsh/` (2.1.304).
- The old root `AGENTS.md` was a gitignored symlink to `agents/codex/project/AGENTS.md`, which was never committed. The bare `AGENTS.md` line in .gitignore matched every AGENTS.md in the repo. Removed that line, and removed the root link from `agents/codex/install.sh`.
- Moved the "Dotfiles" section out of the global CLAUDE.md (pi also injects that file globally). Skills make-check-repo/local-ci no longer create a `@AGENTS.md` CLAUDE.md, and `project-init` scaffolds AGENTS.md.
- New migration `2026-10-19-agents-md-project-instructions.zsh`: replaces a leftover symlink with the tracked file, warns about shadowing CLAUDE files, and runs `claude update` if older than 2.1.277. Tested in scratch clones; `git pull` over the old ignored symlink also works on its own.
- Revisit: `~/.codex/AGENTS.md` and `~/.pi/agent/AGENTS.md` are still dangling (codex/home and pi/home AGENTS.md were never committed, for the same gitignore reason). Codex gets no global instructions today. guard-destructive.sh prints its block message to stdout, so Claude only sees "No stderr output".
- Follow-up: fixed the revisit items. `agents/codex/install.sh` now generates `~/.codex/AGENTS.md` (marker line on top) from global CLAUDE.md + philosophy + rules minus tool-use.md, the same sources pi's shared-rules extension injects. Codex has no `@` imports, so this is a concatenated copy, refreshed on every `dot`. A hand-written file there gets backed up first. Verified with `codex exec` (0.163.0): it sees both the global rules and the project AGENTS.md.
- pi/install.sh no longer links `~/.pi/agent/AGENTS.md` and removes the stale link. guard-destructive.sh writes its BLOCKED message to stderr, so Claude sees why a command was blocked.
- Revisit: edits to the rules reach Codex only after the next `dot` or Codex installer run.
- Follow-up: moved the Codex generator into `agents/codex/generate-agents-md.sh`. The installer and the 2026-10-19 migration both call it, and it can be run by hand after editing rules. It recognizes the old install.sh marker, so existing copies regenerate without a backup. Documented loading per agent (global vs project, why Codex gets a generated copy, the upgrade path, how to check) in `agents/README.md` under "How Instructions Load". Root AGENTS.md tells agents to regenerate after editing rules.

## 2026-10-20: Added Oil to LazyVim
- Added `config/lua/plugins/oil.lua` with default options, mini.icons dependency, and `lazy = false`; the existing plugins import discovers it automatically.
- Validated the spec with headless Neovim and ran `git diff --check`. Left the pre-existing lazy-lock.json changes untouched.
- Revisit: open Neovim to install Oil, then use `:Oil`. Consider `/make-check-repo` to add the repo's missing `make check`.

## 2026-10-20: Added Oil keyboard shortcut
- Mapped `-` in normal mode to `:Oil` through the plugin spec, opening the parent directory.
- Validated the Lua spec with headless Neovim and checked whitespace with `git diff --check`.
- Revisit: restart Neovim to use the mapping.

## 2026-10-20: Warp config managed by dotfiles
- Warp's quake window (Ctrl+`) and theme had to be set up by hand on the new Mac. Both live in ~/.warp/settings.toml (`[global_hotkey.dedicated_window]`, `[appearance.themes]`), which nothing in the repo managed.
- Expanded warp/install.sh (the 2026-10-15 version only linked each theme file). It now symlinks settings.toml, themes/ and tab_configs/ from warp/, and adopts local copies on first run. A differing local file is backed up to `*.pre-dotfiles.<timestamp>` before linking, never overwritten. On the new Mac, ~/.warp/themes is a real dir of per-file links to the same YAML, so `diff -r` matches and it gets swapped for the dir link with no backup.
- launch_configurations/ stays machine-local because it can name work projects and this repo is public.
- Verified on Warp 0.2026.10.14: a Settings save (Cmd+= zoom) wrote through the symlink into warp/settings.toml with the link left in place. The reverse doesn't work: editing the repo copy (zoom back to 100) wasn't picked up by a running Warp, probably because macOS reports the change under ~/.dotfiles/warp/ and not ~/.warp/, where Warp watches.
- Revisit: whether `touch -h ~/.warp/settings.toml` triggers a reload; whether a Settings-panel save writes Warp's in-memory values back over a pulled change; whether the new Mac picks up the linked file after install.

## 2026-10-22: Pulled upstream, repaired agents symlink, adopted tldraw updates
- Stash / pull --ff-only / pop was clean (impeccable 4.7.0, nvim lazy-lock, oil.lua). Committed the local leftovers as 2f5b48e: tldraw-offline SKILL.md and agent file (the tldraw installer writes through the skills symlink), a tldraw SubagentStart hook and a new plugin in settings.json, the heroku credential helper in gitconfig.
- Decided: `model` in settings.json stays `opus`. The working tree had `claude-fable-5-1[1m]` from a `/model` switch; reverted that one line, kept the rest.
- `~/.claude/agents` was a real dir again (tldraw installer replaced the symlink, same failure as the memory note), so only tldraw-offline was visible and the other 7 agents were not. Its tldraw-offline.md was newer than the repo's, so copied it in first, then relinked. The installer's adopt_and_link would have kept the older repo copy.
- `~/.codex/AGENTS.md` was still the old symlink to the never-committed agents/codex/home/AGENTS.md; ran generate-agents-md.sh, which replaced it with the generated file. Deleted agents/codex/home, agents/codex/project and agents/pi/home/AGENTS.md (obsoleted 2026-10-19), and the skills CLI .trash dir (now gitignored).
- Revisit: the tldraw installer will break the agents symlink again on its next update. Worth a migration or a check in agents/claude/install.sh that warns when ~/.claude/agents is a real dir. Not pushed yet.
- Follow-up: fixed the revisit item. adopt_and_link in agents/claude/install.sh no longer drops a file that exists in both the real dir and dotfiles but differs; it saves the local copy as `<name>.local` beside the dotfiles file, prints a [conflict] line per file and a [warn] summary. Tested the function in isolation on a scratch dir.
- Follow-up: ran `dot` to verify. Claude installer reports [ok] on every link. herdr/install.sh was the one failure: a stale standalone herdr 0.8.0 in ~/.local/bin shadowed brew 0.9.5, and that old client also rewrote the SessionStart hook in settings.json (matcher `*`, reordered). Moved it to ~/.local/bin/herdr.0.8.0.stale (delete it). With 0.9.5 the integration step leaves settings.json alone and the script is idempotent. The remaining error was the long-running herdr server (since Sep 8) on an older protocol; the installer now prints a [note] for protocol_mismatch instead of failing, since `herdr server stop` exits every pane and must be run by hand from a plain shell. Also noted: tools/qmd/install.sh runs `qmd update` and `qmd embed` on every dot, which is most of the 5+ minute runtime.

## 2026-11-03: Split uncommitted agent config into distinct commits
- Three dirty files became six commits: use-spark skill adopted at 1.4.1 (Spark's installer wrote it, matches `spark --version`), tldraw-offline skill adopted (new reload endpoint and split recovery section), and settings.json split four ways: serialization normalization (key reorder, `—` escapes to literal em dashes), enable datadops plugin, disable security-guidance plugin, model `opus` -> `fable`.
- The settings.json split was done by writing intermediate copies of the file and committing each, since `git add -p` is interactive. The intermediate versions were checked to round-trip back to the working copy.
- Decided: `model` is now `fable`, reversing the 2026-10-22 "stays opus" decision. Kevin chose this when asked.
- Revisit: not pushed. Claude Code rewrites settings.json on every save, so expect more key-order noise; committing the normalized form should keep future diffs small.
- Follow-up: reversed again, `model` stays `opus` (revert commit, nothing had been pushed). Expect the fable line to reappear after any `/model` switch; leave it out of commits.

## 2026-11-03: Simplification pass (dead docs, migrations, qmd off dot)
- Deleted finished plans (`docs/plans`, `docs/superpowers`, kept in git history) and LazyVim's unused `config/lua/plugins/example.lua`.
- Migrations: deleted the two superseded ones (claude-skills-setup, claude-code-npm-migration). The lazyvim one only ensured a link, so it became `config/install.sh`. Kept 2026-09-04 (native claude installer) and 2026-10-19 (AGENTS.md) until both Macs have run them.
- New rule in AGENTS.md/README: migrations are for one-time transitions only; "keep X linked/installed" goes in an installer; delete a migration once every machine has run it.
- `tools/qmd/install.sh` no longer runs `qmd update`/`qmd embed` (most of dot's runtime). Indexing is covered by the `com.kevin.qmd-sync` launchd agent (5:00 AM, `search update qmd`, log shows daily runs) and the >7d search-time backstop. Installer re-run took 21s.
- Decided: keep agents/ in this repo for now (see the separate-repo discussion). Do option A (third-party skills from a lock file, not vendored) in place first.
- Revisit: qmd/install.sh still removes and re-adds the `bear` collection on every run (re-indexes 5907 docs; vectors survive). That was a one-time fix for old fork installs; guard it. 2693 orphaned embedding chunks: `qmd cleanup`. Not committed.
- Follow-up: guarded the qmd collection re-registration. It only removes and re-adds `bear` when `qmd collection show bear` lacks the expected Path/Update lines (missing, wrong path, or an old fork's path-less collection). A re-run now prints `[ok]` and indexes nothing; the branch logic was checked against fake outputs. Committed as four commits (docs, migrations, qmd, worklog), not pushed.

## 2026-11-03: Third-party skills from a committed list, not vendored (option A)
- New `agents/claude/skills.txt` lists the 22 third-party skills (`<owner/repo> <name>`): 20 mattpocock/jeffallan skills, electron, impeccable. Removed their copies from the repo (all 21 skills-CLI copies were identical to ~/.agents/skills before deletion). That includes impeccable's 19MB bundle; upstream now installs 4.8.0 (2.3MB, engine downloaded on first run).
- `~/.claude/skills` and `~/.claude/agents` are now real directories of per-entry links (`link_each` in agents/claude/install.sh), not links to the repo. The skills CLI, tldraw, Spark and claude.ai sync write into them without touching git. Replaced the old "commit adopted skills?" prompt with a `[note]` for installed skills missing from skills.txt.
- Installer: link from ~/.agents/skills if present, else `npx -y skills@1.7.6 add <repo> -g -s <name> -a claude-code` (that copies into ~/.claude/skills and skips ~/.agents). Fails the installer if an install doesn't land. Tested both paths (removed a link, moved impeccable aside); second run is all [ok].
- Decided (Kevin): tldraw-offline and use-spark skills and the tldraw-offline subagent are left to their apps, untracked; here they were moved into ~/.claude/skills. Removed standalone brainstorming (repo, ~/.agents, lock); superpowers:brainstorming covers it. impeccable's 4 Claude subagents stay tracked, since the skill only ships Codex .toml agents.
- Found: ~/.claude/agents had been a real dir holding only tldraw-offline.md since Oct 27, so the other 7 subagents weren't loading. Fixed by the new layout.
- Why not the skills CLI lock: `experimental_install` restores project skills only, and the global lock also lists skills Claude never had (threejs, find-skills, ...).
- Revisit: on the other Mac, `git pull` deletes the tracked copies of tldraw-offline and use-spark; reinstall from the apps (tldraw: Develop → Install Agent Skills), then run dot to install/link the list. Third-party skills aren't pinned, so a fresh machine gets upstream's latest.
- Follow-up: pinned every line in skills.txt to a commit (`owner/repo#<sha> name`). The skills CLI clones a SHA via `cloneAtSha`. Each pin is the upstream commit whose skill folder tree hash equals the lock's `skillFolderHash`, i.e. exactly what was installed. Exception: impeccable had come back as 4.8.0 (unreviewed), so it's pinned to `skill-v4.7.0` (aeeb3d8) and reinstalled; it reports 4.7.0 again.
- Pinned installs record `ref` in ~/.agents/.skill-lock.json, so the installer prints a `[note]` when an installed skill's commit differs from its pin (tested by temporarily changing impeccable's pin). The 21 older installs recorded no ref and aren't checked, though their content matches the pins.
- Decided: no automatic reinstall on pin mismatch. Upgrades are manual: review upstream, change the pin, delete ~/.claude/skills/<name>, run dot. `npx skills update` is off-limits because it moves past pins.
- Follow-up: reviewed every skill location on this Mac (~/.claude/skills, ~/.agents/skills + lock, ~/.codex/skills, ~/.pi/agent/skills, claude.ai synced, plugins). Added find-skills and threejs-3d-graphics to skills.txt (pinned to the commits matching their installed tree hashes); this also links them into Claude, where they weren't before. Removed skill-creator (dupe of the synced + plugin copies), vercel-react-best-practices (dupe of the vercel plugin) and agent-browser (overlaps dev-browser) with `npx skills remove -g`. Deleted the empty ~/.codex/skills/compound-engineering.
- Revisit: herdr (herdrdev/herdr) is in ~/.agents/skills and linked for pi only, not in skills.txt; add it if Claude should get it on other machines. ~/.codex/skills/requesting-code-review is an untracked local copy of the superpowers skill.
- Follow-up: added herdr to skills.txt, pinned at 51b7064 (matches the installed tree hash); Claude now gets it too, and on a fresh machine pi gets it through ~/.claude/skills. Moved ~/.codex/skills/requesting-code-review (2 files from obra/superpowers) into agents/codex/skills/; the Codex installer links it. Vendored on purpose: it's 6KB and Codex has no skills-list installer.

## 2026-11-03: One link mechanism (option D)
- New `script/link.sh`: `link SOURCE TARGET`, POSIX, sourced by every installer. Already linked -> ok; other/broken link -> replaced; identical copy -> replaced; differing content -> moved to `TARGET.pre-dotfiles.<time>`. Never prompts, and refuses when the target is the source itself through a linked parent dir (the case that would delete the source).
- Replaced 7 separate implementations: Claude's adopt_and_link (merged real dirs into the repo, prompted on conflicts), three copies of link_with_backup (codex, philosophy, pi), warp's and herdr's own blocks, bootstrap's interactive link_file. Bare `ln -sf` calls (git, starship, bearcli, search, pi bin) overwrote real files silently; they now back up.
- `*/*.symlink` linking moved from bootstrap into script/install, so every dot repairs ~/.zshrc and the gitconfig links. bootstrap is now just the gitconfig prompt + dot.
- SOFTWARE_ENGINEERING.md was linked by three installers; now only agents/philosophy/install.sh. Deleted kit/install.sh: git already tracks bin/kit as a symlink and kit/kit as executable.
- Decided: no adopt-into-repo. A source missing from the repo is a [skip]; a local change is a backup to diff. Adoption is how third-party files kept landing in git.
- Verified: every case of link() under sh/bash/zsh in scratch; full script/install exit 0 with 54 [ok] and no link/relink/backup; no dangling links in any target dir. bootstrap's fresh-machine path wasn't run (interactive).
- Revisit: search's config.json keeps its "local file is left alone" exception on purpose.

## 2026-11-03: Option E (kit and notes-organize-tweets to own repos, pi local models deleted)
- kit -> github.com/program247365/kit (private, 18 commits kept via `git subtree split`). New tools/kit/install.sh clones to ~/.kevin/code/kit (pull --ff-only after), links ~/.kevin/bin/kit. kit still reads $DOTFILES; dot still runs `kit index`. Its 16 tests pass from the new clone.
- notes-organize-tweets -> github.com/program247365/notes-organize-tweets (private), reshaped as a skill: SKILL.md (was commands/notes-organize-tweets.md) + scripts/ (was agents/claude/tools/). The three hardcoded ~/.dotfiles paths are now script-relative. tools/notes-organize-tweets/install.sh clones, runs npm install in scripts/ (nothing installed the twitter-scraper dependency before), and links ~/.claude/skills/notes-organize-tweets.
- Decided: notes-organize-tweets follows main with a pull, not a skills.txt pin. Pins are for reviewing other people's code; for actively edited own code a pin only adds a bump per fix. Kevin can ask for a pin instead.
- Both new repos are private and cloned over SSH (skip with a note without a key), matching keeper-cli.
- pi local models deleted: preflight, install-local-models, pi-local-ensure, lib/model_catalog, LOCAL_MODELS.md, models.json.default, --install-ollama, and the pipreflight/pimodels/piensure functions. Removed ollama/apfel from pi's enabledModels and the `~/.claude/commands` prompts entry. apfel stays in the Brewfile (added in April as its own CLI). ~/.pi/agent/models.json on this Mac keeps its local providers.
- Verified: full script/install exit 0, 55 [ok], no dangling links; pi 1.5.0 runs; the skill loads in Claude; Python parses and the Node import resolves from the new clone. The tweet workflow itself wasn't run end to end.
- Other Mac, after pulling: `rm ~/.claude/commands` (now a dangling link), then dot clones both repos.

## 2026-11-14: pull main, split local changes into commits
- Rebased unpushed `make-check-repo` commit onto origin/main (41 commits behind).
- Stash pop conflicted: kept upstream settings.json plus local `opus[1m]` model; took local lazy-lock (matches installed plugins).
- Committed lazy-lock and the model change separately.
- Revisit: `~/.claude/skills` is still a symlink to the repo, so `synced/` and the old `agents/claude/tools/node_modules` show as untracked (upstream dropped their ignores). Run the installer to move to the real-dir layout, then delete the leftovers.

## 2026-11-14: migrate to real-dir skills layout on this machine
- Ran agents/claude/install.sh: ~/.claude/skills and ~/.claude/agents are now real dirs of links; claude.ai `synced/` moved there intact; pinned third-party skills installed from skills.txt.
- Deleted leftover untracked agents/claude/tools/ (old notes-organize-tweets node_modules). Working tree clean.

## 2026-11-18: Moved a project-specific skill out of dotfiles
- A skill and its worklog entries that belong to one personal project moved into that project's repo as a project-local skill. Dotfiles history was rewritten with git filter-repo (paths removed, WORKLOG/README sections stripped, emptied commits pruned) and force-pushed.
- Why: project-specific agent config belongs with the project, not in public dotfiles.
- Revisit: the other Mac's main still has the old history. After checking it has no unpushed work, fetch and hard-reset it to origin/main.

## 2026-11-23: keep agent transcripts; install agentd
- What changed
  - `agents/claude/home/settings.json`: `cleanupPeriodDays: 36500`. The default (30) was deleting Claude Code transcripts.
  - Brewfile: `program247365/tap/agentd` (public: github.com/program247365/agentd; pulls in dolt). New `agentd/install.sh` runs `agentd service install` (idempotent; skips if agentd isn't installed).
  - rules/search.md: agentd archive and the agent-memory source.
- What we decided and why
  - A large number, not 0, for cleanupPeriodDays: 0 has meant "delete aggressively" in some versions.
  - agentd's machine name is fixed on first run (v0.2.1), so upgrade every Mac to 0.2.1 before renaming one.
- What to revisit next time
  - Rerun `agents/codex/generate-agents-md.sh` after pulling, so Codex sees the search rule change.

## 2026-11-23: this Mac moved onto the rewritten history
- What changed
  - Local main reset to origin/main (the 2026-11-18 rewrite). The old local history is kept on branch `pre-rewrite-backup`; only new, non-private changes were replayed (c98a14e).
  - Removed the dangling ~/.claude/skills link left behind by the skill that moved out of dotfiles.
- What we decided and why
  - Pushing the old local commits would have restored content the rewrite removed. Dotfiles is public: no notes about private repos or servers here.
- What to revisit next time
  - Delete `pre-rewrite-backup` once nothing more is needed from it.

## 2026-11-06: Install Spark personal skill for Codex
- Installed the sole skill listed by `spark skill --list`, `use-spark` (1.4.1), into ~/.codex/skills/use-spark/SKILL.md.
- Saved the exact `spark skill use-spark` output and verified all 57,614 bytes; used the personal skills directory as requested.
- Revisit: available on the next turn; no shell files or installers changed.

## 2026-11-21: a server Mac moved to the system tailscaled for Tailscale SSH
- No dotfiles files changed. Installed the Homebrew `tailscale` formula on that Mac and ran its daemon as root (`sudo brew services start tailscale`, `tailscale up --ssh --operator=$USER`) instead of the GUI app.
- Why: the sandboxed GUI build can't run the Tailscale SSH server, and agentd syncs over a Tailscale SSH port forward. `--operator` lets `tailscale serve` run without sudo.
- Revisit: `Brewfile` still installs `cask 'tailscale-app'` everywhere; that Mac needs the formula instead (done 2026-11-23, below).

## 2026-11-23: per-machine brews (Brewfile.local)
- What changed
  - `homebrew/install.zsh` also bundles `~/.config/dotfiles/Brewfile.local` when present (never in git, like `brew-skip`). README and AGENTS.md describe it, and AGENTS.md says to keep host names out of the Brewfile.
  - On the Mac that runs the system tailscaled: `brew-skip` drops `cask 'tailscale-app'` and its `Brewfile.local` has `brew 'tailscale'`.
- What we decided and why
  - The skip file can only drop entries; swapping a cask for a formula needed a way to add one without naming the machine in a public repo. A hostname `if` in the Brewfile was the first try and never left this Mac.
- What to revisit next time
  - Older uncommitted entries above (2026-11-03 to 11-06) describe private projects; they were stripped from history in the 2026-11-18 rewrite and should not be committed as written.

## 2026-11-24: Built a private project from this directory; no dotfiles changes
- What changed
  - Nothing in this repo. The session (2026-11-21 to 11-24) ran from here but did its work in a separate private repo.
  - That repo installs its own command and Claude skill by `make install` (symlinks into `~/.local/bin` and `~/.claude/skills`); neither is managed by `dot`.
- What we decided and why
  - Kept the project's details out of this worklog because this repo is public. Its handoff and worklog live in its own repo.
- What to revisit next time
  - If the tool becomes part of the standard setup, add its install to an installer here so a fresh machine gets it.
  - `/skills` could not save settings: `.claude` in this repo is a symlinked directory and the write was refused (`SymlinkWriteRefusedError` on `.claude/settings.local.json`).

## 2026-11-24: continued the private project; no dotfiles changes
- What changed
  - Nothing in this repo. Finished the review and evaluation left open in the entry above; the work and its worklog are in the private repo.
- What we decided and why
  - Same as above: details stay out of this public worklog.
- What to revisit next time
  - Nothing new for this repo.

## 2026-11-30: finished the history-rewrite checklist on this Mac; sorted uncommitted changes
- What changed
  - This clone was already on the rewritten history (no local commits or stashes; old tips absent). Removed dangling skill links left over from the rewrite.
  - Uncommitted worklog entries about private projects moved to those projects' own worklogs. The 11-23 note about them is resolved.
  - An untracked agent rule about a private project moved into that project.
  - Maestro and Resend PATH lines, appended to `zshrc.symlink` by their installers, moved to `~/.zshrc.local`.
  - Committed the upstream impeccable agent updates and settings.json (more skills off, swift-lsp on, `model` key dropped so the default model applies).
- What we decided and why
  - Public repo: private projects stay unnamed here, as do their paths, skills, commands and hosts. Details go in their own repos.
- What to revisit next time
  - Tool installers that append to `~/.zshrc` write into this repo; move their lines to `~/.zshrc.local` when they appear.

## 2026-12-01: resolved a WORKLOG.md merge conflict
- What changed
  - Two machines had both appended worklog entries; resolved, no repo files changed.
- What we decided and why
  - Worklog entries here cover dotfiles changes only.
- What to revisit next time
  - `WORKLOG.md merge=union` in `.gitattributes` would resolve append/append conflicts like this one automatically.

## 2026-12-01: Brewfile installs Deskling
- What changed
  - Brewfile: `cask 'program247365/tap/deskling'`. It had never been listed; the Claude plugin was enabled in settings.json but the app itself was not installed by `dot`.
- What we decided and why
  - Listed with the other tap cask rather than the alphabetical block, since it needs the tap prefix.
- What to revisit next time
  - The app updates itself, so `brew upgrade` skips it unless run with `--greedy`.

## 2026-12-01: uninstalled OrbStack on this Mac
- What changed
  - No repo files changed. OrbStack was uninstalled here (it held no containers, volumes, images or machines) and its Docker context removed.
- What we decided and why
  - `cask 'orbstack'` stays in the Brewfile, and `docker/*.zsh` stay as they are: other machines still use it.
- What to revisit next time
  - This Mac has no `~/.config/dotfiles/brew-skip`, so `dot` will install OrbStack again here unless `cask 'orbstack'` is listed there.
  - No Docker engine is installed on this Mac now, so the local-ci skill cannot run here.

## 2026-12-03: default Claude model pinned to Opus 5.5
- What changed
  - `agents/claude/home/settings.json`: `"model": "claude-opus-5-5"` (was briefly `"fable"`, uncommitted).
- What we decided and why
  - The full model id rather than the `opus` alias, so the default does not move when a newer Opus ships.
- What to revisit next time
  - Switch to `"opus"` if following the latest Opus is preferred.

## 2026-12-03: Rex uses the Warp Synthgreen theme
- Added `rex/themes/Synthgreen Dark`, a Ghostty-format copy of `warp/themes/synthgreen-dark.yaml`, and imported it into Rex (`client.theme.import`) as the dark theme. Rex appearance is set to always dark.
- Why: Warp's "Synthgreen Light" has the same dark colors as the dark one, and Rex refuses a dark theme in its light slot, so always-dark is the only way to show Synthgreen all the time.
- Rex stores imported themes in its preferences (`com.superlogical.rex`), not on disk, so a new machine needs the import done once by hand. A stray "Dracula" custom theme from a first attempt is still in Rex's theme list; delete it in Rex settings.
- Revisit: add an installer that runs the import if Rex grows a scriptable way to check for an installed theme.

## 2026-12-03: Dotfiles install and configure Rex
- `rex/install.sh`: links `rex/init.lua` (moved from `~/.config/rex`), installs Rex.app from its stable update-feed DMG when missing (it has no Homebrew cask; Gatekeeper must accept the app before it is copied), then, with Rex running, imports `rex/themes/Synthgreen Dark` once and sets the dark theme, always-dark appearance, Source Code Pro 13 and a FiraCode Nerd Font fallback.
- Font: Source Code Pro, Kevin's pick. Warp never named a font, so nothing in the repo recorded it. It lacks Nerd Font icons, so the Nerd Font is only a fallback for starship's default glyphs.
- Removed the stray Dracula theme by rewriting `Workspace.customThemes` in Rex's prefs (Rex has no delete action); the running app kept the change.
- This supersedes the earlier note that the theme import is manual: the installer does it.
- Revisit: the settings step needs Rex open, so on a fresh machine `dot` prints a note and needs a second run after first launch.

## 2026-12-03: Rex matches the rest of the Warp setup
- `rex/install.sh` also sets vertical tabs and activity notifications with sound (Warp: vertical_tabs, notifications). Rex already dims inactive panes by default (70% opacity), so that one is left at the default. Setting `inactive_panes.content_opacity value=0.7` explicitly stored 0.1 (a Rex bug), so don't script it.
- zsh is in vi mode now (`bindkey -v`, KEYTIMEOUT=1, Ctrl-R kept), replacing Warp's input-editor vim mode; Rex hands input straight to zsh.
- The "Light Theme could not be completed" toast came from a failed attempt to put the dark Synthgreen theme in Rex's light slot; it was harmless.
- Kept Warp (cask, config, Claude plugin, claude() branches) as a fallback for now.
- Revisit: the global ctrl-` drop-down (Warp dedicated window) maps to Rex's Quick Terminal, whose hotkey has to be set in Rex's shortcut settings by hand. Decide on Herdr vs Rex (comparison in that session's reply).

## 2026-12-03: Herdr removed; Rex replaces it
- Removed Herdr: Brewfile entry, `herdr/`, the third-party herdr skill (skills.txt), the herdr-ticket-campaign skill, its .gitignore entry, and the Claude SessionStart hook. `migrations/2026-12-03-remove-herdr.zsh` uninstalls the formula and herdr's Claude/Codex/pi integrations and drops links into the deleted files; delete the migration once every Mac has run it. ~/.config/herdr runtime state is left alone.
- `rex/install.sh` runs `rex skill setup` (Rex's skill plus session hooks for Claude and Codex). `rex/init.lua` no longer talks about Herdr.
- Why: Rex keeps agent sessions alive and resumable itself, and Herdr inside Rex nested two multiplexers. The ticket-campaign workflow was already switched off; it's in git history if it's ever ported to Rex (it needs agent start/prompt/wait, which Rex lacks).
- `zsh/rex.zsh` rebuilds two Warp features: alias expansion on space, and an OSC 9 desktop notification when a command runs 30s or more (Rex only; skips interactive programs). Its precmd runs before starship's and returns the command's status, so starship's success/error prompt still works (checked: red after `false`, green after `true`).
- Revisit: Rex's Quick Terminal hotkey (Warp's ctrl-` dropdown) can't be scripted; it's set by hand in Rex's shortcut editor.

## 2026-12-03: Rex's Quick Terminal hotkey in dotfiles
- Kevin recorded ctrl+` for Toggle Quick Terminal (Warp's dropdown) in Rex's shortcut editor. Rex saves recorded shortcuts to `~/Library/Application Support/com.superlogical.rex/Shortcuts/shortcuts.json`; that folder is now `rex/Shortcuts`, linked by `rex/install.sh`.
- Why the folder and not the file: an app that saves by replacing its file would swap a file link for a plain file, as Warp did; a linked folder keeps the saves in the repo. init.lua bindings are a separate keymap layer and weren't shown to register system-wide hotkeys.
- Revisit: after recording another shortcut in Rex, `git status` should show `rex/Shortcuts/shortcuts.json` changed. If it doesn't, Rex replaced the link.
- Verified the same day: a test shortcut (ctrl+9) recorded in Rex landed in `rex/Shortcuts/shortcuts.json` through the folder link, so Rex's saves reach the repo. The test binding was then removed from the file.

## 2026-12-03: Warp and Herdr to Rex, wrapped up
- What changed
  - Committed and pushed: Rex installer (`rex/`), zsh vi mode / alias expansion / long-command notifications (`zsh/rex.zsh`), Herdr removal plus its migration, Warp's Source Code Pro line, and the aseprite plugin settings as their own commit.
- What we decided and why
  - One commit per concern; the aseprite plugin is unrelated to the Rex move, so it went in separately.
- What to revisit next time
  - If ^9 still moves a tab to a new window, delete the test shortcut in Rex's shortcut editor so Rex doesn't save it back.
  - Run `dot` on the other Macs (open Rex, then `dot` again for theme and font); delete `migrations/2026-12-03-remove-herdr.zsh` once all have run it.

## 2026-12-04: Rex hook refreshed; leftover Herdr skill files cleared
- `rex skill setup` from the current Rex writes `--feature-session-naming=false` into the Claude session hook, so `settings.json` was updated to match (`rex skill status` had reported it `outdated`).
- `rex/install.sh`'s theme and font step needs Remote Control on in Rex (Settings > General), not only Rex running. Without it the step fails with "Rex.app is not accepting actions".
- An untracked reference file survived the Herdr removal in `agents/claude/home/skills/herdr-ticket-campaign/`. It moved to a Bear note, and the folder and its `~/.claude/skills` link were deleted.
- Revisit: `rex/install.sh` could check for Remote Control and print a note instead of failing.

## 2026-12-04: Rex Quick Terminal settings in dotfiles
- `rex/install.sh` writes the Quick Terminal preferences with `defaults write com.superlogical.rex Workspace.quickTerminal*`: open on the active window's display, toolbar always shown, hidden during screen sharing, pinned to the top at 100% height, style inherit. Rex has no `client.setting.*` actions for these, and `defaults` works before Rex is first launched, so the step runs ahead of the "needs Rex running" exit.
- Width (100%), transparency (40%) and pane style (Comfortable) aren't in Rex's preferences, so they're Rex's defaults and aren't scripted.
- Revisit: if a later Quick Terminal change in Rex's settings doesn't show up in `defaults read com.superlogical.rex | grep quickTerminal`, Rex stores it under another key; find it before scripting it.

## 2026-12-04: Rex font size 16
- `rex/install.sh` sets Rex's terminal font size to 16 instead of 13, so it no longer matches Warp's `font_size = 13.0`; that comment was dropped. Warp's config was left as is.
- Rex's font is now SauceCodePro Nerd Font Mono (Brewfile: `font-sauce-code-pro-nerd-font`, replacing `font-fira-code-nerd-font`). Homebrew's `font-source-code-pro` is a variable font whose faces macOS names "ExtraLight ...", and text looked wrong in Rex. The Nerd Font build is one static file per weight and carries starship's icons, so Rex's fallback font was cleared and the installer no longer sets one. `font-source-code-pro` stays for Warp.
- Revisit: FiraCode stays installed on Macs that already have it (dropping it from the Brewfile doesn't uninstall it). If Rex's text still looks off, try Terminal Font Style = Regular.
- Then compared 12 popular coding fonts (Nerd Font builds) in Rex and on an HTML page side by side; Kevin kept **Hack**. Brewfile has `font-hack-nerd-font` in place of `font-sauce-code-pro-nerd-font`, and `rex/install.sh` sets `Hack Nerd Font Mono`. The trial fonts were uninstalled.

## 2026-12-04: Rex installer installs its font
- On a Mac that hadn't run `brew bundle` since the Brewfile switched to Hack, `rex/install.sh` stopped at the font step ("Hack Nerd Font Mono isn't a value ... accepts"). Because of `set -e`, the size, vertical tabs and notifications after it were skipped too, so Rex stayed on Menlo 12.
- `rex/install.sh` now installs `font-hack-nerd-font` (`FONT_CASK`) when it's missing. The step runs before the "needs Rex running" exit, so the font is installed even on a first run. The cask also stays in the Brewfile.
- Revisit: the missing-font path wasn't tested end to end, because the font had already been installed by hand on this Mac.

## 2026-12-08: Starship prompt rebuilt as a powerline bar
- `starship/config/starship.toml` is new: a two-line powerline prompt (bar on the first line, arrow on the second) using a `synthgreen` palette taken from Rex's Synthgreen Dark theme. Segments: neon green (OS, user, hostname over ssh), pink (directory), lavender (git), blue (language versions), dark purple (docker, conda, pixi), then the clock.
- Tried the Catppuccin Powerline and Gruvbox Rainbow presets side by side in Rex panes first. Neither palette suited the theme's purple-navy background, so the layout is Gruvbox Rainbow's with the theme's own colors. Of four color orders, Kevin picked the one that puts green's complement (pink) second and then cools and darkens into the background.
- Dropped from the old prompt: always-on hostname, battery, AWS profile and package version. Command duration shows as "took 3s" after the bar for commands over 2s; starship's own notification stays off because `zsh/rex.zsh` already sends one.
- Revisit: the bar needs a Nerd Font, so it will show boxes in a terminal without one. Add `$aws` back to `format` if the profile is missed.

## 2026-12-08: repo-report skill
- New own skill `agents/claude/home/skills/repo-report/`: reviews every git repo on a machine and writes one HTML report. `scripts/collect.py` gathers git state (fetching first), GitHub PRs, issues and CI runs, TODO and WORKLOG notes and recent Claude sessions, and decides each repo's state, filter tags and fact sentences by rule. `scripts/render.py` fills `template.html`, including the clickable filters on the four numbers at the top.
- Decided: the agent writes only a small notes file (lede, priorities, per-repo loose ends, patterns). Counts, tags and states come from the scripts, so two runs agree and the digest costs about 8k tokens instead of several raw dumps. Without a notes file the report still renders from facts alone.
- Decided: the skill fetches before comparing with the remote. The first hand-made report skipped that and missed two repos that were behind and one that had diverged.
- Decided: `--skip` keeps a project's transcripts unread, for projects whose data must not reach a session.
- Revisit: not linked into `~/.claude/skills` yet (run `dot` after review). The scripts were run on one Mac; the skill has not been run end to end from a fresh session. Only Claude transcripts are read, not Codex or pi. The red/amber rules are stricter than a human pass (any modified file is red).

## 2026-12-08: Starship bar colors muted
- After seeing the new prompt in a real shell, Kevin asked for it quieter. The four bar colors in `starship/config/starship.toml` are each blended 22% toward the theme background `#262335` (green `#08cf57`, pink `#cf77d1`, lavender `#ababd2`, blue `#89aed2`). Blending toward the background instead of grey keeps the hues clean.
- The prompt arrow keeps the full neon `#00ff61` (palette key `accent`) so it still matches the cursor; the first segment uses the new `green` key.
- Revisit: the clock text shares the muted lavender, so it's slightly dimmer than before. Give it its own key if it's hard to read.

## 2026-12-08: herdr migration made executable
- `migrations/2026-12-03-remove-herdr.zsh` was committed as 100644, so `dot` failed it with "Permission denied" and carried on. Mode is now 100755, matching the other migrations.
- Revisit: the migration itself has not run yet; the next `dot` runs it (stops the herdr server, removes its hooks, uninstalls the formula).

## 2026-12-08: Linux support, phase 1
- What changed
  - A file name now carries the OS it runs on: `install.sh` and `*.zsh` run everywhere, `install.darwin.sh` / `install.linux.sh` and `*.darwin.zsh` / `*.linux.zsh` on one. The 17 Mac-only installers and the three migrations took the `darwin` suffix; `git` and `starship` run on both. `script/install`, `bin/dot` (now bash) and the zshrc loader follow the rule.
  - Root `install.sh` is the unattended entry point: it links `~/.dotfiles` to the clone when needed and runs `dot` with stdin closed.
  - zsh config loads with nothing on stderr on a bare Ubuntu: tool inits and the eza/nvim aliases are guarded, `EDITOR` falls back, `BUN_INSTALL` and `PNPM_HOME` keep a value the environment set, and the Mac-only aliases, Xcode functions and `QMD_LLAMA_GPU` moved to `*.darwin.zsh`.
  - On Linux, `zsh/install.linux.sh` adds one line to `~/.bashrc` that hands interactive shells to zsh (`zsh/handoff.bash`); `DOTFILES_NO_ZSH=1` turns it off.
  - Git: on Linux `~/.gitconfig` is not linked. It stays the box's own file and gets an include of the tracked gitconfig at its top, so the box's identity and credential helper win and `git config --global` there never writes into this public repo (the first version moved the file to `~/.gitconfig.local` and linked over it, which sent later global writes into the tracked file). The tracked gitconfig now includes `~/.gitconfig.local` last. The pager and editor are `bin/git-pager` and `bin/git-editor`, which fall back when delta or nvim is missing. On Linux the dotfiles checkout gets the personal identity in its own config.
  - `macos/set-defaults.zsh` creates `~/.hushlogin`, so new terminal windows don't print "Last login". Nothing in the dotfiles had set this before.
  - `make check`: a syntax pass over every tracked shell file, then eight install cases in Ubuntu 24.04 containers (`test/linux/`).
  - From the branch review: `bash -ic 'command'` on a terminal runs its command instead of becoming zsh, a zsh that cannot start no longer ends the session, and `install.sh` says so when `~/.dotfiles` is a different checkout than the clone it was run from.
  - Verified beyond the containers: the real `dot` on the Mac from this branch (exit 0, each of 15 installers once, no link changes), and `install.sh` in two Tart VMs over real SSH sessions: Ubuntu 24.04 (no zsh, passwordless sudo) and Omarchy 4.6.0 from its aarch64 ISO. In both, two unattended runs exit 0 and the second changes nothing; the shell stays bash until zsh is installed, then interactive logins become zsh with nothing on stderr; `ssh host command`, `bash -lc` and `scp` are untouched.
- What we decided and why
  - OS in the file name instead of guards inside scripts: `ls` shows what runs where, and it extends the existing name conventions (`*.symlink`, `path.zsh`).
  - bash stays the login shell and hands off, so zsh inherits what the machine sets in `/etc/profile.d` and nothing touches `chsh`.
  - The agent installers are Mac-only for now; they come back to both OSes when they are made Linux-safe.
  - `script/install` no longer searches hidden top-level directories. It had been running every installer of a worktree under `.worktrees/` as well, so each `dot` ran most installers twice.
  - The container cases run against a fresh clone with the uncommitted work laid over it, copied into the container, so they also work from a git worktree.
- What to revisit next time
  - Phase 2: install zsh (when sudo allows) and starship, zoxide, delta and fzf on Linux, and re-ensure them per machine at first login.
  - On a box without `gh`, the tracked github.com credential helper prints `gh: not found` before the machine's own helper answers. Guard it when phase 2 touches git.
  - The zshrc still sources `script/custom_dirs.zsh` at every shell start.
  - On Omarchy the starship installer backs up Omarchy's own `~/.config/starship.toml` and links ours, and our gitconfig (included from `~/.gitconfig`) overrides Omarchy's defaults in `~/.config/git/config` where both set a key (`init.defaultBranch` becomes `main`). Decide whether that is wanted.
  - Tools that write to `~/.zshrc` still write into the tracked file on the Mac: a Homebrew upgrade of broot appended a second `source .../broot/launcher/bash/br` line during `dot`. Removed by hand.
  - The real `dot` was not run on the Mac from this branch (it was built in a worktree); run it once after merging and open a new terminal.

## 2026-12-08: make check in real Linux VMs
- What changed
  - `make check VM=<base>` (and `make vm`) runs the install cases in Tart VMs as well as in containers: `test/linux/run-vm.sh` gives each case its own copy-on-write clone of a base VM, copies the repo in over SSH, runs the case and deletes the clone. `bare` cases clone `<base>`, `zsh` cases clone `<base>-zsh`.
  - `test/linux/make-ubuntu-bases.sh` builds the Ubuntu pair and the SSH key (`~/.config/dotfiles/vm-test-key`, machine-local). The Omarchy pair is built by hand from the ISO; the `linux-vm-check` skill has the steps.
  - New own skill `linux-vm-check`: the commands, how to read a VM-only failure, building and changing bases, and the traps (Tart's VNC drops Shift, an encrypted VM has no IP until its passphrase is typed).
  - The cases no longer assume the container: they find `lib.sh` and the repo under test relative to themselves instead of at `/src`, `EDITOR` is checked against the best editor the machine has, the pager check runs on a sized pty (`on_pty`), and the dangling-link check looks only at links into `~/.dotfiles`.
  - Eight of eight pass in containers, on Ubuntu 24.04 and on Omarchy 4.6.0.
- What we decided and why
  - A clone per case, not one VM for the whole run: every case needs a machine the dotfiles have never touched, and APFS clones cost seconds and almost no disk.
  - VMs are opt-in through `VM=`. Plain `make check` stays the fast loop and needs only Docker.
  - A missing base VM fails the run. A skip would read as a pass.
  - The first Omarchy run failed two cases on Chrome's own lock symlinks, which dangle on purpose: the case was wrong, not the install. Cases must hold on a machine with a desktop on it.
- What to revisit next time
  - The Omarchy bases were made by undoing an earlier test install in an existing VM (links, the `~/.bashrc` line, `~/.gitconfig`, zsh removed), not from a fresh ISO install. Rebuild them from the ISO if a result looks off.
  - `dotfiles-ubuntu` and `dotfiles-omarchy`, the VMs from the first manual tests, are no longer used and can be deleted.

## 2026-12-08: Omarchy base VMs rebuilt from the ISO
- The two Omarchy bases are now a fresh install from the 4.6.0 aarch64 ISO (user `dev`, sshd enabled, port 22 open, the test key), replacing the ones made by undoing a test install. The `-zsh` twin is a clone of it with zsh from pacman. All eight cases pass on them.
- This supersedes the first "revisit" item of the entry above.

## 2026-12-04: Put the rex CLI on PATH outside Rex panes
- rex/install.darwin.sh links Rex's bundled CLI into `~/.local/bin/rex`.
  Rex only puts `rex` on PATH inside its own panes; `rex -S ssh://...` runs it
  non-interactively on the far end and fails with "unexpected end of JSON
  input" when it's missing.

## 2026-12-09: dot --status
- New read-only `dot --status` (`script/status.py`, stdlib Python 3.9+): is this machine caught up with the repo? Sections: repo vs origin, last dot run vs HEAD, Homebrew, links, Claude skills, leftover `.pre-dotfiles` backups. Exit 0 caught up, 2 not, 1 broken. `--offline`, `-v`, `--html` (page in `~/.local/state/dotfiles/status.html`).
- `dot` now records `last-run` (commit, time, status, os) and every `link` call (`links`) in `~/.local/state/dotfiles/`. A dot that stops before the installers finish leaves the old record.
- Decided: Python, not bash, because one data model renders to terminal and HTML. Links come from the record `link()` writes, because half the `link` calls pass variables. Uncommitted files, unpushed commits, extra brews and unlisted skills are info only, so "caught up" means "got the repo's changes". Extra brews collapse to one line (this Mac has 321).
- `make check` runs the unit tests (`make status`); `test/linux/cases/status.sh` covers it end to end; the test image has python3. Design and plan: `docs/superpowers/specs/` and `docs/superpowers/plans/` (2026-12-09).
- Revisit: npm, cargo and curl installs are only covered indirectly (their installer changed since the last dot). Links from installers show as unknown on each Mac until `dot` runs once with this change. Not yet run in the Tart VMs (Tart isn't installed on this Mac).

## 2026-12-10: repo-report: skip covers worklogs, scan every repo folder
- First run from a fresh session worked end to end, but showed two gaps. `--skip` only kept transcripts unread, so a skipped repo's `WORKLOG.md` still reached the session; `collect.py` now leaves that repo's WORKLOG and TODO unread too and the footer says so. The skill also did not say which directories to scan, so the fresh run missed a repo outside the code folder; `SKILL.md` now says to scan every folder that holds repos and list them under Limits.
- Decided: `--skip` matches on the repo path as well as the transcript folder name, so a skipped repo with no transcripts is still marked as skipped.
- Revisit: the fix was checked with an offline run of both scripts, not with another fresh session.

## 2026-12-10: Brewfile failures no longer pass silently
- The first real `dot --status` on a Mac found three Brewfile entries missing after a clean `dot`. Cause: `homebrew/install.zsh` ended with `exit 0`, so `brew bundle` failures never reached `dot` (`fzf-make` had been missing for a year). It now exits nonzero on a failed bundle; `dot` keeps going but records the run as failed, so `dot --status` shows it.
- `dot --status` also reports entries `brew bundle check` says "need to be linked", not only uninstalled ones. Example: coreutils installs a `gfold` (GNU fold) that blocks linking gfold the git tool; `brew link --overwrite gfold` takes the name back.
- Apps installed by hand before their cask was added (Tailscale, Deskling) make `brew bundle` fail; `brew install --cask --adopt <cask>` hands them to Homebrew. Tailscale's cask runs a pkg installer, so it needs sudo in a real terminal.
- Revisit: the bundle-failure change is Mac-only and has no automated test; confirm with the next `dot` on each Mac. A coreutils upgrade may take `gfold` back.

## 2026-12-08: Linux support phase 1 merged; dot run on the Mac
- What changed
  - `linux-support` was fast-forwarded into main and pushed. The worktree it was built in is removed.
  - `dot` was run on the Mac from the merged main: no failures, and the only new link was `~/.claude/skills/linux-vm-check`. This closes the last "revisit" item of the phase 1 entry.
  - `TODO.md` at the repo root now holds the known gaps (credential-helper noise without `gh`, tools writing into the tracked `~/.zshrc`, weak assertions in the `handoff` and `git` cases, the quiet zsh skip in `script/check-syntax`).
- What to revisit next time
  - The `2026-09-04-claude-code-native-installer` migration skips itself when `dot` runs inside an agent session. Run `dot` once from a plain shell.
  - The merged local branch `linux-support` and the unused VMs `dotfiles-ubuntu` and `dotfiles-omarchy` can be deleted.
  - The two Omarchy questions from the phase 1 entry (our starship.toml and gitconfig winning over Omarchy's) are still open.

## 2026-12-14: bear-notes skill: tag index drift
- What changed
  - `agents/claude/home/skills/bear-notes/SKILL.md` has a "Tag Index Drift" section: the check to run after tag edits, and the no-change `bearcli edit` that makes Bear re-parse a note's tags.
- What we decided and why
  - Notes showed under Untagged with their tags still in the text, because Bear's tag index had lost those tags. A no-change edit re-links a note without touching its body or modified date. `bearcli tags add` is not used for this: it appends a duplicate tag to the body.
- What to revisit next time
  - The cause is unknown, so it can come back. If it does, note the Bear version and report it upstream.

## 2026-12-20: iphone-home-screen skill (Apple Configurator)
- What changed
  - New own skill `agents/claude/home/skills/iphone-home-screen/`: reads a USB-connected iPhone's home screen with Apple Configurator's bundled `cfgutil`, reports it with app names (`scripts/layout.py`), checks a proposed layout before it is written (`scripts/check.py`), and applies it with `cfgutil set-icon-layout` after a yes, or walks through Modify → Home Screen Layout in Configurator.
  - Linked into `~/.claude/skills` with `link` (the installer's `link_each` does the same on the next `dot`).
- What we decided and why
  - Names come from `cfgutil get installedApps`, not an App Store lookup: no network, and web apps resolve too (their layout id is the suffix of `com.apple.WebKit.PushBundle.<id>`).
  - `cfgutil get` exits non-zero even on success, so `layout.py` trusts parseable JSON with no per-device errors.
  - cfgutil reports no widgets. `[""]` slots and pages with no icons are treated as widgets and `check.py` refuses a plan that moves or fills them.
  - Tested once with a fresh agent against a real phone (read only); its gaps (rule checks, paths, page capacity, URL web clips, duplicate names) were fixed.
- What to revisit next time
  - `set-icon-layout` on an unsupervised phone is untested: does it apply, and do widgets survive? The skill falls back to the Configurator window.
  - Configurator isn't in the Brewfile (installed from the App Store page by hand, since `mas install` needs sudo and a terminal).
  - Applying a layout deletes every widget: the window's Apply was used once on the real phone (Configurator 2.21) and the widget page came back empty. The layout format has no widgets and nothing in Configurator keeps them. The skill now warns before any apply and has Kevin screenshot his widget pages first; re-adding them is by hand on the phone.
  - IconShuffle (github.com/YakupEmreYerli/ios-homescreen) says it keeps and moves widgets through the phone's SpringBoard service, with backup and rollback. Untested here; if a read shows the widgets, move the skill's read and apply steps to it.

## 2026-12-21: iphone-home-screen skill moved to IconShuffle
- What changed
  - The skill now reads and writes with `iconshuffle` instead of `cfgutil`, and says never to apply a layout with Apple Configurator. This replaces the approach in the 2026-12-20 entry.
  - New `tools/iconshuffle/install.darwin.sh` installs it with `uv tool install`, pinned to a reviewed commit (it isn't on PyPI). The skill links to the tool's agent guide at the same commit: change both together.
- What we decided and why
  - Configurator's layout format has no widgets, so an apply deletes them. IconShuffle uses the phone's SpringBoard service, which lists them. Two writes on iOS 27.2.1 (one from its editor, one with `push`) verified and kept every widget.
  - The 2026-12-20 entry is wrong about `[""]` entries: they are second icons of an app (Clock, Notes), not widget slots.
  - A move Kevin names is pushed without a second question when `check` lists only that move. Anything larger is shown first.
- What to revisit next time
  - uv is installed with Homebrew but isn't in the Brewfile, so on a new Mac the installer skips with a note.
  - The tool is a small beta project on macOS and the layout format is Apple's and undocumented: pull and check again after an iOS update.
- Later the same day: preview and helpers
  - Anything bigger than one named move is now previewed: the skill saves the plan as a layout file and opens `iconshuffle editor`, where Import loads it as a draft and Apply writes it.
  - Three helpers: check my phone, what's new, fix one folder. The skill offers one of them, once per session, after other work on the phone. No scheduled check for now.
  - `scripts/phone.py` reads IconShuffle's saved pulls (never the phone) for the reports. The last review is kept per phone in `~/.local/state/iphone-home-screen/`.
  - Used for real the same day: Kevin imported a three-part plan in the editor and applied it. A reread matched the plan, with every widget and web clip kept.

## 2026-12-10: search rule updated for kpr indexing and doctor's new checks
- What changed
  - `agents/claude/rules/search.md`: the index holds every kpr bookmark (incremental, with an automatic full refresh every 30 days); doctor tests the kpr and stoa logins and reports the last build's per-source counts and failures; the index does not match URLs. Regenerated the Codex copy.
- What we decided and why
  - Agents should run `search doctor` before concluding something isn't in Kevin's corpus: a dead source used to look like no results.

## 2026-12-24: install which-model
- What changed
  - Brewfile: `program247365/tap/which-model` (public: github.com/program247365/which-model). New `which-model/install.darwin.sh` runs `which-model schedule install` (a LaunchAgent that refreshes every 6 hours and notifies) and `which-model skill install` (Claude Code and Codex). Skips if the command isn't installed.
- What we decided and why
  - The skill is copied by the tool, not kept in `agents/claude/home/skills`, so a brew upgrade followed by `dot` updates it.
  - The LaunchAgent saves the PATH of whatever ran the installer. Run it from a normal login shell, not from inside Claude Code, whose PATH has per-session folders.
- What to revisit next time
  - Whether "a tool is behind" notifications come too often, since Claude Code releases often.

## 2026-12-25: qmd installer repairs a Homebrew node that won't start
- What changed
  - `tools/qmd/install.darwin.sh` runs `node --version` and, if it fails, `brew upgrade node`. If node still won't start it skips with a note. Before, it only checked that the file existed.
- What we decided and why
  - The 5:00 AM qmd sync failed on 2026-12-24 with `dyld: Library not loaded: libllhttp.9.4.dylib`: another install had upgraded `llhttp` to 9.5 and left node linked to the old one. `brew upgrade node` fixed it. Shells use mise's node, so only qmd noticed.
- What to revisit next time
  - The repair only happens when `dot` runs. The 5:00 AM job itself still fails, and says so only in `~/Library/Logs/qmd-sync.log`.

## 2026-12-25: the 5:00 AM qmd sync repairs node itself
- What changed
  - `tools/qmd/ensure-node.darwin.sh` holds the node repair. The installer and the new `tools/qmd/sync.darwin.sh` both use it, and the LaunchAgent now runs `sync.darwin.sh` (repair, then `search update qmd`). Run `dot` on another Mac to get the new agent.
- What we decided and why
  - If node still won't start, the job exits 1 without syncing, so the scheduler shows it as failed.
  - Tested against a fake `brew` (healthy, repaired, still broken) and by starting the real agent with a healthy node. A real `brew upgrade node` from launchd has not happened yet.
- What to revisit next time
  - `brew upgrade node` can't help if no newer node is out yet; the log then suggests `brew reinstall node`.

## 2026-12-27: agentd installer skips a Mac that already runs agentd
- What changed
  - `agentd/install.darwin.sh` no longer runs `agentd service install` when `~/Library/LaunchAgents` has another agent with `agentd` in its file name.
- What we decided and why
  - Installing both started a second `agentd serve` on the same port, which failed and restarted over 159,000 times without anyone noticing. Unloading it by hand wasn't enough: every `dot` put it back.
- What to revisit next time
  - The check goes by file name, so an agent that runs agentd under another name isn't noticed.

## 2026-12-31: the Bash guard blocks a launchctl bootout that would log the user out
- What changed
  - `agents/claude/hooks/guard-destructive.sh` blocks `launchctl bootout` when it names no job, or when the job name is a path, a variable or a command. A written-out name (`gui/501/com.example.job`) or plist path still works.
  - New `test/hooks/` tests, run by `make hooks` and `make check`. The hook had no tests before.
- What we decided and why
  - An agent session cleaning up one test job passed a file path where the job name goes. macOS read it as the user's whole domain, stopped everything and ended the login.
  - The path was in a variable, which the hook can't see into, so a name that is only a variable is blocked too, even when it is harmless. The message says to write the name out.
- What to revisit next time
  - The hook is switched on only in this repo's project settings (`agents/claude/project/settings.local.json`), so sessions in other repos don't run it. Codex and pi don't either.
  - It reads the command as text, so writing a script or message that contains a blocked command through Bash is also refused. Use the file editing tools for that.

## 2027-01-01: dot repairs Homebrew packages left with missing libraries
- What changed
  - New `homebrew/repair-linkage`, run by `homebrew/install.zsh` after `brew bundle`: finds installed formulae with missing libraries (`brew linkage --test`), upgrades only those, checks again, and fails the run if any are still broken. Tests in `test/homebrew/` use a fake `brew` (`make homebrew`, also part of `make check`).
  - On the Mac: upgraded bat, cocogitto, eza, git-delta, gitui, node and rust, then fastlane, ffmpeg@4 and libheif (with the new script), then cocoapods.
- What we decided and why
  - A `dot` run upgraded gfold, which brought in libgit2 2.0 and llhttp 9.5. cargo and node were still linked to the old versions and died at launch, so the livediff and search installers failed. The qmd fix of 2026-12-25 covers only node; this covers every formula. `ensure-node` stays, because the 5:00 AM sync runs without `dot`.
  - Not a plain `brew upgrade`: that would have moved 184 packages, some by a major version.
- What to revisit next time
  - The check only sees missing libraries. Upgrading fastlane moved ruby to 4.1 and broke cocoapods through its gems, which it did not report; `brew upgrade cocoapods` fixed it.
  - Confirm with the next full `dot` on each Mac: the repair step has only been run on its own.

## 2027-01-01: Warp removed
- What changed
  - Gone from the repo: the `warp` cask, `warp/` (installer, settings, themes, tab configs), the Warp plugin and marketplace in Claude's settings, and the Warp branches in the `claude()` wrapper, which still sets the tab title.
  - New migration `2027-01-01-remove-warp.darwin.zsh` uninstalls the app on each Mac with `brew uninstall --zap`, which moves its data, including `~/.warp`, to the Trash. It skips itself when `dot` runs inside Warp.
  - On the Mac: ran the migration, and uninstalled `cloudflare-warp` (the VPN, unrelated, never in the Brewfile).
- What we decided and why
  - Warp was kept as a fallback in the 2026-12-03 move to Rex. Kevin no longer needs one. The Synthgreen theme lives on in `rex/themes`.
- What to revisit next time
  - macOS doesn't let brew trash `~/Library/Group Containers/2BBY89MBSN.dev.warp`; delete it in Finder.
  - Delete the migration once every Mac has run it.

## 2027-01-01: one Homebrew tap conflict failed every upgrade
- What changed
  - Brewfile: `apfel` is now `arthur-ficial/tap/apfel`.
  - `rex/install.darwin.sh` runs `rex skill setup --session-naming`. Without the flag, setup keeps the machine's saved choice, which kept putting `--feature-session-naming=false` back into `settings.json`.
  - New `rust/path.zsh` puts `~/.cargo/bin` on PATH. `livediff` was installed but not found: Homebrew's rust creates no `~/.cargo/env` for `~/.zshenv` to source.
  - On the Mac: reinstalled the find-skills and impeccable skills at their pins for Claude, Codex and pi.
- What we decided and why
  - homebrew/core now has an `apfel` too, so the bare name pointed there while the installed one came from the tap. Homebrew refuses to mix them, and that one error failed all 29 upgrades in the batch. The full name keeps the author's tap and needs no uninstall on other Macs.
- What to revisit next time
  - `dot --status` says to delete `~/.claude/skills/<name>` when a pin can't be verified. That does nothing when the skill is a link into `~/.agents/skills`: `dot` links the old copy again. The copy there has to go too, and Codex and pi share it.
  - mise could not verify pnpm's download (attestation error); check again once `dot` has upgraded mise.

## 2027-01-02: the same tap conflict in bun, and the rest of the Brewfile checked
- What changed
  - Brewfile: `noahgorstein/tap/jqp` is now `jqp`, its new name in homebrew/core. The old name still worked, with a warning.
  - On the Mac: replaced `bun` from the `oven-sh/bun` tap with homebrew/core's, which is what the Brewfile names.
- What we decided and why
  - Homebrew reports only one tap conflict at a time, so fixing `apfel` let the next `dot` fail on `bun`. All 55 formulae were then compared with the tap they were installed from; no others differ.
  - The next full `dot` finished clean: bundle complete, no missing libraries, `dot --status` all caught up. The upgraded mise also installs pnpm, which closes the attestation error from the last entry.
- What to revisit next time
  - A Mac that has homebrew/core's `apfel` hits the conflict the other way round: run `brew uninstall apfel` there before `dot`.
