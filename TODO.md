# TODO

## Linux support: known gaps after phase 1

- [ ] On a box without `gh`, the tracked github.com credential helper prints
      `gh: not found` before the box's own helper answers. Guard it.
- [ ] Tools that write to `~/.zshrc` still write into the tracked file on the
      Mac (a broot upgrade did during `dot`; removed by hand).
- [ ] The `linux-vm-check` skill reaches `~/.claude/skills` only after the
      branch is merged and `dot` has run. Run `dot` after merging.
- [ ] Tighten the weak assertions in the `handoff` and `git` cases
      (`test/linux/cases/`).
- [ ] `script/check-syntax` skips zsh files silently when zsh is missing. Make
      the skip loud.
