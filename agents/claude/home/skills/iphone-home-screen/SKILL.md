---
name: iphone-home-screen
description: Use when Kevin wants to organize, tidy, rearrange or audit his iPhone home screen from the Mac, find where an app or icon is, move apps, widgets, folders or pages around, undo such a change, or mentions IconShuffle, Apple Configurator, cfgutil or "Home Screen Layout".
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

`apps` leaves out web clips (sites saved to the home screen) and still exits 0,
so search `layout.toml` before saying something isn't on the phone.

Folder sizes, largest first:

```bash
python3 - "$OUT/layout.toml" <<'PY'
import sys, tomllib
t = tomllib.load(open(sys.argv[1], "rb"))
places = [("dock", t["dock"])] + [(f"page {n}", p) for n, p in enumerate(t["pages"], 1)]
rows = [(len(i.get("items") or sum(i.get("pages", []), [])), i["name"], where)
        for where, p in places for i in p["items"]
        if isinstance(i, dict) and i["type"] == "folder"]
for row in sorted(rows, reverse=True): print(*row, sep="\t")
PY
```

Pull again before every new edit, into a new file: Kevin also moves things on
the phone and in the editor.

## 2a. A move Kevin named

"Move X to the Y folder": edit the pulled file, then run `check`.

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

Then ask before writing, naming the phone and the change.

## 3. Write

```bash
iconshuffle check "$OUT/layout.toml"
iconshuffle push "$OUT/layout.toml" --yes
```

Pull once more into a new file, confirm the change and that the widget count
is the same, and tell Kevin what changed and the backup's name.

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
