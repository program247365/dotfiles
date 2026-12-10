#!/usr/bin/env python3
"""Collect the state of every git repository under the given directories.

Writes everything to a JSON facts file and prints a short digest. Each repo
gets its state (red, amber, green), its filter tags and its fact lines decided
here, by rule, so the report does not depend on anyone's reading of raw git
output. Read-only apart from `git fetch`, which updates remote-tracking refs.

    collect.py [--no-fetch] [--no-gh] [--depth N] [--days N] [--sessions N]
               [--skip TEXT]... [--out FILE] DIR...
"""
import argparse
import datetime
import glob
import json
import os
import re
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

HOME = os.path.expanduser("~")
STANDARD_FILES = ["README.md", "AGENTS.md", "CLAUDE.md", "WORKLOG.md", "TODO.md",
                  "TODO.txt", "Makefile", "LICENSE", "LICENSE.md", ".github/workflows"]


def run(cmd, cwd=None, timeout=120):
    """Return (stdout, ok, stderr). Never raises: a failed command is a fact, not a crash."""
    try:
        done = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return done.stdout.strip(), done.returncode == 0, done.stderr.strip()
    except (OSError, subprocess.TimeoutExpired) as error:
        return "", False, str(error)


def git(repo, *args):
    return run(["git", *args], cwd=repo)[0]


def tilde(path):
    return "~" + path[len(HOME):] if path.startswith(HOME) else path


def short_date(iso):
    try:
        day = datetime.date.fromisoformat(iso[:10])
        return f"{day.day} {day.strftime('%b')}"
    except ValueError:
        return iso


def plural(count, word):
    if count == 1:
        return f"{count} {word}"
    return f"{count} {word}es" if word.endswith(("ch", "sh")) else f"{count} {word}s"


def names(items, limit=4):
    shown = ", ".join(f"`{item}`" for item in items[:limit])
    return shown + (f" and {len(items) - limit} more" if len(items) > limit else "")


def find_repos(dirs, depth):
    found = []
    for order, top in enumerate(dirs):
        top = os.path.abspath(os.path.expanduser(top))
        base = top.rstrip(os.sep).count(os.sep)
        for current, subdirs, files in os.walk(top):
            if ".git" in subdirs or ".git" in files:
                found.append((order, current))
                subdirs[:] = []
                continue
            subdirs[:] = [d for d in subdirs if d != "node_modules" and not d.startswith(".")]
            if current.count(os.sep) - base >= depth:
                subdirs[:] = []
    return found


def github_slug(remote):
    match = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$", remote)
    return match.group(1) if match else None


