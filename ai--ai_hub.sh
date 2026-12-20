#!/data/data/com.termux/files/usr/bin/bash
# The AI Hub lives in modules/ai_hub.sh; this wrapper keeps the old path working.
exec bash "${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/modules/ai_hub.sh" "$@"
