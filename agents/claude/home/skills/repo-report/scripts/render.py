#!/usr/bin/env python3
"""Render the HTML report from collect.py's facts file.

With no notes file the report is built from facts alone. A notes file adds
what only a reader can supply; every key is optional:

    {
      "lede": "Two or three sentences.",
      "priorities": [{"title": "repo: do this.", "body": "Why.", "tag": "disk"}],
      "repos": {"repo-name": {"state": "red", "notes": ["A loose end."]}},
      "across": [{"title": "Pattern", "body": "What and where."}],
      "footer": "Anything else the reader should know about the review."
    }

Text may use `backticks` for code. Counts, tags and filters are always
computed here, never taken from notes.

    render.py FACTS.json [NOTES.json] [-o REPORT.html]
"""
import argparse
import datetime
import html
import json
import os
import re
import string

HERE = os.path.dirname(os.path.abspath(__file__))
GROUPS = [("red", "r", "Needs action"), ("amber", "a", "Loose ends"), ("green", "g", "Clean")]


def rich(text):
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(text, quote=False))


def day(iso, year=False):
    try:
        date = datetime.date.fromisoformat(iso[:10])
    except ValueError:
        return iso
    return f"{date.day} {date.strftime('%B %Y' if year else '%b')}"


def attr(tags):
    return f' data-t="{" ".join(tags)}"' if tags else ""


def row(dot, name, when, tags, lines):
    items = "\n  ".join(f'<li{" class=\"m\"" if muted else ""}>{rich(text)}</li>'
                        for text, muted in lines)
    return (f'<div class="repo"{attr(tags)}><span class="dot {dot}"></span>'
            f'<div class="name">{html.escape(name)}<small>{when}</small></div><ul>\n'
            f'  {items}</ul></div>')


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("facts")
    parser.add_argument("notes", nargs="?")
    parser.add_argument("-o", "--out")
    args = parser.parse_args()

    data = json.load(open(args.facts))
    notes = json.load(open(args.notes)) if args.notes else {}
    repos = data["repos"]
    by_name = {repo["name"]: repo for repo in repos}
    for name in notes.get("repos", {}):
        if name not in by_name:
            parser.error(f"notes mention a repo that was not scanned: {name}")

    for repo in repos:
        extra = notes.get("repos", {}).get(repo["name"], {})
        repo["notes"] = extra.get("notes", [])
        if extra.get("state"):
            repo["state"] = extra["state"]
        elif repo["state"] == "green" and repo["notes"]:
            repo["state"] = "amber"

    groups = []
    for state, dot, label in GROUPS:
        members = [repo for repo in repos if repo["state"] == state]
        rows, quiet = [], []
        for repo in members:
            lines = ([(text, False) for text in repo["facts"]]
                     + [(text, True) for text in repo["notes"] + repo["muted"]])
            if state == "green" and not repo["notes"]:
                quiet.append(repo)
            else:
                rows.append(row(dot, repo["name"], day(repo["last_date"]), repo["tags"],
                                lines or [("Level with the remote.", True)]))
        for start in range(0, len(quiet), 4):
            chunk = quiet[start:start + 4]
            dates = sorted(repo["last_date"] for repo in chunk)
            when = day(dates[0]) if dates[0] == dates[-1] else f"{day(dates[0])} – {day(dates[-1])}"
            rows.append(row(dot, " · ".join(repo["name"] for repo in chunk), when, [],
                            [("Level with the remote, nothing pending.", True)]))
        if rows:
            groups.append(f'<div class="group">\n<div class="label"><span class="dot {dot}">'
                          f'</span>{label}</div>\n' + "\n".join(rows) + "\n</div>")

    disk = [repo for repo in repos if "disk" in repo["tags"]]
    failing = [repo for repo in repos if "ci" in repo["tags"]]
    with_merged = [repo for repo in repos if repo["merged_branches"]]
    merged = sum(repo["merged_branches"] for repo in with_merged)

    priorities = notes.get("priorities")
    if not priorities:
        priorities = [{"title": f"{repo['name']}: {repo['facts'][0]}",
                       "body": " ".join(repo["facts"][1:3]),
                       "tag": next((t for t in ("disk", "ci") if t in repo["tags"]), "")}
                      for repo in repos if repo["state"] == "red" and repo["facts"]][:8]
    priority_items = "\n".join(
        f'  <li{attr([p["tag"]] if p.get("tag") else [])}><div><strong>{rich(p["title"])}</strong>'
        f'\n    <p>{rich(p.get("body", ""))}</p></div></li>' for p in priorities)

    cards = []
    if merged:
        where = ", ".join(f"{repo['name']} {repo['merged_branches']}" for repo in with_merged)
        cards.append(('branches', "Merged branches",
                      f"{merged} local branches are fully merged and can be pruned: {where}."))
    cards += [(card.get("tag", ""), card["title"], card["body"]) for card in notes.get("across", [])]
    across = "\n".join(f'  <div{attr([tag] if tag else [])}><h3>{rich(title)}</h3>'
                       f'<p>{rich(body)}</p></div>' for tag, title, body in cards)

    lede = notes.get("lede") or (
        f"Every git repository on this machine, checked against its remote. "
        f"{len(disk)} of {len(repos)} hold work that exists only on this disk.")

    footer = ["Read-only review: nothing was committed, pushed or deleted."]
    footer.append(f"Every remote was fetched on {day(data['date'])}, so ahead and behind counts "
                  "are current as of then." if data["fetched"] else
                  "Remotes were not fetched, so ahead and behind counts may be out of date.")
    sources = ["git"] + (["the GitHub CLI (open PRs, issues, recent CI runs)"] if data["github"] else [])
    sources += ["TODO and WORKLOG files",
                f"Claude sessions from the last {data['session_days']} days "
                f"({data['session_folders']} project folders)"]
    footer.append("Sources: " + ", ".join(sources) + ".")
    if data["skipped"]:
        footer.append("Session transcripts, worklogs and TODO files were not read for: " + ", ".join(data["skipped"]) + ".")
    if notes.get("footer"):
        footer.append(notes["footer"])

    template = string.Template(open(os.path.join(HERE, "..", "template.html")).read())
    page = template.substitute(
        date=data["date"], kicker=f"{html.escape(data['machine'])} · {day(data['date'], year=True)}",
        lede=rich(lede), repos=len(repos), checkouts=data["checkouts"], disk=len(disk),
        ci=len(failing), branches=merged, priorities=priority_items,
        priority_hidden="" if priorities else " hidden",
        groups="\n\n".join(groups), across=across,
        across_hidden="" if cards else " hidden", footer=rich(" ".join(footer)))

    out = args.out or f"repo-report-{data['date']}.html"
    with open(out, "w") as handle:
        handle.write(page)
    print(f"{os.path.abspath(out)}\n{len(repos)} repos: {len(disk)} disk, {len(failing)} ci, "
          f"{merged} merged branches")


if __name__ == "__main__":
    main()
