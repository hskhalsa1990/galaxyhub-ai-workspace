#!/data/data/com.termux/files/usr/bin/bash
# Old location kept for compatibility. The settings menu is modules/settings.sh (it validates what you
# type and never runs the config file as a script).
exec bash "${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/modules/settings.sh" "$@"
