#!/data/data/com.termux/files/usr/bin/bash
# The real module lives in modules/system_monitor.sh; this wrapper keeps the old path working.
exec bash "${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/modules/system_monitor.sh" "$@"
