.PHONY: check syntax status hooks homebrew linux vm

# Everything to run before calling a change done.
# `make linux CASES="handoff git"` runs named cases only.
# `make check VM=dotfiles-base-ubuntu` also runs the cases in real VMs
# (see agents/claude/home/skills/linux-vm-check/SKILL.md).
check: syntax status hooks homebrew linux $(if $(VM),vm)

syntax:
	@script/check-syntax

status:
	@python3 -m unittest discover -s test/status

hooks:
	@python3 -m unittest discover -s test/hooks

homebrew:
	@python3 -m unittest discover -s test/homebrew

linux:
	@test/linux/run.sh $(CASES)

vm:
	@test/linux/run-vm.sh $(VM) $(CASES)
