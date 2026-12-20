#!/data/data/com.termux/files/usr/bin/bash

# Reads the version from config/config.conf (the single source of truth).
BASE="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}"
CONF="$BASE/config/config.conf"

VERSION=$(grep -E '^VERSION=' "$CONF" 2>/dev/null | head -1 | cut -d= -f2)

echo "================================="
echo " GalaxyHub v${VERSION:-unknown}"
echo "================================="
