.PHONY: check syntax linux

# Everything to run before calling a change done.
# `make linux CASES="handoff git"` runs named cases only.
check: syntax linux

syntax:
	@script/check-syntax

linux:
	@test/linux/run.sh $(CASES)
