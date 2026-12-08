.PHONY: check syntax linux vm

# Everything to run before calling a change done.
# `make linux CASES="handoff git"` runs named cases only.
# `make check VM=dotfiles-base-ubuntu` also runs the cases in real VMs
# (see agents/claude/home/skills/linux-vm-check/SKILL.md).
check: syntax linux $(if $(VM),vm)

syntax:
	@script/check-syntax

linux:
	@test/linux/run.sh $(CASES)

vm:
	@test/linux/run-vm.sh $(VM) $(CASES)
