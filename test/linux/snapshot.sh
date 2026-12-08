# snapshot_repo REPO DEST: the copy of the repo that the cases install from.
# A fresh clone with the working tree's uncommitted work laid over it: no
# git-ignored machine-local files, and a real .git even when REPO is a git
# worktree. Sourced by run.sh and run-vm.sh.

snapshot_repo() {
  local repo="$1" dest="$2"
  git clone -q "$repo" "$dest" || return 1
  (
    cd "$repo" || exit 1
    git ls-files -d -z | (cd "$dest" && xargs -0 rm -f)
    git ls-files -co --exclude-standard -z | while IFS= read -r -d '' file; do
      [ -e "$file" ] || [ -L "$file" ] || continue
      mkdir -p "$dest/$(dirname "$file")"
      cp -pPR "$file" "$dest/$file"
    done
  ) || return 1
  # The user on the test machine is not the owner; git writes some packs
  # owner-only.
  chmod -R a+rX "$dest"
}