def scan(order, path, fetch, skip):
    repo = {"path": path, "name": os.path.basename(path), "order": order,
            "skipped": any(text in path for text in skip),
            "worktree": os.path.isfile(os.path.join(path, ".git"))}
    repo["remote"] = git(path, "remote", "get-url", "origin")
    repo["slug"] = github_slug(repo["remote"])
    repo["fetch_error"] = ""
    if fetch and repo["remote"]:
        _, ok, err = run(["git", "fetch", "--quiet"], cwd=path)
        if not ok:
            repo["fetch_error"] = (err.splitlines() or ["fetch failed"])[0][:120]

    default = git(path, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    if not default:
        for candidate in ("origin/main", "origin/master", "main", "master"):
            if run(["git", "rev-parse", "-q", "--verify", candidate], cwd=path)[1]:
                default = candidate
                break
    repo["default"] = default
    repo["branch"] = git(path, "branch", "--show-current")
    repo["head"] = git(path, "rev-parse", "HEAD")
    repo["commits"] = int(git(path, "rev-list", "--count", "HEAD") or 0)
    last = git(path, "log", "-1", "--format=%cs\t%s").split("\t")
    repo["last_date"], repo["last_subject"] = last[0], (last[1] if len(last) > 1 else "")

    status = git(path, "status", "--porcelain").splitlines()
    # run() strips output, so the first line may have lost its leading space.
    entries = [line.split(None, 1) for line in status]
    repo["modified"] = [e[1] for e in entries if len(e) == 2 and e[0] != "??"]
    repo["untracked"] = [e[1] for e in entries if len(e) == 2 and e[0] == "??"]
    repo["stashes"] = len(git(path, "stash", "list").splitlines())

    repo["upstream"] = git(path, "rev-parse", "--abbrev-ref", "@{u}")
    repo["ahead"] = repo["behind"] = 0
    if repo["upstream"]:
        counts = git(path, "rev-list", "--left-right", "--count", "HEAD...@{u}").split()
        if len(counts) == 2:
            repo["ahead"], repo["behind"] = int(counts[0]), int(counts[1])

    repo["branches"] = []
    repo["unpushed"] = {}
    for branch in git(path, "for-each-ref", "refs/heads", "--format=%(refname:short)").splitlines():
        only_here = int(git(path, "rev-list", "--count", branch, "--not", "--remotes") or 0)
        if only_here and repo["remote"]:
            repo["unpushed"][branch] = only_here
        if not default or branch == default.replace("origin/", "", 1):
            continue
        on_remote = run(["git", "rev-parse", "-q", "--verify",
                         f"refs/remotes/origin/{branch}"], cwd=path)[1]
        unmerged = int(git(path, "rev-list", "--count", f"{default}..{branch}") or 0)
        repo["branches"].append({"name": branch, "unmerged": unmerged, "on_remote": on_remote})

    repo["files"] = [f for f in STANDARD_FILES if os.path.exists(os.path.join(path, f))]
    makefile = os.path.join(path, "Makefile")
    repo["make_check"] = os.path.isfile(makefile) and bool(
        re.search(r"^check:", open(makefile, errors="ignore").read(), re.M))
    tracked = git(path, "ls-files").splitlines()
    repo["test_files"] = sum(1 for f in tracked if re.search(r"(test|spec)[s_./]", f, re.I))
    repo["env_tracked"] = ".env" in tracked

    repo["todo"] = None
    for todo in () if repo["skipped"] else ("TODO.md", "TODO.txt"):
        todo_path = os.path.join(path, todo)
        if os.path.isfile(todo_path):
            text = open(todo_path, errors="ignore").read()
            opened = re.findall(r"^\s*[-*] \[ \] (.*)", text, re.M)
            if "[ ]" not in text and not re.search(r"\[[xX]\]", text):
                opened = re.findall(r"^[-*] (.*)", text, re.M)  # a plain list, no checkboxes
            repo["todo"] = {"file": todo, "open": len(opened),
                            "done": len(re.findall(r"^\s*[-*] \[[xX]\]", text, re.M)),
                            "edited": git(path, "log", "-1", "--format=%cs", "--", todo),
                            "items": [item[:140] for item in opened[:5]]}
            break

    repo["worklog"] = []
    worklog = os.path.join(path, "WORKLOG.md")
    if os.path.isfile(worklog) and not repo["skipped"]:
        lines = open(worklog, errors="ignore").read().splitlines()
        hits = [i for i, line in enumerate(lines) if re.search(r"revisit|^\W*next\b", line, re.I)]
        for i in hits[-2:]:
            note = lines[i].strip()
            if note.rstrip(":").lower().endswith(("next time", "revisit")):
                for following in lines[i + 1:i + 4]:
                    if following.startswith("#"):
                        break
                    note += " " + following.strip()
            repo["worklog"].append(note[:240])
    return repo


def ask_github(repo):
    slug = repo["slug"]
    info = {"visibility": "", "archived": False, "prs": [], "issues": 0, "failing": []}

    def gh_json(*args):
        out, ok, _ = run(["gh", *args], timeout=60)
        try:
            return json.loads(out) if ok and out else None
        except ValueError:
            return None

    view = gh_json("repo", "view", slug, "--json", "visibility,isArchived")
    if view:
        info["visibility"], info["archived"] = view["visibility"], view["isArchived"]
    info["prs"] = [{"number": pr["number"], "title": pr["title"][:90], "since": pr["createdAt"][:10]}
                   for pr in gh_json("pr", "list", "-R", slug, "--state", "open",
                                     "--json", "number,title,createdAt") or []]
    info["issues"] = len(gh_json("issue", "list", "-R", slug, "--state", "open",
                                 "--json", "number") or [])
    runs = gh_json("run", "list", "-R", slug, "-L", "15", "--json",
                   "databaseId,workflowName,conclusion,status,createdAt") or []
    by_workflow = {}
    for item in runs:
        if item["status"] == "completed":
            by_workflow.setdefault(item["workflowName"], []).append(item)
    for workflow, items in by_workflow.items():
        recent = items[:5]
        if len(recent) >= 2 and all(item["conclusion"] == "failure" for item in recent):
            log = run(["gh", "run", "view", str(recent[0]["databaseId"]), "-R", slug,
                       "--log-failed"], timeout=60)[0]
            causes = []
            for line in log.splitlines():
                text = re.sub(r"^.*?\dZ ", "", line).strip()
                # A message ("SomeError: why", "fatal: why"), not a traceback frame.
                if re.search(r"(error|fatal|denied)\S*: \S", text, re.I) and "exit code" not in text:
                    causes.append(text[:160].replace("`", "'"))
            info["failing"].append({"workflow": workflow, "runs": len(recent),
                                    "since": recent[-1]["createdAt"][:10], "causes": causes[:2]})
    return info


def session_summary(path):
    first = ending = ended_on = None
    with open(path, errors="ignore") as lines:
        for line in lines:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            role = entry.get("type")
            if role not in ("user", "assistant") or entry.get("isSidechain"):
                continue
            content = entry.get("message", {}).get("content")
            if isinstance(content, list):
                content = " ".join(b.get("text", "") for b in content
                                   if isinstance(b, dict) and b.get("type") == "text")
            text = (content or "").strip() if isinstance(content, str) else ""
            if not text:
                continue
            ended_on = role
            if role == "assistant":
                ending = text
            elif not text.startswith("<"):
                first = first or text
    if first is None:
        return None
    return {"date": time.strftime("%F", time.localtime(os.path.getmtime(path))),
            "ended_on": ended_on, "ask": " ".join(first.split())[:200],
            "end": " ".join((ending or "").split())[-350:]}


def read_sessions(root, days, per_project, skip):
    folders = {}
    cutoff = time.time() - days * 86400
    if not os.path.isdir(root):
        return folders
    for project in sorted(os.listdir(root)):
        files = sorted(glob.glob(os.path.join(root, project, "*.jsonl")),
                       key=os.path.getmtime, reverse=True)
        files = [f for f in files if os.path.getmtime(f) >= cutoff]
        if not files:
            continue
        if any(text in project for text in skip):
            folders[project] = {"skipped": True, "count": len(files), "sessions": []}
            continue
        summaries = [s for s in map(session_summary, files[:per_project]) if s]
        folders[project] = {"skipped": False, "count": len(files), "sessions": summaries}
    return folders


def judge(repo):
    """Turn raw state into fact lines, filter tags and a red/amber/green state."""
    facts, muted, tags = [], [], set()
    red = False

    if not repo["remote"]:
        facts.append("It has no remote, so this disk holds the only copy.")
        tags.add("disk")
    if repo["fetch_error"]:
        facts.append(f"Fetching failed (`{repo['fetch_error']}`); the remote may be gone.")
        tags.add("disk")
    ahead, behind = repo["ahead"], repo["behind"]
    if ahead and behind:
        facts.append(f"`{repo['branch']}` has diverged from the remote: {ahead} ahead and "
                     f"{behind} behind. Compare both sides before pushing or pulling.")
        red = True
    elif behind:
        facts.append(f"{plural(behind, 'commit')} behind the remote on `{repo['branch']}`.")
    if repo["remote"] and repo["branch"] and not repo["upstream"]:
        facts.append(f"The checked-out branch `{repo['branch']}` has no upstream.")
    for branch, count in repo["unpushed"].items():
        if not (ahead and behind and branch == repo["branch"]):
            facts.append(f"`{branch}` has {plural(count, 'commit')} that the remote does not have.")
        tags.add("disk")
    if repo["modified"]:
        facts.append(f"{plural(len(repo['modified']), 'modified file')} uncommitted: "
                     f"{names(repo['modified'])}.")
        tags.add("disk")
    if repo["untracked"]:
        facts.append(f"{plural(len(repo['untracked']), 'untracked path')}: "
                     f"{names(repo['untracked'])}.")
    if repo["stashes"]:
        facts.append(f"{plural(repo['stashes'], 'stash')} waiting.")
    if repo["env_tracked"]:
        facts.append("A `.env` file is tracked in git.")
        red = True

    hub = repo.get("github") or {}
    for failing in hub.get("failing", []):
        cause = f" Cause: `{failing['causes'][0]}`." if failing["causes"] else ""
        facts.append(f"The `{failing['workflow']}` workflow has failed on its last "
                     f"{failing['runs']} runs, back to {short_date(failing['since'])}.{cause}")
        tags.add("ci")
    for pr in hub.get("prs", [])[:3]:
        facts.append(f"PR #{pr['number']} open since {short_date(pr['since'])}: {pr['title']}")
    if hub.get("issues"):
        muted.append(f"{plural(hub['issues'], 'open issue')}.")

    merged = [b for b in repo["branches"] if not b["unmerged"]]
    repo["merged_branches"] = len(merged)
    if merged:
        also = sum(1 for b in merged if b["on_remote"])
        tail = f" ({also} also on the remote)" if also else ""
        facts.append(f"{plural(len(merged), 'merged branch')} "
                     f"to prune: {names([b['name'] for b in merged])}{tail}.")
        tags.add("branches")

    for other in repo.get("checkouts", []):
        where = f"`{tilde(other['path'])}`"
        if other["worktree"]:
            state = "merged, so it can be removed" if other.get("merged") else "not merged"
            facts.append(f"Worktree {where} is on `{other['branch']}`, which is {state}.")
        elif other.get("behind") is None:
            facts.append(f"The checkout at {where} is on a commit this one does not have.")
        elif other["behind"]:
            facts.append(f"The checkout at {where} is {plural(other['behind'], 'commit')} "
                         "behind this one.")
        if other.get("dirty"):
            facts.append(f"The checkout at {where} has uncommitted changes.")

    if repo["todo"]:
        todo = repo["todo"]
        muted.append(f"`{todo['file']}`: {todo['open']} open, {todo['done']} done, "
                     f"last edited {short_date(todo['edited'])}.")
    if repo["test_files"] and not repo["make_check"]:
        muted.append("It has tests but no `make check` target.")
    if hub.get("visibility") == "PUBLIC":
        muted.append("This repository is public.")

    repo["facts"], repo["muted"], repo["tags"] = facts, muted, sorted(tags)
    repo["state"] = "red" if red or tags & {"disk", "ci"} else "amber" if facts else "green"


def digest(data):
    print(f"{len(data['repos'])} repositories, {data['checkouts']} checkouts. "
          f"Facts: {data['out']}\n")
    quiet = []
    for repo in data["repos"]:
        extras = repo["sessions"] or repo["worklog"] or (repo["todo"] and repo["todo"]["open"])
        if repo["state"] == "green" and not extras and not repo["sessions_skipped"]:
            quiet.append(repo["name"])
            continue
        tags = f"; {' '.join(repo['tags'])}" if repo["tags"] else ""
        print(f"## {repo['name']} [{repo['state']}{tags}] last commit {repo['last_date']}")
        for fact in repo["facts"]:
            print(f"- {fact}")
        for fact in repo["muted"]:
            print(f"  ({fact})")
        if repo["todo"] and repo["todo"]["items"]:
            print("  todo: " + " | ".join(repo["todo"]["items"]))
        for note in repo["worklog"]:
            print(f"  worklog: {note}")
        if repo["sessions_skipped"]:
            print("  sessions, worklog and TODO: not read (skipped on request)")
        for session in repo["sessions"]:
            print(f"  session {session['date']} ended on {session['ended_on']}: "
                  f"ASK {session['ask']} END {session['end']}")
        print()
    if quiet:
        print("Green, nothing to add: " + ", ".join(quiet) + "\n")
    for folder, info in data["other_sessions"].items():
        for session in info["sessions"][:1]:
            print(f"## session outside any repo ({folder}) {session['date']}: "
                  f"ASK {session['ask']} END {session['end']}\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("dirs", nargs="+", metavar="DIR")
    parser.add_argument("--no-fetch", action="store_true")
    parser.add_argument("--no-gh", action="store_true")
    parser.add_argument("--depth", type=int, default=2)
    parser.add_argument("--days", type=int, default=45, help="how far back to read sessions")
    parser.add_argument("--sessions", type=int, default=2, help="sessions to read per project")
    parser.add_argument("--session-root", default=os.path.join(HOME, ".claude", "projects"))
    parser.add_argument("--skip", action="append", default=[],
                        help="text in a repo path whose transcripts, WORKLOG and TODO must not be read")
    parser.add_argument("--out", default=os.path.join(tempfile.gettempdir(), "repo-report-facts.json"))
    args = parser.parse_args()

    found = find_repos(args.dirs, args.depth)
    with ThreadPoolExecutor(8) as pool:
        checkouts = list(pool.map(lambda item: scan(*item, fetch=not args.no_fetch, skip=args.skip), found))

    # Checkouts that share a remote are one repository. The primary is the
    # fullest ordinary clone; the rest are reported as facts about it.
    groups = {}
    for checkout in checkouts:
        key = checkout["slug"] or checkout["remote"] or checkout["path"]
        groups.setdefault(key.lower(), []).append(checkout)
    repos = []
    for members in groups.values():
        members.sort(key=lambda c: (c["worktree"], -c["commits"], c["order"], c["path"]))
        primary, primary["checkouts"] = members[0], []
        for other in members[1:]:
            entry = {"path": other["path"], "worktree": other["worktree"],
                     "branch": other["branch"], "dirty": bool(other["modified"])}
            if other["worktree"]:
                entry["merged"] = any(b["name"] == other["branch"] and not b["unmerged"]
                                      for b in primary["branches"])
            else:
                count, ok, _ = run(["git", "rev-list", "--count", f"{other['head']}..HEAD"],
                                   cwd=primary["path"])
                entry["behind"] = int(count) if ok else None
            primary["checkouts"].append(entry)
        repos.append(primary)

    if not args.no_gh:
        with ThreadPoolExecutor(6) as pool:
            hosted = [repo for repo in repos if repo["slug"] and not repo["fetch_error"]]
            for repo, info in zip(hosted, pool.map(ask_github, hosted)):
                repo["github"] = info

    folders = read_sessions(args.session_root, args.days, args.sessions, args.skip)
    for repo in repos:
        key = re.sub(r"[^A-Za-z0-9]", "-", repo["path"])
        info = folders.pop(key, None) or {"skipped": False, "sessions": []}
        repo["sessions"], repo["sessions_skipped"] = info["sessions"], info["skipped"] or repo["skipped"]
        judge(repo)

    order = {"red": 0, "amber": 1, "green": 2}
    repos.sort(key=lambda r: (order[r["state"]], "disk" not in r["tags"], r["name"].lower()))
    data = {"date": datetime.date.today().isoformat(),
            "machine": run(["hostname", "-s"])[0],
            "fetched": not args.no_fetch, "github": not args.no_gh,
            "session_days": args.days, "session_folders": len(folders) + sum(
                1 for r in repos if r["sessions"] or r["sessions_skipped"]),
            "skipped": args.skip, "checkouts": len(checkouts), "repos": repos,
            "other_sessions": {k: v for k, v in folders.items() if v["sessions"]},
            "out": args.out}
    with open(args.out, "w") as out:
        json.dump(data, out, indent=1)
    digest(data)


if __name__ == "__main__":
    main()
