#!/usr/bin/env python3
"""Facts about the iPhone home screen, from iconshuffle's newest pull.

  phone.py check         what makes things hard to find
  phone.py new           apps and web clips added since the last review
  phone.py new --mark    the same, then record the review

Never talks to the phone: run `iconshuffle pull` first. Until a review is
recorded, `new` compares with the oldest pull of the same phone.
"""
import json
import os
import plistlib
import sys
from datetime import timezone
from pathlib import Path

DATA = Path(os.environ.get("IOS_HOMESCREEN_DATA_DIR")
            or Path.home() / "Library/Application Support/ios-homescreen")
REVIEWED = Path(os.environ.get("XDG_STATE_HOME")
                or Path.home() / ".local/state") / "iphone-home-screen"
FOLDER_MAX, PAGES_MAX, PAGE_CELLS = 9, 3, 24
WIDGET_CELLS = {"small": 4, "medium": 8, "large": 16}


def load(path):
    with open(path, "rb") as f:
        return plistlib.load(f)


def local(pull):
    return pull["created"].replace(tzinfo=timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M")


def is_folder(item):
    return item.get("listType") == "folder"


def is_widget(item):
    return item.get("iconType") == "custom" or item.get("elementType") == "widget"


def is_extra_icon(item):
    """A second icon of an installed app, added on purpose."""
    return item.get("iconType") == "app"


def placed(pull):
    """Yield (item, place, folder name or None) for every icon; widgets too."""
    for number, items in enumerate(pull["state"]):
        place = f"page {number}" if number else "dock"
        for item in items:
            if is_folder(item):
                for page in item["iconLists"]:
                    for inner in page:
                        yield inner, place, item.get("displayName", "")
            else:
                yield item, place, None


def name_of(item, apps):
    ident = item.get("bundleIdentifier") or item.get("displayIdentifier")
    return item.get("displayName") or apps.get(ident, {}).get("name") or ident


def things(pull):
    """id -> name of every visible app, and every web clip on the screen."""
    found = {i: a["name"] for i, a in pull["apps"].items() if not a.get("hidden")}
    for item, _, _ in placed(pull):
        if "webClipURL" in item:
            found[item["displayIdentifier"]] = name_of(item, pull["apps"]) + " (web clip)"
    return found


def check(pull):
    apps, pages = pull["apps"], pull["state"][1:]
    folders = [(len(sum(i["iconLists"], [])), i.get("displayName", ""), f"page {n}" if n else "dock")
               for n, items in enumerate(pull["state"]) for i in items if is_folder(i)]
    print("Folders by size:")
    for size, name, place in sorted(folders, reverse=True):
        note = "  <- too big" if size > FOLDER_MAX else "  <- one item" if size == 1 else ""
        print(f"  {size:3}  {name or '(no name)'} ({place}){note}")

    print(f"\nPages: {len(pages)}" + (f"  <- more than {PAGES_MAX}" if len(pages) > PAGES_MAX else ""))
    for number, items in enumerate(pages, 1):
        loose = [name_of(i, apps) for i in items if not is_folder(i) and not is_widget(i)]
        widgets = [i for i in items if is_widget(i)]
        used = len(items) - len(widgets) + sum(WIDGET_CELLS.get(i.get("gridSize"), 4) for i in widgets)
        note = "  <- nearly empty" if used <= PAGE_CELLS // 4 else ""
        print(f"  page {number}: {PAGE_CELLS - used} free cells, {len(widgets)} widgets, "
              f"loose icons: {', '.join(loose) or 'none'}{note}")

    spots = {}
    for item, place, folder in placed(pull):
        if not is_widget(item) and not is_extra_icon(item):
            where = f"{folder} folder, {place}" if folder is not None else place
            ident = item.get("webClipURL") or item.get("displayIdentifier")
            spots.setdefault(name_of(item, apps), []).append(f"{where} [{ident}]")
    print("\nDifferent items with the same name:")
    for name, where in sorted(spots.items()):
        if len(where) > 1:
            print(f"  {name}: {'; '.join(where)}")

    offloaded = [f"{name_of(item, apps)} ({f'{folder} folder, ' if folder is not None else ''}{place})"
                 for item, place, folder in placed(pull)
                 if apps.get(item.get("displayIdentifier"), {}).get("offloaded")]
    print(f"\nOffloaded (by iOS when unused, or by hand) but still on the screen: {len(offloaded)}"
          + ("  <- could go" if offloaded else ""))
    for line in offloaded:
        print(f"  {line}")


def new(pulls, mark):
    newest = pulls[-1]
    now = things(newest)
    record = REVIEWED / f"reviewed-{newest['device']['udid']}.json"
    if record.exists():
        saved = json.loads(record.read_text())
        before, since = set(saved["ids"]), saved["at"]
    else:
        before, since = set(things(pulls[0])), f"{local(pulls[0])} (oldest pull, no review yet)"
    where = {}
    for item, place, folder in placed(newest):
        if not is_widget(item):
            where.setdefault(item.get("displayIdentifier"), f"{folder} folder, {place}" if folder is not None else place)
    added = sorted((now[i], where.get(i, "App Library only")) for i in now.keys() - before)
    print(f"Added since {since}: {len(added)}")
    for name, place in added:
        print(f"  {name}: {place}")
    if mark:
        record.parent.mkdir(parents=True, exist_ok=True)
        record.write_text(json.dumps({"at": local(newest), "ids": sorted(now)}))
        print("Review recorded.")


def main():
    args = sys.argv[1:]
    if args not in (["check"], ["new"], ["new", "--mark"]):
        sys.exit(__doc__)
    paths = sorted((DATA / "pulls").glob("pull-*.plist"))
    if not paths:
        sys.exit("No pull yet: run `iconshuffle pull` first.")
    newest = load(paths[-1])
    print(f"From the pull of {local(newest)}\n")
    if args == ["check"]:
        return check(newest)
    udid = newest["device"]["udid"]
    oldest = next(p for p in map(load, paths) if p["device"]["udid"] == udid)
    new([oldest, newest], "--mark" in args)


if __name__ == "__main__":
    main()
