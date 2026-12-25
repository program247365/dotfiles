#!/bin/sh
#
# The daily 5:00 AM qmd sync (com.kevin.qmd-sync, set up by install.darwin.sh).
# Repairs node first: nobody is around at that hour to notice it broke.

sh "$HOME/.dotfiles/tools/qmd/ensure-node.darwin.sh" || exit 1
exec "$HOME/.kevin/bin/search" update qmd
