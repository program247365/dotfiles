---
name: iphone-home-screen
description: Use when Kevin wants to organize, tidy, rearrange or audit his iPhone home screen from the Mac, find where an app or icon is, move apps, widgets, folders or pages around, preview or undo such a change, check the phone for clutter, see which apps are new, split up a messy folder, or mentions IconShuffle, Apple Configurator, cfgutil or "Home Screen Layout".
---

# iphone-home-screen: find, plan and move what's on Kevin's iPhone

`iconshuffle` reads the home screen into a text file, checks an edited copy,
and writes it back with a backup, a verifying reread and automatic rollback.
It keeps widgets.

**Never write a layout with Apple Configurator or `cfgutil set-icon-layout`.**
Their format has no widgets, and applying one deleted all of Kevin's.

Before the first edit in a session, read the tool's agent guide. It has the
layout format, limits, JSON shapes and what each error code means:
https://github.com/YakupEmreYerli/ios-homescreen/blob/1e5af2c8bb351a95c089bb6a38763ca400ab4f8a/docs/agent-guide.md

Not installed: `sh ~/.dotfiles/tools/iconshuffle/install.darwin.sh`.

## 1. Read

The phone must be on a cable, unlocked, and trusting this Mac.

```bash
OUT="<session scratchpad>/iphone"; mkdir -p "$OUT"
iconshuffle pull "$OUT/layout.toml"      # read-only
iconshuffle apps "spotify"               # where is an app? (from the newest pull)
grep -n -i "recipes" "$OUT/layout.toml"  # where is a web clip?
```

A pull from this conversation is fresh enough to answer "where is X?". In
`apps`, "page 3, position 5, folder Finance (position 5)" gives the folder's
spot on the page, then the app's spot in the folder.

`apps` leaves out web clips (sites saved to the home screen) and still exits 0,
so search `layout.toml` before saying something isn't on the phone.

Two read-only reports on the newest pull:

```bash
SKILL=~/.claude/skills/iphone-home-screen
python3 "$SKILL/scripts/phone.py" check   # folder sizes, free cells, doubles, offloaded apps
python3 "$SKILL/scripts/phone.py" new     # added since the last review
```

Pull again before every new edit, into a new file: Kevin also moves things on
the phone and in the editor.

## 2a. A move Kevin named

"Move X to the Y folder": edit the pulled file, then run `iconshuffle check`.

- `check` lists only that move: his request was the yes. Push it. (The agent
  guide asks for a second yes; for a single move he named, this rule wins.)
- `check` says push would change nothing: it's already there. Tell him where.
- `check` lists anything else, or the folder or app isn't there or matches
  more than one: show him and ask.

## 2b. "Organize my phone"

Ask for his 8-12 most-used apps unless he already said. Then edit a copy of
the pulled file and give him:

1. **What's wrong now**: 3-6 bullets (folders over 9 apps, related apps split
   across places, pages holding one item, names that don't say what's inside).
2. **Proposed layout**: the dock, then each page, by display name.
3. **Going to the App Library**: every app leaving the home screen.
4. **The size of the change**: the summary line `check` prints.

What makes apps findable:

- Dock: the 4 used most. Page 1 and 2: daily apps as single icons.
- Folders named for the job in one short word ("Money", "Kids"), 2-9 apps.
- At most 3 pages; rarely opened apps go to the App Library.
- Every widget stays at its page and position unless he asks to move it.

Then preview it (section 3).

## 2c. Helpers

All three start with a fresh pull, and end in a preview if he wants a fix.

- **"Check my phone"**: run `phone.py check`. Reply with the 3 fixes that would help
  him most, one line each, and ask which to do. Pick different kinds of
  problem (an overfull folder, a nearly empty page, offloaded apps), not three
  folders, and make sure the free cells allow all three together. Mention the
  rest only as a count.
- **"What's new?"**: run `phone.py new`. Give each app or web clip a suggested folder
  that already exists; propose a new folder only for 2 or more that fit
  nowhere. Run `phone.py new --mark` just before you send the list, also when it's
  empty, so next time starts from here. The first time, say it can only see back to the oldest pull.
- **"Fix one folder"**: only that folder's items move. Split it by job, use
  existing folders with room before making new ones, and check the page has
  cells for the new folders. List what would go to the App Library.

**Offer them.** After answering anything here that isn't one of these helpers or
a full reorganization, run both reports on the pull you already have. If `phone.py new` lists something, or `phone.py check`
marks anything `<-`, end the reply with one line offering the single most useful
helper, with the fact behind it: "Utilities holds 50 items. Want me to split
it up?" One offer per session; if he ignores or declines it, don't repeat it.

## 3. Preview, then write

**A single move he named**: push it.

```bash
iconshuffle check "$OUT/layout.toml"
iconshuffle push "$OUT/layout.toml" --yes
```

**Anything bigger**: show it on a picture of his phone first.

```bash
iconshuffle check "$OUT/plan.toml"                # must say "is valid"
cp "$OUT/plan.toml" ~/Downloads/iphone-plan.toml  # easy to find in the file picker
iconshuffle editor                                # run in the background
```

The editor opens in his browser showing the phone as it is now. Tell him:
click **Import**, choose `iphone-plan.toml` in Downloads, look through the
pages and the change list, drag anything he'd rather have elsewhere, then
click **Apply** to write it, or close the tab to drop it. His Apply is the
yes: don't also push. If he'd rather you write it, push `plan.toml` after he
says so; that leaves out anything he dragged in the editor.

When he says he applied it, or after your push: pull once more into a new
file, confirm the change and that the widget count is the same, and tell Kevin what changed and the backup's name.

If the editor was open during a push, tell him to reload it.

- **Undo**: `iconshuffle backups`, then after his yes
  `iconshuffle restore <name> --yes`. A restore puts back everything as of
  that backup, later moves included, so say what else it would undo.
- **Kevin wants to drag things himself**: run `iconshuffle editor` in the
  background. It opens in his browser and writes only when he clicks Apply.

## Limits worth telling him

- It can't create or resize widgets, or delete web clips: that's done on the
  phone.
- A write can reset which widget a stack shows and close gaps between icons,
  and it makes hidden home screen pages visible again.
- A second icon of an app shows up as `webapp` with the comment "extra icon".
