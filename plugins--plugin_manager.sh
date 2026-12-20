#!/data/data/com.termux/files/usr/bin/bash
# The real module lives in modules/plugin_manager.sh; this wrapper keeps the old path working.
exec bash "${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/modules/plugin_manager.sh" "$@"
